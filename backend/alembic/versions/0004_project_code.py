"""replace project_number with project_code on boards

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-30

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("boards", "project_number")
    op.add_column("boards", sa.Column("project_code", sa.String(50), nullable=True))


def downgrade() -> None:
    op.drop_column("boards", "project_code")
    op.add_column(
        "boards",
        sa.Column("project_number", sa.Integer(), nullable=False, server_default="1"),
    )
