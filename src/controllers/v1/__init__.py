from .reading_controller import router as reading_router
from .sensor_controller import router as sensor_router

__all__ = [
    "sensor_router",
    "reading_router",
]
