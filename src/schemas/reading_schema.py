from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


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
    ts: datetime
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

    sensor_id: int
    sensor_name: str
    latest_reading: Optional[ReadingResponse]


class PredictRequest(BaseModel):
    """Schema for prediction request."""

    metrics: dict


class BulkPredictRequest(BaseModel):
    """Schema for bulk prediction request."""

    readings: list[PredictRequest]


class RollingAverageResponse(BaseModel):
    """Schema for rolling average response."""

    sensor_id: int
    sensor_name: str
    metric_name: str
    average: float
    count: int
    start_time: datetime
    end_time: datetime
