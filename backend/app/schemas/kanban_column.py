from datetime import datetime

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
)


class KanbanColumnCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class KanbanColumnUpdate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class KanbanColumnReorder(BaseModel):

    column_ids: list[int] = Field(
        min_length=4,
    )

    @field_validator("column_ids")
    @classmethod
    def validate_column_ids(cls, values):

        if any(column_id <= 0 for column_id in values):

            raise ValueError(
                "Column IDs must be positive integers."
            )

        if len(values) != len(set(values)):

            raise ValueError(
                "Duplicate column IDs are not allowed."
            )

        return values


class KanbanColumnResponse(BaseModel):

    id: int

    project_id: int

    name: str

    position: int

    is_default: bool

    is_completed: bool

    created_at: datetime

    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )