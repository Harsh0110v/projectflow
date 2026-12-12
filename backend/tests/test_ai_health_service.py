from unittest.mock import patch

import pytest

from app.ai.exceptions import AITimeoutError
from app.schemas.ai_health import AIHealthAdvice, ProjectHealthMetrics
from app.services.ai_health_service import generate_health_advice


@pytest.fixture
def metrics():
    return ProjectHealthMetrics(
        total_tasks=10,
        completed_tasks=4,
        pending_tasks=6,
        overdue_tasks=3,
        high_priority_pending=2,
        unassigned_tasks=1,
        completion_percentage=40,
        days_until_deadline=5,
        workload={"1": 5},
    )


@patch("app.services.ai_health_service.generate_structured_response")
def test_health_advice(mock_generate, metrics):
    mock_generate.return_value = AIHealthAdvice(
        summary="The project requires immediate attention.",
        concerns=["Three tasks are overdue."],
        recommendations=["Complete overdue tasks first."],
    )

    result = generate_health_advice(1, "ProjectFlow", metrics)

    assert result.project_id == 1
    assert result.risk_level == "high"
    assert result.metrics == metrics
    assert len(result.advice.recommendations) == 1
    mock_generate.assert_called_once()


@patch("app.services.ai_health_service.generate_structured_response")
def test_ai_timeout(mock_generate, metrics):
    mock_generate.side_effect = AITimeoutError("Request timed out")

    with pytest.raises(AITimeoutError):
        generate_health_advice(1, "ProjectFlow", metrics)


@patch("app.services.ai_health_service.generate_structured_response")
def test_risk_remains_backend_controlled(mock_generate, metrics):
    mock_generate.return_value = AIHealthAdvice(
        summary="The project is progressing well.",
        concerns=[],
        recommendations=["Continue monitoring progress."],
    )

    result = generate_health_advice(1, "ProjectFlow", metrics)

    assert result.risk_level == "high"
    assert result.metrics.overdue_tasks == 3