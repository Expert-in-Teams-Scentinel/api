from pydantic import BaseModel, ConfigDict, Field


class RoomSchema(BaseModel):
    """Schema for room create."""

    name: str = Field(..., min_length=1, max_length=255)


class RoomResponse(BaseModel):
    """Schema for room response with ID."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
