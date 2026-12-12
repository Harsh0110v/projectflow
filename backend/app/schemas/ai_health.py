from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ProjectHealthMetrics(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    high_priority_pending: int
    unassigned_tasks: int
    completion_percentage: float
    days_until_deadline: int | None
    workload: dict[str, int]


class AIHealthAdvice(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=10, max_length=2000)
    concerns: list[str] = Field(max_length=5)
    recommendations: list[str] = Field(min_length=1, max_length=5)


class AIHealthResponse(BaseModel):
    project_id: int
    risk_level: Literal["low", "medium", "high"]
    risk_indicators: list[str]
    metrics: ProjectHealthMetrics
    advice: AIHealthAdvice