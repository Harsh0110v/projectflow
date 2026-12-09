from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.database import get_db

from app.core.dependencies import get_current_user

from app.models.user import User

from app.schemas.calendar import CalendarResponse

from app.services.calendar_service import get_calendar


router = APIRouter(
    prefix="/calendar",
    tags=["Calendar"],
)


@router.get(
    "",
    response_model=CalendarResponse,
)
def read_calendar(

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db),

):

    return get_calendar(
        db,
        current_user.id,
    )