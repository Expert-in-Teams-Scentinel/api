from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.database import get_db
from repositories.sensor_repository import create_sensor, get_sensor
from schemas.sensor_schema import SensorResponse, SensorSchema
from repositories.sensor_repository import get_all_sensors

router = APIRouter(prefix="/sensors", tags=["sensors"])


@router.post("", response_model=SensorResponse, status_code=status.HTTP_201_CREATED)
def register_sensor(
    sensor_data: SensorSchema, db: Session = Depends(get_db)
) -> SensorResponse:
    """Register a new sensor."""
    sensor = create_sensor(
        db=db,
        name=sensor_data.name,
        kind=sensor_data.kind,
        room_id=sensor_data.room_id,
        meta=sensor_data.meta,
    )
    return SensorResponse.model_validate(sensor)


@router.get("/{sensor_id}", response_model=SensorResponse)
def get_sensor_detail(sensor_id: int, db: Session = Depends(get_db)) -> SensorResponse:
    """Get sensor by ID."""
    sensor = get_sensor(db, sensor_id)
    if not sensor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sensor {sensor_id} not found",
        )
    return SensorResponse.model_validate(sensor)


@router.get("", response_model=list[SensorResponse])
def get_all_sensors(db: Session = Depends(get_db)) -> list[SensorResponse]:
    """Get all sensors."""
    
    sensors = get_all_sensors(db)
    return [SensorResponse.model_validate(sensor) for sensor in sensors]