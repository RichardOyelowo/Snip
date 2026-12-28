import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database import Base, get_session
from app.main import app
from app.utils import verify_header

# Tests run against a real Postgres database, the same engine the app ships
# with. Point TEST_DATABASE_URL at an empty database you are happy to drop
# tables in.
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/snip_test",
)

# The default pool (5 connections, 10 overflow) is kept on purpose: the
# concurrency test fires 100 requests at once and they have to queue on
# the pool the way they would in production.
test_engine = create_async_engine(TEST_DATABASE_URL)
test_session = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def db_setup():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture
async def client(db_setup):
    async def get_test_session():
        async with test_session() as session:
            yield session

    async def bypass_header():
        return None

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[verify_header] = bypass_header

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()

    # Each test starts from empty tables so ids, and therefore short codes,
    # are predictable and tests cannot see each other's rows.
    async with test_engine.begin() as conn:
        await conn.execute(text("TRUNCATE click, link RESTART IDENTITY CASCADE"))


@pytest_asyncio.fixture
async def raw_client(db_setup):
    """Client with the admin header check left in place."""
    async def get_test_session():
        async with test_session() as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()
