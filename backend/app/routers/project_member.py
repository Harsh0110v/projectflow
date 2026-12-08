from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user import User

from app.models.project_member import (
    ProjectMember,
    ProjectRole,
)

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
    require_project_manager,
    require_project_admin,
)

from app.schemas.project_member import (
    ProjectMemberCreate,
    ProjectMemberUpdate,
    ProjectMemberResponse,
)

from app.services.task_assignment_service import (
    unassign_project_tasks,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/members",
    tags=["Project Members"],
)


def build_member_response(
    membership: ProjectMember,
    user: User,
) -> ProjectMemberResponse:

    return ProjectMemberResponse(
        id=membership.id,
        project_id=membership.project_id,
        user_id=membership.user_id,
        full_name=user.full_name,
        email=user.email,
        role=membership.role,
        joined_at=membership.joined_at,
    )


def find_project_member(
    project_id: int,
    user_id: int,
    db: Session,
) -> ProjectMember:

    membership = db.scalar(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )

    if membership is None:

        raise HTTPException(
            status_code=404,
            detail="Project member not found",
        )

    return membership


@router.get(
    "",
    response_model=list[ProjectMemberResponse],
)
def list_project_members(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    rows = db.execute(
        select(ProjectMember, User)
        .join(
            User,
            User.id == ProjectMember.user_id,
        )
        .join(
            WorkspaceMember,
            WorkspaceMember.user_id == User.id,
        )
        .where(
            ProjectMember.project_id == access.project.id,
            WorkspaceMember.workspace_id
            == access.project.workspace_id,
        )
        .order_by(
            ProjectMember.joined_at,
            ProjectMember.id,
        )
    ).all()

    return [
        build_member_response(membership, user)
        for membership, user in rows
    ]


@router.post(
    "",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_project_member(
    member_data: ProjectMemberCreate,
    access: ProjectAccess = Depends(require_project_manager),
    db: Session = Depends(get_db),
):

    if (
        member_data.role == "manager"
        and not access.is_workspace_admin
    ):

        raise HTTPException(
            status_code=403,
            detail="Only workspace administrators can assign project managers",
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

    workspace_membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id
            == access.project.workspace_id,
            WorkspaceMember.user_id == user.id,
        )
        .with_for_update()
    )

    if workspace_membership is None:

        raise HTTPException(
            status_code=400,
            detail="User must be a workspace member first",
        )

    if workspace_membership.role in (
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN,
    ):

        raise HTTPException(
            status_code=400,
            detail="Workspace owners and administrators already have project access",
        )

    existing_membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == access.project.id,
            ProjectMember.user_id == user.id,
        )
    )

    if existing_membership is not None:

        raise HTTPException(
            status_code=409,
            detail="User is already a project member",
        )

    membership = ProjectMember(
        project_id=access.project.id,
        user_id=user.id,
        role=ProjectRole(member_data.role),
    )

    try:

        db.add(membership)
        db.commit()

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to add project member due to a membership conflict",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to add project member",
        )

    db.refresh(membership)

    return build_member_response(
        membership,
        user,
    )


@router.patch(
    "/{user_id}",
    response_model=ProjectMemberResponse,
)
def update_project_member(
    user_id: int,
    member_data: ProjectMemberUpdate,
    access: ProjectAccess = Depends(require_project_admin),
    db: Session = Depends(get_db),
):

    membership = find_project_member(
        access.project.id,
        user_id,
        db,
    )

    workspace_membership = db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id
            == access.project.workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
    )

    if workspace_membership is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace member not found",
        )

    user = db.get(User, user_id)

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    membership.role = ProjectRole(member_data.role)

    try:

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update project member",
        )

    db.refresh(membership)

    return build_member_response(
        membership,
        user,
    )


@router.delete("/{user_id}")
def remove_project_member(
    user_id: int,
    access: ProjectAccess = Depends(require_project_manager),
    db: Session = Depends(get_db),
):

    membership = find_project_member(
        access.project.id,
        user_id,
        db,
    )

    if (
        membership.role == ProjectRole.MANAGER
        and not access.is_workspace_admin
    ):

        raise HTTPException(
            status_code=403,
            detail="Only workspace administrators can remove project managers",
        )

    try:

        workspace_membership = db.scalar(
            select(WorkspaceMember)
            .where(
                WorkspaceMember.workspace_id
                == access.project.workspace_id,
                WorkspaceMember.user_id == user_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        retains_project_access = (
            workspace_membership is not None
            and workspace_membership.role in (
                WorkspaceRole.OWNER,
                WorkspaceRole.ADMIN,
            )
        )

        if not retains_project_access:

            unassign_project_tasks(
                db,
                access.project.id,
                user_id,
            )

        db.delete(membership)
        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to remove project member",
        )

    return {
        "message": "Project member removed successfully"
    }