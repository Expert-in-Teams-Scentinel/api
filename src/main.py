from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from controllers.v1 import reading_router as reading_router_v1
from controllers.v1 import sensor_router as sensor_router_v1
from controllers.v2 import auth_router as auth_router_v2
from controllers.v2 import reading_router as reading_router_v2
from controllers.v2 import room_router as room_router_v2
from controllers.v2 import sensor_router as sensor_router_v2
from controllers.v2 import users_router as users_router_v2
from core.config import get_settings
from core.security import validate_api_key
from db.database import get_db, init_db
from seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    # Create tables
    init_db()

    # Seed with initial data
    db = next(get_db())
    try:
        seed_database(db)
    finally:
        db.close()

    yield


# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Scentinel Backend API",
    description="Backend system for Scentinel odor detection platform",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(
    sensor_router_v1, prefix="/api/v1", dependencies=[Depends(validate_api_key)]
)
app.include_router(
    reading_router_v1, prefix="/api/v1", dependencies=[Depends(validate_api_key)]
)
app.include_router(
    sensor_router_v2, prefix="/api/v2", dependencies=[Depends(validate_api_key)]
)
app.include_router(
    reading_router_v2, prefix="/api/v2", dependencies=[Depends(validate_api_key)]
)
app.include_router(
    room_router_v2, prefix="/api/v2", dependencies=[Depends(validate_api_key)]
)

# Auth routes don't require API key
# User routes require JWT authentication
app.include_router(auth_router_v2, prefix="/api/v2")
app.include_router(users_router_v2, prefix="/api/v2")
