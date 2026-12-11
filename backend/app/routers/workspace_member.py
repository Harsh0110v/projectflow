from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import delete, select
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

from app.services.membership_activity_service import (
    record_membership_activity,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/members",
    tags=["Workspace Members"],
)


def build_member_response(
    membership: WorkspaceMember,
    user: User,
):

    return WorkspaceMemberResponse(
        id=membership.id,
        workspace_id=membership.workspace_id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=membership.role,
        joined_at=membership.joined_at,
    )


def find_workspace_member(
    db: Session,
    workspace_id: int,
    user_id: int,
):

    membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if membership is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    return membership


@router.get(
    "",
    response_model=list[WorkspaceMemberResponse],
)
def list_members(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    statement = (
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
    )

    rows = db.execute(statement).all()

    return [
        build_member_response(member, user)
        for member, user in rows
    ]


@router.post(
    "",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    workspace_id: int,
    data: WorkspaceMemberCreate,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_admin(membership)

    if (
        membership.role == WorkspaceRole.ADMIN
        and data.role == "admin"
    ):

        raise HTTPException(
            status_code=403,
            detail="Only the owner can add administrators",
        )

    user = db.scalar(
        select(User).where(
            User.email == str(data.email).lower(),
            User.is_active.is_(True),
        )
    )

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="User not found",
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

    try:

        new_member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user.id,
            role=WorkspaceRole(data.role),
        )

        db.add(new_member)

        record_membership_activity(
            db,
            workspace_id=workspace_id,
            actor_id=membership.user_id,
            member=user,
            action="workspace_member_added",
            description=(
                f'Added "{user.full_name}" to the workspace '
                f'as {data.role}.'
            ),
        )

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

    return build_member_response(
        new_member,
        user,
    )


@router.patch(
    "/{user_id}",
    response_model=WorkspaceMemberResponse,
)
def update_member(
    workspace_id: int,
    user_id: int,
    data: WorkspaceMemberUpdate,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_owner(membership)

    try:

        target = find_workspace_member(
            db,
            workspace_id,
            user_id,
        )

        if target.role == WorkspaceRole.OWNER:

            raise HTTPException(
                status_code=403,
                detail="The workspace owner role cannot be changed",
            )

        user = db.get(User, user_id)

        if user is None:

            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        previous_role = target.role
        new_role = WorkspaceRole(data.role)

        if previous_role != new_role:

            target.role = new_role

            if (
                previous_role == WorkspaceRole.ADMIN
                and new_role == WorkspaceRole.MEMBER
            ):

                unassign_inaccessible_project_tasks(
                    db,
                    workspace_id,
                    user_id,
                )

            record_membership_activity(
                db,
                workspace_id=workspace_id,
                actor_id=membership.user_id,
                member=user,
                action="workspace_member_role_changed",
                description=(
                    f'Changed the workspace role of '
                    f'"{user.full_name}" from '
                    f'{previous_role.value} to {new_role.value}.'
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
            detail="Unable to update workspace member",
        )

    db.refresh(target)

    return build_member_response(
        target,
        user,
    )


@router.delete("/{user_id}")
def remove_member(
    workspace_id: int,
    user_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_admin(membership)

    try:

        target = find_workspace_member(
            db,
            workspace_id,
            user_id,
        )

        if target.role == WorkspaceRole.OWNER:

            raise HTTPException(
                status_code=403,
                detail="The workspace owner cannot be removed",
            )

        if (
            membership.role == WorkspaceRole.ADMIN
            and target.role == WorkspaceRole.ADMIN
        ):

            raise HTTPException(
                status_code=403,
                detail="Only the owner can remove administrators",
            )

        user = db.get(User, user_id)

        if user is None:

            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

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

        record_membership_activity(
            db,
            workspace_id=workspace_id,
            actor_id=membership.user_id,
            member=user,
            action="workspace_member_removed",
            description=(
                f'Removed "{user.full_name}" '
                f'from the workspace.'
            ),
        )

        db.delete(target)

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to remove workspace member",
        )

    return {
        "message": "Workspace member removed successfully",
    }