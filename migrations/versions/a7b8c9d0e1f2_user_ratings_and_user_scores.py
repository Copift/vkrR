"""user ratings and user score columns

Revision ID: a7b8c9d0e1f2
Revises: f1a2b3c4d5e6
Create Date: 2026-05-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("rating_avg", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "users",
        sa.Column("rating_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.alter_column("users", "rating_avg", server_default=None)
    op.alter_column("users", "rating_count", server_default=None)

    op.create_table(
        "user_ratings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rater_user_id", sa.Integer(), nullable=False),
        sa.Column("target_user_id", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["rater_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["target_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rater_user_id", "target_user_id", name="uq_user_ratings_pair"),
    )
    op.create_index(op.f("ix_user_ratings_id"), "user_ratings", ["id"], unique=False)
    op.create_index(op.f("ix_user_ratings_rater_user_id"), "user_ratings", ["rater_user_id"], unique=False)
    op.create_index(op.f("ix_user_ratings_target_user_id"), "user_ratings", ["target_user_id"], unique=False)
    op.create_check_constraint("ck_user_ratings_score_range", "user_ratings", "score between 1 and 5")
    op.create_check_constraint(
        "ck_user_ratings_not_self",
        "user_ratings",
        "rater_user_id <> target_user_id",
    )


def downgrade() -> None:
    op.drop_constraint("ck_user_ratings_not_self", "user_ratings", type_="check")
    op.drop_constraint("ck_user_ratings_score_range", "user_ratings", type_="check")
    op.drop_index(op.f("ix_user_ratings_target_user_id"), table_name="user_ratings")
    op.drop_index(op.f("ix_user_ratings_rater_user_id"), table_name="user_ratings")
    op.drop_index(op.f("ix_user_ratings_id"), table_name="user_ratings")
    op.drop_table("user_ratings")
    op.drop_column("users", "rating_count")
    op.drop_column("users", "rating_avg")
