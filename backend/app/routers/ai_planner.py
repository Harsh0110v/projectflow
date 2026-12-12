from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.workspace_member import WorkspaceMember
from app.models.project import Project
from app.models.project_member import ProjectMember

from app.ai.client import get_ai_model

from app.ai.exceptions import (
    AIConfigurationError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIServiceError,
)

from app.core.transactions import database_transaction
from app.core.project_permissions import ProjectAccess, get_project_access

from app.schemas.ai_planner import AIPlanRequest, AIProposalResponse
from app.services.ai_planner_service import generate_project_plan

from app.services.ai_proposal_service import (
    create_ai_proposal,
    get_project_proposals,
    get_project_proposal,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/ai-planner",
    tags=["AI Project Planner"],
)


def recheck_project_access(
    db: Session,
    workspace_id: int,
    project_id: int,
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

    project = db.scalar(
        select(Project)
        .where(
            Project.id == project_id,
            Project.workspace_id == workspace_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if membership is None or project is None:
        raise HTTPException(404, "Project not found.")

    if membership.role.value not in ("owner", "admin"):
        project_membership = db.scalar(
            select(ProjectMember)
            .where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
            .with_for_update()
        )

        if project_membership is None:
            raise HTTPException(404, "Project not found.")


@router.post(
    "/generate",
    response_model=AIProposalResponse,
    status_code=201,
)
def generate_plan(
    request: AIPlanRequest,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    project_id = access.project.id
    workspace_id = access.project.workspace_id
    project_name = access.project.name
    user_id = access.user_id

    # Release the database transaction before contacting Gemini.
    db.rollback()

    try:
        model_name = get_ai_model()

        plan = generate_project_plan(
            project_name=project_name,
            request=request,
        )

    except AIConfigurationError:
        raise HTTPException(
            503, "The AI service is currently unavailable."
        ) from None

    except AITimeoutError:
        raise HTTPException(
            504, "The AI request timed out. Please try again."
        ) from None

    except AIRateLimitError:
        raise HTTPException(
            429,
            "The AI usage limit has been reached. Please try again later.",
        ) from None

    except AIInvalidResponseError:
        raise HTTPException(
            502,
            "The AI returned an invalid project plan. Please try again.",
        ) from None

    except AIServiceError:
        raise HTTPException(
            502, "Unable to generate an AI project plan."
        ) from None

    with database_transaction(db, "Unable to save the AI project plan."):
        # Permissions may have changed during the AI request.
        recheck_project_access(
            db, workspace_id, project_id, user_id
        )

        proposal = create_ai_proposal(
            db,
            workspace_id=workspace_id,
            project_id=project_id,
            requested_by=user_id,
            request=request,
            plan=plan,
            model_name=model_name,
        )

        db.flush()
        db.refresh(proposal)

        response = AIProposalResponse.model_validate(proposal)

    return response


@router.get("/proposals", response_model=list[AIProposalResponse])
def list_proposals(
    limit: int = Query(default=20, ge=1, le=100),
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    return get_project_proposals(
        db,
        project_id=access.project.id,
        limit=limit,
    )


@router.get(
    "/proposals/{proposal_id}",
    response_model=AIProposalResponse,
)
def retrieve_proposal(
    proposal_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    return get_project_proposal(
        db,
        project_id=access.project.id,
        proposal_id=proposal_id,
    )