from sqlalchemy import select, and_, or_
from sqlalchemy.orm import Session

from app.models.activity_event import ActivityEvent
from app.models.workspace import Workspace
from app.models.project import Project
from app.models.user import User
from app.models.workspace_member import WorkspaceMember

from app.schemas.activity import (
    ActivityResponse,
    RecentActivityResponse,
)

from app.services.dashboard_access_service import (
    get_accessible_projects_query,
)


def get_recent_activity(
    db: Session,
    user_id: int,
    limit: int = 20,
) -> RecentActivityResponse:

    accessible_workspaces = (
        select(WorkspaceMember.workspace_id)
        .where(
            WorkspaceMember.user_id == user_id
        )
    )

    accessible_projects = (
        get_accessible_projects_query(user_id)
        .with_only_columns(Project.id)
    )

    statement = (
        select(
            ActivityEvent,
            Workspace.name,
            Project.name,
            User.full_name,
        )
        .join(
            Workspace,
            Workspace.id == ActivityEvent.workspace_id,
        )
        .outerjoin(
            Project,
            and_(
                Project.id == ActivityEvent.project_id,
                Project.workspace_id
                == ActivityEvent.workspace_id,
            ),
        )
        .outerjoin(
            User,
            User.id == ActivityEvent.actor_id,
        )
        .where(
            ActivityEvent.workspace_id.in_(
                accessible_workspaces
            ),
            or_(
                ActivityEvent.project_id.is_(None),
                and_(
                    ActivityEvent.project_id.in_(
                        accessible_projects
                    ),
                    Project.id.is_not(None),
                ),
            ),
        )
        .order_by(
            ActivityEvent.created_at.desc(),
            ActivityEvent.id.desc(),
        )
        .limit(limit)
    )

    rows = db.execute(statement).all()

    activities = []

    for (
        event,
        workspace_name,
        project_name,
        actor_name,
    ) in rows:

        activities.append(
            ActivityResponse(
                id=event.id,
                workspace_id=event.workspace_id,
                workspace_name=workspace_name,
                project_id=event.project_id,
                project_name=project_name,
                actor_id=event.actor_id,
                actor_name=actor_name or "Unknown user",
                action=event.action,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                entity_name=event.entity_name,
                description=event.description,
                created_at=event.created_at,
            )
        )

    return RecentActivityResponse(
        activities=activities,
    )