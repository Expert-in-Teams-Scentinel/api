from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.database import get_db
from repositories.room_repository import create_room, get_all_rooms, get_room
from schemas.room_schema import RoomResponse, RoomSchema

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
def register_room(room_data: RoomSchema, db: Session = Depends(get_db)) -> RoomResponse:
    """Register a new room."""
    room = create_room(db=db, name=room_data.name)
    return RoomResponse.model_validate(room)


@router.get("/{room_id}", response_model=RoomResponse)
def get_room_detail(room_id: int, db: Session = Depends(get_db)) -> RoomResponse:
    """Get room by ID."""
    room = get_room(db, room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Room {room_id} not found",
        )
    return RoomResponse.model_validate(room)


@router.get("", response_model=list[RoomResponse])
def list_rooms(db: Session = Depends(get_db)) -> list[RoomResponse]:
    """Get all rooms."""
    rooms = get_all_rooms(db)
    return [RoomResponse.model_validate(room) for room in rooms]
