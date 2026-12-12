from collections import Counter
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.task import Task, TaskPriority
from app.models.kanban_column import KanbanColumn
from app.schemas.ai_health import ProjectHealthMetrics


def get_project_health_metrics(db: Session, project: Project):
    today = date.today()

    rows = db.execute(
        select(Task, KanbanColumn.is_completed)
        .join(KanbanColumn, Task.column_id == KanbanColumn.id)
        .where(
            Task.project_id == project.id,
            KanbanColumn.project_id == project.id,
        )
    ).all()

    total = len(rows)
    pending = [task for task, completed in rows if not completed]
    completed = total - len(pending)

    workload = Counter(
        str(task.assignee_id)
        for task in pending
        if task.assignee_id is not None
    )

    return ProjectHealthMetrics(
        total_tasks=total,
        completed_tasks=completed,
        pending_tasks=len(pending),
        overdue_tasks=sum(
            task.deadline is not None and task.deadline < today
            for task in pending
        ),
        high_priority_pending=sum(
            task.priority == TaskPriority.HIGH for task in pending
        ),
        unassigned_tasks=sum(
            task.assignee_id is None for task in pending
        ),
        completion_percentage=round(completed / total * 100, 2) if total else 0,
        days_until_deadline=(project.deadline - today).days if project.deadline else None,
        workload=dict(workload),
    )