from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def normalize_datetime(v):
    """Normalize datetime string from DB."""
    if isinstance(v, str):
        # Handle '2025-10-23 19:00:00+00' format by replacing space with T
        if " " in v and "T" not in v:
            v = v.replace(" ", "T")
        # Handle +00 timezone suffix which might be causing issues
        if v.endswith("+00"):
            v = v + ":00"
    return v


class ReadingSchema(BaseModel):
    """Schema for reading create."""

    sensor_id: int
    ts: datetime = Field(..., description="ISO 8601 timestamp")
    metrics: dict


class ReadingResponse(BaseModel):
    """Schema for reading response with ID."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    ts: Annotated[datetime, BeforeValidator(normalize_datetime)]
    metrics: dict


class BulkReadingRequest(BaseModel):
    """Schema for bulk creating readings."""

    readings: list[ReadingSchema]


class BulkReadingResponse(BaseModel):
    """Schema for bulk reading response."""

    inserted: int


class PaginatedReadingsResponse(BaseModel):
    """Schema for paginated readings response."""

    data: list[ReadingResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class LatestReadingPerSensor(BaseModel):
    """Schema for latest reading per sensor."""

    model_config = ConfigDict(from_attributes=True)

    sensor_id: int
    sensor_name: str
    latest_reading: Optional[ReadingResponse] = None


class RollingAverageResponse(BaseModel):
    """Schema for rolling average response."""

    sensor_id: int
    sensor_name: str
    metric_name: str
    average: float
    count: int
    start_time: datetime
    end_time: datetime
