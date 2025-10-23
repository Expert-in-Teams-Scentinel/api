from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from db.database import get_db
from repositories.reading_repository import (
    bulk_create_readings,
    create_reading,
    list_readings_since,
)
from schemas.reading_schema import (
    BulkReadingRequest,
    BulkReadingResponse,
    ReadingResponse,
    ReadingSchema,
)

router = APIRouter(prefix="/readings", tags=["readings"])


@router.post("", response_model=ReadingResponse, status_code=status.HTTP_201_CREATED)
def ingest_reading(
    reading_data: ReadingSchema, db: Session = Depends(get_db)
) -> ReadingResponse:
    """Ingest a single sensor reading."""
    reading = create_reading(
        db=db,
        sensor_id=reading_data.sensor_id,
        ts=reading_data.ts,
        metrics=reading_data.metrics.model_dump(),
    )
    return ReadingResponse.model_validate(reading)


@router.post(
    "/bulk", response_model=BulkReadingResponse, status_code=status.HTTP_201_CREATED
)
def ingest_bulk_readings(
    bulk_data: BulkReadingRequest, db: Session = Depends(get_db)
) -> BulkReadingResponse:
    """Ingest multiple sensor readings."""
    readings = [
        {"sensor_id": r.sensor_id, "ts": r.ts, "metrics": r.metrics.model_dump()}
        for r in bulk_data.readings
    ]
    count = bulk_create_readings(db, readings)
    return BulkReadingResponse(inserted=count)


@router.get("", response_model=list[ReadingResponse])
def list_readings(
    since: Optional[str] = Query(None, description="ISO 8601 timestamp"),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    db: Session = Depends(get_db),
) -> list[ReadingResponse]:
    """List readings, optionally filtered by timestamp and/or sensor."""
    readings = list_readings_since(db, since_ts=since or "", sensor_id=sensor_id)
    return [ReadingResponse.model_validate(r) for r in readings]
