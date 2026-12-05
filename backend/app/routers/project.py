from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.workspace_member import WorkspaceMember
from app.core.workspace_permissions import require_workspace_admin

from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects",
    tags=["Projects"],
)


def find_project(
    workspace_id: int,
    project_id: int,
    db: Session,
) -> Project:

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

    return project


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    workspace_id: int,
    project_data: ProjectCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    project = Project(
        workspace_id=workspace_id,
        name=project_data.name,
        description=project_data.description,
        created_by=membership.user_id,
        start_date=project_data.start_date,
        deadline=project_data.deadline,
    )

    try:
        db.add(project)
        db.commit()
    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create project",
        )

    db.refresh(project)

    return project


@router.get(
    "",
    response_model=list[ProjectResponse],
)
def list_projects(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    projects = db.scalars(
        select(Project)
        .where(Project.workspace_id == workspace_id)
        .order_by(
            Project.created_at.desc(),
            Project.id.desc(),
        )
    ).all()

    return projects


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    workspace_id: int,
    project_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    return find_project(
        workspace_id,
        project_id,
        db,
    )


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
def update_project(
    workspace_id: int,
    project_id: int,
    project_data: ProjectUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    project = find_project(
        workspace_id,
        project_id,
        db,
    )

    updates = project_data.model_dump(
        exclude_unset=True
    )

    start_date = updates.get(
        "start_date",
        project.start_date,
    )

    deadline = updates.get(
        "deadline",
        project.deadline,
    )

    if start_date and deadline:
        if deadline < start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Deadline cannot be earlier than start date.",
            )

    for field, value in updates.items():
        setattr(project, field, value)

    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update project",
        )

    db.refresh(project)

    return project


@router.delete("/{project_id}")
def delete_project(
    workspace_id: int,
    project_id: int,
    membership: WorkspaceMember = Depends(
        require_workspace_admin
    ),
    db: Session = Depends(get_db),
):

    project = find_project(
        workspace_id,
        project_id,
        db,
    )

    try:
        db.delete(project)
        db.commit()
    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete project",
        )

    return {
        "message": "Project deleted successfully"
    }