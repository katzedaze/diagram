import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import get_db
from app.main import app
from app.models.base import Base


@pytest_asyncio.fixture
async def test_db():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session
        await session.rollback()
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_db):
    async def _override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_register(client):
    resp = await client.post(
        "/api/auth/register",
        json={"email": "reg@example.com", "name": "Reg User", "password": "pass1234"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "reg@example.com"
    assert "access_token" in resp.cookies


@pytest.mark.asyncio
async def test_login(client):
    await client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "name": "Login User", "password": "pass1234"},
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "pass1234"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["email"] == "login@example.com"
    assert "access_token" in resp.cookies


@pytest.mark.asyncio
async def test_me_authenticated(client):
    reg_resp = await client.post(
        "/api/auth/register",
        json={"email": "me@example.com", "name": "Me User", "password": "pass1234"},
    )
    assert reg_resp.status_code == 201
    cookies = reg_resp.cookies
    resp = await client.get("/api/auth/me", cookies=cookies)
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_me_unauthenticated(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(client):
    reg_resp = await client.post(
        "/api/auth/register",
        json={"email": "logout@example.com", "name": "Logout User", "password": "pass1234"},
    )
    cookies = reg_resp.cookies
    resp = await client.post("/api/auth/logout", cookies=cookies)
    assert resp.status_code == 200
    assert resp.json()["message"] == "Logged out"
    # access_token cookie should be deleted (set to empty or max-age=0)
    assert "access_token" in resp.headers.get("set-cookie", "")
