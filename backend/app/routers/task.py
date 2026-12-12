from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.task import Task
from app.models.kanban_column import KanbanColumn

from app.core.transactions import database_transaction
from app.core.project_permissions import ProjectAccess, get_project_access

from app.core.task_permissions import (
    require_task_update_permission,
    require_task_delete_permission,
    require_task_assignment_permission,
)

from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskAssigneeResponse,
)

from app.services.task_service import (
    get_project_task,
    get_project_tasks,
    validate_task_column,
    validate_task_assignee,
    get_eligible_assignees,
)

from app.services.kanban_service import lock_project
from app.services.task_activity_service import record_task_activity


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/tasks",
    tags=["Tasks"],
)


def lock_task_project(db: Session, project_id: int):
    if lock_project(db, project_id) is None:
        raise HTTPException(404, "Project not found")


def validate_assignment(
    db: Session,
    access: ProjectAccess,
    assignee_id: int | None,
):
    require_task_assignment_permission(access, assignee_id)

    validate_task_assignee(
        db,
        access.project.workspace_id,
        access.project.id,
        assignee_id,
    )


def record_activity(
    db: Session,
    access: ProjectAccess,
    task: Task,
    action: str,
    description: str,
):
    record_task_activity(
        db,
        task=task,
        workspace_id=access.project.workspace_id,
        actor_id=access.user_id,
        action=action,
        description=description,
    )


def record_task_changes(
    db: Session,
    access: ProjectAccess,
    task: Task,
    changed_fields: list[str],
    old_column: KanbanColumn | None,
    new_column: KanbanColumn | None,
):
    if "column_id" in changed_fields:
        old_name = old_column.name if old_column else "Unknown"
        new_name = new_column.name if new_column else "Unknown"

        action = "task_moved"

        if new_column and new_column.is_completed:
            action = "task_completed"

        elif old_column and old_column.is_completed:
            action = "task_reopened"

        record_activity(
            db,
            access,
            task,
            action,
            f'Moved task "{task.title}" from "{old_name}" to "{new_name}".',
        )

    if "assignee_id" in changed_fields:
        if task.assignee_id is None:
            action = "task_unassigned"
            description = f'Removed assignee from "{task.title}".'
        else:
            action = "task_assigned"
            description = f'Changed assignee for "{task.title}".'

        record_activity(db, access, task, action, description)

    other_changes = [
        field.replace("_", " ")
        for field in changed_fields
        if field not in ("column_id", "assignee_id")
    ]

    if other_changes:
        field_names = ", ".join(other_changes)

        record_activity(
            db,
            access,
            task,
            "task_updated",
            f'Updated task "{task.title}": {field_names}.',
        )


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    return get_project_tasks(db, access.project.id)


@router.get("/assignees", response_model=list[TaskAssigneeResponse])
def list_task_assignees(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    users = get_eligible_assignees(
        db,
        access.project.workspace_id,
        access.project.id,
    )

    return [
        TaskAssigneeResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
        )
        for user in users
    ]


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    data: TaskCreate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    with database_transaction(db, "Unable to create task"):
        lock_task_project(db, access.project.id)

        require_task_assignment_permission(access, data.assignee_id)

        validate_task_column(
            db, access.project.id, data.column_id
        )

        validate_task_assignee(
            db,
            access.project.workspace_id,
            access.project.id,
            data.assignee_id,
        )

        task = Task(
            project_id=access.project.id,
            column_id=data.column_id,
            title=data.title,
            description=data.description,
            assignee_id=data.assignee_id,
            created_by=access.user_id,
            priority=data.priority,
            deadline=data.deadline,
        )

        db.add(task)
        db.flush()

        record_activity(
            db,
            access,
            task,
            "task_created",
            f'Created task "{task.title}".',
        )

    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskResponse)
def read_task(
    task_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    return get_project_task(db, access.project.id, task_id)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    data: TaskUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    with database_transaction(db, "Unable to update task"):
        lock_task_project(db, access.project.id)

        task = get_project_task(
            db, access.project.id, task_id, for_update=True
        )

        require_task_update_permission(access, task)

        updates = data.model_dump(exclude_unset=True)

        old_column = db.get(KanbanColumn, task.column_id)
        new_column = old_column

        if "column_id" in updates:
            new_column = validate_task_column(
                db, access.project.id, updates["column_id"]
            )

        if "assignee_id" in updates:
            validate_assignment(db, access, updates["assignee_id"])

        changed_fields = [
            field
            for field, value in updates.items()
            if getattr(task, field) != value
        ]

        for field, value in updates.items():
            setattr(task, field, value)

        record_task_changes(
            db,
            access,
            task,
            changed_fields,
            old_column,
            new_column,
        )

    db.refresh(task)
    return task


@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    require_task_delete_permission(access)

    with database_transaction(db, "Unable to delete task"):
        lock_task_project(db, access.project.id)

        task = get_project_task(
            db, access.project.id, task_id, for_update=True
        )

        record_activity(
            db,
            access,
            task,
            "task_deleted",
            f'Deleted task "{task.title}".',
        )

        db.delete(task)

    return {"message": "Task deleted successfully"}