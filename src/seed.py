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
            "tvoc_ppb": 250,
            "eco2_ppm": 600,
            "h2s_ppb": 5,
            "nh3_ppb": 10,
            "temp_c": 22.0,
            "rh_pct": 45.0,
        },
    )
    reading2 = Reading(
        sensor_id=sensor2.id,
        ts="2025-10-22T10:00:00Z",
        metrics={"wetness_pct": 15, "battery_pct": 90, "rssi_dBm": -50},
    )
    reading3 = Reading(
        sensor_id=sensor1.id,
        ts="2025-10-22T10:05:00Z",
        metrics={
            "tvoc_ppb": 280,
            "eco2_ppm": 620,
            "h2s_ppb": 6,
            "nh3_ppb": 12,
            "temp_c": 22.2,
            "rh_pct": 46.0,
        },
    )
    reading4 = Reading(
        sensor_id=sensor2.id,
        ts="2025-10-22T10:05:00Z",
        metrics={"wetness_pct": 18, "battery_pct": 89, "rssi_dBm": -52},
    )
    reading5 = Reading(
        sensor_id=sensor3.id,
        ts="2025-10-22T10:05:00Z",
        metrics={"wetness_pct": 12, "battery_pct": 92, "rssi_dBm": -48},
    )
    db.add_all([reading1, reading2, reading3, reading4, reading5])

    db.commit()
