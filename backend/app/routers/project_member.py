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

from app.services.membership_activity_service import (
    record_membership_activity,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/members",
    tags=["Project Members"],
)


def build_member_response(
    membership: ProjectMember,
    user: User,
):

    return ProjectMemberResponse(
        id=membership.id,
        project_id=membership.project_id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=membership.role,
        joined_at=membership.joined_at,
    )


def find_project_member(
    db: Session,
    project_id: int,
    user_id: int,
):

    membership = db.scalar(
        select(ProjectMember).where(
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


def lock_workspace_membership(
    db: Session,
    workspace_id: int,
    user_id: int,
):

    return db.scalar(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


@router.get(
    "",
    response_model=list[ProjectMemberResponse],
)
def list_members(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    statement = (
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
    )

    rows = db.execute(statement).all()

    return [
        build_member_response(member, user)
        for member, user in rows
    ]


@router.post(
    "",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    data: ProjectMemberCreate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_project_manager(access)

    if (
        data.role == "manager"
        and not access.is_workspace_admin
    ):

        raise HTTPException(
            status_code=403,
            detail="Only workspace administrators can assign managers",
        )

    try:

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

        workspace_member = lock_workspace_membership(
            db,
            access.project.workspace_id,
            user.id,
        )

        if workspace_member is None:

            raise HTTPException(
                status_code=400,
                detail="User must be a workspace member first",
            )

        if workspace_member.role in [
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
        ]:

            raise HTTPException(
                status_code=400,
                detail="User already has access through their workspace role",
            )

        existing_member = db.scalar(
            select(ProjectMember).where(
                ProjectMember.project_id == access.project.id,
                ProjectMember.user_id == user.id,
            )
        )

        if existing_member is not None:

            raise HTTPException(
                status_code=409,
                detail="User is already a project member",
            )

        new_member = ProjectMember(
            project_id=access.project.id,
            user_id=user.id,
            role=ProjectRole(data.role),
        )

        db.add(new_member)

        record_membership_activity(
            db,
            workspace_id=access.project.workspace_id,
            project_id=access.project.id,
            actor_id=access.user_id,
            member=user,
            action="project_member_added",
            description=(
                f'Added "{user.full_name}" to the project '
                f'as {data.role}.'
            ),
        )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="User is already a project member",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to add project member",
        )

    db.refresh(new_member)

    return build_member_response(
        new_member,
        user,
    )


@router.patch(
    "/{user_id}",
    response_model=ProjectMemberResponse,
)
def update_member(
    user_id: int,
    data: ProjectMemberUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_project_admin(access)

    try:

        workspace_member = lock_workspace_membership(
            db,
            access.project.workspace_id,
            user_id,
        )

        if workspace_member is None:

            raise HTTPException(
                status_code=404,
                detail="Workspace member not found",
            )

        target = find_project_member(
            db,
            access.project.id,
            user_id,
        )

        user = db.get(User, user_id)

        if user is None:

            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        previous_role = target.role
        new_role = ProjectRole(data.role)

        if previous_role != new_role:

            target.role = new_role

            record_membership_activity(
                db,
                workspace_id=access.project.workspace_id,
                project_id=access.project.id,
                actor_id=access.user_id,
                member=user,
                action="project_member_role_changed",
                description=(
                    f'Changed the project role of '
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
            detail="Unable to update project member",
        )

    db.refresh(target)

    return build_member_response(
        target,
        user,
    )


@router.delete("/{user_id}")
def remove_member(
    user_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_project_manager(access)

    try:

        workspace_member = lock_workspace_membership(
            db,
            access.project.workspace_id,
            user_id,
        )

        target = find_project_member(
            db,
            access.project.id,
            user_id,
        )

        if (
            target.role == ProjectRole.MANAGER
            and not access.is_workspace_admin
        ):

            raise HTTPException(
                status_code=403,
                detail="Only workspace administrators can remove managers",
            )

        user = db.get(User, user_id)

        if user is None:

            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        has_implicit_access = (
            workspace_member is not None
            and workspace_member.role in [
                WorkspaceRole.OWNER,
                WorkspaceRole.ADMIN,
            ]
        )

        if not has_implicit_access:

            unassign_project_tasks(
                db,
                access.project.id,
                user_id,
            )

        record_membership_activity(
            db,
            workspace_id=access.project.workspace_id,
            project_id=access.project.id,
            actor_id=access.user_id,
            member=user,
            action="project_member_removed",
            description=(
                f'Removed "{user.full_name}" '
                f'from the project.'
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
            detail="Unable to remove project member",
        )

    return {
        "message": "Project member removed successfully",
    }