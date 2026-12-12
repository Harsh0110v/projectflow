import pytest

from app.schemas.ai_health import ProjectHealthMetrics
from app.services.project_risk_service import assess_project_risk


def make_metrics(**changes):
    data = {
        "total_tasks": 10,
        "completed_tasks": 5,
        "pending_tasks": 5,
        "overdue_tasks": 0,
        "high_priority_pending": 0,
        "unassigned_tasks": 0,
        "completion_percentage": 50,
        "days_until_deadline": 30,
        "workload": {"1": 5},
    }
    data.update(changes)
    return ProjectHealthMetrics(**data)


@pytest.mark.parametrize("changes, expected", [
    ({}, "low"),
    ({"overdue_tasks": 1}, "medium"),
    ({"overdue_tasks": 3}, "high"),
    ({"high_priority_pending": 2}, "medium"),
    ({"unassigned_tasks": 2}, "medium"),
    ({"days_until_deadline": 7}, "high"),
    ({"days_until_deadline": 8}, "low"),
    ({"days_until_deadline": -1}, "high"),
    ({"days_until_deadline": None}, "low"),
    ({"pending_tasks": 0, "completed_tasks": 10}, "low"),
])
def test_risk_level(changes, expected):
    risk, _ = assess_project_risk(make_metrics(**changes))
    assert risk == expected


def test_multiple_risk_indicators():
    metrics = make_metrics(
        overdue_tasks=2,
        high_priority_pending=1,
        unassigned_tasks=2,
        days_until_deadline=3,
    )

    risk, indicators = assess_project_risk(metrics)

    assert risk == "high"
    assert len(indicators) == 4


def test_healthy_project_has_no_indicators():
    _, indicators = assess_project_risk(make_metrics())
    assert indicators == []