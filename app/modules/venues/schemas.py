from pydantic import BaseModel, field_validator
from typing import Optional, List

from app.modules.events.enums import SportType


class VenueBase(BaseModel):
    name: str
    address: str
    description: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    sports: Optional[List[SportType]] = None
    is_active: Optional[bool] = True

    @field_validator("sports")
    @classmethod
    def normalize_sports(cls, value: Optional[List[SportType]]):
        if value is None:
            return value
        seen: set[SportType] = set()
        normalized: list[SportType] = []
        for item in value:
            if item in seen:
                continue
            seen.add(item)
            normalized.append(item)
        return normalized


class VenueCreate(VenueBase):
    pass


class VenueUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    sports: Optional[List[SportType]] = None
    is_active: Optional[bool] = None

    @field_validator("sports")
    @classmethod
    def normalize_sports(cls, value: Optional[List[SportType]]):
        if value is None:
            return value
        seen: set[SportType] = set()
        normalized: list[SportType] = []
        for item in value:
            if item in seen:
                continue
            seen.add(item)
            normalized.append(item)
        return normalized


class VenueOut(VenueBase):
    city: str
    id: int

    class Config:
        from_attributes = True


class VenueList(BaseModel):
    items: List[VenueOut]
    total: int
