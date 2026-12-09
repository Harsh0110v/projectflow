from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_member import ProjectMember

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)


def get_accessible_projects_query(user_id: int):

    return (
        select(Project)
        .join(
            WorkspaceMember,
            WorkspaceMember.workspace_id == Project.workspace_id,
        )
        .outerjoin(
            ProjectMember,
            (
                ProjectMember.project_id == Project.id
            ) & (
                ProjectMember.user_id == user_id
            ),
        )
        .where(
            WorkspaceMember.user_id == user_id,
            or_(
                WorkspaceMember.role.in_([
                    WorkspaceRole.OWNER,
                    WorkspaceRole.ADMIN,
                ]),
                ProjectMember.id.is_not(None),
            ),
        )
    )


def get_accessible_projects(
    db: Session,
    user_id: int,
) -> list[Project]:

    statement = get_accessible_projects_query(
        user_id
    ).order_by(
        Project.name,
        Project.id,
    )

    return list(
        db.scalars(statement).all()
    )


def get_accessible_workspace_count(
    db: Session,
    user_id: int,
) -> int:

    statement = select(
        WorkspaceMember.workspace_id
    ).where(
        WorkspaceMember.user_id == user_id
    ).distinct()

    return len(
        db.scalars(statement).all()
    )   