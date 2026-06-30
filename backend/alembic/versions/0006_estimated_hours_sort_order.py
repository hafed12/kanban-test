"""add estimated_hours to tasks and sort_order to lists

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-30

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("estimated_hours", sa.Float(), nullable=True))
    op.add_column(
        "lists",
        sa.Column("sort_order", sa.String(20), nullable=False, server_default="creation"),
    )


def downgrade() -> None:
    op.drop_column("lists", "sort_order")
    op.drop_column("tasks", "estimated_hours")
