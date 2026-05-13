from typing import Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.modules.events.enums import EventStatus, PaymentStatus, RegistrationStatus, SportType
from app.modules.events import models, registration_models, schemas
from app.modules.venues.models import Venue

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20
PAID_STATUS = PaymentStatus.PAID.value
UNPAID_STATUS = PaymentStatus.UNPAID.value
MOD_ACTION_SUBMITTED = "submitted"
MOD_ACTION_RECHECK_REQUESTED = "recheck_requested"
MOD_ACTION_APPROVED = "approved"
MOD_ACTION_REJECTED = "rejected"
MOD_ACTION_AUTO_APPROVED = "auto_approved"
MOD_ACTION_AUTO_REJECTED = "auto_rejected"


def _normalize_pagination(skip: int, limit: int) -> tuple[int, int]:
    safe_skip = max(0, skip)
    if limit <= 0:
        return safe_skip, DEFAULT_PAGE_SIZE
    return safe_skip, min(limit, MAX_PAGE_SIZE)


def _get_active_project_venue(db: Session, venue_id: int) -> Venue | None:
    return (
        db.query(Venue)
        .filter(
            Venue.id == venue_id,
            Venue.is_active == True,
            Venue.city == settings.PROJECT_CITY,
        )
        .first()
    )


def _next_moderation_due_at() -> datetime:
    delay = max(0, int(settings.MODERATION_DELAY_SECONDS or 0))
    return datetime.utcnow() + timedelta(seconds=delay)


def create_event(
    db: Session,
    manager_id: int,
    event_in: schemas.EventCreate,
) -> models.Event:
    venue = _get_active_project_venue(db, event_in.venue_id)
    if not venue:
        raise ValueError("Venue not found or inactive")

    event_data = event_in.model_dump(
        exclude={"recurrence_days", "recurrence_weeks", "recurrence_until"}
    )
    event = models.Event(
        manager_id=manager_id,
        status=EventStatus.PENDING_MODERATION.value,
        moderation_due_at=_next_moderation_due_at(),
        **event_data,
    )
    db.add(event)
    db.flush()
    db.add(
        models.EventModerationLog(
            event_id=event.id,
            actor_user_id=manager_id,
            action=MOD_ACTION_SUBMITTED,
            reason="Событие отправлено на модерацию",
        )
    )
    db.commit()
    db.refresh(event)
    return event


def create_recurring_events(
    db: Session,
    manager_id: int,
    event_in: schemas.EventCreate,
) -> list[models.Event]:
    venue = _get_active_project_venue(db, event_in.venue_id)
    if not venue:
        raise ValueError("Venue not found or inactive")

    days = sorted(set(event_in.recurrence_days or []))
    weeks = event_in.recurrence_weeks
    until = event_in.recurrence_until
    if not days or (weeks is None and until is None):
        created = create_event(db, manager_id, event_in)
        return [created]

    base = event_in.model_dump(
        exclude={"recurrence_days", "recurrence_weeks", "recurrence_until"}
    )
    start_dt = base["start_time"]
    end_dt = base["end_time"]
    duration = end_dt - start_dt
    start_day = datetime(
        year=start_dt.year,
        month=start_dt.month,
        day=start_dt.day,
        tzinfo=start_dt.tzinfo,
    )

    if until is not None:
        until_day = datetime(
            year=until.year,
            month=until.month,
            day=until.day,
            tzinfo=until.tzinfo,
        )
        days_span = max(0, int((until_day - start_day).days))
    else:
        # Legacy compatibility: recurrence_weeks=1 means current week window only.
        days_span = max(0, int((weeks or 1) * 7 - 1))

    created_events: list[models.Event] = []
    seen_starts: set[datetime] = {start_dt}
    ordered_starts: list[datetime] = [start_dt]

    for offset in range(days_span + 1):
        candidate = start_dt + timedelta(days=offset)
        if candidate < start_dt:
            continue
        if candidate.weekday() not in days:
            continue
        if candidate in seen_starts:
            continue
        seen_starts.add(candidate)
        ordered_starts.append(candidate)

    for new_start in sorted(ordered_starts):
        new_end = new_start + duration
        item = models.Event(
            manager_id=manager_id,
            venue_id=base["venue_id"],
            title=base["title"],
            description=base.get("description"),
            sport_type=base["sport_type"],
            start_time=new_start,
            end_time=new_end,
            price_per_person=base["price_per_person"],
            capacity=base["capacity"],
            status=EventStatus.PENDING_MODERATION.value,
            moderation_due_at=_next_moderation_due_at(),
        )
        db.add(item)
        db.flush()
        db.add(
            models.EventModerationLog(
                event_id=item.id,
                actor_user_id=manager_id,
                action=MOD_ACTION_SUBMITTED,
                reason="Событие отправлено на модерацию",
            )
        )
        created_events.append(item)
    db.commit()
    for event in created_events:
        db.refresh(event)
    return created_events


def get_event(db: Session, event_id: int) -> Optional[models.Event]:
    return db.query(models.Event).filter(models.Event.id == event_id).first()


def list_events(
    db: Session,
    sport_type: Optional[SportType] = None,
    title: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    sort_by: str = "start_time",
    sort_order: str = "asc",
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.Event], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = db.query(models.Event).join(Venue)

    query = query.filter(Venue.city == settings.PROJECT_CITY)
    if sport_type:
        query = query.filter(models.Event.sport_type == sport_type)
    if title:
        query = query.filter(models.Event.title.ilike(f"%{title}%"))
    if date_from:
        query = query.filter(models.Event.start_time >= date_from)
    if date_to:
        query = query.filter(models.Event.start_time <= date_to)

    query = query.filter(models.Event.status == EventStatus.PUBLISHED.value)

    sort_column = {
        "start_time": models.Event.start_time,
        "price_per_person": models.Event.price_per_person,
        "capacity": models.Event.capacity,
        "created_at": models.Event.created_at,
    }.get(sort_by, models.Event.start_time)
    if sort_order == "desc":
        query = query.order_by(sort_column.desc(), models.Event.id.desc())
    else:
        query = query.order_by(sort_column.asc(), models.Event.id.asc())

    total = query.count()
    items = (
        query.offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def get_registered_counts(db: Session, event_ids: list[int]) -> dict[int, int]:
    if not event_ids:
        return {}
    rows = (
        db.query(
            registration_models.EventRegistration.event_id,
            func.count(registration_models.EventRegistration.id),
        )
        .filter(
            registration_models.EventRegistration.event_id.in_(event_ids),
            registration_models.EventRegistration.status.in_(
                [RegistrationStatus.ACTIVE.value, RegistrationStatus.ATTENDED.value]
            ),
        )
        .group_by(registration_models.EventRegistration.event_id)
        .all()
    )
    return {event_id: count for event_id, count in rows}


def get_registered_count(db: Session, event_id: int) -> int:
    return (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.status.in_(
                [RegistrationStatus.ACTIVE.value, RegistrationStatus.ATTENDED.value]
            ),
        )
        .count()
    )


def get_user_registration_statuses(
    db: Session,
    user_id: int,
    event_ids: list[int],
) -> dict[int, str]:
    if not event_ids:
        return {}
    rows = (
        db.query(
            registration_models.EventRegistration.event_id,
            registration_models.EventRegistration.status,
            registration_models.EventRegistration.id,
        )
        .filter(
            registration_models.EventRegistration.user_id == user_id,
            registration_models.EventRegistration.event_id.in_(event_ids),
            registration_models.EventRegistration.status.in_(
                [
                    RegistrationStatus.ACTIVE.value,
                    RegistrationStatus.WAITLIST.value,
                    RegistrationStatus.ATTENDED.value,
                ]
            ),
        )
        .order_by(registration_models.EventRegistration.id.desc())
        .all()
    )
    result: dict[int, str] = {}
    for event_id, status, _ in rows:
        if event_id not in result:
            result[event_id] = status
    return result


def get_user_registration_status(
    db: Session,
    user_id: int,
    event_id: int,
) -> Optional[str]:
    return (
        db.query(registration_models.EventRegistration.status)
        .filter(
            registration_models.EventRegistration.user_id == user_id,
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.status.in_(
                [
                    RegistrationStatus.ACTIVE.value,
                    RegistrationStatus.WAITLIST.value,
                    RegistrationStatus.ATTENDED.value,
                ]
            ),
        )
        .order_by(registration_models.EventRegistration.id.desc())
        .scalar()
    )


def list_manager_events(
    db: Session,
    manager_id: int,
    sport_type: Optional[SportType] = None,
    title: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.Event], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(models.Event)
        .join(Venue, models.Event.venue_id == Venue.id)
        .filter(
            models.Event.manager_id == manager_id,
            Venue.city == settings.PROJECT_CITY,
        )
    )
    if sport_type:
        query = query.filter(models.Event.sport_type == sport_type)
    if title:
        query = query.filter(models.Event.title.ilike(f"%{title}%"))
    if status:
        query = query.filter(models.Event.status == status)
    if date_from:
        query = query.filter(models.Event.start_time >= date_from)
    if date_to:
        query = query.filter(models.Event.start_time <= date_to)

    total = query.count()
    items = (
        query.order_by(models.Event.start_time.desc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def list_events_for_moderation(
    db: Session,
    status: Optional[str] = None,
    title: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.Event], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = db.query(models.Event).join(Venue).filter(Venue.city == settings.PROJECT_CITY)
    if status:
        query = query.filter(models.Event.status == status)
    if title:
        query = query.filter(models.Event.title.ilike(f"%{title}%"))
    total = query.count()
    items = (
        query.order_by(models.Event.created_at.desc(), models.Event.id.desc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def approve_event_by_moderation(
    db: Session,
    event: models.Event,
    actor_user_id: Optional[int] = None,
) -> models.Event:
    return _approve_event_by_moderation(
        db,
        event,
        actor_user_id=actor_user_id,
        action=MOD_ACTION_APPROVED,
    )


def _approve_event_by_moderation(
    db: Session,
    event: models.Event,
    actor_user_id: Optional[int],
    action: str,
) -> models.Event:
    event.status = EventStatus.PUBLISHED.value
    event.moderation_reason = None
    event.moderated_at = datetime.utcnow()
    event.moderation_due_at = None
    db.add(event)
    db.add(
        models.EventModerationLog(
            event_id=event.id,
            actor_user_id=actor_user_id,
            action=action,
            reason=None,
        )
    )
    db.commit()
    db.refresh(event)
    return event


def reject_event_by_moderation(
    db: Session,
    event: models.Event,
    reason: Optional[str] = None,
    actor_user_id: Optional[int] = None,
) -> models.Event:
    return _reject_event_by_moderation(
        db,
        event,
        reason=reason,
        actor_user_id=actor_user_id,
        action=MOD_ACTION_REJECTED,
    )


def _reject_event_by_moderation(
    db: Session,
    event: models.Event,
    reason: Optional[str],
    actor_user_id: Optional[int],
    action: str,
) -> models.Event:
    event.status = EventStatus.REJECTED_MODERATION.value
    event.moderation_reason = (reason or "Отклонено модерацией").strip()
    event.moderated_at = datetime.utcnow()
    event.moderation_due_at = None
    db.add(event)
    db.add(
        models.EventModerationLog(
            event_id=event.id,
            actor_user_id=actor_user_id,
            action=action,
            reason=event.moderation_reason,
        )
    )
    db.commit()
    db.refresh(event)
    return event


def requeue_event_for_moderation(
    db: Session,
    event: models.Event,
    actor_user_id: Optional[int] = None,
) -> models.Event:
    return _requeue_event_for_moderation(
        db,
        event,
        actor_user_id=actor_user_id,
        action=MOD_ACTION_RECHECK_REQUESTED,
        reason="Повторная модерация запрошена",
    )


def _requeue_event_for_moderation(
    db: Session,
    event: models.Event,
    actor_user_id: Optional[int],
    action: str,
    reason: Optional[str],
) -> models.Event:
    event.status = EventStatus.PENDING_MODERATION.value
    event.moderation_reason = None
    event.moderated_at = None
    event.moderation_due_at = _next_moderation_due_at()
    db.add(event)
    db.add(
        models.EventModerationLog(
            event_id=event.id,
            actor_user_id=actor_user_id,
            action=action,
            reason=reason,
        )
    )
    db.commit()
    db.refresh(event)
    return event


def list_event_moderation_logs(
    db: Session,
    event_id: int,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.EventModerationLog], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(models.EventModerationLog)
        .options(joinedload(models.EventModerationLog.actor))
        .filter(models.EventModerationLog.event_id == event_id)
    )
    total = query.count()
    items = (
        query.order_by(models.EventModerationLog.created_at.desc(), models.EventModerationLog.id.desc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def _blocked_terms() -> list[str]:
    raw = settings.MODERATION_BLOCKED_TERMS or ""
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def _moderation_auto_reject_reason(event: models.Event) -> Optional[str]:
    haystack = f"{event.title or ''}\n{event.description or ''}".lower()
    for term in _blocked_terms():
        if term and term in haystack:
            return f"Отклонено автоматически: обнаружен запрещённый термин '{term}'."
    return None


def run_auto_moderation_batch(db: Session, limit: Optional[int] = None) -> int:
    batch_limit = max(1, int(limit or settings.MODERATION_BATCH_SIZE or 50))
    now = datetime.utcnow()
    pending = (
        db.query(models.Event)
        .filter(
            models.Event.status == EventStatus.PENDING_MODERATION.value,
            models.Event.moderation_due_at.isnot(None),
            models.Event.moderation_due_at <= now,
        )
        .order_by(models.Event.moderation_due_at.asc(), models.Event.id.asc())
        .limit(batch_limit)
        .all()
    )
    if not pending:
        return 0

    processed = 0
    for event in pending:
        reject_reason = _moderation_auto_reject_reason(event)
        if reject_reason:
            event.status = EventStatus.REJECTED_MODERATION.value
            event.moderation_reason = reject_reason
            db.add(
                models.EventModerationLog(
                    event_id=event.id,
                    actor_user_id=None,
                    action=MOD_ACTION_AUTO_REJECTED,
                    reason=reject_reason,
                )
            )
        else:
            event.status = EventStatus.PUBLISHED.value
            event.moderation_reason = None
            db.add(
                models.EventModerationLog(
                    event_id=event.id,
                    actor_user_id=None,
                    action=MOD_ACTION_AUTO_APPROVED,
                    reason="Автоматическая модерация пройдена",
                )
            )
        event.moderated_at = now
        event.moderation_due_at = None
        db.add(event)
        processed += 1
    db.commit()
    return processed


def update_event(
    db: Session,
    event: models.Event,
    event_in: schemas.EventUpdate,
) -> models.Event:
    data = event_in.model_dump(exclude_unset=True)
    next_start = data.get("start_time", event.start_time)
    next_end = data.get("end_time", event.end_time)
    if next_end <= next_start:
        raise ValueError("end_time must be later than start_time")
    for field, value in data.items():
        setattr(event, field, value)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event: models.Event) -> None:
    db.delete(event)
    db.commit()


def create_registration(
    db: Session,
    user_id: int,
    event: models.Event,
) -> registration_models.EventRegistration:
    locked_event = (
        db.query(models.Event)
        .filter(models.Event.id == event.id)
        .with_for_update()
        .first()
    )
    if not locked_event:
        raise ValueError("Event not found")
    if locked_event.status != EventStatus.PUBLISHED.value:
        raise ValueError("Event is not available")

    existing = (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id == event.id,
            registration_models.EventRegistration.user_id == user_id,
        )
        .order_by(registration_models.EventRegistration.id.desc())
        .first()
    )
    if existing and existing.status in (
        RegistrationStatus.ACTIVE.value,
        RegistrationStatus.WAITLIST.value,
        RegistrationStatus.ATTENDED.value,
    ):
        raise ValueError("Already registered")

    occupied_count = (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id == event.id,
            registration_models.EventRegistration.status.in_(
                [RegistrationStatus.ACTIVE.value, RegistrationStatus.ATTENDED.value]
            ),
        )
        .count()
    )
    target_status = (
        RegistrationStatus.WAITLIST.value
        if occupied_count >= locked_event.capacity
        else RegistrationStatus.ACTIVE.value
    )

    if existing and existing.status == RegistrationStatus.CANCELLED.value:
        existing.status = target_status
        existing.attended_at = None
        existing.payment_status = UNPAID_STATUS
        existing.paid_amount = None
        existing.paid_at = None
        existing.payment_note = None
        reg = existing
    else:
        reg = registration_models.EventRegistration(
            event_id=event.id,
            user_id=user_id,
            status=target_status,
            payment_status=UNPAID_STATUS,
        )
        db.add(reg)

    db.commit()
    db.refresh(reg)
    return reg


def get_registration(
    db: Session,
    event_id: int,
    user_id: int,
) -> Optional[registration_models.EventRegistration]:
    return (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.user_id == user_id,
        )
        .first()
    )


def list_event_registrations(
    db: Session,
    event_id: int,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[registration_models.EventRegistration], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(registration_models.EventRegistration)
        .options(
            joinedload(registration_models.EventRegistration.user),
            joinedload(registration_models.EventRegistration.event),
        )
        .filter(registration_models.EventRegistration.event_id == event_id)
    )
    if status:
        query = query.filter(registration_models.EventRegistration.status == status)
    total = query.count()
    items = (
        query.order_by(registration_models.EventRegistration.created_at.asc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def get_registration_by_id(
    db: Session,
    registration_id: int,
) -> Optional[registration_models.EventRegistration]:
    return (
        db.query(registration_models.EventRegistration)
        .filter(registration_models.EventRegistration.id == registration_id)
        .first()
    )


def list_user_registrations(
    db: Session,
    user_id: int,
    status: Optional[str] = None,
    title: Optional[str] = None,
    sport_type: Optional[SportType] = None,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[registration_models.EventRegistration], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(registration_models.EventRegistration)
        .options(joinedload(registration_models.EventRegistration.event))
        .filter(registration_models.EventRegistration.user_id == user_id)
    )
    if title or sport_type:
        query = query.join(models.Event, registration_models.EventRegistration.event_id == models.Event.id)
    if status:
        query = query.filter(registration_models.EventRegistration.status == status)
    else:
        query = query.filter(
            registration_models.EventRegistration.status != RegistrationStatus.CANCELLED.value
        )
    if title:
        query = query.filter(models.Event.title.ilike(f"%{title}%"))
    if sport_type:
        query = query.filter(models.Event.sport_type == sport_type)

    total = query.count()
    items = (
        query.order_by(registration_models.EventRegistration.created_at.desc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def cancel_registration(
    db: Session,
    reg: registration_models.EventRegistration,
) -> registration_models.EventRegistration:
    reg.status = RegistrationStatus.CANCELLED.value
    reg.attended_at = None
    reg.payment_status = UNPAID_STATUS
    reg.paid_amount = None
    reg.paid_at = None
    reg.payment_note = None
    db.add(reg)
    waitlist_next = (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id == reg.event_id,
            registration_models.EventRegistration.status == RegistrationStatus.WAITLIST.value,
        )
        .order_by(registration_models.EventRegistration.created_at.asc())
        .first()
    )
    if waitlist_next:
        waitlist_next.status = RegistrationStatus.ACTIVE.value
        db.add(waitlist_next)
    db.commit()
    db.refresh(reg)
    return reg


def mark_registration_attended(
    db: Session,
    reg: registration_models.EventRegistration,
) -> registration_models.EventRegistration:
    reg.status = RegistrationStatus.ATTENDED.value
    if not reg.attended_at:
        reg.attended_at = datetime.utcnow()
    if reg.payment_status not in (PAID_STATUS, UNPAID_STATUS):
        reg.payment_status = UNPAID_STATUS
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return reg


def collect_registration_payment(
    db: Session,
    reg: registration_models.EventRegistration,
    amount: Optional[int] = None,
    note: Optional[str] = None,
) -> registration_models.EventRegistration:
    if reg.status != RegistrationStatus.ATTENDED.value:
        raise ValueError("Registration must be attended before payment collection")
    if amount is None:
        if not reg.event:
            reg = (
                db.query(registration_models.EventRegistration)
                .options(joinedload(registration_models.EventRegistration.event))
                .filter(registration_models.EventRegistration.id == reg.id)
                .first()
            )
            if not reg:
                raise ValueError("Registration not found")
        amount = reg.event.price_per_person
    if amount < 0:
        raise ValueError("Payment amount cannot be negative")

    reg.payment_status = PAID_STATUS
    reg.paid_amount = amount
    reg.paid_at = datetime.utcnow()
    reg.payment_note = note
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return reg


def reset_registration_payment(
    db: Session,
    reg: registration_models.EventRegistration,
) -> registration_models.EventRegistration:
    reg.payment_status = UNPAID_STATUS
    reg.paid_amount = None
    reg.paid_at = None
    reg.payment_note = None
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return reg


def get_event_registration_summary(
    db: Session,
    event_id: int,
) -> schemas.EventRegistrationSummary:
    attended_count = (
        db.query(func.count(registration_models.EventRegistration.id))
        .filter(
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
        )
        .scalar()
        or 0
    )
    paid_count = (
        db.query(func.count(registration_models.EventRegistration.id))
        .filter(
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
            registration_models.EventRegistration.payment_status == PAID_STATUS,
        )
        .scalar()
        or 0
    )
    collected_amount = (
        db.query(func.coalesce(func.sum(registration_models.EventRegistration.paid_amount), 0))
        .filter(
            registration_models.EventRegistration.event_id == event_id,
            registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
            registration_models.EventRegistration.payment_status == PAID_STATUS,
        )
        .scalar()
        or 0
    )
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    price = event.price_per_person if event else 0
    expected_amount = attended_count * price
    unpaid_attended_count = max(0, attended_count - paid_count)
    outstanding_amount = max(0, expected_amount - collected_amount)
    return schemas.EventRegistrationSummary(
        attended_count=attended_count,
        paid_count=paid_count,
        unpaid_attended_count=unpaid_attended_count,
        expected_amount=expected_amount,
        collected_amount=collected_amount,
        outstanding_amount=outstanding_amount,
    )
