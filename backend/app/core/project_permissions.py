from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.workspace_permissions import get_workspace_membership
from app.models.project import Project

from app.models.project_member import (
    ProjectMember,
    ProjectRole,
)

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)


@dataclass
class ProjectAccess:

    project: Project
    workspace_membership: WorkspaceMember
    project_membership: ProjectMember | None

    @property
    def user_id(self) -> int:
        return self.workspace_membership.user_id

    @property
    def is_workspace_admin(self) -> bool:

        return self.workspace_membership.role in (
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
        )

    @property
    def is_project_manager(self) -> bool:

        return (
            self.project_membership is not None
            and self.project_membership.role == ProjectRole.MANAGER
        )

    @property
    def can_manage_project(self) -> bool:

        return (
            self.is_workspace_admin
            or self.is_project_manager
        )

    @property
    def effective_role(self) -> str:

        if self.is_workspace_admin:
            return self.workspace_membership.role.value

        if self.project_membership is not None:
            return self.project_membership.role.value

        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )


def get_project_access(
    workspace_id: int,
    project_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
) -> ProjectAccess:

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.workspace_id == workspace_id,
        )
    )

    if project is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    project_membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == membership.user_id,
        )
    )

    access = ProjectAccess(
        project=project,
        workspace_membership=membership,
        project_membership=project_membership,
    )

    if (
        not access.is_workspace_admin
        and project_membership is None
    ):

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return access


def require_project_manager(
    access: ProjectAccess = Depends(get_project_access),
) -> ProjectAccess:

    if not access.can_manage_project:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Project manager permission required",
        )

    return access


def require_project_admin(
    access: ProjectAccess = Depends(get_project_access),
) -> ProjectAccess:

    if not access.is_workspace_admin:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace administrator permission required",
        )

    return access