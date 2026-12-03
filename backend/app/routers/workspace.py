from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole
)
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceResponse,
    WorkspaceListResponse
)
from app.core.dependencies import get_current_user
from app.core.workspace_permissions import (
    get_workspace_membership,
    require_workspace_admin,
    require_workspace_owner
)


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"]
)


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        owner_id=current_user.id
    )

    try:
        db.add(workspace)
        db.flush()

        membership = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=current_user.id,
            role=WorkspaceRole.OWNER
        )

        db.add(membership)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to create workspace"
        )

    db.refresh(workspace)

    return workspace


@router.get(
    "",
    response_model=list[WorkspaceListResponse]
)
def get_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    statement = (
        select(Workspace, WorkspaceMember.role)
        .join(
            WorkspaceMember,
            Workspace.id == WorkspaceMember.workspace_id
        )
        .where(
            WorkspaceMember.user_id == current_user.id
        )
        .order_by(Workspace.created_at.desc(), Workspace.id.desc())
    )

    results = db.execute(statement).all()

    workspaces = []

    for workspace, role in results:
        workspace_data = WorkspaceResponse.model_validate(
            workspace
        ).model_dump()

        workspaces.append(
            WorkspaceListResponse(
                **workspace_data,
                role=role
            )
        )

    return workspaces


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceListResponse
)
def get_workspace(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db)
):
    workspace = db.get(Workspace, workspace_id)

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    workspace_data = WorkspaceResponse.model_validate(
        workspace
    ).model_dump()

    return WorkspaceListResponse(
        **workspace_data,
        role=membership.role
    )


@router.patch(
    "/{workspace_id}",
    response_model=WorkspaceResponse
)
def update_workspace(
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db)
):
    workspace = db.get(Workspace, workspace_id)

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    updated_fields = workspace_data.model_dump(
        exclude_unset=True
    )

    for field, value in updated_fields.items():
        setattr(workspace, field, value)

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update workspace"
        )

    db.refresh(workspace)

    return workspace


@router.delete("/{workspace_id}")
def delete_workspace(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_owner
    ),
    db: Session = Depends(get_db)
):
    workspace = db.get(Workspace, workspace_id)

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    if workspace.owner_id != membership.user_id:
        raise HTTPException(
            status_code=403,
            detail="Workspace owner permission required"
        )

    try:
        db.delete(workspace)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete workspace"
        )

    return {
        "message": "Workspace deleted successfully"
    }