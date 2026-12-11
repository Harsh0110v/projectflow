from datetime import datetime

from pydantic import BaseModel


class ActivityResponse(BaseModel):

    id: int

    workspace_id: int
    workspace_name: str

    project_id: int | None
    project_name: str | None

    actor_id: int | None
    actor_name: str

    action: str

    entity_type: str
    entity_id: int
    entity_name: str

    description: str

    created_at: datetime


class RecentActivityResponse(BaseModel):

    activities: list[ActivityResponse]