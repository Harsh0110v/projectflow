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
        detail="Kanban column not found",
    )


def prepare_columns(
    db: Session,
    project_id: int,
) -> list[KanbanColumn]:

    project = lock_project(db, project_id)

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
    column_data: KanbanColumnCreate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        for column in columns:

            if (
                column.name.casefold()
                == column_data.name.casefold()
            ):

                raise HTTPException(
                    status_code=409,
                    detail="A column with this name already exists",
                )

        done_column = next(
            (
                column
                for column in columns
                if column.is_completed
            ),
            None,
        )

        if done_column is None:

            raise HTTPException(
                status_code=500,
                detail="Default Done column is missing",
            )

        new_column = KanbanColumn(
            project_id=access.project.id,
            name=column_data.name,
            position=done_column.position,
            is_default=False,
            is_completed=False,
        )

        done_index = columns.index(done_column)

        columns.insert(
            done_index,
            new_column,
        )

        normalize_column_positions(columns)

        db.add(new_column)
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
            detail="Unable to create Kanban column",
        )

    db.refresh(new_column)

    return new_column


@router.patch(
    "/reorder",
    response_model=list[KanbanColumnResponse],
)
def reorder_columns(
    reorder_data: KanbanColumnReorder,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    project_id = access.project.id

    try:

        columns = prepare_columns(
            db,
            project_id,
        )

        column_map = {
            column.id: column
            for column in columns
        }

        if set(reorder_data.column_ids) != set(column_map):

            raise HTTPException(
                status_code=422,
                detail="All project column IDs must be provided exactly once",
            )

        reordered_columns = [
            column_map[column_id]
            for column_id in reorder_data.column_ids
        ]

        original_default_ids = [
            column.id
            for column in columns
            if column.is_default
        ]

        reordered_default_ids = [
            column.id
            for column in reordered_columns
            if column.is_default
        ]

        if original_default_ids != reordered_default_ids:

            raise HTTPException(
                status_code=422,
                detail="The order of default columns cannot be changed",
            )

        if not reordered_columns[0].is_default:

            raise HTTPException(
                status_code=422,
                detail="To Do must remain the first column",
            )

        if not reordered_columns[-1].is_completed:

            raise HTTPException(
                status_code=422,
                detail="Done must remain the last column",
            )

        normalize_column_positions(
            reordered_columns
        )

        db.commit()

    except HTTPException:

        db.rollback()
        raise

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to reorder Kanban columns",
        )

    return get_project_columns(
        db,
        project_id,
    )


@router.patch(
    "/{column_id}",
    response_model=KanbanColumnResponse,
)
def rename_column(
    column_id: int,
    column_data: KanbanColumnUpdate,
    access: ProjectAccess = Depends(get_project_access),
    db: Session = Depends(get_db),
):

    try:

        columns = prepare_columns(
            db,
            access.project.id,
        )

        target_column = get_column(
            columns,
            column_id,
        )

        if target_column.is_default:

            raise HTTPException(
                status_code=403,
                detail="Default columns cannot be renamed",
            )

        for column in columns:

            if (
                column.id != column_id
                and column.name.casefold()
                == column_data.name.casefold()
            ):

                raise HTTPException(
                    status_code=409,
                    detail="A column with this name already exists",
                )

        target_column.name = column_data.name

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
            detail="Unable to rename Kanban column",
        )

    db.refresh(target_column)

    return target_column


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

        target_column = get_column(
            columns,
            column_id,
        )

        if target_column.is_default:

            raise HTTPException(
                status_code=403,
                detail="Default columns cannot be deleted",
            )

        existing_task_id = db.scalar(
            select(Task.id)
            .where(
                Task.column_id == column_id
            )
            .limit(1)
            .with_for_update()
        )

        if existing_task_id is not None:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This column contains tasks. "
                    "Move or delete its tasks first."
                ),
            )

        remaining_columns = [
            column
            for column in columns
            if column.id != column_id
        ]

        db.delete(target_column)

        normalize_column_positions(
            remaining_columns
        )

        db.commit()

    except HTTPException:

        db.rollback()
        raise

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Column cannot be deleted because it has dependent records",
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete Kanban column",
        )

    return {
        "message": "Kanban column deleted successfully"
    }