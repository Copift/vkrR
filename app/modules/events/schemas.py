from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime
from typing import Optional, List

from app.modules.events.enums import (
    EventStatus,
    PaymentStatus,
    RegistrationStatus,
    SportType,
)


class EventBase(BaseModel):
    venue_id: int
    title: str
    description: Optional[str] = None
    sport_type: SportType
    start_time: datetime
    end_time: datetime
    price_per_person: int = Field(ge=0)
    capacity: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time")
        return self


class EventCreate(EventBase):
    recurrence_days: Optional[List[int]] = None
    recurrence_weeks: Optional[int] = Field(default=None, ge=1)
    recurrence_until: Optional[datetime] = None

    @field_validator("recurrence_days")
    @classmethod
    def validate_recurrence_days(cls, value: Optional[List[int]]):
        if value is None:
            return value
        if not value:
            raise ValueError("recurrence_days cannot be empty")
        for day in value:
            if day < 0 or day > 6:
                raise ValueError("recurrence_days must contain values from 0 to 6")
        return sorted(set(value))

    @model_validator(mode="after")
    def validate_recurrence_config(self):
        has_days = bool(self.recurrence_days)
        has_weeks = self.recurrence_weeks is not None
        has_until = self.recurrence_until is not None

        if has_weeks and has_until:
            raise ValueError(
                "recurrence_weeks and recurrence_until cannot be used together"
            )

        if has_days and not (has_weeks or has_until):
            raise ValueError(
                "recurrence_days requires recurrence_weeks or recurrence_until"
            )
        if not has_days and (has_weeks or has_until):
            raise ValueError(
                "recurrence_weeks/recurrence_until requires recurrence_days"
            )
        if self.recurrence_until and self.recurrence_until < self.start_time:
            raise ValueError("recurrence_until must not be earlier than start_time")
        return self


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    sport_type: Optional[SportType] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    price_per_person: Optional[int] = Field(default=None, ge=0)
    capacity: Optional[int] = Field(default=None, ge=1)
    status: Optional[EventStatus] = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("end_time must be later than start_time")
        return self


class EventOut(EventBase):
    id: int
    manager_id: int
    status: EventStatus
    moderation_reason: Optional[str] = None
    moderation_due_at: Optional[datetime] = None
    moderated_at: Optional[datetime] = None
    created_at: datetime
    registered_count: Optional[int] = 0
    my_registration_status: Optional[RegistrationStatus] = None

    class Config:
        from_attributes = True


class EventList(BaseModel):
    items: List[EventOut]
    total: int


class EventRegistrationOut(BaseModel):
    id: int
    event_id: int
    user_id: int
    user_full_name: Optional[str] = None
    event_title: Optional[str] = None
    event_sport_type: Optional[SportType] = None
    event_start_time: Optional[datetime] = None
    event_description: Optional[str] = None
    status: RegistrationStatus
    attended_at: Optional[datetime] = None
    payment_status: PaymentStatus
    paid_amount: Optional[int] = None
    paid_at: Optional[datetime] = None
    payment_note: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EventRegistrationSummary(BaseModel):
    attended_count: int
    paid_count: int
    unpaid_attended_count: int
    expected_amount: int
    collected_amount: int
    outstanding_amount: int


class EventRegistrationList(BaseModel):
    items: List[EventRegistrationOut]
    total: int
    summary: Optional[EventRegistrationSummary] = None


class EventModerationLogOut(BaseModel):
    id: int
    event_id: int
    actor_user_id: Optional[int] = None
    actor_user_email: Optional[str] = None
    action: str
    reason: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EventModerationLogList(BaseModel):
    items: List[EventModerationLogOut]
    total: int


class CollectPaymentIn(BaseModel):
    amount: Optional[int] = None
    note: Optional[str] = None


class ManagerAddRegistrationIn(BaseModel):
    user_id: int


class ModerationDecisionIn(BaseModel):
    reason: Optional[str] = None
