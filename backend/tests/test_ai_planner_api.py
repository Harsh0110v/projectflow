from uuid import uuid4
from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import delete, select

from app.main import app

from app.database import SessionLocal

from app.models.user import User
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


client = TestClient(app)


@pytest.fixture
def sample_plan():

    return AIProjectPlan.model_validate({
        "project_summary": (
            "A project management platform for teams."
        ),
        "recommended_first_step": (
            "Define the project requirements."
        ),
        "tasks": [
            {
                "title": "Define requirements",
                "description": (
                    "Document all functional requirements."
                ),
                "phase": "Planning",
                "suggested_order": 1,
                "priority": "high",
                "priority_reason": (
                    "Requirements guide development."
                ),
            },
            {
                "title": "Implement application",
                "description": (
                    "Develop the core application features."
                ),
                "phase": "Development",
                "suggested_order": 2,
                "priority": "high",
                "priority_reason": (
                    "Core features are essential."
                ),
            },
            {
                "title": "Test application",
                "description": (
                    "Verify all implemented features."
                ),
                "phase": "Testing",
                "suggested_order": 3,
                "priority": "medium",
                "priority_reason": (
                    "Testing ensures application quality."
                ),
            },
        ],
    })


@pytest.fixture
def request_data():

    return {
        "project_description": (
            "Build a project management application "
            "with authentication and task management."
        ),
        "task_count": 3,
    }


@pytest.fixture
def environment():

    suffix = uuid4().hex[:10]

    users = {}

    workspace_id = None

    try:

        for role in [
            "owner",
            "admin",
            "manager",
            "member",
            "unassigned",
            "outsider",
        ]:

            email = (
                f"pf-ai-{role}-{suffix}@example.com"
            )

            password = "TestPassword123"

            registration = client.post(
                "/auth/register",
                json={
                    "full_name": f"AI Test {role}",
                    "email": email,
                    "password": password,
                },
            )

            assert registration.status_code == 201

            users[role] = {
                "id": registration.json()["id"],
                "email": email,
            }

            login = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": password,
                },
            )

            assert login.status_code == 200

            users[role]["headers"] = {
                "Authorization": (
                    f"Bearer {login.json()['access_token']}"
                )
            }

        owner_headers = users["owner"]["headers"]

        workspace = client.post(
            "/workspaces",
            headers=owner_headers,
            json={
                "name": f"AI Test Workspace {suffix}"
            },
        )

        assert workspace.status_code == 201

        workspace_id = workspace.json()["id"]

        for role in [
            "admin",
            "manager",
            "member",
            "unassigned",
        ]:

            response = client.post(
                f"/workspaces/{workspace_id}/members",
                headers=owner_headers,
                json={
                    "email": users[role]["email"],
                    "role": (
                        "admin"
                        if role == "admin"
                        else "member"
                    ),
                },
            )

            assert response.status_code == 201

        project = client.post(
            f"/workspaces/{workspace_id}/projects",
            headers=owner_headers,
            json={
                "name": "AI Test Project"
            },
        )

        assert project.status_code == 201

        project_id = project.json()["id"]

        project_url = (
            f"/workspaces/{workspace_id}"
            f"/projects/{project_id}"
        )

        for role in ["manager", "member"]:

            response = client.post(
                f"{project_url}/members",
                headers=owner_headers,
                json={
                    "email": users[role]["email"],
                    "role": role,
                },
            )

            assert response.status_code == 201

        second_project = client.post(
            f"/workspaces/{workspace_id}/projects",
            headers=owner_headers,
            json={
                "name": "Second AI Test Project"
            },
        )

        assert second_project.status_code == 201

        second_project_id = (
            second_project.json()["id"]
        )

        yield {
            "users": users,
            "workspace_id": workspace_id,
            "project_id": project_id,
            "project_url": project_url,
            "planner_url": (
                f"{project_url}/ai-planner"
            ),
            "second_project_id": second_project_id,
        }

    finally:

        if workspace_id is not None:

            response = client.delete(
                f"/workspaces/{workspace_id}",
                headers=users["owner"]["headers"],
            )

            assert response.status_code == 200

        user_ids = [
            user["id"]
            for user in users.values()
        ]

        if user_ids:

            with SessionLocal() as db:

                db.execute(
                    delete(User).where(
                        User.id.in_(user_ids)
                    )
                )

                db.commit()


@pytest.fixture
def mock_generator(sample_plan):

    with patch(
        "app.routers.ai_planner.generate_project_plan",
        return_value=sample_plan,
    ) as generator:

        yield generator


def get_headers(environment, role="owner"):

    return environment["users"][role]["headers"]


def generate_proposal(
    environment,
    request_data,
    role="owner",
):

    return client.post(
        f"{environment['planner_url']}/generate",
        headers=get_headers(environment, role),
        json=request_data,
    )


def test_authentication_required(
    environment,
    request_data,
    mock_generator,
):

    response = client.post(
        f"{environment['planner_url']}/generate",
        json=request_data,
    )

    assert response.status_code == 401

    mock_generator.assert_not_called()


@pytest.mark.parametrize(
    "role",
    ["owner", "admin", "manager", "member"],
)
def test_authorized_users_can_generate(
    environment,
    request_data,
    mock_generator,
    role,
):

    response = generate_proposal(
        environment,
        request_data,
        role,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "pending"

    assert len(data["generated_plan"]["tasks"]) == 3

    assert data["requested_by"] == (
        environment["users"][role]["id"]
    )

    mock_generator.assert_called_once()


@pytest.mark.parametrize(
    "role",
    ["unassigned", "outsider"],
)
def test_unauthorized_users_cannot_generate(
    environment,
    request_data,
    mock_generator,
    role,
):

    response = generate_proposal(
        environment,
        request_data,
        role,
    )

    assert response.status_code == 404

    mock_generator.assert_not_called()


def test_invalid_request_rejected(
    environment,
    request_data,
    mock_generator,
):

    request_data["task_count"] = 20

    response = generate_proposal(
        environment,
        request_data,
    )

    assert response.status_code == 422

    mock_generator.assert_not_called()


def test_proposal_saved_to_database(
    environment,
    request_data,
    mock_generator,
):

    response = generate_proposal(
        environment,
        request_data,
    )

    assert response.status_code == 201

    proposal_id = response.json()["id"]

    with SessionLocal() as db:

        proposal = db.get(
            AITaskProposal,
            proposal_id,
        )

        assert proposal is not None

        assert proposal.status.value == "pending"

        assert len(
            proposal.generated_plan["tasks"]
        ) == 3


def test_generation_does_not_create_tasks(
    environment,
    request_data,
    mock_generator,
):

    response = generate_proposal(
        environment,
        request_data,
    )

    assert response.status_code == 201

    with SessionLocal() as db:

        tasks = db.scalars(
            select(Task).where(
                Task.project_id
                == environment["project_id"]
            )
        ).all()

        assert len(tasks) == 0


def test_list_proposals(
    environment,
    request_data,
    mock_generator,
):

    generated = generate_proposal(
        environment,
        request_data,
    )

    assert generated.status_code == 201

    response = client.get(
        f"{environment['planner_url']}/proposals",
        headers=get_headers(environment),
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["id"] == (
        generated.json()["id"]
    )


def test_retrieve_proposal(
    environment,
    request_data,
    mock_generator,
):

    generated = generate_proposal(
        environment,
        request_data,
    )

    assert generated.status_code == 201

    proposal_id = generated.json()["id"]

    response = client.get(
        f"{environment['planner_url']}"
        f"/proposals/{proposal_id}",
        headers=get_headers(environment),
    )

    assert response.status_code == 200

    assert response.json()["id"] == proposal_id


def test_cross_project_proposal_access_rejected(
    environment,
    request_data,
    mock_generator,
):

    generated = generate_proposal(
        environment,
        request_data,
    )

    assert generated.status_code == 201

    proposal_id = generated.json()["id"]

    workspace_id = environment["workspace_id"]

    second_project_id = (
        environment["second_project_id"]
    )

    response = client.get(
        f"/workspaces/{workspace_id}"
        f"/projects/{second_project_id}"
        f"/ai-planner/proposals/{proposal_id}",
        headers=get_headers(environment),
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role",
    ["unassigned", "outsider"],
)
def test_proposal_history_access_rejected(
    environment,
    role,
):

    response = client.get(
        f"{environment['planner_url']}/proposals",
        headers=get_headers(environment, role),
    )

    assert response.status_code == 404


def test_invalid_proposal_limit(environment):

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
    environment,
    request_data,
    exception,
    expected_status,
):

    with patch(
        "app.routers.ai_planner.generate_project_plan",
        side_effect=exception(
            "Simulated AI failure"
        ),
    ):

        response = generate_proposal(
            environment,
            request_data,
        )

    assert response.status_code == expected_status

    with SessionLocal() as db:

        proposals = db.scalars(
            select(AITaskProposal).where(
                AITaskProposal.project_id
                == environment["project_id"]
            )
        ).all()

        assert len(proposals) == 0