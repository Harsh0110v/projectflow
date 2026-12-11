from sqlalchemy.orm import Session

from app.models.workspace import Workspace

from app.services.activity_service import record_activity


def record_workspace_activity(
    db: Session,
    *,
    workspace: Workspace,
    actor_id: int,
    action: str,
    description: str,
):

    return record_activity(
        db,
        workspace_id=workspace.id,
        actor_id=actor_id,
        action=action,
        entity_type="workspace",
        entity_id=workspace.id,
        entity_name=workspace.name,
        description=description,
    )