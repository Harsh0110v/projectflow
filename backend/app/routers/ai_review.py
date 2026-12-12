from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
)

from app.core.ai_permissions import (
    require_ai_review_permission,
)

from app.schemas.ai_planner import AIProposalResponse

from app.schemas.ai_review import (
    AIProposalApproval,
    AIProposalApprovalResponse,
)

from app.schemas.task import TaskResponse

from app.services.ai_proposal_service import (
    get_project_proposal,
)

from app.services.ai_review_access_service import (
    lock_ai_review_access,
)

from app.services.ai_review_service import (
    approve_ai_proposal,
    reject_ai_proposal,
)


router = APIRouter(
    prefix=(
        "/workspaces/{workspace_id}"
        "/projects/{project_id}/ai-planner"
    ),
    tags=["AI Proposal Review"],
)


@router.post(
    "/proposals/{proposal_id}/approve",
    response_model=AIProposalApprovalResponse,
)
def approve_proposal(
    proposal_id: int,
    approval: AIProposalApproval,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_ai_review_permission(access)

    workspace_id = access.project.workspace_id
    project_id = access.project.id
    reviewer_id = access.user_id

    try:

        lock_ai_review_access(
            db,
            workspace_id=workspace_id,
            project_id=project_id,
            user_id=reviewer_id,
        )

        proposal = get_project_proposal(
            db,
            project_id,
            proposal_id,
            for_update=True,
        )

        created_tasks = approve_ai_proposal(
            db,
            proposal=proposal,
            approval=approval,
            workspace_id=workspace_id,
            reviewer_id=reviewer_id,
        )

        db.flush()

        db.refresh(proposal)

        for task in created_tasks:

            db.refresh(task)

        response = AIProposalApprovalResponse(
            proposal=AIProposalResponse.model_validate(
                proposal
            ),
            created_tasks=[
                TaskResponse.model_validate(task)
                for task in created_tasks
            ],
            created_task_count=len(created_tasks),
        )

        db.commit()

        return response

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to approve AI proposal. "
                "No tasks were created."
            ),
        ) from None

    except Exception:

        db.rollback()

        raise


@router.post(
    "/proposals/{proposal_id}/reject",
    response_model=AIProposalResponse,
)
def reject_proposal(
    proposal_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    require_ai_review_permission(access)

    workspace_id = access.project.workspace_id
    project_id = access.project.id
    reviewer_id = access.user_id

    try:

        lock_ai_review_access(
            db,
            workspace_id=workspace_id,
            project_id=project_id,
            user_id=reviewer_id,
        )

        proposal = get_project_proposal(
            db,
            project_id,
            proposal_id,
            for_update=True,
        )

        rejected_proposal = reject_ai_proposal(
            db,
            proposal=proposal,
            workspace_id=workspace_id,
            reviewer_id=reviewer_id,
        )

        db.flush()

        db.refresh(rejected_proposal)

        response = AIProposalResponse.model_validate(
            rejected_proposal
        )

        db.commit()

        return response

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reject AI proposal.",
        ) from None

    except Exception:

        db.rollback()

        raise