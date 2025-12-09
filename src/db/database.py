import socket
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import get_settings

settings = get_settings()

# Create engine
engine = create_engine(
    settings.database_url,
    echo=False,  # Set to True for SQL query logging
    pool_pre_ping=True,  # Verify connections before using
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Create Supabase engine
supabase_engine = None
SupabaseSessionLocal = None

if settings.supabase_database_url:
    connect_args = {}
    try:
        # Force IPv4 resolution to avoid Docker IPv6 issues
        url_obj = make_url(settings.supabase_database_url)
        if url_obj.host:
            ip = socket.gethostbyname(url_obj.host)
            connect_args["hostaddr"] = ip
    except Exception:
        pass

    supabase_engine = create_engine(
        settings.supabase_database_url,
        echo=False,
        pool_pre_ping=True,
        connect_args=connect_args,
    )
    SupabaseSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=supabase_engine
    )


def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_supabase_db() -> Generator[Session, None, None]:
    """Dependency to get Supabase database session."""
    if SupabaseSessionLocal is None:
        # Fallback to main DB if Supabase is not configured
        db = SessionLocal()
    else:
        db = SupabaseSessionLocal()

    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize database tables."""
    from ..models import Base

    if supabase_engine:
        # If Supabase is configured, split tables between main DB and Supabase

        # Create all tables in main DB except Incident
        main_tables = [
            t for name, t in Base.metadata.tables.items() if name != "incidents"
        ]
        Base.metadata.create_all(bind=engine, tables=main_tables)

        # Create 'incidents' table in Supabase
        incident_table = [Base.metadata.tables["incidents"]]
        Base.metadata.create_all(bind=supabase_engine, tables=incident_table)
    else:
        # If Supabase is NOT configured, create all tables in main DB (fallback)
        Base.metadata.create_all(bind=engine)
