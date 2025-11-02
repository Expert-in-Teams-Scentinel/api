from .reading_controller import router as reading_router
from .room_controller import router as room_router
from .sensor_controller import router as sensor_router
from .user_controller import router as auth_router
from .user_controller import users_router

__all__ = [
    "sensor_router",
    "reading_router",
    "room_router",
    "auth_router",
    "users_router",
]
