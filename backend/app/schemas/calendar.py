from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.models.task import TaskPriority


class CalendarEvent(BaseModel):

    id: str
    title: str
    event_type: Literal["task", "project"]
    date: date

    workspace_id: int
    project_id: int
    project_name: str

    task_id: int | None = None

    assignee_id: int | None = None
    assignee_name: str | None = None

    priority: TaskPriority | None = None

    is_completed: bool = False
    is_overdue: bool = False


class CalendarProject(BaseModel):

    id: int
    name: str
    workspace_id: int


class CalendarAssignee(BaseModel):

    id: int
    full_name: str


class CalendarResponse(BaseModel):

    events: list[CalendarEvent]

    projects: list[CalendarProject]

    assignees: list[CalendarAssignee]