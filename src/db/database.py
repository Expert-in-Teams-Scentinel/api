from typing import AsyncGenerator, Generator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from supabase._async.client import AsyncClient
from supabase._async.client import create_client as create_async_supabase

from ..core.config import get_settings

settings = get_settings()

# === Sync Postgres (existing domain data) ===
engine = create_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency for sync database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# === Async Postgres (ML training data) ===
async_engine = create_async_engine(
    settings.async_database_url,
    echo=False,
    pool_pre_ping=True,
)
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for async database session."""
    async with AsyncSessionLocal() as session:
        yield session


# === Supabase (ML production data) ===
_supabase_client: AsyncClient | None = None


async def get_supabase() -> AsyncClient:
    """Dependency for Supabase async client. Lazy initialization."""
    global _supabase_client
    if _supabase_client is None:
        if not settings.supabase_url or not settings.supabase_key:
            raise RuntimeError("Supabase credentials not configured")
        _supabase_client = await create_async_supabase(
            settings.supabase_url, settings.supabase_key
        )
    return _supabase_client


def init_db() -> None:
    """Initialize database tables."""
    from ..models import Base

    Base.metadata.create_all(bind=engine)
