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

from app.services.kanban_service import create_default_columns

from app.services.project_activity_service import (
    record_project_activity,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects",
    tags=["Projects"],
)


def build_project_response(
    project: Project,
    role: str,
):

    return ProjectWithRole(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        created_by=project.created_by,
        start_date=project.start_date,
        deadline=project.deadline,
        created_at=project.created_at,
        updated_at=project.updated_at,
        role=role,
    )


@router.post(
    "",
    response_model=ProjectWithRole,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    workspace_id: int,
    data: ProjectCreate,
    membership: WorkspaceMember = Depends(
        get_workspace_membership
    ),
    db: Session = Depends(get_db),
):

    require_workspace_admin(membership)

    try:

        project = Project(
            workspace_id=workspace_id,
            name=data.name,
            description=data.description,
            created_by=membership.user_id,
            start_date=data.start_date,
            deadline=data.deadline,
        )

        db.add(project)

        db.flush()

        create_default_columns(
            db,
            project.id,
        )

        record_project_activity(
            db,
            project=project,
            actor_id=membership.user_id,
            action="project_created",
            description=f'Created project "{project.name}".',
        )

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

    if membership.role in [
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN,
    ]:

        statement = (
            select(Project)
            .where(
                Project.workspace_id == workspace_id
            )
            .order_by(
                Project.created_at.desc(),
                Project.id.desc(),
            )
        )

        projects = db.scalars(statement).all()

        return [
            build_project_response(
                project,
                membership.role.value,
            )
            for project in projects
        ]

    statement = (
        select(Project, ProjectMember)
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
    )

    rows = db.execute(statement).all()

    return [
        build_project_response(
            project,
            project_member.role.value,
        )
        for project, project_member in rows
    ]


@router.get(
    "/{project_id}",
    response_model=ProjectWithRole,
)
def read_project(
    access: ProjectAccess = Depends(get_project_access),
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
    data: ProjectUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_project_manager(access)

    project = access.project

    updates = data.model_dump(
        exclude_unset=True,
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
            detail="Deadline cannot be before start date",
        )

    changed_fields = [
        field
        for field, value in updates.items()
        if getattr(project, field) != value
    ]

    try:

        for field, value in updates.items():

            setattr(
                project,
                field,
                value,
            )

        if changed_fields:

            field_names = ", ".join(
                field.replace("_", " ")
                for field in changed_fields
            )

            record_project_activity(
                db,
                project=project,
                actor_id=access.user_id,
                action="project_updated",
                description=(
                    f'Updated project "{project.name}": '
                    f'{field_names}.'
                ),
            )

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
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_project_admin(access)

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
        "message": "Project deleted successfully",
    }