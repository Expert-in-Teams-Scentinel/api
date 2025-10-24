from pydantic import BaseModel, ConfigDict, Field


class ReadingSchema(BaseModel):
    """Schema for reading create."""

    sensor_id: int
    ts: str = Field(..., description="ISO 8601 timestamp")
    metrics: dict


class ReadingResponse(BaseModel):
    """Schema for reading response with ID."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    ts: str
    metrics: dict


class BulkReadingRequest(BaseModel):
    """Schema for bulk creating readings."""

    readings: list[ReadingSchema]


class BulkReadingResponse(BaseModel):
    """Schema for bulk reading response."""

    inserted: int
