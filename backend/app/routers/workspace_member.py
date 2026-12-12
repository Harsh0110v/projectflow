from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.transactions import database_transaction
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.workspace_member import WorkspaceMember, WorkspaceRole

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

from app.services.membership_activity_service import record_membership_activity


router = APIRouter(
    prefix="/workspaces/{workspace_id}/members",
    tags=["Workspace Members"],
)

DUPLICATE_MEMBER = "User is already a workspace member"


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


def find_workspace_member(
    db: Session,
    workspace_id: int,
    user_id: int,
) -> WorkspaceMember:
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
        raise HTTPException(404, "Workspace member not found")

    return membership


def get_member_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(404, "User not found")

    return user


def record_activity(
    db: Session,
    membership: WorkspaceMember,
    user: User,
    action: str,
    description: str,
):
    record_membership_activity(
        db,
        workspace_id=membership.workspace_id,
        actor_id=membership.user_id,
        member=user,
        action=action,
        description=description,
    )


@router.get("", response_model=list[WorkspaceMemberResponse])
def list_members(
    workspace_id: int,
    membership: WorkspaceMember = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
):
    statement = (
        select(WorkspaceMember, User)
        .join(User, User.id == WorkspaceMember.user_id)
        .where(WorkspaceMember.workspace_id == workspace_id)
        .order_by(WorkspaceMember.joined_at, WorkspaceMember.id)
    )

    return [
        build_member_response(member, user)
        for member, user in db.execute(statement).all()
    ]


@router.post(
    "",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    workspace_id: int,
    data: WorkspaceMemberCreate,
    membership: WorkspaceMember = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
):
    require_workspace_admin(membership)

    if membership.role == WorkspaceRole.ADMIN and data.role == "admin":
        raise HTTPException(403, "Only the owner can add administrators")

    with database_transaction(
        db, "Unable to add workspace member", DUPLICATE_MEMBER
    ):
        user = db.scalar(
            select(User).where(
                User.email == str(data.email).lower(),
                User.is_active.is_(True),
            )
        )

        if user is None:
            raise HTTPException(404, "User not found")

        existing_member = db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user.id,
            )
        )

        if existing_member is not None:
            raise HTTPException(409, DUPLICATE_MEMBER)

        new_member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user.id,
            role=WorkspaceRole(data.role),
        )

        db.add(new_member)

        record_activity(
            db,
            membership,
            user,
            "workspace_member_added",
            f'Added "{user.full_name}" to the workspace as {data.role}.',
        )

    db.refresh(new_member)
    return build_member_response(new_member, user)


@router.patch("/{user_id}", response_model=WorkspaceMemberResponse)
def update_member(
    workspace_id: int,
    user_id: int,
    data: WorkspaceMemberUpdate,
    membership: WorkspaceMember = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
):
    require_workspace_owner(membership)

    with database_transaction(db, "Unable to update workspace member"):
        target = find_workspace_member(db, workspace_id, user_id)

        if target.role == WorkspaceRole.OWNER:
            raise HTTPException(
                403, "The workspace owner role cannot be changed"
            )

        user = get_member_user(db, user_id)

        previous_role = target.role
        new_role = WorkspaceRole(data.role)

        if previous_role != new_role:
            target.role = new_role

            if (
                previous_role == WorkspaceRole.ADMIN
                and new_role == WorkspaceRole.MEMBER
            ):
                unassign_inaccessible_project_tasks(
                    db, workspace_id, user_id
                )

            record_activity(
                db,
                membership,
                user,
                "workspace_member_role_changed",
                f'Changed the workspace role of "{user.full_name}" '
                f"from {previous_role.value} to {new_role.value}.",
            )

    db.refresh(target)
    return build_member_response(target, user)


@router.delete("/{user_id}")
def remove_member(
    workspace_id: int,
    user_id: int,
    membership: WorkspaceMember = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
):
    require_workspace_admin(membership)

    with database_transaction(db, "Unable to remove workspace member"):
        target = find_workspace_member(db, workspace_id, user_id)

        if target.role == WorkspaceRole.OWNER:
            raise HTTPException(403, "The workspace owner cannot be removed")

        if (
            membership.role == WorkspaceRole.ADMIN
            and target.role == WorkspaceRole.ADMIN
        ):
            raise HTTPException(
                403, "Only the owner can remove administrators"
            )

        user = get_member_user(db, user_id)

        unassign_workspace_tasks(db, workspace_id, user_id)

        workspace_projects = select(Project.id).where(
            Project.workspace_id == workspace_id
        )

        db.execute(
            delete(ProjectMember).where(
                ProjectMember.user_id == user_id,
                ProjectMember.project_id.in_(workspace_projects),
            )
        )

        record_activity(
            db,
            membership,
            user,
            "workspace_member_removed",
            f'Removed "{user.full_name}" from the workspace.',
        )

        db.delete(target)

    return {"message": "Workspace member removed successfully"}
