from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.user import User
from app.models.kanban_column import KanbanColumn

from app.schemas.calendar import (
    CalendarEvent,
    CalendarProject,
    CalendarAssignee,
    CalendarResponse,
)

from app.services.dashboard_access_service import (
    get_accessible_projects,
)

from app.services.dashboard_metrics import (
    is_task_overdue,
)


def get_calendar(
    db: Session,
    user_id: int,
) -> CalendarResponse:

    today = date.today()

    projects = get_accessible_projects(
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

    events = []

    calendar_projects = []

    assignees = {}


    for project in projects:

        calendar_projects.append(

            CalendarProject(
                id=project.id,
                name=project.name,
                workspace_id=project.workspace_id,
            )

        )

        if project.deadline is not None:

            events.append(

                CalendarEvent(
                    id=f"project-{project.id}",
                    title=project.name,
                    event_type="project",
                    date=project.deadline,
                    workspace_id=project.workspace_id,
                    project_id=project.id,
                    project_name=project.name,
                )

            )


    if project_ids:

        statement = (

            select(
                Task,
                KanbanColumn,
                User,
            )

            .join(
                KanbanColumn,
                KanbanColumn.id == Task.column_id,
            )

            .outerjoin(
                User,
                User.id == Task.assignee_id,
            )

            .where(
                Task.project_id.in_(project_ids),
                Task.deadline.is_not(None),
                KanbanColumn.project_id == Task.project_id,
            )

        )

        task_rows = db.execute(statement).all()


        for task, column, assignee in task_rows:

            project = project_lookup[
                task.project_id
            ]

            if assignee is not None:

                assignees[assignee.id] = CalendarAssignee(
                    id=assignee.id,
                    full_name=assignee.full_name,
                )


            events.append(

                CalendarEvent(
                    id=f"task-{task.id}",
                    title=task.title,
                    event_type="task",
                    date=task.deadline,
                    workspace_id=project.workspace_id,
                    project_id=project.id,
                    project_name=project.name,
                    task_id=task.id,
                    assignee_id=task.assignee_id,
                    assignee_name=(
                        assignee.full_name
                        if assignee is not None
                        else None
                    ),
                    priority=task.priority,
                    is_completed=column.is_completed,
                    is_overdue=is_task_overdue(
                        task,
                        column.is_completed,
                        today,
                    ),
                )

            )


    events.sort(
        key=lambda event: (
            event.date,
            event.event_type,
            event.id,
        )
    )


    return CalendarResponse(

        events=events,

        projects=calendar_projects,

        assignees=sorted(
            assignees.values(),
            key=lambda assignee: (
                assignee.full_name.lower(),
                assignee.id,
            ),
        ),

    )