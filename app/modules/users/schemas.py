from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

from app.modules.users.enums import UserRole


class UserBase(BaseModel):
    email: str
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None


class UserCreate(UserBase):
    email: EmailStr
    password: str


class UserOut(UserBase):
    id: int
    role: UserRole
    is_active: bool
    rating_avg: float = 0.0
    rating_count: int = 0

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserActiveUpdate(BaseModel):
    is_active: bool


class UserRatingCreate(BaseModel):
    target_user_id: int
    score: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class UserRatingOut(BaseModel):
    id: int
    rater_user_id: int
    target_user_id: int
    score: int
    comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AuditLogOut(BaseModel):
    id: int
    actor_user_id: int
    actor_user_email: Optional[str] = None
    target_user_id: Optional[int] = None
    target_user_email: Optional[str] = None
    action: str
    details: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ProfileStatsOut(BaseModel):
    attended_count: int
    total_spent: int


class UserList(BaseModel):
    items: List[UserOut]
    total: int


class AuditLogList(BaseModel):
    items: List[AuditLogOut]
    total: int


class VKAuthStartOut(BaseModel):
    auth_url: str
    state: str


class VKAuthCodeIn(BaseModel):
    code: str
    state: str
    device_id: Optional[str] = None


class VKAccessTokenIn(BaseModel):
    access_token: str
