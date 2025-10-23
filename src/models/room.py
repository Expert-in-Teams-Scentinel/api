from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .sensor import Sensor


class Room(Base):
    """Room model - represents a physical room."""

    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    sensors: Mapped[list["Sensor"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )
