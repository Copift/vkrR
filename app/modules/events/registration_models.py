from sqlalchemy import Column, Integer, ForeignKey, String, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base import Base
from app.modules.events.enums import PaymentStatus, RegistrationStatus, SportType


class EventRegistration(Base):
    __tablename__ = "event_registrations"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    status = Column(String, default=RegistrationStatus.ACTIVE.value, index=True)
    attended_at = Column(DateTime, nullable=True, index=True)
    payment_status = Column(String, default=PaymentStatus.UNPAID.value, index=True)
    paid_amount = Column(Integer, nullable=True)
    paid_at = Column(DateTime, nullable=True, index=True)
    payment_note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    event = relationship("Event", back_populates="registrations")
    user = relationship("User")

    @property
    def user_full_name(self) -> str | None:
        if not self.user:
            return None
        return self.user.full_name

    @property
    def event_title(self) -> str | None:
        if not self.event:
            return None
        return self.event.title

    @property
    def event_sport_type(self) -> SportType | None:
        if not self.event:
            return None
        return self.event.sport_type

    @property
    def event_start_time(self):
        if not self.event:
            return None
        return self.event.start_time

    @property
    def event_description(self) -> str | None:
        if not self.event:
            return None
        return self.event.description
