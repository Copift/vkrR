from typing import Optional, Tuple
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.modules.events.enums import SportType
from app.modules.venues import models, schemas

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20


def _normalize_pagination(skip: int, limit: int) -> tuple[int, int]:
    safe_skip = max(0, skip)
    if limit <= 0:
        return safe_skip, DEFAULT_PAGE_SIZE
    return safe_skip, min(limit, MAX_PAGE_SIZE)


def _build_sport_rows(
    sports: Optional[list[SportType]],
) -> list[models.VenueSport]:
    if not sports:
        return []
    rows: list[models.VenueSport] = []
    seen: set[SportType] = set()
    for sport in sports:
        if sport in seen:
            continue
        seen.add(sport)
        rows.append(models.VenueSport(sport_type=sport))
    return rows


def create_venue(db: Session, venue_in: schemas.VenueCreate) -> models.Venue:
    data = venue_in.model_dump(exclude={"sports"})
    venue = models.Venue(
        **data,
        city=settings.PROJECT_CITY,
    )
    venue.sports_items = _build_sport_rows(venue_in.sports)
    db.add(venue)
    db.commit()
    db.refresh(venue)
    return venue


def count_foreign_city_venues(db: Session) -> int:
    return int(
        db.query(models.Venue)
        .filter(models.Venue.city != settings.PROJECT_CITY)
        .count()
    )


def get_venue(db: Session, venue_id: int) -> Optional[models.Venue]:
    return (
        db.query(models.Venue)
        .options(selectinload(models.Venue.sports_items))
        .filter(
            models.Venue.id == venue_id,
            models.Venue.city == settings.PROJECT_CITY,
        )
        .first()
    )


def list_venues(
    db: Session,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.Venue], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(models.Venue)
        .options(selectinload(models.Venue.sports_items))
        .filter(
            models.Venue.is_active == True,
            models.Venue.city == settings.PROJECT_CITY,
        )
    )
    if q:
        query = query.filter(
            (models.Venue.name.ilike(f"%{q}%"))
            | (models.Venue.address.ilike(f"%{q}%"))
        )
    total = query.count()
    items = query.order_by(models.Venue.name.asc()).offset(safe_skip).limit(safe_limit).all()
    return items, total


def update_venue(
    db: Session, venue: models.Venue, venue_in: schemas.VenueUpdate
) -> models.Venue:
    data = venue_in.model_dump(exclude_unset=True)
    if "sports" in data:
        sports = venue_in.sports if venue_in.sports is not None else []
        venue.sports_items = _build_sport_rows(sports)
        data.pop("sports", None)
    for field, value in data.items():
        setattr(venue, field, value)
    db.add(venue)
    db.commit()
    db.refresh(venue)
    return venue


def delete_venue(db: Session, venue: models.Venue) -> None:
    db.delete(venue)
    db.commit()
