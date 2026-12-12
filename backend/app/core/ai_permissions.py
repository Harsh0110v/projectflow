from fastapi import HTTPException, status

from app.core.project_permissions import ProjectAccess


def require_ai_review_permission(
    access: ProjectAccess,
) -> None:

    if not access.can_manage_project:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Only workspace owners, administrators "
                "and project managers can review "
                "AI proposals."
            ),
        )