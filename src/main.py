from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from supabase import Client, create_client

from .controllers.v1 import reading_router as reading_router_v1
from .controllers.v1 import sensor_router as sensor_router_v1
from .controllers.v2 import ml_router as ml_router_v2
from .controllers.v2 import reading_router as reading_router_v2
from .controllers.v2 import room_router as room_router_v2
from .controllers.v2 import sensor_router as sensor_router_v2
from .core import get_settings
from .core.security import validate_api_key
from .db import get_db, init_db
from .seed import seed_database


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

# Initialize Supabase client
supabase: Client | None = None
if settings.supabase_url and settings.supabase_key:
    supabase = create_client(settings.supabase_url, settings.supabase_key)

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
app.include_router(
    ml_router_v2, prefix="/api/v2", dependencies=[Depends(validate_api_key)]
)
