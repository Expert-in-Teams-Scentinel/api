from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import (
    Mapped,
    declarative_mixin,
    declared_attr,
    mapped_column,
    relationship,
)

if TYPE_CHECKING:
    from .sensor import Sensor


@declarative_mixin
class ReadingBase:
    """Reading base - sensor reading with timestamp and metrics."""

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id"), nullable=False)
    ts: Mapped[str] = mapped_column(String(50), nullable=False)  # ISO 8601 timestamp
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Shared relationship
    @declared_attr
    def sensor(cls) -> Mapped["Sensor"]:
        return relationship("Sensor")
