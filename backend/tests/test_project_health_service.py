from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

from app.models.task import TaskPriority
from app.services.project_health_service import get_project_health_metrics


def make_task(priority=TaskPriority.MEDIUM, deadline=None, assignee_id=None):
    return SimpleNamespace(
        priority=priority,
        deadline=deadline,
        assignee_id=assignee_id,
    )


def test_project_metrics():
    today = date.today()
    db = Mock()
    project = SimpleNamespace(id=1, deadline=today + timedelta(days=10))

    db.execute.return_value.all.return_value = [
        (make_task(TaskPriority.HIGH, today - timedelta(days=1), 1), False),
        (make_task(assignee_id=1), False),
        (make_task(), False),
        (make_task(TaskPriority.HIGH, today - timedelta(days=2)), True),
    ]

    metrics = get_project_health_metrics(db, project)

    assert metrics.total_tasks == 4
    assert metrics.completed_tasks == 1
    assert metrics.pending_tasks == 3
    assert metrics.overdue_tasks == 1
    assert metrics.high_priority_pending == 1
    assert metrics.unassigned_tasks == 1
    assert metrics.completion_percentage == 25
    assert metrics.days_until_deadline == 10
    assert metrics.workload == {"1": 2}


def test_empty_project():
    db = Mock()
    db.execute.return_value.all.return_value = []
    project = SimpleNamespace(id=1, deadline=None)

    metrics = get_project_health_metrics(db, project)

    assert metrics.total_tasks == 0
    assert metrics.completion_percentage == 0
    assert metrics.days_until_deadline is None
    assert metrics.workload == {}


def test_task_due_today_is_not_overdue():
    db = Mock()
    db.execute.return_value.all.return_value = [
        (make_task(deadline=date.today()), False),
    ]

    project = SimpleNamespace(id=1, deadline=None)
    metrics = get_project_health_metrics(db, project)

    assert metrics.overdue_tasks == 0


def test_completed_tasks_excluded_from_workload():
    db = Mock()
    db.execute.return_value.all.return_value = [
        (make_task(assignee_id=1), True),
        (make_task(assignee_id=2), False),
    ]

    project = SimpleNamespace(id=1, deadline=None)
    metrics = get_project_health_metrics(db, project)

    assert metrics.workload == {"2": 1}
    assert metrics.completion_percentage == 50