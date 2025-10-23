from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.reading import Reading


def create_reading(db: Session, sensor_id: int, ts: str, metrics: dict) -> Reading:
    """Create a single sensor reading."""
    reading = Reading(sensor_id=sensor_id, ts=ts, metrics=metrics)
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


def bulk_create_readings(db: Session, readings_data: list[dict]) -> int:
    """
    Bulk create multiple readings.

    Args:
        readings_data: List of dicts with keys: sensor_id, ts, metrics

    Returns:
        Number of readings inserted
    """
    readings = [
        Reading(sensor_id=data["sensor_id"], ts=data["ts"], metrics=data["metrics"])
        for data in readings_data
    ]
    db.add_all(readings)
    db.commit()
    return len(readings)


def list_readings_since(
    db: Session, since_ts: str, sensor_id: Optional[int] = None
) -> list[Reading]:
    """
    List readings since a given timestamp.

    Args:
        since_ts: ISO 8601 timestamp string
        sensor_id: Optional sensor ID filter

    Returns:
        List of Reading objects
    """
    stmt = select(Reading).where(Reading.ts >= since_ts)

    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    stmt = stmt.order_by(Reading.ts.asc())

    return list(db.execute(stmt).scalars().all())
