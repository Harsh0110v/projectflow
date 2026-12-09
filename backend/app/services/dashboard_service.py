from collections import Counter, defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority
from app.models.kanban_column import KanbanColumn

from app.schemas.dashboard import (
    DashboardSummary,
    DashboardResponse,
    DashboardTask,
    ProjectProgress,
    TaskStatusSummary,
    TaskPrioritySummary,
)

from app.services.dashboard_access_service import (
    get_accessible_projects,
    get_accessible_workspace_count,
)

from app.services.dashboard_metrics import (
    calculate_completion_percentage,
    is_task_overdue,
)


def get_dashboard(
    db: Session,
    user_id: int,
) -> DashboardResponse:

    today = date.today()

    projects = get_accessible_projects(
        db,
        user_id,
    )

    workspace_count = get_accessible_workspace_count(
        db,
        user_id,
    )

    project_ids = [
        project.id for project in projects
    ]

    project_lookup = {
        project.id: project
        for project in projects
    }

    task_rows = []

    if project_ids:

        statement = (
            select(Task, KanbanColumn)
            .join(
                KanbanColumn,
                KanbanColumn.id == Task.column_id,
            )
            .where(
                Task.project_id.in_(project_ids),
                KanbanColumn.project_id == Task.project_id,
            )
        )

        task_rows = db.execute(statement).all()

    status_counts = Counter({
        "To Do": 0,
        "In Progress": 0,
        "Review": 0,
        "Done": 0,
    })

    priority_counts = Counter()

    project_statistics = defaultdict(
        lambda: {
            "total": 0,
            "completed": 0,
            "overdue": 0,
        }
    )

    total_completed = 0

    total_overdue = 0

    my_tasks = []

    for task, column in task_rows:

        completed = column.is_completed

        overdue = is_task_overdue(
            task,
            completed,
            today,
        )

        status_counts[column.name] += 1

        priority_counts[task.priority] += 1

        statistics = project_statistics[
            task.project_id
        ]

        statistics["total"] += 1

        if completed:

            total_completed += 1

            statistics["completed"] += 1

        if overdue:

            total_overdue += 1

            statistics["overdue"] += 1

        if task.assignee_id == user_id:

            project = project_lookup[
                task.project_id
            ]

            my_tasks.append(

                DashboardTask(
                    task_id=task.id,
                    project_id=project.id,
                    workspace_id=project.workspace_id,
                    project_name=project.name,
                    title=task.title,
                    priority=task.priority,
                    column_name=column.name,
                    deadline=task.deadline,
                    is_completed=completed,
                    is_overdue=overdue,
                )

            )

    project_progress = []

    for project in projects:

        statistics = project_statistics[
            project.id
        ]

        project_progress.append(

            ProjectProgress(
                project_id=project.id,
                workspace_id=project.workspace_id,
                project_name=project.name,
                total_tasks=statistics["total"],
                completed_tasks=statistics["completed"],
                overdue_tasks=statistics["overdue"],
                completion_percentage=calculate_completion_percentage(
                    statistics["completed"],
                    statistics["total"],
                ),
                deadline=project.deadline,
            )

        )

    priority_order = {
        TaskPriority.HIGH: 1,
        TaskPriority.MEDIUM: 2,
        TaskPriority.LOW: 3,
    }

    my_tasks.sort(
        key=lambda task: (
            task.is_completed,
            priority_order[task.priority],
            task.deadline is None,
            task.deadline or date.max,
            task.task_id,
        )
    )

    total_tasks = len(task_rows)

    return DashboardResponse(

        summary=DashboardSummary(
            total_workspaces=workspace_count,
            total_projects=len(projects),
            total_tasks=total_tasks,
            completed_tasks=total_completed,
            pending_tasks=total_tasks - total_completed,
            overdue_tasks=total_overdue,
            completion_percentage=calculate_completion_percentage(
                total_completed,
                total_tasks,
            ),
        ),

        task_status=[
            TaskStatusSummary(
                status=status,
                count=count,
            )
            for status, count in status_counts.items()
        ],

        task_priorities=[
            TaskPrioritySummary(
                priority=priority,
                count=priority_counts[priority],
            )
            for priority in TaskPriority
        ],

        projects=project_progress,

        my_tasks=my_tasks,

    )