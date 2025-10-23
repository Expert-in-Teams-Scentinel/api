from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .sensor import Sensor


class Reading(Base):
    """Reading model - sensor reading with timestamp and metrics."""

    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id"), nullable=False)
    ts: Mapped[str] = mapped_column(String(50), nullable=False)  # ISO 8601 timestamp
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Relationships
    sensor: Mapped["Sensor"] = relationship(back_populates="readings")
