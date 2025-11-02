from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.room import Room


def create_room(db: Session, name: str) -> Room:
    """Create a new room."""
    room = Room(name=name)
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


def get_room(db: Session, room_id: int) -> Optional[Room]:
    """Get a room by ID."""
    stmt = select(Room).where(Room.id == room_id)
    return db.execute(stmt).scalar_one_or_none()


def get_all_rooms(db: Session) -> list[Room]:
    """Get all rooms."""
    stmt = select(Room)
    return list(db.execute(stmt).scalars().all())
