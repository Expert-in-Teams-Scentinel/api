import asyncio
import os
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.db import get_async_db, get_db, get_supabase
from src.main import app
from src.models import Base

# Sync engine for regular tests
engine = create_engine(
    os.environ.get(
        "DATABASE_URL", "sqlite:///file:test_db?mode=memory&cache=shared&uri=true"
    ),
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Async engine for ML training endpoint tests
async_engine = create_async_engine(
    os.environ.get(
        "ASYNC_DATABASE_URL",
        "sqlite+aiosqlite:///file:test_db_async?mode=memory&cache=shared&uri=true",
    ),
    echo=False,
)
AsyncTestingSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


@asynccontextmanager
async def empty_lifespan(app):
    """Empty lifespan for tests."""
    yield


def override_get_db():
    """Override sync database dependency for tests."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


async def override_get_async_db():
    """Override async database dependency for tests."""
    async with AsyncTestingSessionLocal() as session:
        yield session


# In-memory store for mock Supabase data
_mock_supabase_readings = []
_mock_supabase_id_counter = 0


def create_mock_supabase():
    """Create mock Supabase client that stores data in memory for testing."""
    global _mock_supabase_readings, _mock_supabase_id_counter
    mock_client = MagicMock()

    def mock_insert(data):
        """Insert data and return with generated IDs."""
        global _mock_supabase_id_counter
        mock_result = MagicMock()
        if isinstance(data, list):
            inserted = []
            for item in data:
                _mock_supabase_id_counter += 1
                record = {"id": _mock_supabase_id_counter, **item}
                _mock_supabase_readings.append(record)
                inserted.append(record)
            mock_result.data = inserted
        else:
            _mock_supabase_id_counter += 1
            record = {"id": _mock_supabase_id_counter, **data}
            _mock_supabase_readings.append(record)
            mock_result.data = [record]
        mock_execute = AsyncMock(return_value=mock_result)
        mock_chain = MagicMock()
        mock_chain.execute = mock_execute
        return mock_chain

    def mock_select(*args, **kwargs):
        """Return a chainable select query builder."""
        mock_query = MagicMock()
        # Track filters
        filters = {"sensor_id": None, "gte": None, "lt": None, "id": None}
        order_desc = False
        limit_val = 1000
        range_start = 0
        range_end = 999

        def apply_eq(field, value):
            filters[field] = value
            return mock_query

        def apply_gte(field, value):
            filters["gte"] = (field, value)
            return mock_query

        def apply_lt(field, value):
            filters["lt"] = (field, value)
            return mock_query

        def apply_order(field, desc=False):
            nonlocal order_desc
            order_desc = desc
            return mock_query

        def apply_limit(val):
            nonlocal limit_val
            limit_val = val
            return mock_query

        def apply_range(start, end):
            nonlocal range_start, range_end
            range_start = start
            range_end = end
            return mock_query

        async def execute():
            result = MagicMock()
            data = list(_mock_supabase_readings)

            # Apply filters
            if filters.get("id"):
                data = [r for r in data if r["id"] == filters["id"]]
            if filters.get("sensor_id"):
                data = [r for r in data if r["sensor_id"] == filters["sensor_id"]]
            if filters.get("gte"):
                field, val = filters["gte"]
                data = [r for r in data if r.get(field, "") >= val]
            if filters.get("lt"):
                field, val = filters["lt"]
                data = [r for r in data if r.get(field, "") < val]

            # Apply ordering
            data.sort(key=lambda x: x.get("ts", ""), reverse=order_desc)

            # Apply range/limit
            data = data[range_start : range_end + 1]

            result.data = data
            result.count = len(_mock_supabase_readings)  # Total before filters
            return result

        mock_query.eq = apply_eq
        mock_query.gte = apply_gte
        mock_query.lt = apply_lt
        mock_query.order = apply_order
        mock_query.limit = apply_limit
        mock_query.range = apply_range
        mock_query.execute = execute
        return mock_query

    mock_table = MagicMock()
    mock_table.insert = mock_insert
    mock_table.select = mock_select
    mock_client.table = MagicMock(return_value=mock_table)
    return mock_client


def reset_mock_supabase():
    """Reset mock Supabase data store."""
    global _mock_supabase_readings, _mock_supabase_id_counter
    _mock_supabase_readings = []
    _mock_supabase_id_counter = 0


async def override_get_supabase():
    """Mock Supabase client for tests."""
    return create_mock_supabase()


def _run_async(coro):
    """Run async coroutine in sync context."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        # Already in async context, create task
        return asyncio.ensure_future(coro)
    else:
        return asyncio.run(coro)


async def _create_async_tables():
    """Create tables in async database."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _drop_async_tables():
    """Drop tables in async database."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function", autouse=True)
def reset_db():
    """Reset sync DB, async DB, and mock Supabase before each test."""
    reset_mock_supabase()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    asyncio.run(_create_async_tables())
    yield
    Base.metadata.drop_all(bind=engine)
    asyncio.run(_drop_async_tables())


@pytest.fixture(scope="function")
def db():
    """Create fresh sync database session for each test."""
    db = TestingSessionLocal()
    yield db
    # Suppress errors when in-memory SQLite connection is already closed by reset_db
    try:
        db.close()
    except Exception:
        pass


@pytest.fixture(scope="function")
def client():
    """Create test client with overridden dependencies and API key header."""
    app.router.lifespan_context = empty_lifespan
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_async_db] = override_get_async_db
    app.dependency_overrides[get_supabase] = override_get_supabase

    with TestClient(app, headers={"X-API-KEY": "testkey"}) as test_client:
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
