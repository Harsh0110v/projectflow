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

from app.services.task_assignment_service import (
    unassign_workspace_tasks,
    unassign_inaccessible_project_tasks,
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
        user_id=membership.user_id,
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

    rows = db.execute(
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
        for member, user in rows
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
        member_data.role == "admin"
        and membership.role != WorkspaceRole.OWNER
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

    existing_membership = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
    )

    if existing_membership is not None:

        raise HTTPException(
            status_code=409,
            detail="User is already a workspace member",
        )

    new_membership = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=user.id,
        role=WorkspaceRole(member_data.role),
    )

    try:

        db.add(new_membership)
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

    db.refresh(new_membership)

    return build_member_response(
        new_membership,
        user,
    )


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

    target_membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if target_membership is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    if target_membership.role == WorkspaceRole.OWNER:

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

    previous_role = target_membership.role

    new_role = WorkspaceRole(member_data.role)

    try:

        target_membership.role = new_role

        if (
            previous_role == WorkspaceRole.ADMIN
            and new_role == WorkspaceRole.MEMBER
        ):

            unassign_inaccessible_project_tasks(
                db,
                workspace_id,
                user_id,
            )

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update workspace member",
        )

    db.refresh(target_membership)

    return build_member_response(
        target_membership,
        user,
    )


@router.delete("/{user_id}")
def remove_workspace_member(
    workspace_id: int,
    user_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    target_membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if target_membership is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    if target_membership.role == WorkspaceRole.OWNER:

        raise HTTPException(
            status_code=403,
            detail="Workspace owner cannot be removed",
        )

    if (
        target_membership.role == WorkspaceRole.ADMIN
        and membership.role != WorkspaceRole.OWNER
    ):

        raise HTTPException(
            status_code=403,
            detail="Only the owner can remove administrators",
        )

    try:

        unassign_workspace_tasks(
            db,
            workspace_id,
            user_id,
        )

        workspace_projects = select(Project.id).where(
            Project.workspace_id == workspace_id
        )

        db.execute(
            delete(ProjectMember).where(
                ProjectMember.user_id == user_id,
                ProjectMember.project_id.in_(
                    workspace_projects
                ),
            )
        )

        db.delete(target_membership)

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