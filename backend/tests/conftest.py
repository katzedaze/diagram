import uuid

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
# Import all models so Base.metadata knows about all tables
import app.models.user  # noqa: F401
import app.models.diagram  # noqa: F401

from app.main import app as fastapi_app
from app.models.base import Base
from app.models.user import User


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:

        async def _override_get_db():
            yield session

        fastapi_app.dependency_overrides[get_db] = _override_get_db
        yield session
        await session.rollback()
        fastapi_app.dependency_overrides.pop(get_db, None)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    user = User(
        email=f"test-{uuid.uuid4().hex[:8]}@example.com",
        name="Test User",
        provider="email",
        password_hash="hashed",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def test_user_id(test_user: User) -> uuid.UUID:
    return test_user.id


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    """Unauthenticated HTTP client."""
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app), base_url="http://test"
    ) as c:
        yield c


@pytest_asyncio.fixture
async def auth_client(db_session: AsyncSession):
    """Authenticated HTTP client with a test user."""
    user = User(
        email=f"test-{uuid.uuid4().hex[:8]}@example.com",
        name="Auth Test User",
        password_hash=hash_password("testpass"),
        provider="email",
    )
    db_session.add(user)
    await db_session.flush()

    token = create_access_token(subject=str(user.id))

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app),
        base_url="http://test",
        cookies={"access_token": token},
    ) as c:
        c.test_user = user  # type: ignore[attr-defined]
        yield c


@pytest_asyncio.fixture
async def other_auth_client(db_session: AsyncSession):
    """Authenticated HTTP client with a different test user."""
    user = User(
        email=f"other-{uuid.uuid4().hex[:8]}@example.com",
        name="Other Test User",
        password_hash=hash_password("otherpass"),
        provider="email",
    )
    db_session.add(user)
    await db_session.flush()

    token = create_access_token(subject=str(user.id))

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app),
        base_url="http://test",
        cookies={"access_token": token},
    ) as c:
        c.test_user = user  # type: ignore[attr-defined]
        yield c
