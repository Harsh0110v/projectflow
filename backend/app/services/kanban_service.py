from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.kanban_column import KanbanColumn
from app.models.project import Project


DEFAULT_COLUMNS = (
    ("To Do", 1, False),
    ("In Progress", 2, False),
    ("Review", 3, False),
    ("Done", 4, True),
)


def create_default_columns(
    db: Session,
    project_id: int,
) -> list[KanbanColumn]:

    columns = []

    for name, position, is_completed in DEFAULT_COLUMNS:

        column = KanbanColumn(
            project_id=project_id,
            name=name,
            position=position,
            is_default=True,
            is_completed=is_completed,
        )

        columns.append(column)

    db.add_all(columns)

    return columns


def get_project_columns(
    db: Session,
    project_id: int,
) -> list[KanbanColumn]:

    columns = db.scalars(
        select(KanbanColumn)
        .where(
            KanbanColumn.project_id == project_id
        )
        .order_by(
            KanbanColumn.position,
            KanbanColumn.id,
        )
    ).all()

    return list(columns)


def lock_project(
    db: Session,
    project_id: int,
) -> Project | None:

    return db.scalar(
        select(Project)
        .where(
            Project.id == project_id
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )


def get_locked_project_columns(
    db: Session,
    project_id: int,
) -> list[KanbanColumn]:

    columns = db.scalars(
        select(KanbanColumn)
        .where(
            KanbanColumn.project_id == project_id
        )
        .order_by(
            KanbanColumn.position,
            KanbanColumn.id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    ).all()

    return list(columns)


def normalize_column_positions(
    columns: list[KanbanColumn],
) -> None:

    for position, column in enumerate(
        columns,
        start=1,
    ):

        column.position = position