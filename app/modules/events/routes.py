from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.events.enums import (
    EventSortBy,
    EventStatus,
    RegistrationStatus,
    SortOrder,
    SportType,
)
from app.modules.events import schemas, service
from app.modules.users.enums import UserRole
from app.modules.users import models as user_models
from app.modules.users.deps import (
    get_current_user,
    get_optional_current_user,
    require_manager,
)

router = APIRouter()


def _attach_registered_counts(db: Session, items: list) -> None:
    ids = [item.id for item in items]
    counts = service.get_registered_counts(db, ids)
    for item in items:
        item.registered_count = counts.get(item.id, 0)


def _attach_my_registration_statuses(
    db: Session,
    items: list,
    user_id: Optional[int],
) -> None:
    if not user_id:
        return
    ids = [item.id for item in items]
    statuses = service.get_user_registration_statuses(db, user_id=user_id, event_ids=ids)
    for item in items:
        item.my_registration_status = statuses.get(item.id)


@router.post("/", response_model=schemas.EventOut)
@router.post("", response_model=schemas.EventOut, include_in_schema=False)
def create_event(
    event_in: schemas.EventCreate,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(require_manager),
):
    try:
        events = service.create_recurring_events(
            db, manager_id=current_user.id, event_in=event_in
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    event = events[0]
    event.registered_count = service.get_registered_count(db, event.id)
    return event


@router.get("/", response_model=schemas.EventList)
@router.get("", response_model=schemas.EventList, include_in_schema=False)
def list_events(
    sport_type: Optional[SportType] = None,
    title: Optional[str] = None,
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    sort_by: EventSortBy = Query(default=EventSortBy.START_TIME),
    sort_order: SortOrder = Query(default=SortOrder.ASC),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Optional[user_models.User] = Depends(get_optional_current_user),
):
    items, total = service.list_events(
        db,
        sport_type=sport_type,
        title=title,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by.value,
        sort_order=sort_order.value,
        skip=skip,
        limit=limit,
    )
    _attach_registered_counts(db, items)
    _attach_my_registration_statuses(
        db,
        items,
        user_id=current_user.id if current_user else None,
    )
    return {"items": items, "total": total}


# NOTE: Static paths must be declared before /{event_id} to avoid path conflicts.
@router.get("/my", response_model=schemas.EventList)
def list_my_events(
    sport_type: Optional[SportType] = None,
    title: Optional[str] = None,
    status: Optional[EventStatus] = None,
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(require_manager),
):
    items, total = service.list_manager_events(
        db,
        manager_id=current_user.id,
        sport_type=sport_type,
        title=title,
        status=status.value if status else None,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )
    _attach_registered_counts(db, items)
    return {"items": items, "total": total}


@router.get("/me", response_model=schemas.EventRegistrationList)
def list_my_registrations(
    status: Optional[RegistrationStatus] = None,
    title: Optional[str] = None,
    sport_type: Optional[SportType] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    regs, total = service.list_user_registrations(
        db,
        user_id=current_user.id,
        status=status.value if status else None,
        title=title,
        sport_type=sport_type,
        skip=skip,
        limit=limit,
    )
    return {"items": regs, "total": total}


@router.get("/moderation/queue", response_model=schemas.EventList)
def list_moderation_queue(
    status: Optional[EventStatus] = EventStatus.PENDING_MODERATION,
    title: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Moderator only")
    items, total = service.list_events_for_moderation(
        db,
        status=status.value if status else None,
        title=title,
        skip=skip,
        limit=limit,
    )
    _attach_registered_counts(db, items)
    return {"items": items, "total": total}


@router.post("/{event_id}/moderation/approve", response_model=schemas.EventOut)
def moderation_approve_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Moderator only")
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    updated = service.approve_event_by_moderation(
        db,
        event,
        actor_user_id=current_user.id,
    )
    updated.registered_count = service.get_registered_count(db, updated.id)
    return updated


@router.post("/{event_id}/moderation/reject", response_model=schemas.EventOut)
def moderation_reject_event(
    event_id: int,
    body: schemas.ModerationDecisionIn,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Moderator only")
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    updated = service.reject_event_by_moderation(
        db,
        event,
        reason=body.reason,
        actor_user_id=current_user.id,
    )
    updated.registered_count = service.get_registered_count(db, updated.id)
    return updated


@router.post("/{event_id}/moderation/recheck", response_model=schemas.EventOut)
def request_event_recheck(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    updated = service.requeue_event_for_moderation(
        db,
        event,
        actor_user_id=current_user.id,
    )
    updated.registered_count = service.get_registered_count(db, updated.id)
    return updated


@router.get("/{event_id}/moderation/history", response_model=schemas.EventModerationLogList)
def list_event_moderation_history(
    event_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    items, total = service.list_event_moderation_logs(
        db,
        event_id=event_id,
        skip=skip,
        limit=limit,
    )
    return {"items": items, "total": total}


@router.get("/{event_id}", response_model=schemas.EventOut)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[user_models.User] = Depends(get_optional_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    event.registered_count = service.get_registered_count(db, event.id)
    event.my_registration_status = (
        service.get_user_registration_status(db, current_user.id, event.id)
        if current_user
        else None
    )
    return event


@router.put("/{event_id}", response_model=schemas.EventOut)
def update_event(
    event_id: int,
    event_in: schemas.EventUpdate,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    if event_in.status is not None and current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Only moderator can change event status")
    has_user_updates = bool(event_in.model_dump(exclude_unset=True))

    try:
        updated = service.update_event(db, event, event_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if current_user.role != UserRole.ADMIN.value and has_user_updates:
        updated = service.requeue_event_for_moderation(
            db,
            updated,
            actor_user_id=current_user.id,
        )
    updated.registered_count = service.get_registered_count(db, updated.id)
    return updated


@router.delete("/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    service.delete_event(db, event)
    return


@router.post("/{event_id}/register", response_model=schemas.EventRegistrationOut)
def register_for_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event or event.status != EventStatus.PUBLISHED.value:
        raise HTTPException(status_code=404, detail="Event not found or not available")
    try:
        return service.create_registration(db, user_id=current_user.id, event=event)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{event_id}/cancel", response_model=schemas.EventRegistrationOut)
def cancel_my_registration(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    reg = service.get_registration(db, event_id=event_id, user_id=current_user.id)
    if not reg or reg.status == RegistrationStatus.CANCELLED.value:
        raise HTTPException(status_code=404, detail="Registration not found")

    reg = service.cancel_registration(db, reg)
    return reg


@router.get("/{event_id}/registrations", response_model=schemas.EventRegistrationList)
def list_event_registrations(
    event_id: int,
    status: Optional[RegistrationStatus] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    regs, total = service.list_event_registrations(
        db,
        event_id=event_id,
        status=status.value if status else None,
        skip=skip,
        limit=limit,
    )
    summary = service.get_event_registration_summary(db, event_id=event_id)
    return {"items": regs, "total": total, "summary": summary}


@router.post(
    "/{event_id}/registrations/{registration_id}/attend",
    response_model=schemas.EventRegistrationOut,
)
def mark_registration_attended(
    event_id: int,
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    reg = service.get_registration_by_id(db, registration_id=registration_id)
    if not reg or reg.event_id != event_id:
        raise HTTPException(status_code=404, detail="Registration not found")
    if reg.status == RegistrationStatus.CANCELLED.value:
        raise HTTPException(status_code=400, detail="Cannot mark cancelled registration")
    if reg.status == RegistrationStatus.ATTENDED.value:
        return reg

    return service.mark_registration_attended(db, reg)


@router.post(
    "/{event_id}/registrations/{registration_id}/collect-payment",
    response_model=schemas.EventRegistrationOut,
)
def collect_registration_payment(
    event_id: int,
    registration_id: int,
    body: schemas.CollectPaymentIn,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    reg = service.get_registration_by_id(db, registration_id=registration_id)
    if not reg or reg.event_id != event_id:
        raise HTTPException(status_code=404, detail="Registration not found")
    if reg.status == RegistrationStatus.CANCELLED.value:
        raise HTTPException(status_code=400, detail="Cannot collect payment for cancelled registration")
    try:
        return service.collect_registration_payment(
            db,
            reg,
            amount=body.amount,
            note=body.note,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{event_id}/registrations/{registration_id}/reset-payment",
    response_model=schemas.EventRegistrationOut,
)
def reset_registration_payment(
    event_id: int,
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(get_current_user),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    reg = service.get_registration_by_id(db, registration_id=registration_id)
    if not reg or reg.event_id != event_id:
        raise HTTPException(status_code=404, detail="Registration not found")
    if reg.status == RegistrationStatus.CANCELLED.value:
        raise HTTPException(status_code=400, detail="Cannot reset payment for cancelled registration")
    return service.reset_registration_payment(db, reg)


@router.post(
    "/{event_id}/registrations/add",
    response_model=schemas.EventRegistrationOut,
)
def manager_add_registration(
    event_id: int,
    body: schemas.ManagerAddRegistrationIn,
    db: Session = Depends(get_db),
    current_user: user_models.User = Depends(require_manager),
):
    event = service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role != UserRole.ADMIN.value and event.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    target_user = (
        db.query(user_models.User)
        .filter(user_models.User.id == body.user_id, user_models.User.is_active == True)
        .first()
    )
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found or inactive")
    try:
        return service.create_registration(db, user_id=target_user.id, event=event)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
