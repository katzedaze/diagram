from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = UserRepository(session)

    async def register(self, email: str, name: str, password: str) -> User:
        existing = await self._repo.get_by_email(email)
        if existing:
            raise ValueError("Email already registered")
        password_hash = hash_password(password)
        return await self._repo.create(
            email=email, name=name, password_hash=password_hash
        )

    async def login(self, email: str, password: str) -> User:
        user = await self._repo.get_by_email(email)
        if not user:
            raise ValueError("Invalid email or password")
        if not user.password_hash:
            raise ValueError("Invalid email or password")
        if not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        return user

    async def get_or_create_oauth_user(
        self,
        provider: str,
        provider_id: str,
        email: str,
        name: str,
        avatar_url: str | None = None,
    ) -> User:
        user = await self._repo.get_by_provider(provider, provider_id)
        if user:
            return user
        user = await self._repo.get_by_email(email)
        if user:
            return user
        return await self._repo.create(
            email=email,
            name=name,
            provider=provider,
            provider_id=provider_id,
            avatar_url=avatar_url,
        )
