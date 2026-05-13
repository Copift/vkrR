from sqlalchemy import inspect

from app.db.session import engine


REQUIRED_COLUMNS: dict[str, set[str]] = {
    "users": {"auth_provider", "external_auth_id", "avatar_url", "rating_avg", "rating_count"},
    "event_registrations": {"attended_at", "payment_status", "paid_amount", "paid_at", "payment_note"},
    "events": {"moderation_reason", "moderation_due_at", "moderated_at"},
}
REQUIRED_TABLES: set[str] = {"venue_sports", "user_ratings", "event_moderation_logs"}


def validate_required_schema() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    missing_tables = sorted(REQUIRED_TABLES - existing_tables)
    if missing_tables:
        joined = ", ".join(missing_tables)
        raise RuntimeError(
            "Database schema is outdated. Run migrations: `alembic upgrade head`. "
            f"Missing tables: {joined}"
        )

    missing: list[str] = []
    for table_name, columns in REQUIRED_COLUMNS.items():
        existing = {item["name"] for item in inspector.get_columns(table_name)}
        for column_name in sorted(columns):
            if column_name not in existing:
                missing.append(f"{table_name}.{column_name}")
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(
            "Database schema is outdated. Run migrations: `alembic upgrade head`. "
            f"Missing columns: {joined}"
        )
