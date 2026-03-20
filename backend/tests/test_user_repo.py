import pytest
import pytest_asyncio

from app.core.security import hash_password
from app.repositories.user import UserRepository


@pytest_asyncio.fixture
async def user_repo(db_session):
    return UserRepository(db_session)


@pytest.mark.asyncio
async def test_create_user(user_repo):
    user = await user_repo.create(
        email="test@example.com",
        name="Test User",
        password_hash=hash_password("password123"),
    )
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert user.provider == "email"


@pytest.mark.asyncio
async def test_get_by_email_found(user_repo):
    await user_repo.create(
        email="found@example.com",
        name="Found User",
        password_hash=hash_password("password123"),
    )
    user = await user_repo.get_by_email("found@example.com")
    assert user is not None
    assert user.email == "found@example.com"


@pytest.mark.asyncio
async def test_get_by_email_not_found(user_repo):
    user = await user_repo.get_by_email("nonexistent@example.com")
    assert user is None


@pytest.mark.asyncio
async def test_get_by_provider(user_repo):
    await user_repo.create(
        email="oauth@example.com",
        name="OAuth User",
        provider="google",
        provider_id="google-123",
    )
    user = await user_repo.get_by_provider("google", "google-123")
    assert user is not None
    assert user.email == "oauth@example.com"
    assert user.provider == "google"
    assert user.provider_id == "google-123"


@pytest.mark.asyncio
async def test_get_by_id(user_repo):
    created = await user_repo.create(
        email="byid@example.com",
        name="ById User",
        password_hash=hash_password("password123"),
    )
    user = await user_repo.get_by_id(created.id)
    assert user is not None
    assert user.email == "byid@example.com"
