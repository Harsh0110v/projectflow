from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)

from app.core.workspace_permissions import (
    get_workspace_membership,
    require_workspace_admin,
    require_workspace_owner,
)

from app.schemas.workspace_member import (
    WorkspaceMemberCreate,
    WorkspaceMemberUpdate,
    WorkspaceMemberResponse,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/members",
    tags=["Workspace Members"],
)


def build_member_response(
    membership: WorkspaceMember,
    user: User,
) -> WorkspaceMemberResponse:

    return WorkspaceMemberResponse(
        id=membership.id,
        workspace_id=membership.workspace_id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=membership.role,
        joined_at=membership.joined_at,
    )


@router.get(
    "",
    response_model=list[WorkspaceMemberResponse],
)
def list_workspace_members(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    results = db.execute(
        select(WorkspaceMember, User)
        .join(
            User,
            User.id == WorkspaceMember.user_id,
        )
        .where(
            WorkspaceMember.workspace_id == workspace_id
        )
        .order_by(
            WorkspaceMember.joined_at,
            WorkspaceMember.id,
        )
    ).all()

    return [
        build_member_response(member, user)
        for member, user in results
    ]


@router.post(
    "",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_workspace_member(
    workspace_id: int,
    member_data: WorkspaceMemberCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    if (
        membership.role == WorkspaceRole.ADMIN
        and member_data.role == "admin"
    ):
        raise HTTPException(
            status_code=403,
            detail="Only the owner can assign administrator roles",
        )

    user = db.scalar(
        select(User).where(
            User.email == member_data.email.lower(),
            User.is_active.is_(True),
        )
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Active user not found",
        )

    existing_member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
    )

    if existing_member is not None:
        raise HTTPException(
            status_code=409,
            detail="User is already a workspace member",
        )

    new_member = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=user.id,
        role=WorkspaceRole(member_data.role),
    )

    try:

        db.add(new_member)
        db.commit()

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="User is already a workspace member",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to add workspace member",
        )

    db.refresh(new_member)

    return build_member_response(new_member, user)


@router.patch(
    "/{user_id}",
    response_model=WorkspaceMemberResponse,
)
def update_workspace_member(
    workspace_id: int,
    user_id: int,
    member_data: WorkspaceMemberUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_owner
    ),
    db: Session = Depends(get_db),
):

    target_member = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if target_member is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    if target_member.role == WorkspaceRole.OWNER:
        raise HTTPException(
            status_code=403,
            detail="Workspace owner role cannot be changed",
        )

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    target_member.role = WorkspaceRole(member_data.role)

    try:

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update member role",
        )

    db.refresh(target_member)

    return build_member_response(target_member, user)


@router.delete("/{user_id}")
def remove_workspace_member(
    workspace_id: int,
    user_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    target_member = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if target_member is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    if target_member.role == WorkspaceRole.OWNER:
        raise HTTPException(
            status_code=403,
            detail="Workspace owner cannot be removed",
        )

    if (
        membership.role == WorkspaceRole.ADMIN
        and target_member.role == WorkspaceRole.ADMIN
    ):
        raise HTTPException(
            status_code=403,
            detail="Only the owner can remove administrators",
        )

    try:

        # Find all projects belonging to this workspace.
        workspace_projects = select(Project.id).where(
            Project.workspace_id == workspace_id
        )

        # Remove the user's assignments from those projects.
        db.execute(
            delete(ProjectMember).where(
                ProjectMember.user_id == user_id,
                ProjectMember.project_id.in_(
                    workspace_projects
                ),
            )
        )

        # Remove the workspace membership.
        db.delete(target_member)

        # Save both changes in one transaction.
        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to remove workspace member",
        )

    return {
        "message": "Workspace member removed successfully"
    }