"""move venues.sports to typed venue_sports relation

Revision ID: f1a2b3c4d5e6
Revises: e4c91f7b2a10
Create Date: 2026-05-13
"""

from collections import defaultdict
import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "e4c91f7b2a10"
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

SPORT_ALIAS_MAP = {
    "football": "football",
    "soccer": "football",
    "futsal": "football",
    "футбол": "football",
    "мини-футбол": "football",
    "basketball": "basketball",
    "баскетбол": "basketball",
    "volleyball": "volleyball",
    "волейбол": "volleyball",
    "tennis": "tennis",
    "теннис": "tennis",
    "table_tennis": "table_tennis",
    "table tennis": "table_tennis",
    "ping-pong": "table_tennis",
    "настольный теннис": "table_tennis",
    "badminton": "badminton",
    "бадминтон": "badminton",
    "swimming": "swimming",
    "плавание": "swimming",
    "running": "running",
    "бег": "running",
    "cycling": "cycling",
    "велоспорт": "cycling",
    "велосипед": "cycling",
    "yoga": "yoga",
    "йога": "yoga",
    "crossfit": "crossfit",
    "кроссфит": "crossfit",
    "pilates": "pilates",
    "пилатес": "pilates",
    "stretching": "stretching",
    "стретчинг": "stretching",
    "hockey": "hockey",
    "хоккей": "hockey",
    "boxing": "boxing",
    "бокс": "boxing",
    "mma": "mma",
    "мма": "mma",
    "ufc": "mma",
    "dance": "dance",
    "танцы": "dance",
    "dance sport": "dance",
    "chess": "chess",
    "шахматы": "chess",
    "other": "other",
}


def _normalize_sports(raw: str | None) -> list[str]:
    if not raw:
        return []
    normalized: list[str] = []
    seen: set[str] = set()
    for token in re.split(r"[;,]", raw):
        key = token.strip().lower()
        if not key:
            continue
        sport_type = SPORT_ALIAS_MAP.get(key, "other")
        if sport_type in seen:
            continue
        seen.add(sport_type)
        normalized.append(sport_type)
    return normalized


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        sport_type_column = postgresql.ENUM(
            *SPORT_VALUES,
            name="sport_type_enum",
            create_type=False,
        )
    else:
        sport_type_column = sa.String(length=64)

    op.create_table(
        "venue_sports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column("sport_type", sport_type_column, nullable=False),
        sa.ForeignKeyConstraint(["venue_id"], ["venues.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("venue_id", "sport_type", name="uq_venue_sports_pair"),
    )
    op.create_index(op.f("ix_venue_sports_id"), "venue_sports", ["id"], unique=False)
    op.create_index(op.f("ix_venue_sports_venue_id"), "venue_sports", ["venue_id"], unique=False)
    op.create_index(op.f("ix_venue_sports_sport_type"), "venue_sports", ["sport_type"], unique=False)

    if not is_postgres:
        allowed_values = ", ".join(f"'{value}'" for value in SPORT_VALUES)
        op.create_check_constraint(
            "ck_venue_sports_sport_type_enum",
            "venue_sports",
            f"sport_type in ({allowed_values})",
        )

    rows = bind.execute(sa.text("SELECT id, sports FROM venues")).mappings().all()
    for row in rows:
        for sport_type in _normalize_sports(row.get("sports")):
            bind.execute(
                sa.text(
                    "INSERT INTO venue_sports (venue_id, sport_type) VALUES (:venue_id, :sport_type)"
                ),
                {"venue_id": row["id"], "sport_type": sport_type},
            )

    with op.batch_alter_table("venues") as batch_op:
        batch_op.drop_column("sports")


def downgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    with op.batch_alter_table("venues") as batch_op:
        batch_op.add_column(sa.Column("sports", sa.String(), nullable=True))

    rows = bind.execute(
        sa.text(
            "SELECT venue_id, sport_type FROM venue_sports "
            "ORDER BY venue_id ASC, id ASC"
        )
    ).mappings().all()
    by_venue: dict[int, list[str]] = defaultdict(list)
    for row in rows:
        venue_id = row["venue_id"]
        value = row["sport_type"]
        if value not in by_venue[venue_id]:
            by_venue[venue_id].append(value)
    for venue_id, sports in by_venue.items():
        bind.execute(
            sa.text("UPDATE venues SET sports = :sports WHERE id = :venue_id"),
            {"sports": ",".join(sports), "venue_id": venue_id},
        )

    if not is_postgres:
        op.drop_constraint("ck_venue_sports_sport_type_enum", "venue_sports", type_="check")
    op.drop_index(op.f("ix_venue_sports_sport_type"), table_name="venue_sports")
    op.drop_index(op.f("ix_venue_sports_venue_id"), table_name="venue_sports")
    op.drop_index(op.f("ix_venue_sports_id"), table_name="venue_sports")
    op.drop_table("venue_sports")
