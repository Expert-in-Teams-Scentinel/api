from .ml_controller import router as ml_router
from .reading_controller import router as reading_router
from .room_controller import router as room_router
from .sensor_controller import router as sensor_router

__all__ = [
    "sensor_router",
    "reading_router",
    "room_router",
    "ml_router",
]
