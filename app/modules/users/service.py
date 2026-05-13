from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password, verify_password
from app.modules.users.enums import AuthProvider, UserRole
from app.modules.users import models, schemas
from app.modules.users.audit_models import AuditLog
from app.modules.events.enums import PaymentStatus, RegistrationStatus
from app.modules.events import registration_models
from app.modules.events import models as event_models

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20


def _normalize_pagination(skip: int, limit: int) -> tuple[int, int]:
    safe_skip = max(0, skip)
    if limit <= 0:
        return safe_skip, DEFAULT_PAGE_SIZE
    return safe_skip, min(limit, MAX_PAGE_SIZE)


def create_user(db: Session, user_in: schemas.UserCreate) -> models.User:
    user = models.User(
        email=user_in.email,
        phone=user_in.phone,
        full_name=user_in.full_name,
        avatar_url=user_in.avatar_url,
        hashed_password=hash_password(user_in.password),
        auth_provider=AuthProvider.LOCAL.value,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> models.User | None:
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> models.User | None:
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_external_auth(
    db: Session,
    provider: AuthProvider,
    external_auth_id: str,
) -> models.User | None:
    return (
        db.query(models.User)
        .filter(
            models.User.auth_provider == provider.value,
            models.User.external_auth_id == external_auth_id,
        )
        .first()
    )


def create_or_update_vk_user(
    db: Session,
    vk_user_id: str,
    email: Optional[str],
    full_name: Optional[str],
    avatar_url: Optional[str] = None,
    phone: Optional[str] = None,
) -> models.User:
    user = get_user_by_external_auth(db, AuthProvider.VKID, vk_user_id)
    resolved_email = email or f"vk_{vk_user_id}@vkid.local"
    if not user and email:
        user_by_email = get_user_by_email(db, email)
        if user_by_email:
            if user_by_email.external_auth_id and user_by_email.external_auth_id != vk_user_id:
                raise ValueError("Email is already linked to another account")
            if (
                user_by_email.auth_provider == AuthProvider.VKID.value
                and user_by_email.external_auth_id == vk_user_id
            ):
                user = user_by_email
            elif not user_by_email.external_auth_id:
                user_by_email.auth_provider = AuthProvider.VKID.value
                user_by_email.external_auth_id = vk_user_id
                user = user_by_email
            else:
                raise ValueError("Email is already linked to another account")
    if not user:
        user = models.User(
            email=resolved_email,
            phone=phone,
            full_name=full_name,
            avatar_url=avatar_url,
            hashed_password=hash_password(vk_user_id + resolved_email),
            auth_provider=AuthProvider.VKID.value,
            external_auth_id=vk_user_id,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    if email and user.email != email:
        conflict = (
            db.query(models.User)
            .filter(models.User.email == email, models.User.id != user.id)
            .first()
        )
        if conflict:
            raise ValueError("Email is already used by another account")
        user.email = email
    if full_name:
        user.full_name = full_name
    if avatar_url:
        user.avatar_url = avatar_url
    if phone:
        user.phone = phone
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_profile(
    db: Session, user: models.User, profile_in: schemas.UserProfileUpdate
) -> models.User:
    data = profile_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(user, field, value)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: models.User, new_password: str) -> None:
    user.hashed_password = hash_password(new_password)
    db.add(user)
    db.commit()


def list_users(
    db: Session,
    q: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    exclude_admin: bool = False,
    skip: int = 0,
    limit: int = 20,
) -> Tuple[list[models.User], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = db.query(models.User)
    if q:
        query = query.filter(
            (models.User.email.ilike(f"%{q}%"))
            | (models.User.full_name.ilike(f"%{q}%"))
        )
    if role:
        query = query.filter(models.User.role == role)
    if exclude_admin:
        query = query.filter(models.User.role != UserRole.ADMIN.value)
    if is_active is not None:
        query = query.filter(models.User.is_active == is_active)

    total = query.count()
    items = (
        query.order_by(models.User.id.asc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def manager_can_moderate_user(
    db: Session,
    manager_id: int,
    target_user_id: int,
) -> bool:
    related = (
        db.query(registration_models.EventRegistration.id)
        .join(
            event_models.Event,
            registration_models.EventRegistration.event_id == event_models.Event.id,
        )
        .filter(
            registration_models.EventRegistration.user_id == target_user_id,
            event_models.Event.manager_id == manager_id,
        )
        .first()
    )
    return related is not None


def update_role(db: Session, user: models.User, role: str) -> models.User:
    user.role = role
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_active(db: Session, user: models.User, is_active: bool) -> models.User:
    user.is_active = is_active
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _recalculate_user_rating(db: Session, target_user_id: int) -> None:
    avg_score, count_score = (
        db.query(
            func.coalesce(func.avg(models.UserRating.score), 0.0),
            func.count(models.UserRating.id),
        )
        .filter(models.UserRating.target_user_id == target_user_id)
        .one()
    )
    target = get_user_by_id(db, target_user_id)
    if not target:
        return
    target.rating_avg = float(round(float(avg_score or 0.0), 2))
    target.rating_count = int(count_score or 0)
    db.add(target)


def _can_rate_target(
    db: Session,
    rater: models.User,
    target: models.User,
) -> bool:
    if rater.id == target.id:
        return False
    if rater.role == UserRole.ADMIN.value:
        return True
    if target.role == UserRole.ADMIN.value:
        return False

    if rater.role == UserRole.USER.value and target.role == UserRole.MANAGER.value:
        rel = (
            db.query(registration_models.EventRegistration.id)
            .join(
                event_models.Event,
                registration_models.EventRegistration.event_id == event_models.Event.id,
            )
            .filter(
                registration_models.EventRegistration.user_id == rater.id,
                registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
                event_models.Event.manager_id == target.id,
            )
            .first()
        )
        return rel is not None

    if rater.role == UserRole.MANAGER.value and target.role == UserRole.USER.value:
        rel = (
            db.query(registration_models.EventRegistration.id)
            .join(
                event_models.Event,
                registration_models.EventRegistration.event_id == event_models.Event.id,
            )
            .filter(
                registration_models.EventRegistration.user_id == target.id,
                registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
                event_models.Event.manager_id == rater.id,
            )
            .first()
        )
        return rel is not None

    return False


def create_or_update_user_rating(
    db: Session,
    rater: models.User,
    target: models.User,
    score: int,
    comment: Optional[str] = None,
) -> models.UserRating:
    if not _can_rate_target(db, rater=rater, target=target):
        raise ValueError("Rating is not allowed for this user pair")

    existing = (
        db.query(models.UserRating)
        .filter(
            models.UserRating.rater_user_id == rater.id,
            models.UserRating.target_user_id == target.id,
        )
        .first()
    )
    if existing:
        existing.score = score
        existing.comment = comment
        existing.updated_at = datetime.utcnow()
        rating = existing
    else:
        rating = models.UserRating(
            rater_user_id=rater.id,
            target_user_id=target.id,
            score=score,
            comment=comment,
        )
        db.add(rating)
    db.flush()
    _recalculate_user_rating(db, target.id)
    db.commit()
    db.refresh(rating)
    return rating


def add_audit_log(
    db: Session,
    actor_user_id: int,
    action: str,
    target_user_id: int | None = None,
    details: str | None = None,
) -> AuditLog:
    log = AuditLog(
        actor_user_id=actor_user_id,
        target_user_id=target_user_id,
        action=action,
        details=details,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_audit_logs(
    db: Session,
    action: Optional[str] = None,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> Tuple[list[AuditLog], int]:
    safe_skip, safe_limit = _normalize_pagination(skip, limit)
    query = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.actor), joinedload(AuditLog.target))
    )
    if action:
        query = query.filter(AuditLog.action == action)
    if q:
        query = query.filter(AuditLog.details.ilike(f"%{q}%"))

    total = query.count()
    items = (
        query.order_by(AuditLog.created_at.desc())
        .offset(safe_skip)
        .limit(safe_limit)
        .all()
    )
    return items, total


def get_profile_stats(db: Session, user_id: int) -> tuple[int, int]:
    attended_regs = (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.user_id == user_id,
            registration_models.EventRegistration.status == RegistrationStatus.ATTENDED.value,
        )
        .all()
    )
    if not attended_regs:
        return 0, 0
    paid_total = sum(
        (reg.paid_amount or 0)
        for reg in attended_regs
        if reg.payment_status == PaymentStatus.PAID.value
    )
    return len(attended_regs), paid_total
