from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User

from app.core.dependencies import get_current_user

from app.schemas.activity import RecentActivityResponse

from app.services.activity_query_service import (
    get_recent_activity,
)


router = APIRouter(
    prefix="/activity",
    tags=["Activity"],
)


@router.get(
    "",
    response_model=RecentActivityResponse,
)
def read_recent_activity(
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    return get_recent_activity(
        db,
        user_id=current_user.id,
        limit=limit,
    )