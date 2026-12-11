from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from sqlalchemy.exc import SQLAlchemyError

from sqlalchemy.orm import Session

from app.database import get_db

from app.ai.client import get_ai_model

from app.ai.exceptions import (
    AIConfigurationError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIServiceError,
)

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
)

from app.schemas.ai_planner import (
    AIPlanRequest,
    AIProposalResponse,
)

from app.services.ai_planner_service import (
    generate_project_plan,
)

from app.services.ai_proposal_service import (
    create_ai_proposal,
    get_project_proposals,
    get_project_proposal,
)


router = APIRouter(
    prefix=(
        "/workspaces/{workspace_id}"
        "/projects/{project_id}/ai-planner"
    ),
    tags=["AI Project Planner"],
)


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

        # Recheck access after the external AI request.
        from app.models.workspace_member import WorkspaceMember
        from app.models.project import Project
        from app.models.project_member import ProjectMember

        from sqlalchemy import select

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

            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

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

                raise HTTPException(
                    status_code=404,
                    detail="Project not found.",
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

        db.commit()

        db.refresh(proposal)

        return proposal

    except AIConfigurationError:

        db.rollback()

        raise HTTPException(
            status_code=503,
            detail="The AI service is currently unavailable.",
        ) from None

    except AITimeoutError:

        db.rollback()

        raise HTTPException(
            status_code=504,
            detail="The AI request timed out. Please try again.",
        ) from None

    except AIRateLimitError:

        db.rollback()

        raise HTTPException(
            status_code=429,
            detail=(
                "The AI usage limit has been reached. "
                "Please try again later."
            ),
        ) from None

    except AIInvalidResponseError:

        db.rollback()

        raise HTTPException(
            status_code=502,
            detail=(
                "The AI returned an invalid project plan. "
                "Please try again."
            ),
        ) from None

    except AIServiceError:

        db.rollback()

        raise HTTPException(
            status_code=502,
            detail="Unable to generate an AI project plan.",
        ) from None

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save the AI project plan.",
        ) from None


@router.get(
    "/proposals",
    response_model=list[AIProposalResponse],
)
def list_proposals(
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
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