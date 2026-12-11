from fastapi import HTTPException

from sqlalchemy import select

from sqlalchemy.orm import Session

from app.models.ai_task_proposal import (
    AITaskProposal,
    AIProposalStatus,
)

from app.schemas.ai_planner import (
    AIPlanRequest,
    AIProjectPlan,
)

from app.services.activity_service import record_activity


def create_ai_proposal(
    db: Session,
    *,
    workspace_id: int,
    project_id: int,
    requested_by: int,
    request: AIPlanRequest,
    plan: AIProjectPlan,
    model_name: str,
) -> AITaskProposal:

    proposal = AITaskProposal(
        project_id=project_id,
        requested_by=requested_by,
        project_description=request.project_description,
        generated_plan=plan.model_dump(mode="json"),
        provider="gemini",
        model_name=model_name,
        status=AIProposalStatus.PENDING,
    )

    db.add(proposal)

    db.flush()

    record_activity(
        db,
        workspace_id=workspace_id,
        project_id=project_id,
        actor_id=requested_by,
        action="ai_plan_generated",
        entity_type="ai_proposal",
        entity_id=proposal.id,
        entity_name=f"AI proposal #{proposal.id}",
        description=(
            f"Generated an AI project plan containing "
            f"{len(plan.tasks)} proposed tasks."
        ),
    )

    return proposal


def get_project_proposals(
    db: Session,
    project_id: int,
    limit: int = 20,
) -> list[AITaskProposal]:

    statement = (
        select(AITaskProposal)
        .where(
            AITaskProposal.project_id == project_id
        )
        .order_by(
            AITaskProposal.created_at.desc(),
            AITaskProposal.id.desc(),
        )
        .limit(limit)
    )

    return list(
        db.scalars(statement).all()
    )


def get_project_proposal(
    db: Session,
    project_id: int,
    proposal_id: int,
    for_update: bool = False,
) -> AITaskProposal:

    statement = select(AITaskProposal).where(
        AITaskProposal.project_id == project_id,
        AITaskProposal.id == proposal_id,
    )

    if for_update:

        statement = (
            statement
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    proposal = db.scalar(statement)

    if proposal is None:

        raise HTTPException(
            status_code=404,
            detail="AI proposal not found.",
        )

    return proposal