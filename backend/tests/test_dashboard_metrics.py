from datetime import date

import pytest

from app.models.task import Task

from app.services.dashboard_metrics import (
    calculate_completion_percentage,
    is_task_overdue,
)


@pytest.mark.parametrize(
    "completed,total,expected",
    [
        (0, 0, 0.0),
        (0, 10, 0.0),
        (5, 10, 50.0),
        (10, 10, 100.0),
        (1, 3, 33.33),
        (2, 3, 66.67),
    ],
)
def test_completion_percentage(
    completed,
    total,
    expected,
):

    result = calculate_completion_percentage(
        completed,
        total,
    )

    assert result == expected


def test_overdue_task():

    task = Task(
        deadline=date(2026, 12, 1),
    )

    assert is_task_overdue(
        task,
        False,
        date(2026, 12, 8),
    ) is True


def test_completed_task_is_not_overdue():

    task = Task(
        deadline=date(2026, 12, 1),
    )

    assert is_task_overdue(
        task,
        True,
        date(2026, 12, 8),
    ) is False


def test_task_without_deadline():

    task = Task(
        deadline=None,
    )

    assert is_task_overdue(
        task,
        False,
        date(2026, 12, 8),
    ) is False


def test_task_due_today():

    task = Task(
        deadline=date(2026, 12, 8),
    )

    assert is_task_overdue(
        task,
        False,
        date(2026, 12, 8),
    ) is False


def test_task_with_future_deadline():

    task = Task(
        deadline=date(2026, 12, 20),
    )

    assert is_task_overdue(
        task,
        False,
        date(2026, 12, 8),
    ) is False