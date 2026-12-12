from datetime import datetime, timezone

from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_task_proposal import (
    AITaskProposal,
    AIProposalStatus,
)

from app.models.kanban_column import KanbanColumn

from app.models.task import Task

from app.schemas.ai_review import AIProposalApproval

from app.services.activity_service import record_activity

from app.services.task_activity_service import (
    record_task_activity,
)


def ensure_pending_proposal(
    proposal: AITaskProposal,
) -> None:

    if proposal.status != AIProposalStatus.PENDING:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This AI proposal has already "
                "been reviewed."
            ),
        )


def get_default_task_column(
    db: Session,
    project_id: int,
) -> KanbanColumn:

    column = db.scalar(
        select(KanbanColumn)
        .where(
            KanbanColumn.project_id == project_id,
            KanbanColumn.name == "To Do",
            KanbanColumn.is_default.is_(True),
            KanbanColumn.is_completed.is_(False),
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    if column is None:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "The default To Do column "
                "could not be found."
            ),
        )

    return column


def approve_ai_proposal(
    db: Session,
    *,
    proposal: AITaskProposal,
    approval: AIProposalApproval,
    workspace_id: int,
    reviewer_id: int,
) -> list[Task]:

    ensure_pending_proposal(proposal)

    column = get_default_task_column(
        db,
        proposal.project_id,
    )

    created_tasks = []

    for proposed_task in approval.tasks:

        task = Task(
            project_id=proposal.project_id,
            column_id=column.id,
            title=proposed_task.title,
            description=proposed_task.description,
            priority=proposed_task.priority,
            assignee_id=None,
            deadline=None,
            created_by=reviewer_id,
        )

        db.add(task)

        db.flush()

        record_task_activity(
            db,
            task=task,
            workspace_id=workspace_id,
            actor_id=reviewer_id,
            action="task_created",
            description=(
                f"Created task '{task.title}' "
                f"from AI proposal #{proposal.id}."
            ),
        )

        created_tasks.append(task)

    proposal.status = AIProposalStatus.APPROVED

    proposal.approved_plan = approval.model_dump(
        mode="json"
    )

    proposal.reviewed_by = reviewer_id

    proposal.reviewed_at = datetime.now(
        timezone.utc
    ).replace(tzinfo=None)

    record_activity(
        db,
        workspace_id=workspace_id,
        project_id=proposal.project_id,
        actor_id=reviewer_id,
        action="ai_plan_approved",
        entity_type="ai_proposal",
        entity_id=proposal.id,
        entity_name=f"AI proposal #{proposal.id}",
        description=(
            f"Approved AI proposal #{proposal.id} "
            f"and created {len(created_tasks)} tasks."
        ),
    )

    db.flush()

    return created_tasks


def reject_ai_proposal(
    db: Session,
    *,
    proposal: AITaskProposal,
    workspace_id: int,
    reviewer_id: int,
) -> AITaskProposal:

    ensure_pending_proposal(proposal)

    proposal.status = AIProposalStatus.REJECTED

    proposal.approved_plan = None

    proposal.reviewed_by = reviewer_id

    proposal.reviewed_at = datetime.now(
        timezone.utc
    ).replace(tzinfo=None)

    record_activity(
        db,
        workspace_id=workspace_id,
        project_id=proposal.project_id,
        actor_id=reviewer_id,
        action="ai_plan_rejected",
        entity_type="ai_proposal",
        entity_id=proposal.id,
        entity_name=f"AI proposal #{proposal.id}",
        description=(
            f"Rejected AI proposal #{proposal.id}."
        ),
    )

    db.flush()

    return proposal