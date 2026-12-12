from copy import deepcopy
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models.task import Task
from app.models.ai_task_proposal import AITaskProposal, AIProposalStatus


@pytest.fixture
def review_context(client, project_environment, sample_plan_data):
    context = project_environment.copy()

    with SessionLocal() as db:
        proposal = AITaskProposal(
            project_id=context["project_id"],
            requested_by=context["users"]["owner"]["id"],
            project_description="Build a project management application.",
            generated_plan=deepcopy(sample_plan_data),
            provider="gemini",
            model_name="test-model",
            status=AIProposalStatus.PENDING,
        )

        db.add(proposal)
        db.commit()
        db.refresh(proposal)

        context["proposal_id"] = proposal.id

    context["proposal_url"] = (
        f"{context['planner_url']}/proposals/{context['proposal_id']}"
    )
    context["plan"] = deepcopy(sample_plan_data)
    context["client"] = client

    return context


def review_headers(context, role="owner"):
    return context["users"][role]["headers"]


def approval_payload(context):
    return {"tasks": deepcopy(context["plan"]["tasks"])}


def approve(context, role="owner", payload=None):
    return context["client"].post(
        f"{context['proposal_url']}/approve",
        headers=review_headers(context, role),
        json=payload if payload is not None else approval_payload(context),
    )


def reject(context, role="owner"):
    return context["client"].post(
        f"{context['proposal_url']}/reject",
        headers=review_headers(context, role),
    )


def get_proposal(context):
    response = context["client"].get(
        context["proposal_url"],
        headers=review_headers(context),
    )

    assert response.status_code == 200
    return response.json()


def get_tasks(context):
    response = context["client"].get(
        f"{context['project_url']}/tasks",
        headers=review_headers(context),
    )

    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("role", ["owner", "admin", "manager"])
def test_authorized_approval(review_context, role):
    response = approve(review_context, role)

    assert response.status_code == 200

    result = response.json()

    assert result["proposal"]["status"] == "approved"
    assert result["created_task_count"] == 3
    assert len(result["created_tasks"]) == 3
    assert result["proposal"]["reviewed_by"] == review_context["users"][role]["id"]


@pytest.mark.parametrize("role", ["owner", "admin", "manager"])
def test_authorized_rejection(review_context, role):
    response = reject(review_context, role)

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert get_tasks(review_context) == []


@pytest.mark.parametrize(
    "role,expected_status",
    [
        ("member", 403),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_unauthorized_approval(review_context, role, expected_status):
    response = approve(review_context, role)

    assert response.status_code == expected_status
    assert get_proposal(review_context)["status"] == "pending"
    assert get_tasks(review_context) == []


@pytest.mark.parametrize(
    "role,expected_status",
    [
        ("member", 403),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_unauthorized_rejection(review_context, role, expected_status):
    response = reject(review_context, role)

    assert response.status_code == expected_status
    assert get_proposal(review_context)["status"] == "pending"


def test_approval_requires_authentication(client, review_context):
    response = client.post(
        f"{review_context['proposal_url']}/approve",
        json=approval_payload(review_context),
    )

    assert response.status_code == 401


def test_rejection_requires_authentication(client, review_context):
    response = client.post(
        f"{review_context['proposal_url']}/reject",
    )

    assert response.status_code == 401


def test_approved_tasks_created_in_to_do(client, review_context):
    response = approve(review_context)

    assert response.status_code == 200

    columns_response = client.get(
        f"{review_context['project_url']}/columns",
        headers=review_headers(review_context),
    )

    assert columns_response.status_code == 200

    todo_column = next(
        column for column in columns_response.json()
        if column["name"] == "To Do"
    )

    tasks = get_tasks(review_context)

    assert len(tasks) == 3

    for task in tasks:
        assert task["column_id"] == todo_column["id"]
        assert task["assignee_id"] is None
        assert task["deadline"] is None


def test_edited_task_is_saved(review_context):
    payload = approval_payload(review_context)
    payload["tasks"][0]["title"] = "Review business requirements"
    payload["tasks"][0]["priority"] = "medium"

    response = approve(review_context, payload=payload)

    assert response.status_code == 200

    edited_task = next(
        task for task in get_tasks(review_context)
        if task["title"] == "Review business requirements"
    )

    assert edited_task["priority"] == "medium"


def test_removed_task_is_not_created(review_context):
    payload = approval_payload(review_context)
    payload["tasks"].pop(1)

    for index, task in enumerate(payload["tasks"], start=1):
        task["suggested_order"] = index

    response = approve(review_context, payload=payload)

    assert response.status_code == 200
    assert response.json()["created_task_count"] == 2
    assert len(get_tasks(review_context)) == 2


def test_single_task_approval(review_context):
    payload = approval_payload(review_context)
    payload["tasks"] = payload["tasks"][:1]

    response = approve(review_context, payload=payload)

    assert response.status_code == 200
    assert len(get_tasks(review_context)) == 1


def test_empty_approval_rejected(review_context):
    response = approve(review_context, payload={"tasks": []})

    assert response.status_code == 422
    assert get_tasks(review_context) == []


def test_duplicate_titles_rejected(review_context):
    payload = approval_payload(review_context)
    payload["tasks"][1]["title"] = payload["tasks"][0]["title"]

    response = approve(review_context, payload=payload)

    assert response.status_code == 422
    assert get_tasks(review_context) == []


def test_invalid_order_rejected(review_context):
    payload = approval_payload(review_context)
    payload["tasks"][1]["suggested_order"] = 1

    response = approve(review_context, payload=payload)

    assert response.status_code == 422


def test_invalid_priority_rejected(review_context):
    payload = approval_payload(review_context)
    payload["tasks"][0]["priority"] = "urgent"

    response = approve(review_context, payload=payload)

    assert response.status_code == 422


def test_original_plan_preserved(review_context):
    payload = approval_payload(review_context)
    payload["tasks"][0]["title"] = "Updated requirements task"

    response = approve(review_context, payload=payload)

    assert response.status_code == 200

    proposal = get_proposal(review_context)

    assert proposal["generated_plan"] == review_context["plan"]
    assert proposal["approved_plan"] == payload


def test_duplicate_approval_prevented(review_context):
    assert approve(review_context).status_code == 200
    assert approve(review_context).status_code == 409
    assert len(get_tasks(review_context)) == 3


def test_duplicate_rejection_prevented(review_context):
    assert reject(review_context).status_code == 200
    assert reject(review_context).status_code == 409


def test_rejected_proposal_cannot_be_approved(review_context):
    assert reject(review_context).status_code == 200
    assert approve(review_context).status_code == 409
    assert get_tasks(review_context) == []


def test_approved_proposal_cannot_be_rejected(review_context):
    assert approve(review_context).status_code == 200
    assert reject(review_context).status_code == 409
    assert len(get_tasks(review_context)) == 3


def test_approval_transaction_rollback(review_context):
    with patch(
        "app.services.ai_review_service.record_task_activity",
        side_effect=SQLAlchemyError("Simulated database failure"),
    ):
        response = approve(review_context)

    assert response.status_code == 500
    assert get_tasks(review_context) == []

    proposal = get_proposal(review_context)

    assert proposal["status"] == "pending"
    assert proposal["approved_plan"] is None
    assert proposal["reviewed_by"] is None
    assert proposal["reviewed_at"] is None


def test_rejection_transaction_rollback(review_context):
    with patch(
        "app.services.ai_review_service.record_activity",
        side_effect=SQLAlchemyError("Simulated database failure"),
    ):
        response = reject(review_context)

    assert response.status_code == 500

    proposal = get_proposal(review_context)

    assert proposal["status"] == "pending"
    assert proposal["reviewed_by"] is None


def test_approval_persisted_in_database(review_context):
    response = approve(review_context)

    assert response.status_code == 200

    with SessionLocal() as db:
        proposal = db.get(
            AITaskProposal,
            review_context["proposal_id"],
        )

        tasks = db.scalars(
            select(Task).where(
                Task.project_id == review_context["project_id"]
            )
        ).all()

        assert proposal.status == AIProposalStatus.APPROVED
        assert proposal.reviewed_at is not None
        assert len(tasks) == 3