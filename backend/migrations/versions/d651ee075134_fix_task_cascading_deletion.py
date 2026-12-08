"""fix task cascading deletion

Revision ID: d651ee075134
Revises: ea4acab53c11
Create Date: 2026-12-06 17:08:18.590350

"""

from typing import Sequence, Union

from alembic import op


revision: str = "d651ee075134"

down_revision: Union[str, Sequence[str], None] = "ea4acab53c11"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.drop_constraint(
        "tasks_ibfk_2",
        "tasks",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_tasks_column_id",
        "tasks",
        "kanban_columns",
        ["column_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:

    op.drop_constraint(
        "fk_tasks_column_id",
        "tasks",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "tasks_ibfk_2",
        "tasks",
        "kanban_columns",
        ["column_id"],
        ["id"],
    )