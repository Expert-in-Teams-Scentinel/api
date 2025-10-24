from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.sensor import Sensor


def create_sensor(
    db: Session,
    name: str,
    kind: str,
    room_id: Optional[int] = None,
    meta: Optional[dict] = None,
) -> Sensor:
    """Create a new sensor."""
    sensor = Sensor(name=name, kind=kind, room_id=room_id, meta=meta or {})
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor


def get_sensor(db: Session, sensor_id: int) -> Optional[Sensor]:
    """Get a sensor by ID."""
    stmt = select(Sensor).where(Sensor.id == sensor_id)
    return db.execute(stmt).scalar_one_or_none()


def get_all_sensors(db: Session) -> list[Sensor]:
    """Get all sensors."""
    stmt = select(Sensor)
    return list(db.execute(stmt).scalars().all())