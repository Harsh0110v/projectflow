from datetime import date

from pydantic import BaseModel

from app.models.task import TaskPriority


class DashboardSummary(BaseModel):

    total_workspaces: int
    total_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    completion_percentage: float


class TaskStatusSummary(BaseModel):

    status: str
    count: int


class TaskPrioritySummary(BaseModel):

    priority: TaskPriority
    count: int


class ProjectProgress(BaseModel):

    project_id: int
    workspace_id: int
    project_name: str
    total_tasks: int
    completed_tasks: int
    overdue_tasks: int
    completion_percentage: float
    deadline: date | None


class DashboardTask(BaseModel):

    task_id: int
    project_id: int
    workspace_id: int
    project_name: str
    title: str
    priority: TaskPriority
    column_name: str
    deadline: date | None
    is_completed: bool
    is_overdue: bool


class DashboardResponse(BaseModel):

    summary: DashboardSummary

    task_status: list[TaskStatusSummary]

    task_priorities: list[TaskPrioritySummary]

    projects: list[ProjectProgress]

    my_tasks: list[DashboardTask]