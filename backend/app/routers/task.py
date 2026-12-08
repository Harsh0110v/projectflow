from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.task import Task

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


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/tasks",
    tags=["Tasks"],
)


def lock_task_project(
    db: Session,
    project_id: int,
) -> None:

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
    task_data: TaskCreate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    project_id = access.project.id

    try:

        lock_task_project(
            db,
            project_id,
        )

        require_task_assignment_permission(
            access,
            task_data.assignee_id,
        )

        validate_task_column(
            db,
            project_id,
            task_data.column_id,
        )

        validate_task_assignee(
            db,
            access.project.workspace_id,
            project_id,
            task_data.assignee_id,
        )

        task = Task(
            project_id=project_id,
            column_id=task_data.column_id,
            title=task_data.title,
            description=task_data.description,
            assignee_id=task_data.assignee_id,
            created_by=access.user_id,
            priority=task_data.priority,
            deadline=task_data.deadline,
        )

        db.add(task)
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
def retrieve_task(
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
    task_data: TaskUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    project_id = access.project.id

    try:

        lock_task_project(
            db,
            project_id,
        )

        task = get_project_task(
            db,
            project_id,
            task_id,
            for_update=True,
        )

        require_task_update_permission(
            access,
            task,
        )

        updates = task_data.model_dump(
            exclude_unset=True
        )

        if "column_id" in updates:

            validate_task_column(
                db,
                project_id,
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
                project_id,
                updates["assignee_id"],
            )

        for field, value in updates.items():

            setattr(task, field, value)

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
        "message": "Task deleted successfully"
    }