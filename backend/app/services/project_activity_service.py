from sqlalchemy.orm import Session

from app.models.project import Project

from app.services.activity_service import record_activity


def record_project_activity(
    db: Session,
    *,
    project: Project,
    actor_id: int,
    action: str,
    description: str,
):

    return record_activity(
        db,
        workspace_id=project.workspace_id,
        project_id=project.id,
        actor_id=actor_id,
        action=action,
        entity_type="project",
        entity_id=project.id,
        entity_name=project.name,
        description=description,
    )