from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.project import Project
from app.models.project_member import ProjectMember


def unassign_project_tasks(
    db: Session,
    project_id: int,
    user_id: int,
) -> None:

    db.execute(
        update(Task)
        .where(
            Task.project_id == project_id,
            Task.assignee_id == user_id,
        )
        .values(assignee_id=None)
    )


def unassign_workspace_tasks(
    db: Session,
    workspace_id: int,
    user_id: int,
) -> None:

    workspace_projects = select(Project.id).where(
        Project.workspace_id == workspace_id
    )

    db.execute(
        update(Task)
        .where(
            Task.project_id.in_(workspace_projects),
            Task.assignee_id == user_id,
        )
        .values(assignee_id=None)
    )


def unassign_inaccessible_project_tasks(
    db: Session,
    workspace_id: int,
    user_id: int,
) -> None:

    assigned_projects = select(
        ProjectMember.project_id
    ).where(
        ProjectMember.user_id == user_id
    )

    inaccessible_projects = select(
        Project.id
    ).where(
        Project.workspace_id == workspace_id,
        Project.id.not_in(assigned_projects),
    )

    db.execute(
        update(Task)
        .where(
            Task.project_id.in_(inaccessible_projects),
            Task.assignee_id == user_id,
        )
        .values(assignee_id=None)
    )