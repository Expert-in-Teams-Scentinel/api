from datetime import datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Reading, Sensor


def create_reading(db: Session, sensor_id: int, ts: datetime, metrics: dict) -> Reading:
    """Create a single sensor reading. Auto-creates sensor if missing."""
    # Check if sensor exists
    sensor = db.get(Sensor, sensor_id)
    if not sensor:
        # Create sensor if it doesn't exist
        # We need default values for name and kind since they are not nullable
        sensor = Sensor(
            id=sensor_id,
            name=f"Unknown Sensor {sensor_id}",
            kind="room_enose",  # Default kind
            meta={},
        )
        db.add(sensor)
        db.commit()

    reading = Reading(sensor_id=sensor_id, ts=ts, metrics=metrics)
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


def bulk_create_readings(db: Session, readings_data: list[dict]) -> int:
    """Bulk create multiple readings. Returns count of inserted readings."""
    # Identify all unique sensor_ids in the input
    sensor_ids = {data["sensor_id"] for data in readings_data}

    # Find which ones already exist
    existing_sensors = (
        db.execute(select(Sensor.id).where(Sensor.id.in_(sensor_ids))).scalars().all()
    )
    existing_sensor_ids = set(existing_sensors)

    # Determine missing sensor IDs
    missing_sensor_ids = sensor_ids - existing_sensor_ids

    # Create missing sensors
    if missing_sensor_ids:
        new_sensors = [
            Sensor(
                id=sid,
                name=f"Unknown Sensor {sid}",
                kind="room_enose",
                meta={},
            )
            for sid in missing_sensor_ids
        ]
        db.add_all(new_sensors)
        db.commit()

    readings = [
        Reading(
            sensor_id=data["sensor_id"],
            ts=data["ts"],
            metrics=data["metrics"],
        )
        for data in readings_data
    ]
    db.add_all(readings)
    db.commit()
    return len(readings)


def list_readings_paginated(
    db: Session,
    since_ts: Optional[datetime] = None,
    until_ts: Optional[datetime] = None,
    sensor_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    order: str = "asc",
) -> tuple[list[Reading], int]:
    """List readings with pagination and filters. Returns (readings, total_count)."""
    stmt = select(Reading)

    if since_ts:
        stmt = stmt.where(Reading.ts >= since_ts)
    if until_ts:
        stmt = stmt.where(Reading.ts < until_ts)
    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    # Need total count before applying limit/offset for pagination metadata
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.execute(count_stmt).scalar_one()

    if order.lower() == "desc":
        stmt = stmt.order_by(Reading.ts.desc())
    else:
        stmt = stmt.order_by(Reading.ts.asc())

    stmt = stmt.limit(limit).offset(offset)

    readings = list(db.execute(stmt).scalars().all())
    return readings, total


def get_latest_reading_per_sensor(
    db: Session, sensor_id: Optional[int] = None
) -> list[dict]:
    """Get the most recent reading for each sensor."""
    subq = (
        select(
            Reading.sensor_id,
            func.max(Reading.ts).label("max_ts"),
        )
        .group_by(Reading.sensor_id)
        .subquery()
    )

    stmt = (
        select(Reading, Sensor)
        .join(subq, Reading.sensor_id == subq.c.sensor_id)
        .join(Sensor, Reading.sensor_id == Sensor.id)
        .where(Reading.ts == subq.c.max_ts)
    )

    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    results = db.execute(stmt).all()

    return [
        {
            "sensor_id": sensor.id,
            "sensor_name": sensor.name,
            "latest_reading": reading,
        }
        for reading, sensor in results
    ]


def get_rolling_averages(
    db: Session,
    metric_name: str,
    since_ts: Optional[datetime] = None,
    until_ts: Optional[datetime] = None,
    sensor_id: Optional[int] = None,
) -> list[dict]:
    """Calculate rolling averages for a specific metric."""
    stmt = select(Reading, Sensor).join(Sensor, Reading.sensor_id == Sensor.id)

    if since_ts:
        stmt = stmt.where(Reading.ts >= since_ts)
    if until_ts:
        stmt = stmt.where(Reading.ts < until_ts)
    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    results = db.execute(stmt).all()

    sensor_data = {}
    for reading, sensor in results:
        if sensor.id not in sensor_data:
            sensor_data[sensor.id] = {
                "sensor_id": sensor.id,
                "sensor_name": sensor.name,
                "values": [],
                "timestamps": [],
            }

        if metric_name in reading.metrics:
            try:
                value = float(reading.metrics[metric_name])
                sensor_data[sensor.id]["values"].append(value)
                sensor_data[sensor.id]["timestamps"].append(reading.ts)
            except (ValueError, TypeError):
                # Silently skip - not all metrics are numeric, and that's expected
                pass

    averages = []
    for sensor_id, data in sensor_data.items():
        if data["values"]:
            averages.append(
                {
                    "sensor_id": data["sensor_id"],
                    "sensor_name": data["sensor_name"],
                    "metric_name": metric_name,
                    "average": sum(data["values"]) / len(data["values"]),
                    "count": len(data["values"]),
                    "start_time": min(data["timestamps"]),
                    "end_time": max(data["timestamps"]),
                }
            )

    return averages


def list_readings_since(
    db: Session, since_ts: str, sensor_id: Optional[int] = None
) -> list[Reading]:
    """List readings since a given timestamp."""
    stmt = select(Reading).where(Reading.ts >= since_ts)

    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    stmt = stmt.order_by(Reading.ts.asc())

    return list(db.execute(stmt).scalars().all())


def get_reading_by_id(db: Session, reading_id: int) -> Optional[Reading]:
    """Get a reading by ID."""
    return db.get(Reading, reading_id)


def list_training_readings(
    db: Session,
    since_ts: Optional[str] = None,
    sensor_id: Optional[int] = None,
) -> list[Reading]:
    """List readings that are marked as training data."""
    stmt = select(Reading)

    if since_ts:
        stmt = stmt.where(Reading.ts >= since_ts)

    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    stmt = stmt.order_by(Reading.ts.asc())

    # Filter in Python to ensure consistent handling of JSON boolean values
    # across different database backends (SQLite vs Postgres).
    all_readings = db.execute(stmt).scalars().all()
    return [r for r in all_readings if r.metrics.get("training") is True]


def get_total_readings_count(db: Session) -> int:
    """Get the total count of all readings in the database."""
    stmt = select(func.count()).select_from(Reading)
    return db.execute(stmt).scalar_one()


def list_readings_with_action(
    db: Session,
    since_ts: Optional[datetime] = None,
    until_ts: Optional[datetime] = None,
    sensor_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    order: str = "asc",
) -> tuple[list[Reading], int]:
    """List readings where action is not 'no_action'. Returns (readings, total_count)."""
    stmt = select(Reading)

    if since_ts:
        stmt = stmt.where(Reading.ts >= since_ts)
    if until_ts:
        stmt = stmt.where(Reading.ts < until_ts)
    if sensor_id is not None:
        stmt = stmt.where(Reading.sensor_id == sensor_id)

    # Get all readings that match the filters (before action filtering)
    all_readings = db.execute(stmt).scalars().all()
    
    # Filter in Python to handle JSON field filtering across different databases
    # and to handle both string "no_action" and numeric action values
    filtered_readings = [
        r for r in all_readings 
        if r.metrics.get("action") not in ["no_action", None]
    ]
    
    total = len(filtered_readings)

    # Apply ordering
    if order.lower() == "desc":
        filtered_readings.sort(key=lambda r: r.ts, reverse=True)
    else:
        filtered_readings.sort(key=lambda r: r.ts)

    # Apply pagination
    paginated_readings = filtered_readings[offset:offset + limit]
    
    return paginated_readings, total


def list_readings_greater_than_id(db: Session, reading_id: int) -> list[Reading]:
    """List all readings with ID greater than the specified reading_id."""
    stmt = select(Reading).where(Reading.id > reading_id).order_by(Reading.id.asc())
    return list(db.execute(stmt).scalars().all())


def list_readings_by_sensor(db: Session, sensor_id: int) -> list[Reading]:
    """List all readings for a specific sensor."""
    stmt = select(Reading).where(Reading.sensor_id == sensor_id).order_by(Reading.ts.asc())
    return list(db.execute(stmt).scalars().all())
