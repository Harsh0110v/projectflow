from unittest.mock import patch

import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models.task import Task
from app.models.ai_task_proposal import AITaskProposal
from app.schemas.ai_planner import AIProjectPlan
from app.ai.exceptions import (
    AIConfigurationError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIProviderError,
)


@pytest.fixture
def environment(project_environment):
    return project_environment


@pytest.fixture
def mock_generator(sample_plan_data):
    plan = AIProjectPlan.model_validate(sample_plan_data)

    with patch(
        "app.routers.ai_planner.generate_project_plan",
        return_value=plan,
    ) as generator:
        yield generator


def get_headers(environment, role="owner"):
    return environment["users"][role]["headers"]


def generate_proposal(client, environment, request_data, role="owner"):
    return client.post(
        f"{environment['planner_url']}/generate",
        headers=get_headers(environment, role),
        json=request_data,
    )


def test_authentication_required(
    client, environment, request_data, mock_generator
):
    response = client.post(
        f"{environment['planner_url']}/generate",
        json=request_data,
    )

    assert response.status_code == 401
    mock_generator.assert_not_called()


@pytest.mark.parametrize("role", ["owner", "admin", "manager", "member"])
def test_authorized_users_can_generate(
    client, environment, request_data, mock_generator, role
):
    response = generate_proposal(
        client, environment, request_data, role
    )

    assert response.status_code == 201

    data = response.json()
    assert data["status"] == "pending"
    assert len(data["generated_plan"]["tasks"]) == 3
    assert data["requested_by"] == environment["users"][role]["id"]

    mock_generator.assert_called_once()


@pytest.mark.parametrize("role", ["unassigned", "outsider"])
def test_unauthorized_users_cannot_generate(
    client, environment, request_data, mock_generator, role
):
    response = generate_proposal(
        client, environment, request_data, role
    )

    assert response.status_code == 404
    mock_generator.assert_not_called()


def test_invalid_request_rejected(
    client, environment, request_data, mock_generator
):
    request_data["task_count"] = 20

    response = generate_proposal(client, environment, request_data)

    assert response.status_code == 422
    mock_generator.assert_not_called()


def test_proposal_saved_to_database(
    client, environment, request_data, mock_generator
):
    response = generate_proposal(client, environment, request_data)

    assert response.status_code == 201

    with SessionLocal() as db:
        proposal = db.get(AITaskProposal, response.json()["id"])

        assert proposal is not None
        assert proposal.status.value == "pending"
        assert len(proposal.generated_plan["tasks"]) == 3


def test_generation_does_not_create_tasks(
    client, environment, request_data, mock_generator
):
    response = generate_proposal(client, environment, request_data)

    assert response.status_code == 201

    with SessionLocal() as db:
        tasks = db.scalars(
            select(Task).where(
                Task.project_id == environment["project_id"]
            )
        ).all()

        assert len(tasks) == 0


def test_list_proposals(
    client, environment, request_data, mock_generator
):
    generated = generate_proposal(client, environment, request_data)

    assert generated.status_code == 201

    response = client.get(
        f"{environment['planner_url']}/proposals",
        headers=get_headers(environment),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == generated.json()["id"]


def test_retrieve_proposal(
    client, environment, request_data, mock_generator
):
    generated = generate_proposal(client, environment, request_data)

    assert generated.status_code == 201

    proposal_id = generated.json()["id"]

    response = client.get(
        f"{environment['planner_url']}/proposals/{proposal_id}",
        headers=get_headers(environment),
    )

    assert response.status_code == 200
    assert response.json()["id"] == proposal_id


def test_cross_project_proposal_access_rejected(
    client, environment, request_data, mock_generator
):
    generated = generate_proposal(client, environment, request_data)

    assert generated.status_code == 201

    proposal_id = generated.json()["id"]
    workspace_url = environment["workspace_url"]

    second_project = client.post(
        f"{workspace_url}/projects",
        headers=get_headers(environment),
        json={"name": "Second AI Test Project"},
    )

    assert second_project.status_code == 201

    second_project_id = second_project.json()["id"]

    response = client.get(
        f"{workspace_url}/projects/{second_project_id}"
        f"/ai-planner/proposals/{proposal_id}",
        headers=get_headers(environment),
    )

    assert response.status_code == 404


@pytest.mark.parametrize("role", ["unassigned", "outsider"])
def test_proposal_history_access_rejected(client, environment, role):
    response = client.get(
        f"{environment['planner_url']}/proposals",
        headers=get_headers(environment, role),
    )

    assert response.status_code == 404


def test_invalid_proposal_limit(client, environment):
    response = client.get(
        f"{environment['planner_url']}/proposals",
        headers=get_headers(environment),
        params={"limit": 101},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "exception, expected_status",
    [
        (AIConfigurationError, 503),
        (AITimeoutError, 504),
        (AIRateLimitError, 429),
        (AIInvalidResponseError, 502),
        (AIProviderError, 502),
    ],
)
def test_provider_errors(
    client, environment, request_data, exception, expected_status
):
    with patch(
        "app.routers.ai_planner.generate_project_plan",
        side_effect=exception("Simulated AI failure"),
    ):
        response = generate_proposal(client, environment, request_data)

    assert response.status_code == expected_status

    with SessionLocal() as db:
        proposals = db.scalars(
            select(AITaskProposal).where(
                AITaskProposal.project_id == environment["project_id"]
            )
        ).all()

        assert len(proposals) == 0