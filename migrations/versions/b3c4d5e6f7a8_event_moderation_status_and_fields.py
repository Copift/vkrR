"""event moderation fields and extended status enum

Revision ID: b3c4d5e6f7a8
Revises: a7b8c9d0e1f2
Create Date: 2026-05-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b3c4d5e6f7a8"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("events", sa.Column("moderation_reason", sa.Text(), nullable=True))
    op.add_column("events", sa.Column("moderation_due_at", sa.DateTime(), nullable=True))
    op.add_column("events", sa.Column("moderated_at", sa.DateTime(), nullable=True))
    op.create_index(op.f("ix_events_moderation_due_at"), "events", ["moderation_due_at"], unique=False)
    op.create_index(op.f("ix_events_moderated_at"), "events", ["moderated_at"], unique=False)

    op.drop_constraint("ck_events_status_enum", "events", type_="check")
    op.create_check_constraint(
        "ck_events_status_enum",
        "events",
        "status in ('draft', 'pending_moderation', 'published', 'rejected_moderation', 'cancelled')",
    )

    op.execute(
        """
        UPDATE events
        SET status = 'pending_moderation',
            moderation_due_at = CURRENT_TIMESTAMP
        WHERE status = 'draft'
        """
    )


def downgrade() -> None:
    op.drop_constraint("ck_events_status_enum", "events", type_="check")
    op.create_check_constraint(
        "ck_events_status_enum",
        "events",
        "status in ('draft', 'published', 'cancelled')",
    )

    op.execute(
        """
        UPDATE events
        SET status = 'draft'
        WHERE status in ('pending_moderation', 'rejected_moderation')
        """
    )

    op.drop_index(op.f("ix_events_moderated_at"), table_name="events")
    op.drop_index(op.f("ix_events_moderation_due_at"), table_name="events")
    op.drop_column("events", "moderated_at")
    op.drop_column("events", "moderation_due_at")
    op.drop_column("events", "moderation_reason")
