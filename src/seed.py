"""Database seeding utility to populate initial data."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.reading import Reading
from models.room import Room
from models.sensor import Sensor
import random
from datetime import datetime, timedelta


def seed_database(db: Session) -> None:
    """Seed the database with dummy data if empty."""

    # Check if data already exists
    stmt = select(Room)
    existing_rooms = db.execute(stmt).first()
    if existing_rooms:
        return  # Already seeded

    # Create 7 rooms total
    rooms = [
        Room(name="Room 101"),
        Room(name="Room 102"),
        Room(name="Room 103"),
        Room(name="Room 104"),
        Room(name="Room 105"),
        Room(name="Room 106"),
        Room(name="Room 107"),
    ]
    db.add_all(rooms)
    db.flush()

    # Create sensors for each room (2 per room)
    sensors = []
    for room in rooms:
        sensors.append(
            Sensor(
                name=f"{room.name} E-Nose",
                kind="room_enose",
                room_id=room.id,
                meta={"location": "ceiling_center"},
            )
        )
        sensors.append(
            Sensor(
                name=f"{room.name} Secondary Sensor",
                kind="secondary_sensor",
                room_id=room.id,
                meta={"device_model": "ClipSense v2"},
            )
        )
    db.add_all(sensors)
    db.flush()

    # Create readings spread over 3 hours with varying values
    
    readings = []
    base_time = datetime(2025, 10, 22, 10, 0, 0)
    
    for sensor in sensors:
        num_readings = random.randint(5, 10)
        base_values = {
            "data1": random.randint(50, 300),
            "data2": random.randint(400, 700),
            "data3": random.randint(600, 900),
            "data4": random.randint(1000, 1500),
            "data5": random.randint(700, 1000),
        }
        
        for i in range(num_readings):
            time_offset = timedelta(minutes=random.randint(0, 180))
            timestamp = (base_time + time_offset).isoformat() + "Z"
            
            # Add variation to base values
            metrics = {
                "data1": base_values["data1"] + random.randint(-50, 100),
                "data2": base_values["data2"] + random.randint(-100, 150),
                "data3": base_values["data3"] + random.randint(-150, 200),
                "data4": base_values["data4"] + random.randint(-200, 300),
                "data5": base_values["data5"] + random.randint(-100, 150),
                "action": random.randint(0, 2),
            }
            
            readings.append(
                Reading(
                    sensor_id=sensor.id,
                    ts=timestamp,
                    metrics=metrics,
                )
            )
    
    db.add_all(readings)
    db.commit()
