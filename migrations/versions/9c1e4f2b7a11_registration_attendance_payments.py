"""registration attendance and payments

Revision ID: 9c1e4f2b7a11
Revises: 2a4d6f9b1c2d
Create Date: 2026-05-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c1e4f2b7a11"
down_revision: Union[str, Sequence[str], None] = "2a4d6f9b1c2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("event_registrations", sa.Column("attended_at", sa.DateTime(), nullable=True))
    op.add_column(
        "event_registrations",
        sa.Column("payment_status", sa.String(), nullable=False, server_default="unpaid"),
    )
    op.add_column("event_registrations", sa.Column("paid_amount", sa.Integer(), nullable=True))
    op.add_column("event_registrations", sa.Column("paid_at", sa.DateTime(), nullable=True))
    op.add_column("event_registrations", sa.Column("payment_note", sa.Text(), nullable=True))

    op.create_index(
        op.f("ix_event_registrations_attended_at"),
        "event_registrations",
        ["attended_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_event_registrations_payment_status"),
        "event_registrations",
        ["payment_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_event_registrations_paid_at"),
        "event_registrations",
        ["paid_at"],
        unique=False,
    )

    op.execute(
        "UPDATE event_registrations "
        "SET attended_at = created_at "
        "WHERE status = 'attended' AND attended_at IS NULL"
    )
    op.execute(
        "UPDATE event_registrations "
        "SET payment_status = 'unpaid' "
        "WHERE payment_status IS NULL"
    )
    op.alter_column("event_registrations", "payment_status", server_default=None)


def downgrade() -> None:
    op.drop_index(op.f("ix_event_registrations_paid_at"), table_name="event_registrations")
    op.drop_index(op.f("ix_event_registrations_payment_status"), table_name="event_registrations")
    op.drop_index(op.f("ix_event_registrations_attended_at"), table_name="event_registrations")

    op.drop_column("event_registrations", "payment_note")
    op.drop_column("event_registrations", "paid_at")
    op.drop_column("event_registrations", "paid_amount")
    op.drop_column("event_registrations", "payment_status")
    op.drop_column("event_registrations", "attended_at")
