from sqlalchemy.orm import Session

from app.models.activity_event import ActivityEvent


def record_activity(

    db: Session,

    *,

    workspace_id: int,

    actor_id: int | None,

    action: str,

    entity_type: str,

    entity_id: int,

    entity_name: str,

    description: str,

    project_id: int | None = None,

) -> ActivityEvent:

    activity = ActivityEvent(

        workspace_id=workspace_id,

        project_id=project_id,

        actor_id=actor_id,

        action=action,

        entity_type=entity_type,

        entity_id=entity_id,

        entity_name=entity_name,

        description=description,

    )

    db.add(activity)

    return activity