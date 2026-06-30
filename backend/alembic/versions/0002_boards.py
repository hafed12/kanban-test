"""add boards entity and new task fields

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-30

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create boards table
    op.create_table(
        "boards",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("project_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # Add board_id to lists (nullable first for data migration)
    op.add_column("lists", sa.Column("board_id", postgresql.UUID(as_uuid=True), nullable=True))

    # Create a default board for each distinct list owner and point lists at it
    op.execute(
        """
        INSERT INTO boards (id, name, description, project_number, owner_id, created_at)
        SELECT DISTINCT
            gen_random_uuid(),
            'My Board',
            '',
            1,
            owner_id,
            NOW()
        FROM lists
        """
    )
    op.execute(
        """
        UPDATE lists l
        SET board_id = b.id
        FROM boards b
        WHERE l.owner_id = b.owner_id
        """
    )

    # Make board_id NOT NULL and add FK
    op.alter_column("lists", "board_id", nullable=False)
    op.create_foreign_key(
        "lists_board_id_fkey", "lists", "boards", ["board_id"], ["id"], ondelete="CASCADE"
    )

    # Drop old owner_id FK and column from lists
    op.drop_constraint("lists_owner_id_fkey", "lists", type_="foreignkey")
    op.drop_column("lists", "owner_id")

    # Add new task fields
    op.add_column("tasks", sa.Column("story_points", sa.Integer(), nullable=True))
    op.add_column(
        "tasks",
        sa.Column("priority", sa.Integer(), nullable=False, server_default="3"),
    )
    op.add_column(
        "tasks",
        sa.Column("importance", sa.Integer(), nullable=False, server_default="3"),
    )
    op.add_column(
        "tasks",
        sa.Column("submission_date", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tasks", "submission_date")
    op.drop_column("tasks", "importance")
    op.drop_column("tasks", "priority")
    op.drop_column("tasks", "story_points")

    op.add_column("lists", sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(
        """
        UPDATE lists l
        SET owner_id = b.owner_id
        FROM boards b
        WHERE l.board_id = b.id
        """
    )
    op.alter_column("lists", "owner_id", nullable=False)
    op.create_foreign_key(
        "lists_owner_id_fkey", "lists", "user", ["owner_id"], ["id"], ondelete="CASCADE"
    )
    op.drop_constraint("lists_board_id_fkey", "lists", type_="foreignkey")
    op.drop_column("lists", "board_id")

    op.drop_table("boards")
