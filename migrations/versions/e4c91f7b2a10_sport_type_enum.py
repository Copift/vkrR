"""convert events.sport_type to enum

Revision ID: e4c91f7b2a10
Revises: c2b7a8e9d123
Create Date: 2026-05-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "e4c91f7b2a10"
down_revision: Union[str, Sequence[str], None] = "c2b7a8e9d123"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


SPORT_VALUES = [
    "football",
    "basketball",
    "volleyball",
    "tennis",
    "table_tennis",
    "badminton",
    "swimming",
    "running",
    "cycling",
    "yoga",
    "crossfit",
    "pilates",
    "stretching",
    "hockey",
    "boxing",
    "mma",
    "dance",
    "chess",
    "other",
]


def _normalize_values() -> None:
    op.execute(
        """
        UPDATE events
        SET sport_type = CASE
            WHEN sport_type IS NULL THEN 'other'
            WHEN lower(trim(sport_type)) IN ('football', 'soccer', 'futsal', 'футбол', 'мини-футбол') THEN 'football'
            WHEN lower(trim(sport_type)) IN ('basketball', 'баскетбол') THEN 'basketball'
            WHEN lower(trim(sport_type)) IN ('volleyball', 'волейбол') THEN 'volleyball'
            WHEN lower(trim(sport_type)) IN ('tennis', 'теннис') THEN 'tennis'
            WHEN lower(trim(sport_type)) IN ('table_tennis', 'table tennis', 'ping-pong', 'настольный теннис') THEN 'table_tennis'
            WHEN lower(trim(sport_type)) IN ('badminton', 'бадминтон') THEN 'badminton'
            WHEN lower(trim(sport_type)) IN ('swimming', 'плавание') THEN 'swimming'
            WHEN lower(trim(sport_type)) IN ('running', 'бег') THEN 'running'
            WHEN lower(trim(sport_type)) IN ('cycling', 'велоспорт', 'велосипед') THEN 'cycling'
            WHEN lower(trim(sport_type)) IN ('yoga', 'йога') THEN 'yoga'
            WHEN lower(trim(sport_type)) IN ('crossfit', 'кроссфит') THEN 'crossfit'
            WHEN lower(trim(sport_type)) IN ('pilates', 'пилатес') THEN 'pilates'
            WHEN lower(trim(sport_type)) IN ('stretching', 'стретчинг') THEN 'stretching'
            WHEN lower(trim(sport_type)) IN ('hockey', 'хоккей') THEN 'hockey'
            WHEN lower(trim(sport_type)) IN ('boxing', 'бокс') THEN 'boxing'
            WHEN lower(trim(sport_type)) IN ('mma', 'мма', 'ufc') THEN 'mma'
            WHEN lower(trim(sport_type)) IN ('dance', 'танцы', 'dance sport') THEN 'dance'
            WHEN lower(trim(sport_type)) IN ('chess', 'шахматы') THEN 'chess'
            ELSE 'other'
        END
        """
    )


def upgrade() -> None:
    bind = op.get_bind()
    _normalize_values()

    if bind.dialect.name == "postgresql":
        sport_enum = postgresql.ENUM(*SPORT_VALUES, name="sport_type_enum")
        sport_enum.create(bind, checkfirst=True)
        op.execute(
            "ALTER TABLE events ALTER COLUMN sport_type TYPE sport_type_enum USING sport_type::sport_type_enum"
        )
        return

    allowed_values = ", ".join(f"'{value}'" for value in SPORT_VALUES)
    op.create_check_constraint(
        "ck_events_sport_type_enum",
        "events",
        f"sport_type in ({allowed_values})",
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE events ALTER COLUMN sport_type TYPE VARCHAR USING sport_type::text")
        sport_enum = postgresql.ENUM(*SPORT_VALUES, name="sport_type_enum")
        sport_enum.drop(bind, checkfirst=True)
        return

    op.drop_constraint("ck_events_sport_type_enum", "events", type_="check")
