from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SensorSchema(BaseModel):
    """Schema for sensor create and update."""

    name: str = Field(..., min_length=1, max_length=255)
    kind: str = Field(..., pattern="^(room_enose|secondary_sensor)$")
    room_id: Optional[int] = None
    meta: dict = Field(default_factory=dict)


class SensorResponse(BaseModel):
    """Schema for sensor response with ID."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: str
    room_id: Optional[int] = None
    meta: dict
