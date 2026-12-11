from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.kanban_column import KanbanColumn
from app.models.task import Task

from app.core.project_permissions import (
    ProjectAccess,
    get_project_access,
)

from app.schemas.kanban_column import (
    KanbanColumnCreate,
    KanbanColumnUpdate,
    KanbanColumnReorder,
    KanbanColumnResponse,
)

from app.services.kanban_service import (
    get_project_columns,
    lock_project,
    get_locked_project_columns,
    normalize_column_positions,
)

from app.services.column_activity_service import (
    record_column_activity,
)


router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/columns",
    tags=["Kanban Columns"],
)


def get_column(
    columns: list[KanbanColumn],
    column_id: int,
) -> KanbanColumn:

    for column in columns:

        if column.id == column_id:

            return column

    raise HTTPException(
        status_code=404,
        detail="Column not found",
    )


def prepare_columns(
    db: Session,
    project_id: int,
):

    project = lock_project(
        db,
        project_id,
    )

    if project is None:

        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    return get_locked_project_columns(
        db,
        project_id,
    )


@router.get(
    "",
    response_model=list[KanbanColumnResponse],
)
def list_columns(
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    return get_project_columns(
        db,
        access.project.id,
    )


@router.post(
    "",
    response_model=KanbanColumnResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_column(
    data: KanbanColumnCreate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        if any(
            column.name.casefold() == data.name.casefold()
            for column in columns
        ):

            raise HTTPException(
                status_code=409,
                detail="A column with this name already exists",
            )

        column = KanbanColumn(
            project_id=access.project.id,
            name=data.name,
            position=len(columns),
            is_default=False,
            is_completed=False,
        )

        completed_index = next(
            (
                index
                for index, existing_column in enumerate(columns)
                if existing_column.is_completed
            ),
            len(columns),
        )

        columns.insert(
            completed_index,
            column,
        )

        normalize_column_positions(columns)

        db.add(column)

        db.flush()

        record_column_activity(
            db,
            column=column,
            workspace_id=access.project.workspace_id,
            actor_id=access.user_id,
            action="column_created",
            description=f'Created column "{column.name}".',
        )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="A column with this name already exists",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to create column",
        )

    db.refresh(column)

    return column


@router.patch(
    "/reorder",
    response_model=list[KanbanColumnResponse],
)
def reorder_columns(
    data: KanbanColumnReorder,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        existing_ids = [
            column.id
            for column in columns
        ]

        if (
            len(data.column_ids) != len(existing_ids)
            or set(data.column_ids) != set(existing_ids)
        ):

            raise HTTPException(
                status_code=422,
                detail="All project column IDs must be provided",
            )

        column_lookup = {
            column.id: column
            for column in columns
        }

        ordered_columns = [
            column_lookup[column_id]
            for column_id in data.column_ids
        ]

        default_ids = [
            column.id
            for column in columns
            if column.is_default
        ]

        reordered_default_ids = [
            column.id
            for column in ordered_columns
            if column.is_default
        ]

        if default_ids != reordered_default_ids:

            raise HTTPException(
                status_code=422,
                detail="Default column order cannot be changed",
            )

        if (
            ordered_columns[0].id != default_ids[0]
            or not ordered_columns[-1].is_completed
        ):

            raise HTTPException(
                status_code=422,
                detail="To Do must remain first and Done must remain last",
            )

        if existing_ids != data.column_ids:

            normalize_column_positions(
                ordered_columns,
            )

            for position, column in enumerate(
                ordered_columns,
                start=1,
            ):

                if (
                    not column.is_default
                    and existing_ids[position - 1] != column.id
                ):

                    record_column_activity(
                        db,
                        column=column,
                        workspace_id=access.project.workspace_id,
                        actor_id=access.user_id,
                        action="column_reordered",
                        description=(
                            f'Moved column "{column.name}" '
                            f'to position {position}.'
                        ),
                    )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to reorder columns",
        )

    return get_project_columns(
        db,
        access.project.id,
    )


@router.patch(
    "/{column_id}",
    response_model=KanbanColumnResponse,
)
def rename_column(
    column_id: int,
    data: KanbanColumnUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        column = get_column(
            columns,
            column_id,
        )

        if column.is_default:

            raise HTTPException(
                status_code=403,
                detail="Default columns cannot be renamed",
            )

        if any(
            existing_column.id != column.id
            and existing_column.name.casefold()
            == data.name.casefold()
            for existing_column in columns
        ):

            raise HTTPException(
                status_code=409,
                detail="A column with this name already exists",
            )

        old_name = column.name

        if old_name != data.name:

            column.name = data.name

            record_column_activity(
                db,
                column=column,
                workspace_id=access.project.workspace_id,
                actor_id=access.user_id,
                action="column_renamed",
                description=(
                    f'Renamed column "{old_name}" '
                    f'to "{column.name}".'
                ),
            )

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="A column with this name already exists",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to rename column",
        )

    db.refresh(column)

    return column


@router.delete("/{column_id}")
def delete_column(
    column_id: int,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        column = get_column(
            columns,
            column_id,
        )

        if column.is_default:

            raise HTTPException(
                status_code=403,
                detail="Default columns cannot be deleted",
            )

        existing_task = db.scalar(
            select(Task.id)
            .where(Task.column_id == column_id)
            .limit(1)
            .with_for_update()
        )

        if existing_task is not None:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This column contains tasks. "
                    "Move or delete its tasks first."
                ),
            )

        record_column_activity(
            db,
            column=column,
            workspace_id=access.project.workspace_id,
            actor_id=access.user_id,
            action="column_deleted",
            description=f'Deleted column "{column.name}".',
        )

        columns.remove(column)

        db.delete(column)

        normalize_column_positions(columns)

        db.commit()

    except HTTPException:

        db.rollback()

        raise

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Column contains dependent records",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete column",
        )

    return {
        "message": "Column deleted successfully",
    }
