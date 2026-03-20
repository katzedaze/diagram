import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.diagram import DiagramRepository


@pytest_asyncio.fixture
async def diagram_repo(db_session: AsyncSession) -> DiagramRepository:
    return DiagramRepository(db_session)


@pytest_asyncio.fixture
async def system_user(db_session: AsyncSession) -> User:
    user = User(
        email="system@diagram.local",
        name="System",
        provider="email",
        password_hash="hashed",
    )
    db_session.add(user)
    await db_session.flush()
    return user


# ---------------------------------------------------------------------------
# GET /api/templates
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_templates_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/templates")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_list_templates_empty(auth_client: AsyncClient):
    resp = await auth_client.get("/api/templates")
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
    assert data["system_count"] == 0
    assert data["user_count"] == 0


@pytest.mark.asyncio
async def test_list_templates_with_data(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
    system_user: User,
):
    user_id = auth_client.test_user.id
    await diagram_repo.create(
        user_id=system_user.id, title="System Template", is_template=True
    )
    await diagram_repo.create(
        user_id=user_id, title="User Template", is_template=True
    )
    # Regular diagram should not appear
    await diagram_repo.create(
        user_id=user_id, title="Regular Diagram", is_template=False
    )

    resp = await auth_client.get("/api/templates")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 2
    assert data["system_count"] == 1
    assert data["user_count"] == 1


# ---------------------------------------------------------------------------
# POST /api/templates (save diagram as template)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_as_template(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
):
    user_id = auth_client.test_user.id
    diagram = await diagram_repo.create(
        user_id=user_id, title="My Diagram", description="Desc"
    )

    resp = await auth_client.post(
        "/api/templates",
        json={
            "diagram_id": str(diagram.id),
            "title": "My Template",
            "description": "Template desc",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "My Template"
    assert data["description"] == "Template desc"


@pytest.mark.asyncio
async def test_save_as_template_not_found(auth_client: AsyncClient):
    resp = await auth_client.post(
        "/api/templates",
        json={
            "diagram_id": str(uuid.uuid4()),
            "title": "Ghost Template",
        },
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_save_as_template_invalid_title(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
):
    user_id = auth_client.test_user.id
    diagram = await diagram_repo.create(user_id=user_id, title="D")

    resp = await auth_client.post(
        "/api/templates",
        json={"diagram_id": str(diagram.id), "title": ""},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# POST /api/templates/{template_id}/use
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_use_template(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
):
    user_id = auth_client.test_user.id
    template = await diagram_repo.create(
        user_id=user_id, title="Template", is_template=True
    )

    resp = await auth_client.post(
        f"/api/templates/{template.id}/use",
        json={"title": "New Diagram"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "New Diagram"
    assert data["is_template"] is False
    assert data["template_id"] == str(template.id)


@pytest.mark.asyncio
async def test_use_template_not_found(auth_client: AsyncClient):
    resp = await auth_client.post(
        f"/api/templates/{uuid.uuid4()}/use",
        json={"title": "Nothing"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_use_system_template(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
    system_user: User,
):
    template = await diagram_repo.create(
        user_id=system_user.id, title="System Template", is_template=True
    )

    resp = await auth_client.post(
        f"/api/templates/{template.id}/use",
        json={"title": "From System"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "From System"
    assert data["template_id"] == str(template.id)


# ---------------------------------------------------------------------------
# DELETE /api/templates/{template_id}
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_template(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
):
    user_id = auth_client.test_user.id
    template = await diagram_repo.create(
        user_id=user_id, title="Delete Me", is_template=True
    )

    resp = await auth_client.delete(f"/api/templates/{template.id}")
    assert resp.status_code == 204

    # Verify it's gone from list
    list_resp = await auth_client.get("/api/templates")
    assert list_resp.json()["items"] == []


@pytest.mark.asyncio
async def test_delete_template_not_found(auth_client: AsyncClient):
    resp = await auth_client.delete(f"/api/templates/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_system_template_forbidden(
    auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
    system_user: User,
):
    template = await diagram_repo.create(
        user_id=system_user.id, title="System", is_template=True
    )

    resp = await auth_client.delete(f"/api/templates/{template.id}")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_delete_other_users_template_forbidden(
    auth_client: AsyncClient,
    other_auth_client: AsyncClient,
    diagram_repo: DiagramRepository,
):
    other_user_id = other_auth_client.test_user.id
    template = await diagram_repo.create(
        user_id=other_user_id, title="Other's", is_template=True
    )

    resp = await auth_client.delete(f"/api/templates/{template.id}")
    assert resp.status_code == 403
