from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .reading import Reading
    from .room import Room


class Sensor(Base):
    """Sensor model - room e-nose or secondary sensor."""

    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "room_enose" or "secondary_sensor"
    room_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("rooms.id"), nullable=True
    )
    meta: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Relationships
    room: Mapped[Optional["Room"]] = relationship(back_populates="sensors")
    readings: Mapped[list["Reading"]] = relationship(
        back_populates="sensor", cascade="all, delete-orphan"
    )
