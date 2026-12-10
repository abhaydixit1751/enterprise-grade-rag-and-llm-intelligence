"""Pytest fixtures for backend tests."""
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# SQLite for tests — no asyncpg required
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    from app.db.base import Base
    # Import all models so they register with Base.metadata
    import app.models.user  # noqa: F401
    import app.models.document  # noqa: F401
    import app.models.conversation  # noqa: F401
    import app.models.analytics  # noqa: F401

    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture
async def test_client():
    from app.main import app
    from app.db.session import get_db

    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await test_engine.dispose()


@pytest_asyncio.fixture
async def auth_headers(test_client: AsyncClient) -> dict:
    """Register a user and return auth headers."""
    await test_client.post("/api/v1/auth/register", json={
        "email": "fixture@enterprise.com",
        "password": "FixturePass123!",
        "full_name": "Fixture User",
    })
    resp = await test_client.post("/api/v1/auth/login", json={
        "email": "fixture@enterprise.com",
        "password": "FixturePass123!",
    })
    tokens = resp.json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}
