from sqlalchemy.orm import Session

from app.models.kanban_column import KanbanColumn

from app.services.activity_service import record_activity


def record_column_activity(
    db: Session,
    *,
    column: KanbanColumn,
    workspace_id: int,
    actor_id: int,
    action: str,
    description: str,
):

    return record_activity(
        db,
        workspace_id=workspace_id,
        project_id=column.project_id,
        actor_id=actor_id,
        action=action,
        entity_type="column",
        entity_id=column.id,
        entity_name=column.name,
        description=description,
    )