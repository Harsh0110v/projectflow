from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole
)
from app.core.dependencies import get_current_user


def get_workspace_membership(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> WorkspaceMember:

    membership = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found"
        )

    return membership


def require_workspace_admin(
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    )
) -> WorkspaceMember:

    allowed_roles = (
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN
    )

    if membership.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace administrator permission required"
        )

    return membership


def require_workspace_owner(
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    )
) -> WorkspaceMember:

    if membership.role != WorkspaceRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace owner permission required"
        )

    return membership