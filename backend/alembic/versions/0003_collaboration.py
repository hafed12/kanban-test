"""add board membership and task user assignments

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-30

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Board membership table
    op.create_table(
        "board_members",
        sa.Column("board_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["board_id"], ["boards.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("board_id", "user_id"),
    )

    # Task user assignment columns
    op.add_column("tasks", sa.Column("assigned_to_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("tasks", sa.Column("review_by_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("tasks", sa.Column("owned_by_id", postgresql.UUID(as_uuid=True), nullable=True))

    op.create_foreign_key(
        "tasks_assigned_to_fkey", "tasks", "user", ["assigned_to_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "tasks_review_by_fkey", "tasks", "user", ["review_by_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "tasks_owned_by_fkey", "tasks", "user", ["owned_by_id"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint("tasks_owned_by_fkey", "tasks", type_="foreignkey")
    op.drop_constraint("tasks_review_by_fkey", "tasks", type_="foreignkey")
    op.drop_constraint("tasks_assigned_to_fkey", "tasks", type_="foreignkey")
    op.drop_column("tasks", "owned_by_id")
    op.drop_column("tasks", "review_by_id")
    op.drop_column("tasks", "assigned_to_id")
    op.drop_table("board_members")
