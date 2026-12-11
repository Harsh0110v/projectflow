from sqlalchemy.orm import Session

from app.models.user import User

from app.services.activity_service import record_activity


def record_membership_activity(
    db: Session,
    *,
    workspace_id: int,
    actor_id: int,
    member: User,
    action: str,
    description: str,
    project_id: int | None = None,
):

    entity_type = (
        "project_member"
        if project_id is not None
        else "workspace_member"
    )

    return record_activity(
        db,
        workspace_id=workspace_id,
        project_id=project_id,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=member.id,
        entity_name=member.full_name,
        description=description,
    )