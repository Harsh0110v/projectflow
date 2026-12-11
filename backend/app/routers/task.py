from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.task import Task
from app.models.kanban_column import KanbanColumn

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
)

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


def lock_task_project(
    db: Session,
    project_id: int,
):

    project = lock_project(db, project_id)

    if project is None:

        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )


@router.get(
    "",
    response_model=list[TaskResponse],
)
def list_tasks(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    return get_project_tasks(
        db,
        access.project.id,
    )


@router.get(
    "/assignees",
    response_model=list[TaskAssigneeResponse],
)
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

    try:

        lock_task_project(
            db,
            access.project.id,
        )

        require_task_assignment_permission(
            access,
            data.assignee_id,
        )

        validate_task_column(
            db,
            access.project.id,
            data.column_id,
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

        record_task_activity(
            db,
            task=task,
            workspace_id=access.project.workspace_id,
            actor_id=access.user_id,
            action="task_created",
            description=f'Created task "{task.title}".',
        )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to create task",
        )

    db.refresh(task)

    return task


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
)
def read_task(
    task_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    return get_project_task(
        db,
        access.project.id,
        task_id,
    )


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
def update_task(
    task_id: int,
    data: TaskUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        lock_task_project(
            db,
            access.project.id,
        )

        task = get_project_task(
            db,
            access.project.id,
            task_id,
            for_update=True,
        )

        require_task_update_permission(
            access,
            task,
        )

        updates = data.model_dump(
            exclude_unset=True,
        )

        old_column = db.get(
            KanbanColumn,
            task.column_id,
        )

        new_column = old_column

        if "column_id" in updates:

            new_column = validate_task_column(
                db,
                access.project.id,
                updates["column_id"],
            )

        if "assignee_id" in updates:

            require_task_assignment_permission(
                access,
                updates["assignee_id"],
            )

            validate_task_assignee(
                db,
                access.project.workspace_id,
                access.project.id,
                updates["assignee_id"],
            )

        changed_fields = [
            field
            for field, value in updates.items()
            if getattr(task, field) != value
        ]

        for field, value in updates.items():

            setattr(
                task,
                field,
                value,
            )

        if "column_id" in changed_fields:

            old_column_name = (
                old_column.name
                if old_column is not None
                else "Unknown"
            )

            new_column_name = (
                new_column.name
                if new_column is not None
                else "Unknown"
            )

            action = "task_moved"

            if (
                new_column is not None
                and new_column.is_completed
            ):

                action = "task_completed"

            elif (
                old_column is not None
                and old_column.is_completed
            ):

                action = "task_reopened"

            record_task_activity(
                db,
                task=task,
                workspace_id=access.project.workspace_id,
                actor_id=access.user_id,
                action=action,
                description=(
                    f'Moved task "{task.title}" '
                    f'from "{old_column_name}" '
                    f'to "{new_column_name}".'
                ),
            )

        if "assignee_id" in changed_fields:

            action = (
                "task_unassigned"
                if task.assignee_id is None
                else "task_assigned"
            )

            description = (
                f'Removed assignee from "{task.title}".'
                if task.assignee_id is None
                else f'Changed assignee for "{task.title}".'
            )

            record_task_activity(
                db,
                task=task,
                workspace_id=access.project.workspace_id,
                actor_id=access.user_id,
                action=action,
                description=description,
            )

        other_changes = [
            field
            for field in changed_fields
            if field not in [
                "column_id",
                "assignee_id",
            ]
        ]

        if other_changes:

            field_names = ", ".join(
                field.replace("_", " ")
                for field in other_changes
            )

            record_task_activity(
                db,
                task=task,
                workspace_id=access.project.workspace_id,
                actor_id=access.user_id,
                action="task_updated",
                description=(
                    f'Updated task "{task.title}": '
                    f'{field_names}.'
                ),
            )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update task",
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

    try:

        lock_task_project(
            db,
            access.project.id,
        )

        task = get_project_task(
            db,
            access.project.id,
            task_id,
            for_update=True,
        )

        record_task_activity(
            db,
            task=task,
            workspace_id=access.project.workspace_id,
            actor_id=access.user_id,
            action="task_deleted",
            description=f'Deleted task "{task.title}".',
        )

        db.delete(task)

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete task",
        )

    return {
        "message": "Task deleted successfully",
    }