"""create kanban columns table

Revision ID: 40498951cf16
Revises: 256652e8637f
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "40498951cf16"

down_revision: Union[str, Sequence[str], None] = (
    "256652e8637f"
)

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table(
        "kanban_columns",

        sa.Column(
            "id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
        ),

        sa.Column(
            "project_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=100),
            nullable=False,
        ),

        sa.Column(
            "position",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "is_default",
            sa.Boolean(),
            nullable=False,
        ),

        sa.Column(
            "is_completed",
            sa.Boolean(),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "project_id",
            "name",
            name="uq_project_column_name",
        ),
    )

    op.create_index(
        op.f("ix_kanban_columns_project_id"),
        "kanban_columns",
        ["project_id"],
        unique=False,
    )

    # Add default columns to existing projects.

    default_columns = [
        ("To Do", 1, False),
        ("In Progress", 2, False),
        ("Review", 3, False),
        ("Done", 4, True),
    ]

    connection = op.get_bind()

    for name, position, is_completed in default_columns:

        connection.execute(
            sa.text(
                """
                INSERT INTO kanban_columns (
                    project_id,
                    name,
                    position,
                    is_default,
                    is_completed
                )
                SELECT
                    id,
                    :name,
                    :position,
                    :is_default,
                    :is_completed
                FROM projects
                """
            ),
            {
                "name": name,
                "position": position,
                "is_default": True,
                "is_completed": is_completed,
            },
        )


def downgrade() -> None:

    op.drop_index(
        op.f("ix_kanban_columns_project_id"),
        table_name="kanban_columns",
    )

    op.drop_table("kanban_columns")