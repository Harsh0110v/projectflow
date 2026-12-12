from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.project_permissions import ProjectAccess, get_project_access
from app.models.workspace_member import WorkspaceMember
from app.ai.exceptions import (
    AIConfigurationError, AITimeoutError, AIRateLimitError, AIServiceError,
)
from app.schemas.ai_health import AIHealthResponse
from app.services.project_health_service import get_project_health_metrics
from app.services.ai_health_service import generate_health_advice

router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/ai-health",
    tags=["AI Health Advisor"],
)


@router.post("/analyze", response_model=AIHealthResponse)
def analyze_project_health(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):
    project_id = access.project.id
    project_name = access.project.name
    workspace_id = access.project.workspace_id
    user_id = access.user_id

    metrics = get_project_health_metrics(db, access.project)
    db.rollback()

    try:
        result = generate_health_advice(project_id, project_name, metrics)
    except AIConfigurationError:
        raise HTTPException(503, "AI service is unavailable.")
    except AITimeoutError:
        raise HTTPException(504, "AI request timed out.")
    except AIRateLimitError:
        raise HTTPException(429, "AI usage limit reached. Try again later.")
    except AIServiceError:
        raise HTTPException(502, "Unable to generate project health advice.")

    membership = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
    )

    if membership is None:
        raise HTTPException(404, "Project not found")

    get_project_access(workspace_id, project_id, membership, db)

    return result