from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from supabase._async.client import AsyncClient

from ...db import get_async_db, get_supabase
from ...repositories.reading_repository import (
    bulk_create_ml_readings_supabase,
    bulk_create_training_readings_postgres,
    create_ml_reading_supabase,
    create_training_reading_postgres,
    get_latest_reading_supabase,
    get_rolling_averages_supabase,
    list_readings_supabase,
)
from ...schemas import (
    BulkReadingRequest,
    BulkReadingResponse,
    PaginatedReadingsResponse,
    ReadingResponse,
    ReadingSchema,
)

router = APIRouter(prefix="/readings", tags=["readings"])


# === Production Readings (Supabase) ===


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def ingest_reading(
    reading_data: ReadingSchema,
    supabase: AsyncClient = Depends(get_supabase),
) -> dict:
    """Ingest a single sensor reading to Supabase (production)."""
    result = await create_ml_reading_supabase(
        supabase,
        sensor_id=reading_data.sensor_id,
        ts=reading_data.ts,
        metrics=reading_data.metrics,
    )
    return result


@router.post(
    "/bulk", response_model=BulkReadingResponse, status_code=status.HTTP_201_CREATED
)
async def ingest_bulk_readings(
    bulk_data: BulkReadingRequest,
    supabase: AsyncClient = Depends(get_supabase),
) -> BulkReadingResponse:
    """Ingest multiple sensor readings to Supabase (production)."""
    readings = [
        {"sensor_id": r.sensor_id, "ts": r.ts, "metrics": r.metrics}
        for r in bulk_data.readings
    ]
    count = await bulk_create_ml_readings_supabase(supabase, readings)
    return BulkReadingResponse(inserted=count)


# === Training Readings (Postgres) ===


@router.post(
    "/training", response_model=ReadingResponse, status_code=status.HTTP_201_CREATED
)
async def ingest_training_reading(
    reading_data: ReadingSchema,
    db: AsyncSession = Depends(get_async_db),
) -> ReadingResponse:
    """Ingest a single training reading to Postgres."""
    result = await create_training_reading_postgres(
        db,
        sensor_id=reading_data.sensor_id,
        ts=reading_data.ts,
        metrics=reading_data.metrics,
    )
    return ReadingResponse.model_validate(result)


@router.post(
    "/training/bulk",
    response_model=BulkReadingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_training_bulk_readings(
    bulk_data: BulkReadingRequest,
    db: AsyncSession = Depends(get_async_db),
) -> BulkReadingResponse:
    """Ingest multiple training readings to Postgres."""
    readings = [
        {"sensor_id": r.sensor_id, "ts": r.ts, "metrics": r.metrics}
        for r in bulk_data.readings
    ]
    count = await bulk_create_training_readings_postgres(db, readings)
    return BulkReadingResponse(inserted=count)


# === Query Endpoints (Supabase) ===


@router.get("", response_model=PaginatedReadingsResponse)
async def list_readings(
    since: Optional[datetime] = Query(
        None, description="timestamp start of range (inclusive)"
    ),
    until: Optional[datetime] = Query(
        None, description="timestamp end of range (exclusive)"
    ),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    limit: int = Query(
        100, ge=1, le=1000, description="Maximum number of results to return"
    ),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    order: str = Query(
        "asc", pattern="^(asc|desc)$", description="Sort order by timestamp"
    ),
    supabase: AsyncClient = Depends(get_supabase),
) -> PaginatedReadingsResponse:
    """List readings from Supabase with pagination and filters."""
    readings, total = await list_readings_supabase(
        supabase,
        since_ts=since,
        until_ts=until,
        sensor_id=sensor_id,
        limit=limit,
        offset=offset,
        order=order,
    )

    return PaginatedReadingsResponse(
        data=[ReadingResponse(**r) for r in readings],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(readings)) < total,
    )


@router.get("/latest", response_model=list[dict])
async def get_latest_readings(
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    supabase: AsyncClient = Depends(get_supabase),
) -> list[dict]:
    """Get the most recent reading for each sensor from Supabase.

    Returns list of {"sensor_id": int, "latest_reading": {...}}
    """
    return await get_latest_reading_supabase(supabase, sensor_id=sensor_id)


@router.get("/averages", response_model=list[dict])
async def get_rolling_averages(
    metric_name: str = Query(..., description="Name of the metric to average"),
    since: Optional[datetime] = Query(None, description="Start of time range"),
    until: Optional[datetime] = Query(None, description="End of time range"),
    sensor_id: Optional[int] = Query(None, description="Filter by sensor ID"),
    supabase: AsyncClient = Depends(get_supabase),
) -> list[dict]:
    """Calculate rolling averages for a metric from Supabase.

    Returns list of {"sensor_id": int, "metric": str, "average": float or null}
    """
    return await get_rolling_averages_supabase(
        supabase,
        metric_name=metric_name,
        since_ts=since,
        until_ts=until,
        sensor_id=sensor_id,
    )
