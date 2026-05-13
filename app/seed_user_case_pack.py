from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.events import registration_models
from app.modules.events.enums import EventStatus, PaymentStatus, RegistrationStatus, SportType
from app.modules.events.models import Event
from app.modules.users.enums import AuthProvider, UserRole
from app.modules.users.models import User
from app.modules.venues.models import Venue, VenueSport

PACK_PREFIX = "[UC-LARGE]"

ADMIN_EMAIL = "qa.admin@copift.local"
ADMIN_PASSWORD = "Admin12345!"
MANAGER_PASSWORD = "Manager12345!"
USER_PASSWORD = "User12345!"

MANAGER_SPECS = [
    ("qa.manager1@copift.local", "Тест Менеджер 1"),
    ("qa.manager2@copift.local", "Тест Менеджер 2"),
    ("qa.manager3@copift.local", "Тест Менеджер 3"),
]

USER_SPECS = [
    (f"qa.user{idx:02d}@copift.local", f"Тест Пользователь {idx:02d}")
    for idx in range(1, 37)
]


def ensure_user(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    role: UserRole,
    phone: str | None = None,
) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role.value,
            is_active=True,
            auth_provider=AuthProvider.LOCAL.value,
            phone=phone,
        )
        db.add(user)
        db.flush()
        return user

    user.full_name = full_name
    user.role = role.value
    user.is_active = True
    user.auth_provider = AuthProvider.LOCAL.value
    if phone:
        user.phone = phone
    if not user.hashed_password:
        user.hashed_password = hash_password(password)
    db.add(user)
    db.flush()
    return user


def ensure_venue(
    db: Session,
    *,
    name: str,
    address: str,
    description: str,
    sports: Iterable[SportType],
) -> Venue:
    venue = (
        db.query(Venue)
        .filter(Venue.name == name, Venue.city == settings.PROJECT_CITY)
        .first()
    )
    if not venue:
        venue = Venue(
            name=name,
            address=address,
            city=settings.PROJECT_CITY,
            description=description,
            is_active=True,
        )
        db.add(venue)
        db.flush()

    venue.address = address
    venue.description = description
    venue.city = settings.PROJECT_CITY
    venue.is_active = True
    target = set(sports)
    current = {item.sport_type for item in venue.sports_items}
    if current != target:
        venue.sports_items = [VenueSport(sport_type=s) for s in sorted(target, key=lambda x: x.value)]
    db.add(venue)
    db.flush()
    return venue


def ensure_event(
    db: Session,
    *,
    title: str,
    manager_id: int,
    venue_id: int,
    sport_type: SportType,
    start_time: datetime,
    end_time: datetime,
    price: int,
    capacity: int,
    status: EventStatus,
    description: str,
    moderation_reason: str | None = None,
) -> Event:
    event = (
        db.query(Event)
        .filter(
            Event.title == title,
            Event.manager_id == manager_id,
            Event.venue_id == venue_id,
        )
        .first()
    )
    if not event:
        event = Event(
            title=title,
            manager_id=manager_id,
            venue_id=venue_id,
            sport_type=sport_type.value,
            start_time=start_time,
            end_time=end_time,
            price_per_person=price,
            capacity=capacity,
            status=status.value,
            description=description,
            moderation_reason=moderation_reason,
        )
        db.add(event)
        db.flush()
        return event

    event.sport_type = sport_type.value
    event.start_time = start_time
    event.end_time = end_time
    event.price_per_person = price
    event.capacity = capacity
    event.status = status.value
    event.description = description
    event.moderation_reason = moderation_reason
    if status == EventStatus.PUBLISHED:
        event.moderation_due_at = None
        event.moderated_at = datetime.utcnow()
    db.add(event)
    db.flush()
    return event


def clear_pack_registrations(db: Session, event_ids: list[int], user_ids: list[int]) -> None:
    if not event_ids or not user_ids:
        return
    (
        db.query(registration_models.EventRegistration)
        .filter(
            registration_models.EventRegistration.event_id.in_(event_ids),
            registration_models.EventRegistration.user_id.in_(user_ids),
        )
        .delete(synchronize_session=False)
    )
    db.flush()


def add_registration(
    db: Session,
    *,
    event: Event,
    user_id: int,
    status: RegistrationStatus,
    payment_status: PaymentStatus = PaymentStatus.UNPAID,
    paid_amount: int | None = None,
    paid_note: str | None = None,
    attended_at: datetime | None = None,
    created_at: datetime | None = None,
) -> None:
    reg = registration_models.EventRegistration(
        event_id=event.id,
        user_id=user_id,
        status=status.value,
        payment_status=payment_status.value,
        paid_amount=paid_amount,
        paid_at=(datetime.utcnow() if payment_status == PaymentStatus.PAID else None),
        payment_note=paid_note,
        attended_at=attended_at,
        created_at=created_at or datetime.utcnow(),
    )
    db.add(reg)


def seed_user_case_pack() -> dict:
    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()

        admin = ensure_user(
            db,
            email=ADMIN_EMAIL,
            password=ADMIN_PASSWORD,
            full_name="Тест Администратор",
            role=UserRole.ADMIN,
            phone="+79000000001",
        )
        managers = [
            ensure_user(
                db,
                email=email,
                password=MANAGER_PASSWORD,
                full_name=name,
                role=UserRole.MANAGER,
            )
            for email, name in MANAGER_SPECS
        ]
        users = [
            ensure_user(
                db,
                email=email,
                password=USER_PASSWORD,
                full_name=name,
                role=UserRole.USER,
            )
            for email, name in USER_SPECS
        ]

        venue_main = ensure_venue(
            db,
            name=f"{PACK_PREFIX} Арена Центр",
            address="ул. Тестовая, 1",
            description="Главная площадка для пользовательских сценариев.",
            sports=[SportType.FOOTBALL, SportType.BASKETBALL, SportType.VOLLEYBALL, SportType.HOCKEY],
        )
        venue_fit = ensure_venue(
            db,
            name=f"{PACK_PREFIX} Фитнес Парк",
            address="ул. Тестовая, 2",
            description="Зал для тренировок, йоги и функциональных занятий.",
            sports=[SportType.YOGA, SportType.CROSSFIT, SportType.STRETCHING, SportType.PILATES],
        )

        event_specs = [
            # ongoing
            ("ongoing_full_waitlist", f"{PACK_PREFIX} Текущий футбол (full+waitlist)", managers[0], venue_main, SportType.FOOTBALL, now - timedelta(minutes=40), now + timedelta(hours=1, minutes=20), 600, 8, EventStatus.PUBLISHED, "Текущий матч, все места заняты, есть лист ожидания."),
            ("ongoing_open", f"{PACK_PREFIX} Текущая йога (open)", managers[1], venue_fit, SportType.YOGA, now - timedelta(minutes=20), now + timedelta(minutes=80), 300, 16, EventStatus.PUBLISHED, "Текущее занятие с доступными местами."),
            # future published
            ("future_full_waitlist", f"{PACK_PREFIX} Будущий баскетбол (full+waitlist)", managers[0], venue_main, SportType.BASKETBALL, now + timedelta(days=1, hours=3), now + timedelta(days=1, hours=5), 700, 10, EventStatus.PUBLISHED, "Событие на завтра, полный состав и очередь."),
            ("future_open", f"{PACK_PREFIX} Будущий кроссфит (open)", managers[1], venue_fit, SportType.CROSSFIT, now + timedelta(days=2, hours=2), now + timedelta(days=2, hours=3, minutes=30), 500, 14, EventStatus.PUBLISHED, "Открытая запись."),
            ("future_cancelled", f"{PACK_PREFIX} Отмененный волейбол", managers[2], venue_main, SportType.VOLLEYBALL, now + timedelta(days=3), now + timedelta(days=3, hours=2), 450, 12, EventStatus.CANCELLED, "Событие отменено."),
            # past
            ("past_attended_paid", f"{PACK_PREFIX} Прошедший теннис (attended+paid)", managers[0], venue_main, SportType.TENNIS, now - timedelta(days=4, hours=2), now - timedelta(days=4), 900, 8, EventStatus.PUBLISHED, "Прошедшее событие с оплатой."),
            ("past_attended_mixed", f"{PACK_PREFIX} Прошедший running (mixed)", managers[1], venue_main, SportType.RUNNING, now - timedelta(days=8, hours=2), now - timedelta(days=8), 200, 20, EventStatus.PUBLISHED, "Прошедшее событие со смешанными статусами."),
            # moderation states
            ("pending_mod", f"{PACK_PREFIX} На модерации футбол", managers[2], venue_main, SportType.FOOTBALL, now + timedelta(days=4), now + timedelta(days=4, hours=2), 500, 16, EventStatus.PENDING_MODERATION, "Ожидает ручной проверки."),
            ("rejected_mod", f"{PACK_PREFIX} Отклонено модерацией", managers[2], venue_fit, SportType.OTHER, now + timedelta(days=5), now + timedelta(days=5, hours=1), 100, 50, EventStatus.REJECTED_MODERATION, "Отклоненное событие.", "Отклонено модерацией: тестовый контент."),
        ]

        events_by_key: dict[str, Event] = {}
        for (
            key,
            title,
            manager,
            venue,
            sport,
            start_time,
            end_time,
            price,
            capacity,
            status,
            description,
            *maybe_reason,
        ) in event_specs:
            events_by_key[key] = ensure_event(
                db,
                title=title,
                manager_id=manager.id,
                venue_id=venue.id,
                sport_type=sport,
                start_time=start_time,
                end_time=end_time,
                price=price,
                capacity=capacity,
                status=status,
                description=description,
                moderation_reason=maybe_reason[0] if maybe_reason else None,
            )

        # Additional future/past events for pagination/search load
        for idx in range(1, 25):
            manager = managers[idx % len(managers)]
            venue = venue_main if idx % 2 == 0 else venue_fit
            sport = list(SportType)[idx % len(SportType)]
            start = now + timedelta(days=6 + idx, hours=(idx % 5) * 2)
            end = start + timedelta(hours=2)
            ensure_event(
                db,
                title=f"{PACK_PREFIX} Массовый тест #{idx:02d}",
                manager_id=manager.id,
                venue_id=venue.id,
                sport_type=sport,
                start_time=start,
                end_time=end,
                price=200 + idx * 10,
                capacity=10 + (idx % 7) * 3,
                status=EventStatus.PUBLISHED,
                description="Событие для нагрузки фильтров и пагинации.",
            )

        db.flush()

        pack_event_ids = [event.id for event in events_by_key.values()]
        all_test_user_ids = [admin.id, *(m.id for m in managers), *(u.id for u in users)]
        clear_pack_registrations(db, pack_event_ids, all_test_user_ids)

        # Registrations distribution
        # ongoing full + waitlist
        e = events_by_key["ongoing_full_waitlist"]
        for idx in range(e.capacity):
            add_registration(
                db,
                event=e,
                user_id=users[idx].id,
                status=RegistrationStatus.ACTIVE,
                created_at=e.start_time - timedelta(days=1, minutes=idx),
            )
        for idx in range(6):
            add_registration(
                db,
                event=e,
                user_id=users[e.capacity + idx].id,
                status=RegistrationStatus.WAITLIST,
                created_at=e.start_time - timedelta(hours=10, minutes=idx),
            )

        # ongoing open
        e = events_by_key["ongoing_open"]
        for idx in range(5):
            add_registration(
                db,
                event=e,
                user_id=users[14 + idx].id,
                status=RegistrationStatus.ACTIVE,
                created_at=e.start_time - timedelta(hours=3, minutes=idx),
            )

        # future full + waitlist
        e = events_by_key["future_full_waitlist"]
        for idx in range(e.capacity):
            add_registration(
                db,
                event=e,
                user_id=users[idx].id,
                status=RegistrationStatus.ACTIVE,
                created_at=now - timedelta(hours=idx + 1),
            )
        for idx in range(8):
            add_registration(
                db,
                event=e,
                user_id=users[e.capacity + idx].id,
                status=RegistrationStatus.WAITLIST,
                created_at=now - timedelta(minutes=idx + 5),
            )

        # future open + cancelled registration examples
        e = events_by_key["future_open"]
        for idx in range(4):
            add_registration(
                db,
                event=e,
                user_id=users[22 + idx].id,
                status=RegistrationStatus.ACTIVE,
                created_at=now - timedelta(hours=2, minutes=idx),
            )
        add_registration(
            db,
            event=e,
            user_id=users[30].id,
            status=RegistrationStatus.CANCELLED,
            created_at=now - timedelta(hours=1),
        )

        # past attended paid
        e = events_by_key["past_attended_paid"]
        for idx in range(6):
            add_registration(
                db,
                event=e,
                user_id=users[idx].id,
                status=RegistrationStatus.ATTENDED,
                payment_status=PaymentStatus.PAID,
                paid_amount=e.price_per_person,
                paid_note="Оплата через кассу",
                attended_at=e.end_time - timedelta(minutes=15),
                created_at=e.start_time - timedelta(days=2, minutes=idx),
            )
        for idx in range(2):
            add_registration(
                db,
                event=e,
                user_id=users[8 + idx].id,
                status=RegistrationStatus.ATTENDED,
                payment_status=PaymentStatus.UNPAID,
                attended_at=e.end_time - timedelta(minutes=5),
                created_at=e.start_time - timedelta(days=1, minutes=idx),
            )

        # past mixed with cancelled
        e = events_by_key["past_attended_mixed"]
        for idx in range(7):
            add_registration(
                db,
                event=e,
                user_id=users[10 + idx].id,
                status=RegistrationStatus.ATTENDED,
                payment_status=PaymentStatus.PAID if idx % 2 == 0 else PaymentStatus.UNPAID,
                paid_amount=e.price_per_person if idx % 2 == 0 else None,
                attended_at=e.end_time - timedelta(minutes=10),
                created_at=e.start_time - timedelta(days=3, minutes=idx),
            )
        for idx in range(3):
            add_registration(
                db,
                event=e,
                user_id=users[20 + idx].id,
                status=RegistrationStatus.CANCELLED,
                created_at=e.start_time - timedelta(days=1, minutes=idx),
            )

        db.commit()

        event_count = db.query(Event).filter(Event.title.like(f"{PACK_PREFIX}%")).count()
        reg_count = (
            db.query(registration_models.EventRegistration)
            .join(Event, registration_models.EventRegistration.event_id == Event.id)
            .filter(Event.title.like(f"{PACK_PREFIX}%"))
            .count()
        )
        return {
            "admin_email": ADMIN_EMAIL,
            "admin_password": ADMIN_PASSWORD,
            "manager_password": MANAGER_PASSWORD,
            "user_password": USER_PASSWORD,
            "manager_emails": [email for email, _ in MANAGER_SPECS],
            "user_emails": [email for email, _ in USER_SPECS],
            "pack_events": event_count,
            "pack_registrations": reg_count,
        }
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    result = seed_user_case_pack()
    print("User-case pack seeded successfully.")
    print(f"Admin: {result['admin_email']} / {result['admin_password']}")
    print("Managers:")
    for email in result["manager_emails"]:
        print(f"  - {email} / {result['manager_password']}")
    print(f"Users: {len(result['user_emails'])} accounts, password: {result['user_password']}")
    print(f"Pack events: {result['pack_events']}")
    print(f"Pack registrations: {result['pack_registrations']}")
