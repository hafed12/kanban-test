"""add task numbers, board task counter, and member roles

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-30

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Role column on board_members (default 'member' for existing rows)
    op.add_column(
        "board_members",
        sa.Column("role", sa.String(20), nullable=False, server_default="member"),
    )

    # Task counter on boards (starts at 0)
    op.add_column(
        "boards",
        sa.Column("task_counter", sa.Integer(), nullable=False, server_default="0"),
    )

    # Task number on tasks (nullable — existing tasks have no number)
    op.add_column("tasks", sa.Column("task_number", sa.String(30), nullable=True))


def downgrade() -> None:
    op.drop_column("tasks", "task_number")
    op.drop_column("boards", "task_counter")
    op.drop_column("board_members", "role")
