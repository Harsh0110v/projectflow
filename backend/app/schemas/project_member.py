from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.models.project_member import ProjectRole


class ProjectMemberCreate(BaseModel):

    email: EmailStr = Field(max_length=255)

    role: Literal["manager", "member"] = "member"


class ProjectMemberUpdate(BaseModel):

    role: Literal["manager", "member"]


class ProjectMemberResponse(BaseModel):

    id: int

    project_id: int

    user_id: int

    full_name: str

    email: EmailStr

    role: ProjectRole

    joined_at: datetime