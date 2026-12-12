from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.ai_planner import (
    AIGeneratedTask,
    AIProposalResponse,
)

from app.schemas.task import TaskResponse


class AIProposalApproval(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    tasks: list[AIGeneratedTask] = Field(
        min_length=1,
        max_length=15,
    )

    @field_validator("tasks")
    @classmethod
    def validate_unique_titles(
        cls,
        tasks: list[AIGeneratedTask],
    ) -> list[AIGeneratedTask]:

        titles = [
            task.title.strip().casefold()
            for task in tasks
        ]

        if len(titles) != len(set(titles)):

            raise ValueError(
                "Approved task titles must be unique."
            )

        return tasks

    @model_validator(mode="after")
    def validate_task_order(self):

        orders = sorted(
            task.suggested_order
            for task in self.tasks
        )

        expected_orders = list(
            range(1, len(self.tasks) + 1)
        )

        if orders != expected_orders:

            raise ValueError(
                "Task order must be consecutive "
                "and start from 1."
            )

        self.tasks.sort(
            key=lambda task: task.suggested_order
        )

        return self


class AIProposalApprovalResponse(BaseModel):

    proposal: AIProposalResponse

    created_tasks: list[TaskResponse]

    created_task_count: int