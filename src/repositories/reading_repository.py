from datetime import datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from supabase._async.client import AsyncClient

from ..models import Reading, Sensor

# Supabase Read


async def get_reading_by_id_supabase(
    supabase: AsyncClient, reading_id: int
) -> Optional[dict]:
    """Get a reading by ID from Supabase."""
    result = await supabase.table("readings").select("*").eq("id", reading_id).execute()
    return result.data[0] if result.data else None


async def list_readings_supabase(
    supabase: AsyncClient,
    since_ts: Optional[datetime] = None,
    until_ts: Optional[datetime] = None,
    sensor_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    order: str = "asc",
) -> tuple[list[dict], int]:
    """List readings from Supabase with pagination and filters."""
    query = supabase.table("readings").select("*", count="exact")

    if since_ts:
        query = query.gte("ts", since_ts.isoformat())
    if until_ts:
        query = query.lt("ts", until_ts.isoformat())
    if sensor_id is not None:
        query = query.eq("sensor_id", sensor_id)

    query = query.order("ts", desc=(order.lower() == "desc"))
    query = query.range(offset, offset + limit - 1)

    result = await query.execute()
    return result.data, result.count or 0


async def get_latest_reading_supabase(
    supabase: AsyncClient, sensor_id: Optional[int] = None
) -> list[dict]:
    """Get latest reading per sensor from Supabase."""
    # Supabase doesn't have native group by, so we fetch recent readings and dedupe
    query = supabase.table("readings").select("*").order("ts", desc=True).limit(1000)

    if sensor_id is not None:
        query = query.eq("sensor_id", sensor_id)

    result = await query.execute()

    # Dedupe to get latest per sensor
    latest_by_sensor = {}
    for reading in result.data:
        sid = reading["sensor_id"]
        if sid not in latest_by_sensor:
            latest_by_sensor[sid] = reading

    # Return in the expected format
    return [
        {"sensor_id": sid, "latest_reading": reading}
        for sid, reading in latest_by_sensor.items()
    ]


async def get_rolling_averages_supabase(
    supabase: AsyncClient,
    metric_name: str,
    since_ts: Optional[datetime] = None,
    until_ts: Optional[datetime] = None,
    sensor_id: Optional[int] = None,
) -> list[dict]:
    """Calculate rolling averages for a metric from Supabase."""
    query = supabase.table("readings").select("*")

    if since_ts:
        query = query.gte("ts", since_ts.isoformat())
    if until_ts:
        query = query.lt("ts", until_ts.isoformat())
    if sensor_id is not None:
        query = query.eq("sensor_id", sensor_id)

    result = await query.execute()

    # Group by sensor and calculate averages
    sensor_values: dict[int, list[float]] = {}
    for reading in result.data:
        sid = reading["sensor_id"]
        metrics = reading.get("metrics", {})
        if metric_name in metrics:
            value = metrics[metric_name]
            if isinstance(value, (int, float)):
                if sid not in sensor_values:
                    sensor_values[sid] = []
                sensor_values[sid].append(float(value))

    # Calculate averages
    return [
        {
            "sensor_id": sid,
            "metric": metric_name,
            "average": sum(values) / len(values) if values else None,
        }
        for sid, values in sensor_values.items()
    ]


# Supabase Write


async def create_ml_reading_supabase(
    supabase: AsyncClient, sensor_id: int, ts: datetime, metrics: dict
) -> dict:
    """Insert single ML reading to Supabase (production data)."""
    data = {"sensor_id": sensor_id, "ts": ts.isoformat(), "metrics": metrics}
    result = await supabase.table("readings").insert(data).execute()
    return result.data[0]


async def bulk_create_ml_readings_supabase(
    supabase: AsyncClient, readings_data: list[dict]
) -> int:
    """Bulk insert ML readings to Supabase. Returns count of inserted readings."""
    data = [
        {
            "sensor_id": r["sensor_id"],
            "ts": r["ts"].isoformat() if isinstance(r["ts"], datetime) else r["ts"],
            "metrics": r["metrics"],
        }
        for r in readings_data
    ]
    result = await supabase.table("readings").insert(data).execute()
    return len(result.data)


async def create_training_reading_postgres(
    db: AsyncSession, sensor_id: int, ts: datetime, metrics: dict
) -> Reading:
    """Insert single training reading to Postgres (training data)."""
    reading = Reading(sensor_id=sensor_id, ts=ts, metrics=metrics)
    db.add(reading)
    await db.commit()
    await db.refresh(reading)
    return reading


async def bulk_create_training_readings_postgres(
    db: AsyncSession, readings_data: list[dict]
) -> int:
    """Bulk insert training readings to Postgres. Returns count of inserted readings."""
    readings = [
        Reading(
            sensor_id=data["sensor_id"],
            ts=data["ts"],
            metrics=data["metrics"],
        )
        for data in readings_data
    ]
    db.add_all(readings)
    await db.commit()
    return len(readings)


# Sync Repository


def create_reading(db: Session, sensor_id: int, ts: datetime, metrics: dict) -> Reading:
    """Create a single sensor reading."""
    reading = Reading(sensor_id=sensor_id, ts=ts, metrics=metrics)
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


def bulk_create_readings(db: Session, readings_data: list[dict]) -> int:
    """Bulk create multiple readings. Returns count of inserted readings."""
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


async def get_training_readings(db: AsyncSession) -> list[Reading]:
    """Get all readings that have a label in metrics (training data)."""
    stmt = select(Reading)
    result = await db.execute(stmt)
    readings = result.scalars().all()

    # Filter for those with 'action' in metrics
    training_readings = [r for r in readings if r.metrics and "action" in r.metrics]
    return training_readings
