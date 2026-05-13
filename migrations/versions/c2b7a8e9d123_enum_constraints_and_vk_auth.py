"""enum constraints and vk auth fields

Revision ID: c2b7a8e9d123
Revises: 9c1e4f2b7a11
Create Date: 2026-05-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2b7a8e9d123"
down_revision: Union[str, Sequence[str], None] = "9c1e4f2b7a11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("auth_provider", sa.String(), nullable=False, server_default="local"),
    )
    op.add_column("users", sa.Column("external_auth_id", sa.String(), nullable=True))
    op.create_index(op.f("ix_users_auth_provider"), "users", ["auth_provider"], unique=False)
    op.create_index(op.f("ix_users_external_auth_id"), "users", ["external_auth_id"], unique=False)
    op.create_unique_constraint(
        "uq_users_auth_provider_external_auth_id",
        "users",
        ["auth_provider", "external_auth_id"],
    )
    op.alter_column("users", "auth_provider", server_default=None)

    op.create_check_constraint(
        "ck_events_status_enum",
        "events",
        "status in ('draft', 'published', 'cancelled')",
    )
    op.create_check_constraint(
        "ck_event_registrations_status_enum",
        "event_registrations",
        "status in ('active', 'waitlist', 'attended', 'cancelled')",
    )
    op.create_check_constraint(
        "ck_event_registrations_payment_status_enum",
        "event_registrations",
        "payment_status in ('unpaid', 'paid')",
    )
    op.create_check_constraint(
        "ck_users_role_enum",
        "users",
        "role in ('user', 'manager', 'admin')",
    )
    op.create_check_constraint(
        "ck_users_auth_provider_enum",
        "users",
        "auth_provider in ('local', 'vkid')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_users_auth_provider_enum", "users", type_="check")
    op.drop_constraint("ck_users_role_enum", "users", type_="check")
    op.drop_constraint("ck_event_registrations_payment_status_enum", "event_registrations", type_="check")
    op.drop_constraint("ck_event_registrations_status_enum", "event_registrations", type_="check")
    op.drop_constraint("ck_events_status_enum", "events", type_="check")

    op.drop_constraint("uq_users_auth_provider_external_auth_id", "users", type_="unique")
    op.drop_index(op.f("ix_users_external_auth_id"), table_name="users")
    op.drop_index(op.f("ix_users_auth_provider"), table_name="users")
    op.drop_column("users", "external_auth_id")
    op.drop_column("users", "auth_provider")
