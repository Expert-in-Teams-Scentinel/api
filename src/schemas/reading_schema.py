from pydantic import BaseModel, ConfigDict, Field


class MetricsSchema(BaseModel):
    """Schema for sensor metrics data.

    Based on the sensor setup:
    - data1-data5: Analog sensor values (0-4095 range)
    - action: Action indicator (0-4 range)
    """

    data1: int = Field(..., ge=0, le=4095, description="Sensor 1 reading (0-4095)")
    data2: int = Field(..., ge=0, le=4095, description="Sensor 2 reading (0-4095)")
    data3: int = Field(..., ge=0, le=4095, description="Sensor 3 reading (0-4095)")
    data4: int = Field(..., ge=0, le=4095, description="Sensor 4 reading (0-4095)")
    data5: int = Field(..., ge=0, le=4095, description="Sensor 5 reading (0-4095)")
    action: int = Field(..., ge=0, le=4, description="Action indicator (0-4)")


class ReadingSchema(BaseModel):
    """Schema for reading create."""

    sensor_id: int
    ts: str = Field(..., description="ISO 8601 timestamp")
    metrics: MetricsSchema


class ReadingResponse(BaseModel):
    """Schema for reading response with ID."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    ts: str
    metrics: MetricsSchema


class BulkReadingRequest(BaseModel):
    """Schema for bulk creating readings."""

    readings: list[ReadingSchema]


class BulkReadingResponse(BaseModel):
    """Schema for bulk reading response."""

    inserted: int
