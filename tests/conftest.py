import asyncio
from typing import AsyncGenerator
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.database import Base, get_db
from app.main import app
from httpx import AsyncClient, ASGITransport

import pytest_asyncio

# In-memory SQLite for speed and isolation
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Set the default loop scope to "session" or "function"
# In pytest-asyncio >= 0.23, we can specify loop_scope="session" on the fixture
@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db():
    # Dynamic table creation in test DB
    async with engine.begin() as conn:
        import app.models  # load models
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

app.dependency_overrides[get_db] = override_get_db

@pytest_asyncio.fixture(scope="function")
async def client() -> AsyncGenerator[AsyncClient, None]:
    # In httpx >= 0.28.0, transport=ASGITransport(app=app) is the correct standard
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
