from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)

from app.models.project_member import (
    ProjectMember,
    ProjectRole,
)

from app.models.project import Project


def lock_ai_review_access(
    db: Session,
    *,
    workspace_id: int,
    project_id: int,
    user_id: int,
) -> Project:

    workspace_membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if workspace_membership is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    project = db.scalar(
        select(Project)
        .where(
            Project.id == project_id,
            Project.workspace_id == workspace_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if project is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    if workspace_membership.role in (
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN,
    ):

        return project

    project_membership = db.scalar(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if project_membership is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    if project_membership.role != ProjectRole.MANAGER:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You do not have permission "
                "to review AI proposals."
            ),
        )

    return project