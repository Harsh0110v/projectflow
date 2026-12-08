from datetime import date, datetime

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
)

from app.models.task import TaskPriority


class TaskCreate(BaseModel):

    title: str = Field(
        min_length=2,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=10000,
    )

    column_id: int = Field(gt=0)

    assignee_id: int | None = Field(
        default=None,
        gt=0,
    )

    priority: TaskPriority = TaskPriority.MEDIUM

    deadline: date | None = None

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class TaskUpdate(BaseModel):

    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=10000,
    )

    column_id: int | None = Field(
        default=None,
        gt=0,
    )

    assignee_id: int | None = Field(
        default=None,
        gt=0,
    )

    priority: TaskPriority | None = None

    deadline: date | None = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value):

        if value is None:

            raise ValueError(
                "Task title cannot be null."
            )

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator(
        "column_id",
        "priority",
        mode="before",
    )
    @classmethod
    def validate_required_fields(cls, value):

        if value is None:

            raise ValueError(
                "This field cannot be null."
            )

        return value


class TaskResponse(BaseModel):

    id: int

    project_id: int

    column_id: int

    title: str

    description: str | None

    assignee_id: int | None

    created_by: int

    priority: TaskPriority

    deadline: date | None

    created_at: datetime

    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class TaskAssigneeResponse(BaseModel):

    id: int

    full_name: str

    email: str