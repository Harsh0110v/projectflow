from fastapi import HTTPException

from sqlalchemy import select, or_, case
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.task import Task, TaskPriority
from app.models.kanban_column import KanbanColumn
from app.models.project_member import ProjectMember

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)


def get_project_task(
    db: Session,
    project_id: int,
    task_id: int,
    for_update: bool = False,
) -> Task:

    statement = select(Task).where(
        Task.project_id == project_id,
        Task.id == task_id,
    )

    if for_update:

        statement = (
            statement
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    task = db.scalar(statement)

    if task is None:

        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task


def validate_task_column(
    db: Session,
    project_id: int,
    column_id: int,
) -> KanbanColumn:

    column = db.scalar(
        select(KanbanColumn)
        .where(
            KanbanColumn.project_id == project_id,
            KanbanColumn.id == column_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if column is None:

        raise HTTPException(
            status_code=422,
            detail="Column does not belong to this project",
        )

    return column


def eligible_assignees_query(
    workspace_id: int,
    project_id: int,
):

    return (
        select(User)
        .join(
            WorkspaceMember,
            WorkspaceMember.user_id == User.id,
        )
        .outerjoin(
            ProjectMember,
            (
                ProjectMember.user_id == User.id
            ) & (
                ProjectMember.project_id == project_id
            ),
        )
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            User.is_active.is_(True),
            or_(
                WorkspaceMember.role.in_([
                    WorkspaceRole.OWNER,
                    WorkspaceRole.ADMIN,
                ]),
                ProjectMember.id.is_not(None),
            ),
        )
    )


def get_eligible_assignees(
    db: Session,
    workspace_id: int,
    project_id: int,
) -> list[User]:

    statement = eligible_assignees_query(
        workspace_id,
        project_id,
    ).order_by(
        User.full_name,
        User.id,
    )

    return list(
        db.scalars(statement).all()
    )


def validate_task_assignee(
    db: Session,
    workspace_id: int,
    project_id: int,
    assignee_id: int | None,
) -> User | None:

    if assignee_id is None:

        return None

    statement = eligible_assignees_query(
        workspace_id,
        project_id,
    ).where(
        User.id == assignee_id
    )

    user = db.scalar(statement)

    if user is None:

        raise HTTPException(
            status_code=422,
            detail="Assignee must be an active user with project access",
        )

    return user


def get_project_tasks(
    db: Session,
    project_id: int,
) -> list[Task]:

    priority_order = case(
        (Task.priority == TaskPriority.HIGH, 1),
        (Task.priority == TaskPriority.MEDIUM, 2),
        (Task.priority == TaskPriority.LOW, 3),
        else_=4,
    )

    deadline_order = case(
        (Task.deadline.is_(None), 1),
        else_=0,
    )

    statement = (
        select(Task)
        .where(
            Task.project_id == project_id
        )
        .order_by(
            priority_order.asc(),
            deadline_order.asc(),
            Task.deadline.asc(),
            Task.id.asc(),
        )
    )

    return list(
        db.scalars(statement).all()
    )