import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest_asyncio.fixture
async def diagram_id(auth_client: AsyncClient) -> uuid.UUID:
    resp = await auth_client.post(
        "/api/diagrams", json={"title": "Version Test Diagram"}
    )
    assert resp.status_code == 201
    return uuid.UUID(resp.json()["id"])


@pytest_asyncio.fixture
async def diagram_with_canvas(
    auth_client: AsyncClient, diagram_id: uuid.UUID
) -> uuid.UUID:
    await auth_client.put(
        f"/api/diagrams/{diagram_id}/canvas",
        json={
            "nodes": [
                {"type": "rect", "position_x": 0, "position_y": 0},
                {"type": "circle", "position_x": 100, "position_y": 100},
            ],
            "edges": [],
        },
    )
    return diagram_id


@pytest.mark.asyncio
class TestListVersions:
    async def test_empty_list(
        self, auth_client: AsyncClient, diagram_id: uuid.UUID
    ):
        resp = await auth_client.get(f"/api/diagrams/{diagram_id}/versions")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_list_after_create(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        # Create a manual snapshot
        resp = await auth_client.post(
            f"/api/diagrams/{did}/versions", json={"label": "v1"}
        )
        assert resp.status_code == 201

        resp = await auth_client.get(f"/api/diagrams/{did}/versions")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 1
        assert items[0]["version_number"] == 1
        assert items[0]["label"] == "v1"
        assert items[0]["node_count"] == 2

    async def test_requires_auth(self, client: AsyncClient, diagram_id: uuid.UUID):
        resp = await client.get(f"/api/diagrams/{diagram_id}/versions")
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestGetVersion:
    async def test_get_existing(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})
        resp = await auth_client.get(f"/api/diagrams/{did}/versions/1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["version_number"] == 1
        assert data["snapshot"] is not None

    async def test_get_not_found(
        self, auth_client: AsyncClient, diagram_id: uuid.UUID
    ):
        resp = await auth_client.get(f"/api/diagrams/{diagram_id}/versions/99")
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestCreateManualSnapshot:
    async def test_create_with_label(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        resp = await auth_client.post(
            f"/api/diagrams/{did}/versions", json={"label": "Before refactor"}
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["version_number"] == 1
        assert data["label"] == "Before refactor"

    async def test_create_without_label(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        resp = await auth_client.post(f"/api/diagrams/{did}/versions", json={})
        assert resp.status_code == 201
        assert resp.json()["label"] is None

    async def test_increments_version(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})
        resp = await auth_client.post(f"/api/diagrams/{did}/versions", json={})
        assert resp.status_code == 201
        assert resp.json()["version_number"] == 2

    async def test_owner_only(
        self,
        auth_client: AsyncClient,
        other_auth_client: AsyncClient,
        diagram_with_canvas: uuid.UUID,
    ):
        did = diagram_with_canvas
        resp = await other_auth_client.post(
            f"/api/diagrams/{did}/versions", json={}
        )
        assert resp.status_code == 403


@pytest.mark.asyncio
class TestComputeDiff:
    async def test_diff_between_versions(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        # Create version 1
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})

        # Update canvas
        await auth_client.put(
            f"/api/diagrams/{did}/canvas",
            json={
                "nodes": [
                    {"type": "rect", "position_x": 50, "position_y": 50},
                ],
                "edges": [],
            },
        )
        # Create version 2
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})

        resp = await auth_client.get(f"/api/diagrams/{did}/versions/1/diff/2")
        assert resp.status_code == 200
        data = resp.json()
        assert data["from_version"] == 1
        assert data["to_version"] == 2
        assert "entries" in data
        assert "summary" in data

    async def test_diff_version_not_found(
        self, auth_client: AsyncClient, diagram_id: uuid.UUID
    ):
        resp = await auth_client.get(
            f"/api/diagrams/{diagram_id}/versions/1/diff/2"
        )
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestRestoreVersion:
    async def test_restore_creates_new_version(
        self, auth_client: AsyncClient, diagram_with_canvas: uuid.UUID
    ):
        did = diagram_with_canvas
        # Create version 1
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})

        # Update canvas
        await auth_client.put(
            f"/api/diagrams/{did}/canvas",
            json={"nodes": [], "edges": []},
        )
        # Create version 2
        await auth_client.post(f"/api/diagrams/{did}/versions", json={})

        # Restore to version 1
        resp = await auth_client.post(
            f"/api/diagrams/{did}/versions/1/restore"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["restored_version"] == 1
        assert data["new_version_number"] == 3
        assert "Restored" in data["message"]

    async def test_restore_not_found(
        self, auth_client: AsyncClient, diagram_id: uuid.UUID
    ):
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/versions/99/restore"
        )
        assert resp.status_code == 404
