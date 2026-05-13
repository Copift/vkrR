"""event moderation history logs

Revision ID: d4e5f6a7b8c9
Revises: b3c4d5e6f7a8
Create Date: 2026-05-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "b3c4d5e6f7a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "event_moderation_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"]),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_event_moderation_logs_id"), "event_moderation_logs", ["id"], unique=False)
    op.create_index(op.f("ix_event_moderation_logs_event_id"), "event_moderation_logs", ["event_id"], unique=False)
    op.create_index(op.f("ix_event_moderation_logs_actor_user_id"), "event_moderation_logs", ["actor_user_id"], unique=False)
    op.create_index(op.f("ix_event_moderation_logs_action"), "event_moderation_logs", ["action"], unique=False)
    op.create_index(op.f("ix_event_moderation_logs_created_at"), "event_moderation_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_event_moderation_logs_created_at"), table_name="event_moderation_logs")
    op.drop_index(op.f("ix_event_moderation_logs_action"), table_name="event_moderation_logs")
    op.drop_index(op.f("ix_event_moderation_logs_actor_user_id"), table_name="event_moderation_logs")
    op.drop_index(op.f("ix_event_moderation_logs_event_id"), table_name="event_moderation_logs")
    op.drop_index(op.f("ix_event_moderation_logs_id"), table_name="event_moderation_logs")
    op.drop_table("event_moderation_logs")
