from enum import Enum


class SportType(str, Enum):
    FOOTBALL = "football"
    BASKETBALL = "basketball"
    VOLLEYBALL = "volleyball"
    TENNIS = "tennis"
    TABLE_TENNIS = "table_tennis"
    BADMINTON = "badminton"
    SWIMMING = "swimming"
    RUNNING = "running"
    CYCLING = "cycling"
    YOGA = "yoga"
    CROSSFIT = "crossfit"
    PILATES = "pilates"
    STRETCHING = "stretching"
    HOCKEY = "hockey"
    BOXING = "boxing"
    MMA = "mma"
    DANCE = "dance"
    CHESS = "chess"
    OTHER = "other"


class EventStatus(str, Enum):
    DRAFT = "draft"
    PENDING_MODERATION = "pending_moderation"
    PUBLISHED = "published"
    REJECTED_MODERATION = "rejected_moderation"
    CANCELLED = "cancelled"


class RegistrationStatus(str, Enum):
    ACTIVE = "active"
    WAITLIST = "waitlist"
    ATTENDED = "attended"
    CANCELLED = "cancelled"


class PaymentStatus(str, Enum):
    UNPAID = "unpaid"
    PAID = "paid"


class EventSortBy(str, Enum):
    START_TIME = "start_time"
    PRICE = "price_per_person"
    CAPACITY = "capacity"
    CREATED_AT = "created_at"


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"
