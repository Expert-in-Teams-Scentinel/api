"""Database seeding utility to populate initial data."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.reading import Reading
from models.room import Room
from models.sensor import Sensor


def seed_database(db: Session) -> None:
    """Seed the database with dummy data if empty."""

    # Check if data already exists
    stmt = select(Room)
    existing_rooms = db.execute(stmt).first()
    if existing_rooms:
        return  # Already seeded

    # Create rooms
    room1 = Room(name="Room 101")
    room2 = Room(name="Room 102")
    db.add_all([room1, room2])
    db.flush()

    # Create sensors
    sensor1 = Sensor(
        name="Room 101 E-Nose",
        kind="room_enose",
        room_id=room1.id,
        meta={"location": "ceiling_center"},
    )
    sensor2 = Sensor(
        name="Room 101 Secondary Sensor",
        kind="secondary_sensor",
        room_id=room1.id,
        meta={"device_model": "ClipSense v2"},
    )
    sensor3 = Sensor(
        name="Room 102 E-Nose",
        kind="room_enose",
        room_id=room2.id,
        meta={"location": "ceiling_center"},
    )
    sensor4 = Sensor(
        name="Room 102 Secondary Sensor",
        kind="secondary_sensor",
        room_id=room2.id,
        meta={"device_model": "ClipSense v2"},
    )
    db.add_all([sensor1, sensor2, sensor3, sensor4])
    db.flush()

    # Create sample readings
    reading1 = Reading(
        sensor_id=sensor1.id,
        ts="2025-10-22T10:00:00Z",
        metrics={
            "data1": 250,
            "data2": 600,
            "data3": 800,
            "data4": 1200,
            "data5": 900,
            "action": 0,
        },
    )
    reading2 = Reading(
        sensor_id=sensor2.id,
        ts="2025-10-22T10:00:00Z",
        metrics={
            "data1": 150,
            "data2": 500,
            "data3": 700,
            "data4": 1100,
            "data5": 800,
            "action": 1,
        },
    )
    reading3 = Reading(
        sensor_id=sensor1.id,
        ts="2025-10-22T10:05:00Z",
        metrics={
            "data1": 280,
            "data2": 620,
            "data3": 820,
            "data4": 1220,
            "data5": 920,
            "action": 2,
        },
    )
    reading4 = Reading(
        sensor_id=sensor2.id,
        ts="2025-10-22T10:05:00Z",
        metrics={
            "data1": 180,
            "data2": 520,
            "data3": 720,
            "data4": 1120,
            "data5": 820,
            "action": 1,
        },
    )
    reading5 = Reading(
        sensor_id=sensor3.id,
        ts="2025-10-22T10:05:00Z",
        metrics={
            "data1": 120,
            "data2": 480,
            "data3": 680,
            "data4": 1080,
            "data5": 780,
            "action": 0,
        },
    )
    db.add_all([reading1, reading2, reading3, reading4, reading5])

    db.commit()
