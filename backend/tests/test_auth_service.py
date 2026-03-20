import pytest
import pytest_asyncio

from app.services.auth import AuthService


@pytest_asyncio.fixture
async def auth_service(db_session):
    return AuthService(db_session)


@pytest.mark.asyncio
async def test_register_success(auth_service):
    user = await auth_service.register("new@example.com", "New User", "password123")
    assert user.id is not None
    assert user.email == "new@example.com"
    assert user.name == "New User"
    assert user.password_hash is not None


@pytest.mark.asyncio
async def test_register_duplicate_email(auth_service):
    await auth_service.register("dup@example.com", "User One", "password123")
    with pytest.raises(ValueError, match="Email already registered"):
        await auth_service.register("dup@example.com", "User Two", "password456")


@pytest.mark.asyncio
async def test_login_success(auth_service):
    await auth_service.register("login@example.com", "Login User", "password123")
    user = await auth_service.login("login@example.com", "password123")
    assert user.email == "login@example.com"


@pytest.mark.asyncio
async def test_login_wrong_password(auth_service):
    await auth_service.register("wrong@example.com", "Wrong User", "password123")
    with pytest.raises(ValueError, match="Invalid email or password"):
        await auth_service.login("wrong@example.com", "wrongpassword")


@pytest.mark.asyncio
async def test_login_nonexistent_user(auth_service):
    with pytest.raises(ValueError, match="Invalid email or password"):
        await auth_service.login("noone@example.com", "password123")


@pytest.mark.asyncio
async def test_get_or_create_oauth_user_creates(auth_service):
    user = await auth_service.get_or_create_oauth_user(
        provider="google",
        provider_id="g-123",
        email="oauth@example.com",
        name="OAuth User",
        avatar_url="https://example.com/avatar.png",
    )
    assert user.provider == "google"
    assert user.provider_id == "g-123"
    assert user.email == "oauth@example.com"


@pytest.mark.asyncio
async def test_get_or_create_oauth_user_returns_existing(auth_service):
    user1 = await auth_service.get_or_create_oauth_user(
        provider="google",
        provider_id="g-456",
        email="existing@example.com",
        name="Existing User",
    )
    user2 = await auth_service.get_or_create_oauth_user(
        provider="google",
        provider_id="g-456",
        email="existing@example.com",
        name="Existing User",
    )
    assert str(user1.id) == str(user2.id)
