from datetime import datetime, timedelta

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.modules.events.enums import EventStatus, PaymentStatus, RegistrationStatus, SportType
from app.modules.events.models import Event
from app.modules.users.enums import UserRole
from app.modules.users.models import User
from app.modules.venues.models import Venue


def _auth_headers(user_id: int) -> dict[str, str]:
    token = create_access_token(str(user_id))
    return {"Authorization": f"Bearer {token}"}


def _create_user(db_session, email: str, role: UserRole = UserRole.USER) -> User:
    user = User(
        email=email,
        hashed_password=hash_password("pass12345"),
        role=role.value,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _create_venue(db_session, name: str = "Arena") -> Venue:
    venue = Venue(
        name=name,
        address="Main st",
        city=settings.PROJECT_CITY,
        is_active=True,
    )
    db_session.add(venue)
    db_session.commit()
    db_session.refresh(venue)
    return venue


def _create_event(db_session, manager_id: int, venue_id: int, capacity: int = 1) -> Event:
    now = datetime.utcnow()
    event = Event(
        venue_id=venue_id,
        manager_id=manager_id,
        title="Morning football",
        sport_type=SportType.FOOTBALL.value,
        start_time=now + timedelta(hours=1),
        end_time=now + timedelta(hours=2),
        price_per_person=1000,
        capacity=capacity,
        status=EventStatus.PUBLISHED.value,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


def test_attended_participant_keeps_capacity_slot(client, db_session):
    manager = _create_user(db_session, "manager@test.local", UserRole.MANAGER)
    user1 = _create_user(db_session, "u1@test.local")
    user2 = _create_user(db_session, "u2@test.local")
    venue = _create_venue(db_session)
    event = _create_event(db_session, manager.id, venue.id, capacity=1)

    reg1 = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(user1.id),
    )
    assert reg1.status_code == 200
    assert reg1.json()["status"] == RegistrationStatus.ACTIVE.value

    attend = client.post(
        f"/api/events/{event.id}/registrations/{reg1.json()['id']}/attend",
        headers=_auth_headers(manager.id),
    )
    assert attend.status_code == 200
    assert attend.json()["status"] == RegistrationStatus.ATTENDED.value

    reg2 = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(user2.id),
    )
    assert reg2.status_code == 200
    assert reg2.json()["status"] == RegistrationStatus.WAITLIST.value


def test_manager_can_add_user_to_event(client, db_session):
    manager = _create_user(db_session, "manager2@test.local", UserRole.MANAGER)
    target_user = _create_user(db_session, "target@test.local")
    venue = _create_venue(db_session, name="Hall")
    event = _create_event(db_session, manager.id, venue.id, capacity=10)

    added = client.post(
        f"/api/events/{event.id}/registrations/add",
        json={"user_id": target_user.id},
        headers=_auth_headers(manager.id),
    )
    assert added.status_code == 200
    assert added.json()["user_id"] == target_user.id

    duplicate = client.post(
        f"/api/events/{event.id}/registrations/add",
        json={"user_id": target_user.id},
        headers=_auth_headers(manager.id),
    )
    assert duplicate.status_code == 400
    assert "Already registered" in duplicate.json()["detail"]


def test_status_enum_validation(client, db_session):
    manager = _create_user(db_session, "manager3@test.local", UserRole.MANAGER)
    venue = _create_venue(db_session, name="Arena 3")
    event = _create_event(db_session, manager.id, venue.id, capacity=5)

    bad_update = client.put(
        f"/api/events/{event.id}",
        json={"status": "wrong_status"},
        headers=_auth_headers(manager.id),
    )
    assert bad_update.status_code == 422

    bad_filter = client.get(
        f"/api/events/{event.id}/registrations?status=not_real",
        headers=_auth_headers(manager.id),
    )
    assert bad_filter.status_code == 422

    bad_sport_filter = client.get("/api/events/?sport_type=not_real_sport")
    assert bad_sport_filter.status_code == 422


def test_payment_collection_summary(client, db_session):
    manager = _create_user(db_session, "manager4@test.local", UserRole.MANAGER)
    user = _create_user(db_session, "buyer@test.local")
    venue = _create_venue(db_session, name="Arena 4")
    event = _create_event(db_session, manager.id, venue.id, capacity=5)

    reg = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(user.id),
    )
    reg_id = reg.json()["id"]

    client.post(
        f"/api/events/{event.id}/registrations/{reg_id}/attend",
        headers=_auth_headers(manager.id),
    )
    paid = client.post(
        f"/api/events/{event.id}/registrations/{reg_id}/collect-payment",
        json={},
        headers=_auth_headers(manager.id),
    )
    assert paid.status_code == 200
    assert paid.json()["payment_status"] == PaymentStatus.PAID.value
    assert paid.json()["paid_amount"] == event.price_per_person

    listed = client.get(
        f"/api/events/{event.id}/registrations",
        headers=_auth_headers(manager.id),
    )
    assert listed.status_code == 200
    summary = listed.json()["summary"]
    assert summary["paid_count"] == 1
    assert summary["collected_amount"] == event.price_per_person
    assert summary["outstanding_amount"] == 0


def test_public_events_support_search_sort_and_pagination(client, db_session):
    manager = _create_user(db_session, "manager5@test.local", UserRole.MANAGER)
    venue = _create_venue(db_session, name="Arena Search")

    now = datetime.utcnow()
    seeded = [
        Event(
            venue_id=venue.id,
            manager_id=manager.id,
            title="Football basic",
            sport_type=SportType.FOOTBALL.value,
            start_time=now + timedelta(days=1),
            end_time=now + timedelta(days=1, hours=1),
            price_per_person=300,
            capacity=10,
            status=EventStatus.PUBLISHED.value,
        ),
        Event(
            venue_id=venue.id,
            manager_id=manager.id,
            title="Football pro",
            sport_type=SportType.FOOTBALL.value,
            start_time=now + timedelta(days=2),
            end_time=now + timedelta(days=2, hours=1),
            price_per_person=700,
            capacity=20,
            status=EventStatus.PUBLISHED.value,
        ),
        Event(
            venue_id=venue.id,
            manager_id=manager.id,
            title="Yoga class",
            sport_type=SportType.YOGA.value,
            start_time=now + timedelta(days=3),
            end_time=now + timedelta(days=3, hours=1),
            price_per_person=200,
            capacity=15,
            status=EventStatus.PUBLISHED.value,
        ),
    ]
    db_session.add_all(seeded)
    db_session.commit()

    filtered = client.get(f"/api/events/?sport_type={SportType.FOOTBALL.value}")
    assert filtered.status_code == 200
    items = filtered.json()["items"]
    assert len(items) >= 2
    assert all(item["sport_type"] == SportType.FOOTBALL.value for item in items)

    # Sorting by price descending.
    sorted_resp = client.get(
        "/api/events/?title=Football&sort_by=price_per_person&sort_order=desc&limit=2"
    )
    assert sorted_resp.status_code == 200
    sorted_items = sorted_resp.json()["items"]
    assert len(sorted_items) == 2
    assert sorted_items[0]["price_per_person"] >= sorted_items[1]["price_per_person"]

    # Pagination with explicit skip/limit.
    paged = client.get("/api/events/?sort_by=start_time&sort_order=asc&skip=1&limit=1")
    assert paged.status_code == 200
    assert len(paged.json()["items"]) == 1


def test_manager_can_create_recurring_events_until_date(client, db_session):
    manager = _create_user(db_session, "manager6@test.local", UserRole.MANAGER)
    venue = _create_venue(db_session, name="Arena Repeat")

    start = datetime.utcnow().replace(second=0, microsecond=0) + timedelta(days=1)
    end = start + timedelta(hours=1)
    until = start + timedelta(days=40)

    create_resp = client.post(
        "/api/events/",
        json={
            "venue_id": venue.id,
            "title": "Repeat football",
            "sport_type": SportType.FOOTBALL.value,
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "price_per_person": 500,
            "capacity": 12,
            "recurrence_days": [start.weekday()],
            "recurrence_until": until.isoformat(),
        },
        headers=_auth_headers(manager.id),
    )
    assert create_resp.status_code == 200

    created = (
        db_session.query(Event)
        .filter(Event.manager_id == manager.id, Event.title == "Repeat football")
        .all()
    )
    assert len(created) >= 5


def test_event_moderation_queue_and_decisions(client, db_session):
    manager = _create_user(db_session, "manager_moderation@test.local", UserRole.MANAGER)
    moderator = _create_user(db_session, "moderator@test.local", UserRole.ADMIN)
    attendee = _create_user(db_session, "attendee@test.local")
    venue = _create_venue(db_session, name="Arena Moderation")

    start = datetime.utcnow().replace(second=0, microsecond=0) + timedelta(days=1)
    end = start + timedelta(hours=1)
    create_resp = client.post(
        "/api/events/",
        json={
            "venue_id": venue.id,
            "title": "Needs moderation",
            "sport_type": SportType.FOOTBALL.value,
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "price_per_person": 700,
            "capacity": 10,
        },
        headers=_auth_headers(manager.id),
    )
    assert create_resp.status_code == 200
    event_id = create_resp.json()["id"]
    assert create_resp.json()["status"] == EventStatus.PENDING_MODERATION.value

    public_list = client.get("/api/events/")
    assert public_list.status_code == 200
    assert all(item["id"] != event_id for item in public_list.json()["items"])

    queue = client.get(
        "/api/events/moderation/queue",
        headers=_auth_headers(moderator.id),
    )
    assert queue.status_code == 200
    assert any(item["id"] == event_id for item in queue.json()["items"])

    reject = client.post(
        f"/api/events/{event_id}/moderation/reject",
        json={"reason": "Запрещенный контент"},
        headers=_auth_headers(moderator.id),
    )
    assert reject.status_code == 200
    assert reject.json()["status"] == EventStatus.REJECTED_MODERATION.value
    assert reject.json()["moderation_reason"] == "Запрещенный контент"

    recheck = client.post(
        f"/api/events/{event_id}/moderation/recheck",
        headers=_auth_headers(manager.id),
    )
    assert recheck.status_code == 200
    assert recheck.json()["status"] == EventStatus.PENDING_MODERATION.value

    approve = client.post(
        f"/api/events/{event_id}/moderation/approve",
        headers=_auth_headers(moderator.id),
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == EventStatus.PUBLISHED.value

    history = client.get(
        f"/api/events/{event_id}/moderation/history",
        headers=_auth_headers(manager.id),
    )
    assert history.status_code == 200
    actions = {item["action"] for item in history.json()["items"]}
    assert "submitted" in actions
    assert "rejected" in actions
    assert "recheck_requested" in actions
    assert "approved" in actions

    register = client.post(
        f"/api/events/{event_id}/register",
        headers=_auth_headers(attendee.id),
    )
    assert register.status_code == 200
    assert register.json()["status"] == RegistrationStatus.ACTIVE.value


def test_manager_update_event_requeues_moderation(client, db_session):
    manager = _create_user(db_session, "manager_update_mod@test.local", UserRole.MANAGER)
    attendee = _create_user(db_session, "attendee_update_mod@test.local")
    venue = _create_venue(db_session, name="Arena Update Moderation")
    event = _create_event(db_session, manager.id, venue.id, capacity=5)

    update_resp = client.put(
        f"/api/events/{event.id}",
        json={"title": "Updated title"},
        headers=_auth_headers(manager.id),
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == EventStatus.PENDING_MODERATION.value
    assert update_resp.json()["moderation_due_at"] is not None

    register = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(attendee.id),
    )
    assert register.status_code == 404


def test_manager_can_block_related_user_only(client, db_session):
    manager = _create_user(db_session, "manager_block@test.local", UserRole.MANAGER)
    related_user = _create_user(db_session, "related@test.local")
    unrelated_user = _create_user(db_session, "unrelated@test.local")
    venue = _create_venue(db_session, name="Arena Block")
    event = _create_event(db_session, manager.id, venue.id, capacity=5)

    reg = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(related_user.id),
    )
    assert reg.status_code == 200

    related_block = client.patch(
        f"/api/users/manager/users/{related_user.id}/active",
        json={"is_active": False},
        headers=_auth_headers(manager.id),
    )
    assert related_block.status_code == 200
    assert related_block.json()["is_active"] is False

    unrelated_block = client.patch(
        f"/api/users/manager/users/{unrelated_user.id}/active",
        json={"is_active": False},
        headers=_auth_headers(manager.id),
    )
    assert unrelated_block.status_code == 403


def test_user_and_manager_rating_flow(client, db_session):
    manager = _create_user(db_session, "manager_rate@test.local", UserRole.MANAGER)
    user = _create_user(db_session, "user_rate@test.local")
    venue = _create_venue(db_session, name="Arena Rating")
    event = _create_event(db_session, manager.id, venue.id, capacity=5)

    reg = client.post(
        f"/api/events/{event.id}/register",
        headers=_auth_headers(user.id),
    )
    assert reg.status_code == 200
    reg_id = reg.json()["id"]

    attend = client.post(
        f"/api/events/{event.id}/registrations/{reg_id}/attend",
        headers=_auth_headers(manager.id),
    )
    assert attend.status_code == 200

    user_rates_manager = client.post(
        "/api/users/ratings",
        json={"target_user_id": manager.id, "score": 5},
        headers=_auth_headers(user.id),
    )
    assert user_rates_manager.status_code == 200
    me_manager = client.get("/api/users/me", headers=_auth_headers(manager.id))
    assert me_manager.status_code == 200
    assert me_manager.json()["rating_count"] == 1
    assert float(me_manager.json()["rating_avg"]) == 5.0

    manager_rates_user = client.post(
        "/api/users/ratings",
        json={"target_user_id": user.id, "score": 4},
        headers=_auth_headers(manager.id),
    )
    assert manager_rates_user.status_code == 200
    me_user = client.get("/api/users/me", headers=_auth_headers(user.id))
    assert me_user.status_code == 200
    assert me_user.json()["rating_count"] == 1
    assert float(me_user.json()["rating_avg"]) == 4.0
