import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ...db import get_db, get_supabase_db
from ...repositories import (
    bulk_create_incidents,
    bulk_create_readings,
    create_incident,
    create_reading,
    get_latest_reading_per_sensor,
    get_rolling_averages,
    get_total_readings_count,
    list_readings_by_sensor,
    list_readings_greater_than_id,
    list_readings_paginated,
    list_readings_with_action,
    list_training_readings,
)
from ...schemas import (
    BulkReadingRequest,
    BulkReadingResponse,
    LatestReadingPerSensor,
    PaginatedReadingsResponse,
    ReadingResponse,
    ReadingSchema,
    RollingAverageResponse,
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

    if reading_data.metrics.get("sgp30_tvoc_ppb", 0) > 50000 and reading_data.metrics.get("sgp30_co2eq_ppm", 0) > 30000:
        try:
            create_incident(
                db=supabase_db,
                triggered_at=reading_data.ts,
                status="triggered",
                room_id="3462e455-1f3d-4cee-bedb-9771cacf7b32",
            )
        except Exception as e:
            logger.error(f"Prediction failed: {e}")

    
    # Predict and create incident if not training data
    if not reading_data.metrics.get("training"):
        try:
            prediction = ml_service.predict_reading(reading_data.metrics)
            create_incident(
                db=supabase_db,
                triggered_at=reading_data.ts,
                status="triggered",
                room_id="3462e455-1f3d-4cee-bedb-9771cacf7b32",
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
                        "triggered_at": r.ts,
                        "status": "triggered",
                        "room_id": "3462e455-1f3d-4cee-bedb-9771cacf7b32",
                    }
                )
            bulk_create_incidents(supabase_db, incidents_data)
        except Exception as e:
            logger.error(f"Bulk prediction failed: {e}")

    return BulkReadingResponse(inserted=count)


@router.get("/training", response_model=list[ReadingResponse])
def list_training_data(
    since: Optional[datetime] = Query(None, description="ISO 8601 timestamp"),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    db: Session = Depends(get_db),
) -> list[ReadingResponse]:
    """List training data readings."""
    since_str = since.isoformat() if since else None
    readings = list_training_readings(db, since_ts=since_str, sensor_id=sensor_id)
    return [ReadingResponse.model_validate(r) for r in readings]


@router.get("", response_model=PaginatedReadingsResponse)
def list_readings(
    since: Optional[datetime] = Query(
        None, description="timestamp start of range (inclusive)"
    ),
    until: Optional[datetime] = Query(
        None, description="timestamp end of range (exclusive)"
    ),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    limit: int = Query(
        100, ge=1, description="Maximum number of results to return"
    ),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    order: str = Query(
        "asc", pattern="^(asc|desc)$", description="Sort order by timestamp"
    ),
    db: Session = Depends(get_db),
) -> PaginatedReadingsResponse:
    """List readings with pagination and filters."""
    readings, total = list_readings_paginated(
        db=db,
        since_ts=since,
        until_ts=until,
        sensor_id=sensor_id,
        limit=limit,
        offset=offset,
        order=order,
    )

    return PaginatedReadingsResponse(
        data=[ReadingResponse.model_validate(r) for r in readings],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(readings)) < total,
    )


@router.get("/latest", response_model=list[LatestReadingPerSensor])
def get_latest_readings(
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    db: Session = Depends(get_db),
) -> list[LatestReadingPerSensor]:
    """Get the most recent reading for each sensor."""
    results = get_latest_reading_per_sensor(db=db, sensor_id=sensor_id)

    return [
        LatestReadingPerSensor(
            sensor_id=r["sensor_id"],
            sensor_name=r["sensor_name"],
            latest_reading=ReadingResponse.model_validate(r["latest_reading"])
            if r["latest_reading"]
            else None,
        )
        for r in results
    ]


@router.get("/averages", response_model=list[RollingAverageResponse])
def get_metric_averages(
    metric_name: str = Query(..., description="Name of the metric to average"),
    since: Optional[datetime] = Query(
        None, description="timestamp - start of range (inclusive)"
    ),
    until: Optional[datetime] = Query(
        None, description="timestamp - end of range (exclusive)"
    ),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    db: Session = Depends(get_db),
) -> list[RollingAverageResponse]:
    """Calculate rolling averages for a specific metric."""
    results = get_rolling_averages(
        db=db,
        metric_name=metric_name,
        since_ts=since,
        until_ts=until,
        sensor_id=sensor_id,
    )

    return [RollingAverageResponse(**r) for r in results]


@router.get("/count", response_model=dict)
def get_readings_count(
    db: Session = Depends(get_db),
) -> dict:
    """Get the total count of all readings in the database."""
    total = get_total_readings_count(db=db)
    return {"total": total}


@router.get("/with-action", response_model=PaginatedReadingsResponse)
def list_readings_with_action_endpoint(
    since: Optional[datetime] = Query(
        None, description="timestamp start of range (inclusive)"
    ),
    until: Optional[datetime] = Query(
        None, description="timestamp end of range (exclusive)"
    ),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    limit: int = Query(
        100, ge=1, description="Maximum number of results to return"
    ),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    order: str = Query(
        "asc", pattern="^(asc|desc)$", description="Sort order by timestamp"
    ),
    db: Session = Depends(get_db),
) -> PaginatedReadingsResponse:
    """List readings where action is not 'no_action'. Filters out readings with no action."""
    readings, total = list_readings_with_action(
        db=db,
        since_ts=since,
        until_ts=until,
        sensor_id=sensor_id,
        limit=limit,
        offset=offset,
        order=order,
    )

    return PaginatedReadingsResponse(
        data=[ReadingResponse.model_validate(r) for r in readings],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(readings)) < total,
    )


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
