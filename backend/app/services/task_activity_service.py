from sqlalchemy.orm import Session

from app.models.task import Task

from app.services.activity_service import record_activity


def record_task_activity(
    db: Session,
    *,
    task: Task,
    workspace_id: int,
    actor_id: int,
    action: str,
    description: str,
):

    return record_activity(
        db,
        workspace_id=workspace_id,
        project_id=task.project_id,
        actor_id=actor_id,
        action=action,
        entity_type="task",
        entity_id=task.id,
        entity_name=task.title,
        description=description,
    )