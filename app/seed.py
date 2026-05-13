from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.events.models import Event
from app.modules.events.enums import EventStatus, SportType
from app.modules.users.enums import UserRole
from app.modules.users.models import User
from app.modules.venues.models import Venue, VenueSport


def seed():
    db: Session = SessionLocal()
    try:
        # ---- Users (менеджеры), idempotent ----
        manager_specs = [
            {
                "email": "manager1@example.com",
                "phone": "+7-900-111-11-11",
                "password": "manager1-pass",
                "full_name": "Иван Петров",
            },
            {
                "email": "manager2@example.com",
                "phone": "+7-900-222-22-22",
                "password": "manager2-pass",
                "full_name": "Ольга Сидорова",
            },
        ]
        managers: list[User] = []
        for spec in manager_specs:
            user = db.query(User).filter(User.email == spec["email"]).first()
            if not user:
                user = User(
                    email=spec["email"],
                    phone=spec["phone"],
                    hashed_password=hash_password(spec["password"]),
                    full_name=spec["full_name"],
                    role=UserRole.MANAGER.value,
                    is_active=True,
                )
                db.add(user)
                db.flush()
            managers.append(user)

        # ---- Venues, idempotent ----
        venue_specs = [
            {
                "name": "Центральный спортивный комплекс",
                "address": "ул. Ленина, 10",
                "latitude": "55.0415",
                "longitude": "82.9346",
                "description": "Большой комплекс с несколькими залами и бассейном",
                "sports": [
                    SportType.FOOTBALL,
                    SportType.BASKETBALL,
                    SportType.VOLLEYBALL,
                    SportType.SWIMMING,
                ],
            },
            {
                "name": "Фитнес-клуб 'Энергия'",
                "address": "ул. Спортивная, 5",
                "latitude": None,
                "longitude": None,
                "description": "Фитнес-клуб с залом для йоги и кроссфита",
                "sports": [
                    SportType.YOGA,
                    SportType.CROSSFIT,
                    SportType.STRETCHING,
                ],
            },
        ]
        venues: list[Venue] = []
        for spec in venue_specs:
            venue = (
                db.query(Venue)
                .filter(Venue.name == spec["name"], Venue.city == settings.PROJECT_CITY)
                .first()
            )
            if not venue:
                venue = Venue(
                    name=spec["name"],
                    address=spec["address"],
                    city=settings.PROJECT_CITY,
                    latitude=spec["latitude"],
                    longitude=spec["longitude"],
                    description=spec["description"],
                    is_active=True,
                )
                venue.sports_items = [
                    VenueSport(sport_type=sport)
                    for sport in spec["sports"]
                ]
                db.add(venue)
                db.flush()
            else:
                existing_sports = {item.sport_type for item in venue.sports_items}
                target_sports = set(spec["sports"])
                if existing_sports != target_sports:
                    venue.sports_items = [
                        VenueSport(sport_type=sport)
                        for sport in spec["sports"]
                    ]
            venues.append(venue)

        # ---- Events, idempotent ----
        now = datetime.utcnow()
        event_specs = [
            {
                "venue_id": venues[0].id,
                "manager_id": managers[0].id,
                "title": "Турнир по мини-футболу",
                "description": "Любительский турнир 5x5, минимум 4 команды.",
                "sport_type": SportType.FOOTBALL.value,
                "start_time": now + timedelta(days=1, hours=10),
                "end_time": now + timedelta(days=1, hours=14),
                "price_per_person": 500,
                "capacity": 40,
                "status": EventStatus.PUBLISHED.value,
            },
            {
                "venue_id": venues[0].id,
                "manager_id": managers[1].id,
                "title": "Ночная лига по баскетболу",
                "description": "Серия вечерних матчей по баскетболу 3x3.",
                "sport_type": SportType.BASKETBALL.value,
                "start_time": now + timedelta(days=2, hours=19),
                "end_time": now + timedelta(days=2, hours=23),
                "price_per_person": 700,
                "capacity": 30,
                "status": EventStatus.PUBLISHED.value,
            },
            {
                "venue_id": venues[1].id,
                "manager_id": managers[0].id,
                "title": "Утренняя йога",
                "description": "Занятие йогой для начинающих, коврики включены.",
                "sport_type": SportType.YOGA.value,
                "start_time": now + timedelta(days=1, hours=8),
                "end_time": now + timedelta(days=1, hours=9, minutes=30),
                "price_per_person": 300,
                "capacity": 20,
                "status": EventStatus.PUBLISHED.value,
            },
            {
                "venue_id": venues[1].id,
                "manager_id": managers[1].id,
                "title": "Тренировка по кроссфиту",
                "description": "Интенсивная круговая тренировка, опыт обязателен.",
                "sport_type": SportType.CROSSFIT.value,
                "start_time": now + timedelta(days=3, hours=18),
                "end_time": now + timedelta(days=3, hours=19),
                "price_per_person": 600,
                "capacity": 15,
                "status": EventStatus.PUBLISHED.value,
            },
        ]
        for spec in event_specs:
            exists = (
                db.query(Event)
                .filter(
                    Event.title == spec["title"],
                    Event.venue_id == spec["venue_id"],
                    Event.manager_id == spec["manager_id"],
                )
                .first()
            )
            if not exists:
                db.add(Event(**spec))

        db.commit()
        print("DB seeded successfully (idempotent).")
    except Exception as e:
        db.rollback()
        print("Seed failed:", e)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
