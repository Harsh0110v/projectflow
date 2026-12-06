from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator,
)


class ProjectCreate(BaseModel):

    name: str = Field(min_length=2, max_length=150)

    description: str | None = Field(
        default=None, max_length=5000
    )

    start_date: date | None = None

    deadline: date | None = None

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_dates(self):

        if self.start_date and self.deadline:
            if self.deadline < self.start_date:
                raise ValueError(
                    "Deadline cannot be earlier than start date."
                )

        return self


class ProjectUpdate(BaseModel):

    name: str | None = Field(
        default=None, min_length=2, max_length=150
    )

    description: str | None = Field(
        default=None, max_length=5000
    )

    start_date: date | None = None

    deadline: date | None = None

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):

        if value is None:
            raise ValueError("Project name cannot be null.")

        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_dates(self):

        if self.start_date and self.deadline:
            if self.deadline < self.start_date:
                raise ValueError(
                    "Deadline cannot be earlier than start date."
                )

        return self


class ProjectResponse(BaseModel):

    id: int
    workspace_id: int
    name: str
    description: str | None
    created_by: int
    start_date: date | None
    deadline: date | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectWithRole(ProjectResponse):

    role: Literal["owner", "admin", "manager", "member"]