from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models.task import TaskPriority

from app.models.ai_task_proposal import AIProposalStatus


class AIPlanRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    project_description: str = Field(
        min_length=20,
        max_length=5000,
    )

    task_count: int = Field(
        default=8,
        ge=3,
        le=15,
    )


class AIGeneratedTask(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    title: str = Field(
        min_length=2,
        max_length=200,
    )

    description: str = Field(
        min_length=10,
        max_length=2000,
    )

    phase: str = Field(
        min_length=2,
        max_length=100,
    )

    suggested_order: int = Field(
        ge=1,
        le=15,
    )

    priority: TaskPriority

    priority_reason: str = Field(
        min_length=5,
        max_length=500,
    )


class AIProjectPlan(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    project_summary: str = Field(
        min_length=10,
        max_length=2000,
    )

    recommended_first_step: str = Field(
        min_length=5,
        max_length=1000,
    )

    tasks: list[AIGeneratedTask] = Field(
        min_length=3,
        max_length=15,
    )

    @field_validator("tasks")
    @classmethod
    def validate_unique_tasks(
        cls,
        tasks: list[AIGeneratedTask],
    ) -> list[AIGeneratedTask]:

        titles = [
            task.title.casefold()
            for task in tasks
        ]

        if len(titles) != len(set(titles)):

            raise ValueError(
                "Generated task titles must be unique."
            )

        return tasks

    @model_validator(mode="after")
    def validate_task_order(self):

        orders = [
            task.suggested_order
            for task in self.tasks
        ]

        expected_orders = list(
            range(1, len(self.tasks) + 1)
        )

        if sorted(orders) != expected_orders:

            raise ValueError(
                "Suggested task order must be consecutive "
                "and unique, starting from 1."
            )

        self.tasks.sort(
            key=lambda task: task.suggested_order
        )

        return self


class AIProposalResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int

    project_id: int

    requested_by: int

    project_description: str

    generated_plan: AIProjectPlan

    provider: str

    model_name: str

    status: AIProposalStatus

    approved_plan: dict | None

    reviewed_by: int | None

    reviewed_at: datetime | None

    created_at: datetime

    updated_at: datetime