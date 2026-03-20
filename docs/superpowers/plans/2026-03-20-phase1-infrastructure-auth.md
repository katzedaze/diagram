# Phase 1: Infrastructure & Authentication Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up Docker environment, database schema, FastAPI backend scaffold, Next.js frontend scaffold, and full authentication system (email/password + OAuth).

**Architecture:** Docker Compose orchestrates three services (frontend, backend, db). FastAPI serves REST API with SQLAlchemy ORM. Next.js 16 App Router serves the frontend. Auth uses httpOnly cookie JWT tokens.

**Tech Stack:** Docker, PostgreSQL 16, FastAPI 0.128+, SQLAlchemy 2.0, Alembic, Next.js 16, Bun, shadcn/ui, Zod, Auth.js v5

**Spec:** `docs/superpowers/specs/2026-03-20-diagram-tool-design.md`

---

## File Structure

```text
diagram/
├── docker-compose.yml                         # 3 services: frontend, backend, db
├── .env.example                               # Environment variables template
├── .gitignore
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── components.json                        # shadcn/ui config
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx                     # Root layout
│   │   │   ├── page.tsx                       # Redirect to dashboard
│   │   │   ├── (auth)/
│   │   │   │   ├── login/page.tsx
│   │   │   │   └── register/page.tsx
│   │   │   └── (dashboard)/
│   │   │       └── dashboard/page.tsx         # Placeholder
│   │   ├── components/
│   │   │   └── ui/                            # shadcn/ui components
│   │   ├── lib/
│   │   │   ├── api-client.ts                  # Fetch wrapper with cookie auth
│   │   │   └── utils.ts                       # cn() helper
│   │   └── types/
│   │       └── auth.ts                        # Auth Zod schemas & types
│   └── tests/
│       └── lib/
│           └── api-client.test.ts
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                            # FastAPI app, CORS, routers
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                        # Auth endpoints
│   │   │   └── deps.py                        # Shared dependencies (get_current_user)
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                        # SQLAlchemy Base + mixins
│   │   │   └── user.py                        # User model
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                        # Auth request/response schemas
│   │   │   └── error.py                       # Error response schema
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   └── auth.py                        # Auth business logic
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   └── user.py                        # User data access
│   │   └── core/
│   │       ├── __init__.py
│   │       ├── config.py                      # Settings from env vars
│   │       ├── database.py                    # DB engine & session
│   │       └── security.py                    # JWT, password hashing
│   ├── migrations/
│   │   ├── env.py
│   │   └── versions/                          # Alembic migrations
│   └── tests/
│       ├── conftest.py                        # Test fixtures (db, client)
│       ├── test_auth.py                       # Auth endpoint tests
│       └── test_user_repo.py                  # User repository tests
```

---

### Task 1: Docker Compose & PostgreSQL

**Files:**
- Create: `docker-compose.yml`
- Create: `.env.example`
- Update: `.gitignore`

- [ ] **Step 1: Create docker-compose.yml**

```yaml
# docker-compose.yml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-diagram}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-diagram}
      POSTGRES_DB: ${POSTGRES_DB:-diagram}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U diagram"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    ports:
      - "8000:8000"
    env_file: .env
    volumes:
      - ./backend:/app
      - ./uploads:/app/uploads
    depends_on:
      db:
        condition: service_healthy

  frontend:
    build: ./frontend
    command: bun run dev
    ports:
      - "3000:3000"
    env_file: .env
    volumes:
      - ./frontend:/app
      - /app/node_modules
    depends_on:
      - backend

volumes:
  pgdata:
```

- [ ] **Step 2: Create .env.example**

```bash
# Database
POSTGRES_USER=diagram
POSTGRES_PASSWORD=diagram
POSTGRES_DB=diagram
DATABASE_URL=postgresql://diagram:diagram@db:5432/diagram

# Backend
SECRET_KEY=change-me-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
BACKEND_CORS_ORIGINS=http://localhost:3000

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000

# OAuth (optional for dev)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
```

- [ ] **Step 3: Update .gitignore**

Append to existing `.gitignore`:
```
# Environment
.env
uploads/

# Python
__pycache__/
*.pyc
.venv/

# Node
node_modules/
.next/

# IDE
.idea/
.vscode/
```

- [ ] **Step 4: Copy .env.example to .env**

Run: `cp .env.example .env`

- [ ] **Step 5: Verify PostgreSQL starts**

Run: `docker compose up db -d && docker compose exec db pg_isready -U diagram`
Expected: `db:5432 - accepting connections`

- [ ] **Step 6: Commit**

```bash
git add docker-compose.yml .env.example .gitignore
git commit -m "feat: add Docker Compose with PostgreSQL 16"
```

---

### Task 2: Backend Scaffold (FastAPI)

**Files:**
- Create: `backend/Dockerfile`
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/error.py`

- [ ] **Step 1: Create backend/Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml .
RUN uv pip install --system -e ".[dev]"

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

- [ ] **Step 2: Create backend/pyproject.toml**

```toml
[project]
name = "diagram-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.128.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
    "httpx>=0.27.0",
]

[build-system]
requires = ["setuptools>=75.0"]
build-backend = "setuptools.build_meta"
```

- [ ] **Step 3: Create backend/app/core/config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://diagram:diagram@db:5432/diagram"
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    BACKEND_CORS_ORIGINS: str = "http://localhost:3000"

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
```

- [ ] **Step 4: Create backend/app/core/database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
```

- [ ] **Step 5: Create backend/app/schemas/error.py**

```python
from pydantic import BaseModel


class FieldError(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    detail: str
    code: str
    errors: list[FieldError] | None = None
```

- [ ] **Step 6: Create backend/app/main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

app = FastAPI(title="Diagram Tool API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
```

- [ ] **Step 7: Create empty __init__.py files**

Create `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/schemas/__init__.py`, `backend/app/api/__init__.py`, `backend/app/models/__init__.py`, `backend/app/services/__init__.py`, `backend/app/repositories/__init__.py` — all empty.

- [ ] **Step 8: Build and test backend starts**

Run: `docker compose up backend -d && sleep 5 && curl http://localhost:8000/api/health`
Expected: `{"status":"ok"}`

- [ ] **Step 9: Commit**

```bash
git add backend/
git commit -m "feat: add FastAPI backend scaffold with Docker"
```

---

### Task 3: Database Models & Alembic Migrations

**Files:**
- Create: `backend/app/models/base.py`
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/diagram.py`
- Create: `backend/migrations/env.py`
- Create: `backend/alembic.ini`

- [ ] **Step 1: Create backend/app/models/base.py**

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
```

- [ ] **Step 2: Create backend/app/models/user.py**

```python
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("provider", "provider_id", name="uq_users_provider"),
    )

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    avatar_url: Mapped[str | None] = mapped_column(String(512))
    password_hash: Mapped[str | None] = mapped_column(String(255))
    provider: Mapped[str] = mapped_column(String(50), default="email")
    provider_id: Mapped[str | None] = mapped_column(String(255))
```

- [ ] **Step 3: Create backend/app/models/diagram.py**

```python
import uuid

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class Diagram(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagrams"
    __table_args__ = (
        Index("ix_diagrams_user_deleted", "user_id", "is_deleted"),
        Index("ix_diagrams_template_deleted", "is_template", "is_deleted"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), default="Untitled")
    description: Mapped[str | None] = mapped_column(Text)
    diagram_type: Mapped[str] = mapped_column(String(50), default="generic")
    thumbnail_url: Mapped[str | None] = mapped_column(String(512))
    is_template: Mapped[bool] = mapped_column(Boolean, default=False)
    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id")
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    nodes: Mapped[list["DiagramNode"]] = relationship(back_populates="diagram", cascade="all, delete-orphan")
    edges: Mapped[list["DiagramEdge"]] = relationship(back_populates="diagram", cascade="all, delete-orphan")
    versions: Mapped[list["DiagramVersion"]] = relationship(back_populates="diagram", cascade="all, delete-orphan")


class DiagramNode(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagram_nodes"

    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    type: Mapped[str] = mapped_column(String(50))
    position_x: Mapped[float] = mapped_column(Float, default=0.0)
    position_y: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[float] = mapped_column(Float, default=150.0)
    height: Mapped[float] = mapped_column(Float, default=40.0)
    data: Mapped[dict] = mapped_column(JSONB, default=dict)
    style: Mapped[dict] = mapped_column(JSONB, default=dict)
    z_index: Mapped[int] = mapped_column(Integer, default=0)

    diagram: Mapped["Diagram"] = relationship(back_populates="nodes")


class DiagramEdge(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagram_edges"

    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagram_nodes.id"), index=True
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagram_nodes.id"), index=True
    )
    source_handle: Mapped[str | None] = mapped_column(String(50))
    target_handle: Mapped[str | None] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(50), default="bezier")
    data: Mapped[dict] = mapped_column(JSONB, default=dict)
    style: Mapped[dict] = mapped_column(JSONB, default=dict)
    animated: Mapped[bool] = mapped_column(Boolean, default=False)

    diagram: Mapped["Diagram"] = relationship(back_populates="edges")


class DiagramVersion(Base):
    __tablename__ = "diagram_versions"
    __table_args__ = (
        UniqueConstraint("diagram_id", "version_number", name="uq_diagram_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict | None] = mapped_column(JSONB)
    diff: Mapped[dict | None] = mapped_column(JSONB)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    diagram: Mapped["Diagram"] = relationship(back_populates="versions")
```

Note: Add missing imports at top: `from datetime import datetime`, `from sqlalchemy import DateTime, UniqueConstraint, func`

- [ ] **Step 4: Initialize Alembic**

Run inside backend container:
```bash
docker compose exec backend alembic init migrations
```

- [ ] **Step 5: Update backend/alembic.ini**

Set `sqlalchemy.url` line to empty (we'll use env.py):
```ini
sqlalchemy.url =
```

- [ ] **Step 6: Update backend/migrations/env.py**

Replace target_metadata and run_migrations_online:
```python
from app.core.config import settings
from app.models.base import Base
from app.models.user import User  # noqa: F401
from app.models.diagram import Diagram, DiagramNode, DiagramEdge, DiagramVersion  # noqa: F401

target_metadata = Base.metadata
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("+asyncpg", ""))
```

- [ ] **Step 7: Generate initial migration**

Run: `docker compose exec backend alembic revision --autogenerate -m "initial schema"`
Expected: New file in `migrations/versions/`

- [ ] **Step 8: Apply migration**

Run: `docker compose exec backend alembic upgrade head`
Expected: Tables created in PostgreSQL

- [ ] **Step 9: Verify tables exist**

Run: `docker compose exec db psql -U diagram -c "\dt"`
Expected: Lists `users`, `diagrams`, `diagram_nodes`, `diagram_edges`, `diagram_versions`

- [ ] **Step 10: Commit**

```bash
git add backend/app/models/ backend/alembic.ini backend/migrations/
git commit -m "feat: add database models and initial migration"
```

---

### Task 4: Security Utilities (JWT + Password Hashing)

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_security.py`

- [ ] **Step 1: Write failing tests for security utilities**

```python
# backend/tests/test_security.py
import pytest
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token


def test_hash_and_verify_password():
    hashed = hash_password("mysecret123")
    assert hashed != "mysecret123"
    assert verify_password("mysecret123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token(subject="user-uuid-123")
    payload = decode_token(token)
    assert payload["sub"] == "user-uuid-123"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token(subject="user-uuid-123")
    payload = decode_token(token)
    assert payload["sub"] == "user-uuid-123"
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    with pytest.raises(ValueError):
        decode_token("invalid.token.here")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `docker compose exec backend pytest tests/test_security.py -v`
Expected: FAIL — ImportError

- [ ] **Step 3: Implement security.py**

```python
# backend/app/core/security.py
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    to_encode = {"sub": subject, "exp": expire, "type": "access"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    to_encode = {"sub": subject, "exp": expire, "type": "refresh"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        raise ValueError(f"Invalid token: {e}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `docker compose exec backend pytest tests/test_security.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/tests/
git commit -m "feat: add JWT and password hashing utilities"
```

---

### Task 5: User Repository

**Files:**
- Create: `backend/app/repositories/user.py`
- Create: `backend/tests/test_user_repo.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_user_repo.py
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user import UserRepository


@pytest_asyncio.fixture
async def user_repo(db_session: AsyncSession):
    return UserRepository(db_session)


@pytest.mark.asyncio
async def test_create_user(user_repo: UserRepository):
    user = await user_repo.create(
        email="test@example.com",
        name="Test User",
        password_hash="hashed",
        provider="email",
    )
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert user.id is not None


@pytest.mark.asyncio
async def test_get_by_email(user_repo: UserRepository):
    await user_repo.create(
        email="find@example.com", name="Find Me", password_hash="h", provider="email"
    )
    found = await user_repo.get_by_email("find@example.com")
    assert found is not None
    assert found.email == "find@example.com"


@pytest.mark.asyncio
async def test_get_by_email_not_found(user_repo: UserRepository):
    found = await user_repo.get_by_email("nonexistent@example.com")
    assert found is None


@pytest.mark.asyncio
async def test_get_by_provider(user_repo: UserRepository):
    await user_repo.create(
        email="oauth@example.com",
        name="OAuth User",
        provider="google",
        provider_id="google-123",
    )
    found = await user_repo.get_by_provider("google", "google-123")
    assert found is not None
    assert found.provider_id == "google-123"
```

- [ ] **Step 2: Create test conftest with DB fixtures**

```python
# backend/tests/conftest.py
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models.base import Base


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `docker compose exec backend pytest tests/test_user_repo.py -v`
Expected: FAIL — ImportError

- [ ] **Step 4: Implement user repository**

```python
# backend/app/repositories/user.py
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(
        self,
        email: str,
        name: str,
        provider: str = "email",
        password_hash: str | None = None,
        provider_id: str | None = None,
        avatar_url: str | None = None,
    ) -> User:
        user = User(
            id=uuid.uuid4(),
            email=email,
            name=name,
            password_hash=password_hash,
            provider=provider,
            provider_id=provider_id,
            avatar_url=avatar_url,
        )
        self._session.add(user)
        await self._session.flush()
        return user

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_provider(self, provider: str, provider_id: str) -> User | None:
        result = await self._session.execute(
            select(User).where(
                User.provider == provider, User.provider_id == provider_id
            )
        )
        return result.scalar_one_or_none()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `docker compose exec backend pytest tests/test_user_repo.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/repositories/user.py backend/tests/
git commit -m "feat: add user repository with CRUD operations"
```

---

### Task 6: Auth Schemas (Pydantic)

**Files:**
- Create: `backend/app/schemas/auth.py`

- [ ] **Step 1: Create auth schemas**

```python
# backend/app/schemas/auth.py
from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    avatar_url: str | None = None
    provider: str

    model_config = {"from_attributes": True}

    @classmethod
    def from_user(cls, user) -> "UserResponse":
        return cls(
            id=str(user.id),
            email=user.email,
            name=user.name,
            avatar_url=user.avatar_url,
            provider=user.provider,
        )


class AuthResponse(BaseModel):
    user: UserResponse
    message: str = "Success"
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/schemas/auth.py
git commit -m "feat: add auth Pydantic schemas"
```

---

### Task 7: Auth Service

**Files:**
- Create: `backend/app/services/auth.py`
- Create: `backend/tests/test_auth_service.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_auth_service.py
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.auth import AuthService
from app.repositories.user import UserRepository


@pytest_asyncio.fixture
async def auth_service(db_session: AsyncSession):
    user_repo = UserRepository(db_session)
    return AuthService(user_repo)


@pytest.mark.asyncio
async def test_register_user(auth_service: AuthService):
    user = await auth_service.register(
        email="new@example.com", name="New User", password="password123"
    )
    assert user.email == "new@example.com"
    assert user.password_hash is not None
    assert user.password_hash != "password123"


@pytest.mark.asyncio
async def test_register_duplicate_email(auth_service: AuthService):
    await auth_service.register(
        email="dup@example.com", name="First", password="pass123"
    )
    with pytest.raises(ValueError, match="already registered"):
        await auth_service.register(
            email="dup@example.com", name="Second", password="pass456"
        )


@pytest.mark.asyncio
async def test_login_success(auth_service: AuthService):
    await auth_service.register(
        email="login@example.com", name="Login", password="correct"
    )
    user = await auth_service.login(email="login@example.com", password="correct")
    assert user.email == "login@example.com"


@pytest.mark.asyncio
async def test_login_wrong_password(auth_service: AuthService):
    await auth_service.register(
        email="wrong@example.com", name="Wrong", password="correct"
    )
    with pytest.raises(ValueError, match="Invalid"):
        await auth_service.login(email="wrong@example.com", password="wrong")


@pytest.mark.asyncio
async def test_login_nonexistent_email(auth_service: AuthService):
    with pytest.raises(ValueError, match="Invalid"):
        await auth_service.login(email="nobody@example.com", password="pass")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `docker compose exec backend pytest tests/test_auth_service.py -v`
Expected: FAIL — ImportError

- [ ] **Step 3: Implement auth service**

```python
# backend/app/services/auth.py
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, user_repo: UserRepository):
        self._user_repo = user_repo

    async def register(self, email: str, name: str, password: str) -> User:
        existing = await self._user_repo.get_by_email(email)
        if existing:
            raise ValueError("Email already registered")
        return await self._user_repo.create(
            email=email,
            name=name,
            password_hash=hash_password(password),
            provider="email",
        )

    async def login(self, email: str, password: str) -> User:
        user = await self._user_repo.get_by_email(email)
        if not user or not user.password_hash:
            raise ValueError("Invalid email or password")
        if not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        return user

    async def get_or_create_oauth_user(
        self, provider: str, provider_id: str, email: str, name: str, avatar_url: str | None = None
    ) -> User:
        user = await self._user_repo.get_by_provider(provider, provider_id)
        if user:
            return user
        # Check if email exists with different provider
        existing = await self._user_repo.get_by_email(email)
        if existing:
            raise ValueError("Email already registered with different provider")
        return await self._user_repo.create(
            email=email,
            name=name,
            provider=provider,
            provider_id=provider_id,
            avatar_url=avatar_url,
        )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `docker compose exec backend pytest tests/test_auth_service.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth.py backend/tests/test_auth_service.py
git commit -m "feat: add auth service with register, login, OAuth"
```

---

### Task 8: Auth API Endpoints

**Files:**
- Create: `backend/app/api/deps.py`
- Create: `backend/app/api/auth.py`
- Update: `backend/app/main.py` (add router)
- Create: `backend/tests/test_auth.py`

- [ ] **Step 1: Write failing integration tests**

```python
# backend/tests/test_auth.py
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.mark.asyncio
async def test_register(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "name": "Test", "password": "pass1234"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "test@example.com"
    # Check httpOnly cookie is set
    assert "access_token" in resp.cookies


@pytest.mark.asyncio
async def test_login(client: AsyncClient):
    # Register first
    await client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "name": "Login", "password": "pass1234"},
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "pass1234"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.cookies


@pytest.mark.asyncio
async def test_me_authenticated(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"email": "me@example.com", "name": "Me", "password": "pass1234"},
    )
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"email": "logout@example.com", "name": "Logout", "password": "pass1234"},
    )
    resp = await client.post("/api/auth/logout")
    assert resp.status_code == 200
    # Cookie should be cleared
    resp2 = await client.get("/api/auth/me")
    assert resp2.status_code == 401
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `docker compose exec backend pytest tests/test_auth.py -v`
Expected: FAIL

- [ ] **Step 3: Create deps.py (get_current_user dependency)**

```python
# backend/app/api/deps.py
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User
from app.repositories.user import UserRepository


async def get_current_user(
    access_token: str | None = Cookie(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    try:
        payload = decode_token(access_token)
        if payload.get("type") != "access":
            raise ValueError("Not an access token")
        user_id = payload.get("sub")
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user
```

- [ ] **Step 4: Create auth router**

```python
# backend/app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, create_refresh_token
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_auth_cookies(response: Response, user_id: str) -> None:
    access_token = create_access_token(subject=user_id)
    refresh_token = create_refresh_token(subject=user_id)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=False,  # True in production
        max_age=30 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=7 * 24 * 60 * 60,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(UserRepository(db))
    try:
        user = await service.register(email=body.email, name=body.name, password=body.password)
        await db.commit()
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    _set_auth_cookies(response, str(user.id))
    return AuthResponse(user=UserResponse.from_user(user))


@router.post("/login", response_model=AuthResponse)
async def login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(UserRepository(db))
    try:
        user = await service.login(email=body.email, password=body.password)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    _set_auth_cookies(response, str(user.id))
    return AuthResponse(user=UserResponse.from_user(user))


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.from_user(current_user)


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"message": "Logged out"}


@router.post("/refresh", response_model=AuthResponse)
async def refresh_token(
    response: Response,
    refresh_token: str | None = Cookie(None),
    db: AsyncSession = Depends(get_db),
):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token")
    from app.core.security import decode_token
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Not a refresh token")
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    _set_auth_cookies(response, str(user.id))
    return AuthResponse(user=UserResponse.from_user(user))
```

- [ ] **Step 5: Update main.py to include auth router**

Add to `backend/app/main.py`:
```python
from app.api.auth import router as auth_router
app.include_router(auth_router)
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `docker compose exec backend pytest tests/test_auth.py -v`
Expected: 5 passed

- [ ] **Step 7: Run all backend tests**

Run: `docker compose exec backend pytest -v`
Expected: All tests pass

- [ ] **Step 8: Commit**

```bash
git add backend/app/api/ backend/tests/test_auth.py backend/app/main.py
git commit -m "feat: add auth API endpoints with JWT cookie auth"
```

---

### Task 9: Frontend Scaffold (Next.js + shadcn/ui)

**Files:**
- Create: `frontend/Dockerfile`
- Create: `frontend/package.json` (via bun create)
- Create: `frontend/src/app/layout.tsx`
- Create: `frontend/src/app/page.tsx`
- Create: `frontend/src/lib/utils.ts`

- [ ] **Step 1: Initialize Next.js project with Bun**

Run from project root:
```bash
cd frontend && bun create next-app . --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"
```

- [ ] **Step 2: Create frontend/Dockerfile**

```dockerfile
FROM oven/bun:1-alpine

WORKDIR /app

COPY package.json bun.lock* ./
RUN bun install --frozen-lockfile || bun install

COPY . .

CMD ["bun", "run", "dev"]
```

- [ ] **Step 3: Install dependencies**

Run:
```bash
cd frontend && bun add @xyflow/react zustand zod && bun add -d @types/node
```

- [ ] **Step 4: Initialize shadcn/ui**

Run:
```bash
cd frontend && bunx shadcn@latest init -d
```

- [ ] **Step 5: Add shadcn/ui components we'll need**

Run:
```bash
cd frontend && bunx shadcn@latest add button input label card dialog dropdown-menu separator toast
```

- [ ] **Step 6: Create root redirect page**

```typescript
// frontend/src/app/page.tsx
import { redirect } from "next/navigation";

export default function Home() {
  redirect("/dashboard");
}
```

- [ ] **Step 7: Verify frontend starts**

Run: `docker compose up frontend -d && sleep 10 && curl -s http://localhost:3000 | head -20`
Expected: HTML response

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat: add Next.js 16 frontend scaffold with shadcn/ui"
```

---

### Task 10: Frontend API Client & Auth Types

**Files:**
- Create: `frontend/src/lib/api-client.ts`
- Create: `frontend/src/types/auth.ts`

- [ ] **Step 1: Create Zod schemas and types for auth**

```typescript
// frontend/src/types/auth.ts
import { z } from "zod";

export const registerSchema = z.object({
  email: z.string().email("有効なメールアドレスを入力してください"),
  name: z.string().min(1, "名前は必須です"),
  password: z.string().min(8, "パスワードは8文字以上です"),
});

export const loginSchema = z.object({
  email: z.string().email("有効なメールアドレスを入力してください"),
  password: z.string().min(1, "パスワードは必須です"),
});

export type RegisterInput = z.infer<typeof registerSchema>;
export type LoginInput = z.infer<typeof loginSchema>;

export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url: string | null;
  provider: string;
}

export interface AuthResponse {
  user: User;
  message: string;
}
```

- [ ] **Step 2: Create API client with cookie auth**

```typescript
// frontend/src/lib/api-client.ts
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ApiError {
  detail: string;
  code: string;
  errors?: Array<{ field: string; message: string }>;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    path: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    const response = await fetch(url, {
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-Requested-With": "XMLHttpRequest",
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      const error: ApiError = await response.json().catch(() => ({
        detail: "Unknown error",
        code: "UNKNOWN",
      }));
      throw new Error(error.detail);
    }

    return response.json();
  }

  async get<T>(path: string): Promise<T> {
    return this.request<T>(path);
  }

  async post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async put<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async patch<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "DELETE" });
  }
}

export const api = new ApiClient(API_BASE);
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/lib/api-client.ts frontend/src/types/auth.ts
git commit -m "feat: add API client and auth types with Zod validation"
```

---

### Task 11: Frontend Auth Pages (Login & Register)

**Files:**
- Create: `frontend/src/app/(auth)/login/page.tsx`
- Create: `frontend/src/app/(auth)/register/page.tsx`
- Create: `frontend/src/app/(auth)/layout.tsx`
- Create: `frontend/src/app/(dashboard)/dashboard/page.tsx`

- [ ] **Step 1: Create auth layout**

```typescript
// frontend/src/app/(auth)/layout.tsx
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="w-full max-w-md p-6">{children}</div>
    </div>
  );
}
```

- [ ] **Step 2: Create login page**

```typescript
// frontend/src/app/(auth)/login/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { loginSchema, type LoginInput } from "@/types/auth";
import { api } from "@/lib/api-client";
import type { AuthResponse } from "@/types/auth";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const formData = new FormData(e.currentTarget);
    const input: LoginInput = {
      email: formData.get("email") as string,
      password: formData.get("password") as string,
    };

    const result = loginSchema.safeParse(input);
    if (!result.success) {
      setError(result.error.errors[0].message);
      setLoading(false);
      return;
    }

    try {
      await api.post<AuthResponse>("/api/auth/login", input);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "ログインに失敗しました");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-2xl text-center">ログイン</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <p className="text-sm text-destructive text-center">{error}</p>
          )}
          <div className="space-y-2">
            <Label htmlFor="email">メールアドレス</Label>
            <Input id="email" name="email" type="email" required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">パスワード</Label>
            <Input id="password" name="password" type="password" required />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "ログイン中..." : "ログイン"}
          </Button>
          <p className="text-sm text-center text-muted-foreground">
            アカウントがない場合は{" "}
            <Link href="/register" className="underline">
              新規登録
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  );
}
```

- [ ] **Step 3: Create register page**

```typescript
// frontend/src/app/(auth)/register/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { registerSchema, type RegisterInput } from "@/types/auth";
import { api } from "@/lib/api-client";
import type { AuthResponse } from "@/types/auth";

export default function RegisterPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const formData = new FormData(e.currentTarget);
    const input: RegisterInput = {
      email: formData.get("email") as string,
      name: formData.get("name") as string,
      password: formData.get("password") as string,
    };

    const result = registerSchema.safeParse(input);
    if (!result.success) {
      setError(result.error.errors[0].message);
      setLoading(false);
      return;
    }

    try {
      await api.post<AuthResponse>("/api/auth/register", input);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登録に失敗しました");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-2xl text-center">新規登録</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <p className="text-sm text-destructive text-center">{error}</p>
          )}
          <div className="space-y-2">
            <Label htmlFor="name">名前</Label>
            <Input id="name" name="name" required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="email">メールアドレス</Label>
            <Input id="email" name="email" type="email" required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">パスワード</Label>
            <Input id="password" name="password" type="password" required />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "登録中..." : "登録"}
          </Button>
          <p className="text-sm text-center text-muted-foreground">
            既にアカウントがある場合は{" "}
            <Link href="/login" className="underline">
              ログイン
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  );
}
```

- [ ] **Step 4: Create placeholder dashboard page**

```typescript
// frontend/src/app/(dashboard)/dashboard/page.tsx
export default function DashboardPage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold">Dashboard</h1>
      <p className="text-muted-foreground mt-2">Welcome to Diagram Tool</p>
    </div>
  );
}
```

- [ ] **Step 5: Verify all services start together**

Run: `docker compose up -d && docker compose ps`
Expected: All 3 services running (frontend, backend, db)

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/
git commit -m "feat: add login, register, and dashboard pages"
```

---

### Task 12: End-to-End Smoke Test

- [ ] **Step 1: Verify health endpoint**

Run: `curl http://localhost:8000/api/health`
Expected: `{"status":"ok"}`

- [ ] **Step 2: Test register via curl**

Run:
```bash
curl -c cookies.txt -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","name":"Test","password":"password123"}'
```
Expected: 201 with user JSON, cookies.txt contains access_token

- [ ] **Step 3: Test /me with cookie**

Run: `curl -b cookies.txt http://localhost:8000/api/auth/me`
Expected: 200 with user JSON

- [ ] **Step 4: Test login**

Run:
```bash
curl -c cookies.txt -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"password123"}'
```
Expected: 200 with user JSON

- [ ] **Step 5: Test logout**

Run:
```bash
curl -b cookies.txt -c cookies.txt -X POST http://localhost:8000/api/auth/logout
curl -b cookies.txt http://localhost:8000/api/auth/me
```
Expected: First returns 200, second returns 401

- [ ] **Step 6: Verify frontend loads**

Open: `http://localhost:3000/login`
Expected: Login form renders

- [ ] **Step 7: Clean up and commit**

```bash
rm -f cookies.txt
git add -A
git commit -m "chore: phase 1 complete - infrastructure and auth"
```
