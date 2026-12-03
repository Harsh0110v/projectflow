from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.models.workspace_member import WorkspaceRole


class WorkspaceMemberCreate(BaseModel):
    email: EmailStr = Field(max_length=255)

    role: Literal["admin", "member"] = "member"


class WorkspaceMemberUpdate(BaseModel):
    role: Literal["admin", "member"]


class WorkspaceMemberResponse(BaseModel):
    id: int
    workspace_id: int
    user_id: int
    full_name: str
    email: EmailStr
    role: WorkspaceRole
    joined_at: datetime