from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base import Base
from app.modules.events.enums import EventStatus, SportType


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    venue_id = Column(Integer, ForeignKey("venues.id"), nullable=False, index=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    sport_type = Column(
        SAEnum(
            SportType,
            name="sport_type_enum",
            values_callable=lambda items: [item.value for item in items],
            native_enum=True,
            create_constraint=True,
        ),
        nullable=False,
        index=True,
    )

    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)

    price_per_person = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)

    status = Column(String, default=EventStatus.PENDING_MODERATION.value, index=True)
    moderation_reason = Column(Text, nullable=True)
    moderation_due_at = Column(DateTime, nullable=True, index=True)
    moderated_at = Column(DateTime, nullable=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    venue = relationship("Venue", back_populates="events")
    manager = relationship("User")
    registrations = relationship("EventRegistration", back_populates="event")
    moderation_logs = relationship(
        "EventModerationLog",
        back_populates="event",
        order_by="EventModerationLog.created_at.desc()",
    )


class EventModerationLog(Base):
    __tablename__ = "event_moderation_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String, nullable=False, index=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    event = relationship("Event", back_populates="moderation_logs")
    actor = relationship("User", foreign_keys=[actor_user_id])

    @property
    def actor_user_email(self) -> str | None:
        if not self.actor:
            return None
        return self.actor.email

#
# class EventRegistration(Base):
#     __tablename__ = "event_registrations"
#     extend_existing = True
#     id = Column(Integer, primary_key=True, index=True)
#     event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
#     user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
#
#     created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
#
#     event = relationship("Event", back_populates="registrations")
#     user = relationship("User")
