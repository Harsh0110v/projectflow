from fastapi import HTTPException

from app.core.project_permissions import ProjectAccess
from app.models.task import Task


def require_task_update_permission(
    access: ProjectAccess,
    task: Task,
) -> None:

    if access.can_manage_project:
        return

    if task.assignee_id == access.user_id:
        return

    raise HTTPException(
        status_code=403,
        detail="You can only update tasks assigned to you",
    )


def require_task_delete_permission(
    access: ProjectAccess,
) -> None:

    if access.can_manage_project:
        return

    raise HTTPException(
        status_code=403,
        detail="Project manager permission required to delete tasks",
    )


def require_task_assignment_permission(
    access: ProjectAccess,
    assignee_id: int | None,
) -> None:

    if access.can_manage_project:
        return

    if assignee_id == access.user_id:
        return

    if assignee_id is None:
        return

    raise HTTPException(
        status_code=403,
        detail="Members cannot assign tasks to other users",
    )