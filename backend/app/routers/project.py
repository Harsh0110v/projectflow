from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.project import Project
from app.models.project_member import ProjectMember

from app.models.workspace_member import (
    WorkspaceMember,
    WorkspaceRole,
)

from app.core.workspace_permissions import (
    get_workspace_membership,
    require_workspace_admin,
)

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
    require_project_manager,
    require_project_admin,
)

from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectWithRole,
)

from app.services.kanban_service import (
    create_default_columns,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects",
    tags=["Projects"],
)


def build_project_response(
    project: Project,
    role: str,
) -> ProjectWithRole:

    return ProjectWithRole(
        **ProjectResponse.model_validate(
            project
        ).model_dump(),
        role=role,
    )


@router.post(
    "",
    response_model=ProjectWithRole,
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

        # Generate the project ID before creating columns.
        db.flush()

        create_default_columns(
            db=db,
            project_id=project.id,
        )

        # Save the project and its columns together.
        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to create project",
        )

    db.refresh(project)

    return build_project_response(
        project,
        membership.role.value,
    )


@router.get(
    "",
    response_model=list[ProjectWithRole],
)
def list_projects(
    workspace_id: int,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    if membership.role in (
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN,
    ):

        projects = db.scalars(
            select(Project)
            .where(
                Project.workspace_id == workspace_id
            )
            .order_by(
                Project.created_at.desc(),
                Project.id.desc(),
            )
        ).all()

        return [
            build_project_response(
                project,
                membership.role.value,
            )
            for project in projects
        ]

    results = db.execute(
        select(Project, ProjectMember.role)
        .join(
            ProjectMember,
            ProjectMember.project_id == Project.id,
        )
        .where(
            Project.workspace_id == workspace_id,
            ProjectMember.user_id == membership.user_id,
        )
        .order_by(
            Project.created_at.desc(),
            Project.id.desc(),
        )
    ).all()

    return [
        build_project_response(
            project,
            role.value,
        )
        for project, role in results
    ]


@router.get(
    "/{project_id}",
    response_model=ProjectWithRole,
)
def get_project(
    access: ProjectAccess = Depends(
        get_project_access
    ),
):

    return build_project_response(
        access.project,
        access.effective_role,
    )


@router.patch(
    "/{project_id}",
    response_model=ProjectWithRole,
)
def update_project(
    project_data: ProjectUpdate,
    access: ProjectAccess = Depends(
        require_project_manager
    ),
    db: Session = Depends(get_db),
):

    project = access.project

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

    if (
        start_date is not None
        and deadline is not None
        and deadline < start_date
    ):

        raise HTTPException(
            status_code=422,
            detail="Deadline cannot be earlier than start date.",
        )

    for field, value in updates.items():

        setattr(project, field, value)

    try:

        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update project",
        )

    db.refresh(project)

    return build_project_response(
        project,
        access.effective_role,
    )


@router.delete("/{project_id}")
def delete_project(
    access: ProjectAccess = Depends(
        require_project_admin
    ),
    db: Session = Depends(get_db),
):

    try:

        db.delete(access.project)
        db.commit()

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete project",
        )

    return {
        "message": "Project deleted successfully"
    }