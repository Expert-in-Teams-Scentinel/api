import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ...db import get_db, get_supabase_db
from ...repositories import (
    bulk_create_incidents,
    bulk_create_readings,
    create_incident,
    create_reading,
    list_readings_by_sensor,
    list_readings_greater_than_id,
    list_readings_since,
)
from ...schemas import (
    BulkReadingRequest,
    BulkReadingResponse,
    ReadingResponse,
    ReadingSchema,
)
from ...services.ml_service import ml_service

router = APIRouter(prefix="/readings", tags=["readings"])
logger = logging.getLogger(__name__)


@router.post("", response_model=ReadingResponse, status_code=status.HTTP_201_CREATED)
def ingest_reading(
    reading_data: ReadingSchema,
    db: Session = Depends(get_db),
    supabase_db: Session = Depends(get_supabase_db),
) -> ReadingResponse:
    """Ingest a single sensor reading."""
    reading = create_reading(
        db=db,
        sensor_id=reading_data.sensor_id,
        ts=reading_data.ts,
        metrics=reading_data.metrics,
    )

    # Predict and create incident if not training data
    if not reading_data.metrics.get("training"):
        try:
            prediction = ml_service.predict_reading(reading_data.metrics)
            create_incident(
                db=supabase_db,
                sensor_id=reading_data.sensor_id,
                ts=reading_data.ts,
                metrics=prediction,
            )
        except Exception as e:
            # Log error but continue
            logger.error(f"Prediction failed: {e}")

    return ReadingResponse.model_validate(reading)


@router.post(
    "/bulk", response_model=BulkReadingResponse, status_code=status.HTTP_201_CREATED
)
def ingest_bulk_readings(
    bulk_data: BulkReadingRequest,
    db: Session = Depends(get_db),
    supabase_db: Session = Depends(get_supabase_db),
) -> BulkReadingResponse:
    """Ingest multiple sensor readings."""
    readings = [
        {"sensor_id": r.sensor_id, "ts": r.ts, "metrics": r.metrics}
        for r in bulk_data.readings
    ]
    count = bulk_create_readings(db, readings)

    # Bulk predict and create incidents
    metrics_to_predict = []
    readings_to_predict = []

    for r in bulk_data.readings:
        if not r.metrics.get("training"):
            metrics_to_predict.append(r.metrics)
            readings_to_predict.append(r)

    if metrics_to_predict:
        try:
            predictions = ml_service.predict_readings(metrics_to_predict)
            incidents_data = []
            for r, pred in zip(readings_to_predict, predictions):
                incidents_data.append(
                    {
                        "sensor_id": r.sensor_id,
                        "ts": r.ts,
                        "metrics": pred,
                    }
                )
            bulk_create_incidents(supabase_db, incidents_data)
        except Exception as e:
            logger.error(f"Bulk prediction failed: {e}")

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


@router.get("/after/{reading_id}", response_model=list[ReadingResponse])
def get_readings_after_id(
    reading_id: int,
    db: Session = Depends(get_db),
) -> list[ReadingResponse]:
    """Get all readings with ID greater than the specified reading_id."""
    readings = list_readings_greater_than_id(db, reading_id)
    return [ReadingResponse.model_validate(r) for r in readings]


@router.get("/sensor/{sensor_id}", response_model=list[ReadingResponse])
def get_readings_by_sensor(
    sensor_id: int,
    db: Session = Depends(get_db),
) -> list[ReadingResponse]:
    """Get all readings for a specific sensor."""
    readings = list_readings_by_sensor(db, sensor_id)
    return [ReadingResponse.model_validate(r) for r in readings]
