from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user import User
from app.models.workspace import Workspace

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)

from app.core.dependencies import get_current_user

from app.core.workspace_permissions import (
    get_workspace_membership,
    require_workspace_admin,
    require_workspace_owner,
)

from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceResponse,
    WorkspaceListResponse,
)

from app.services.workspace_activity_service import (
    record_workspace_activity,
)


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"],
)


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace(
    data: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    try:

        workspace = Workspace(
            name=data.name,
            description=data.description,
            owner_id=current_user.id,
        )

        db.add(workspace)

        db.flush()

        membership = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=current_user.id,
            role=WorkspaceRole.OWNER,
        )

        db.add(membership)

        record_workspace_activity(
            db,
            workspace=workspace,
            actor_id=current_user.id,
            action="workspace_created",
            description=(
                f'Created workspace "{workspace.name}".'
            ),
        )

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to create workspace",
        )

    db.refresh(workspace)

    return workspace


@router.get(
    "",
    response_model=list[WorkspaceListResponse],
)
def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    statement = (
        select(Workspace, WorkspaceMember)
        .join(
            WorkspaceMember,
            WorkspaceMember.workspace_id == Workspace.id,
        )
        .where(
            WorkspaceMember.user_id == current_user.id
        )
        .order_by(
            Workspace.created_at.desc(),
            Workspace.id.desc(),
        )
    )

    rows = db.execute(statement).all()

    return [
        WorkspaceListResponse(
            id=workspace.id,
            name=workspace.name,
            description=workspace.description,
            owner_id=workspace.owner_id,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
            role=membership.role,
        )
        for workspace, membership in rows
    ]


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def read_workspace(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    workspace = db.get(
        Workspace,
        workspace_id,
    )

    if workspace is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    return workspace


@router.patch(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def update_workspace(
    workspace_id: int,
    data: WorkspaceUpdate,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_admin(membership)

    workspace = db.get(
        Workspace,
        workspace_id,
    )

    if workspace is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    updates = data.model_dump(
        exclude_unset=True,
    )

    changed_fields = [
        field
        for field, value in updates.items()
        if getattr(workspace, field) != value
    ]

    try:

        for field, value in updates.items():

            setattr(
                workspace,
                field,
                value,
            )

        if changed_fields:

            field_names = ", ".join(
                field.replace("_", " ")
                for field in changed_fields
            )

            record_workspace_activity(
                db,
                workspace=workspace,
                actor_id=membership.user_id,
                action="workspace_updated",
                description=(
                    f'Updated workspace "{workspace.name}": '
                    f'{field_names}.'
                ),
            )

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update workspace",
        )

    db.refresh(workspace)

    return workspace


@router.delete("/{workspace_id}")
def delete_workspace(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_owner(membership)

    workspace = db.get(
        Workspace,
        workspace_id,
    )

    if workspace is None:

        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    if workspace.owner_id != membership.user_id:

        raise HTTPException(
            status_code=403,
            detail="Only the workspace owner can delete it",
        )

    try:

        db.delete(workspace)

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete workspace",
        )

    return {
        "message": "Workspace deleted successfully",
    }