from datetime import date, timedelta
from unittest.mock import patch

import pytest

from app.ai.exceptions import (
    AIConfigurationError, AITimeoutError,
    AIRateLimitError, AIInvalidResponseError,
)
from app.schemas.ai_health import AIHealthAdvice

MOCK_PATH = "app.services.ai_health_service.generate_structured_response"


@pytest.fixture
def health_environment(project_environment):
    env = project_environment
    env["health_url"] = f"{env['project_url']}/ai-health/analyze"
    return env


@pytest.fixture
def mock_ai():
    with patch(MOCK_PATH) as mock:
        mock.return_value = AIHealthAdvice(
            summary="Review the current project progress.",
            concerns=[],
            recommendations=["Monitor incomplete tasks."],
        )
        yield mock


@pytest.mark.parametrize("role, expected", [
    ("owner", 200),
    ("admin", 200),
    ("manager", 200),
    ("member", 200),
    ("unassigned", 404),
    ("outsider", 404),
])
def test_health_permissions(client, health_environment, mock_ai, role, expected):
    env = health_environment
    response = client.post(
        env["health_url"],
        headers=env["users"][role]["headers"],
    )

    assert response.status_code == expected
    assert mock_ai.call_count == (1 if expected == 200 else 0)


def test_unauthenticated_request(client, health_environment, mock_ai):
    response = client.post(health_environment["health_url"])

    assert response.status_code in (401, 403)
    mock_ai.assert_not_called()


def test_empty_project(client, health_environment, mock_ai):
    env = health_environment
    response = client.post(
        env["health_url"],
        headers=env["users"]["owner"]["headers"],
    )

    assert response.status_code == 200
    data = response.json()

    assert data["project_id"] == env["project_id"]
    assert data["risk_level"] == "low"
    assert data["metrics"]["total_tasks"] == 0
    assert data["metrics"]["completion_percentage"] == 0


def test_actual_project_metrics(client, health_environment, mock_ai):
    env = health_environment
    headers = env["users"]["owner"]["headers"]
    url = env["project_url"]

    response = client.get(f"{url}/columns", headers=headers)
    assert response.status_code == 200

    columns = {item["name"]: item["id"] for item in response.json()}
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    for title, column, priority in [
        ("Overdue task", "To Do", "high"),
        ("Completed task", "Done", "high"),
        ("Pending task", "In Progress", "medium"),
    ]:
        response = client.post(f"{url}/tasks", headers=headers, json={
            "title": title,
            "column_id": columns[column],
            "priority": priority,
            "deadline": yesterday if priority == "high" else None,
        })
        assert response.status_code == 201

    response = client.post(env["health_url"], headers=headers)
    assert response.status_code == 200

    data = response.json()
    metrics = data["metrics"]

    assert metrics["total_tasks"] == 3
    assert metrics["completed_tasks"] == 1
    assert metrics["pending_tasks"] == 2
    assert metrics["overdue_tasks"] == 1
    assert metrics["high_priority_pending"] == 1
    assert metrics["unassigned_tasks"] == 2
    assert metrics["completion_percentage"] == 33.33
    assert data["risk_level"] == "medium"


@pytest.mark.parametrize("error, expected", [
    (AIConfigurationError, 503),
    (AITimeoutError, 504),
    (AIRateLimitError, 429),
    (AIInvalidResponseError, 502),
])
def test_ai_errors(client, health_environment, mock_ai, error, expected):
    env = health_environment
    mock_ai.side_effect = error("Test AI error")

    response = client.post(
        env["health_url"],
        headers=env["users"]["owner"]["headers"],
    )

    assert response.status_code == expected