from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.database import get_db
from src.main import app
from src.models.base import Base

# Create in-memory SQLite database for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@asynccontextmanager
async def empty_lifespan(app):
    """Empty lifespan for tests."""
    yield


def override_get_db():
    """Override database dependency for tests."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function", autouse=True)
def reset_db():
    """Reset database before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db():
    """Create fresh database session for each test."""
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="function")
def client():
    """Create test client with overridden database."""
    # Override lifespan to prevent seeding
    app.router.lifespan_context = empty_lifespan
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def sample_room(db):
    """Create a sample room."""
    from src.models import Room

    room = Room(name="Test Room 101")
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@pytest.fixture
def sample_enose_sensor(db, sample_room):
    """Create a sample room e-nose sensor."""
    from src.models import Sensor

    sensor = Sensor(
        name="Test E-Nose",
        kind="room_enose",
        room_id=sample_room.id,
        meta={"location": "ceiling"},
    )
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor


@pytest.fixture
def sample_clip_sensor(db, sample_room):
    """Create a sample secondary sensor."""
    from src.models import Sensor

    sensor = Sensor(
        name="Test Secondary Sensor",
        kind="secondary_sensor",
        room_id=sample_room.id,
        meta={"model": "ClipSense"},
    )
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor
