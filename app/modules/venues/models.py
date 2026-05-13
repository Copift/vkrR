from sqlalchemy import (
    Boolean,
    Column,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base import Base
from app.modules.events.enums import SportType


class Venue(Base):
    __tablename__ = "venues"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False, index=True)
    address = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)

    latitude = Column(String, nullable=True)
    longitude = Column(String, nullable=True)

    description = Column(Text, nullable=True)

    is_active = Column(Boolean, default=True, index=True)

    events = relationship("Event", back_populates="venue")
    sports_items = relationship(
        "VenueSport",
        back_populates="venue",
        cascade="all, delete-orphan",
    )

    @property
    def sports(self) -> list[SportType]:
        return [item.sport_type for item in self.sports_items]


class VenueSport(Base):
    __tablename__ = "venue_sports"
    __table_args__ = (UniqueConstraint("venue_id", "sport_type", name="uq_venue_sports_pair"),)

    id = Column(Integer, primary_key=True, index=True)
    venue_id = Column(Integer, ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True)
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

    venue = relationship("Venue", back_populates="sports_items")
