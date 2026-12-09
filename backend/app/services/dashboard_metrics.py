from datetime import date

from app.models.task import Task


def calculate_completion_percentage(
    completed_tasks: int,
    total_tasks: int,
) -> float:

    if total_tasks == 0:

        return 0.0

    return round(
        (completed_tasks / total_tasks) * 100,
        2,
    )


def is_task_overdue(
    task: Task,
    is_completed: bool,
    today: date,
) -> bool:

    if is_completed:

        return False

    if task.deadline is None:

        return False

    return task.deadline < today