import pytest
import pytest_asyncio

pytestmark = pytest.mark.asyncio


class TestListDiagrams:
    async def test_list_requires_auth(self, client):
        resp = await client.get("/api/diagrams")
        assert resp.status_code == 401

    async def test_list_empty(self, auth_client):
        resp = await auth_client.get("/api/diagrams")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1

    async def test_list_with_diagrams(self, auth_client):
        await auth_client.post(
            "/api/diagrams", json={"title": "D1", "diagram_type": "generic"}
        )
        await auth_client.post(
            "/api/diagrams", json={"title": "D2", "diagram_type": "flowchart"}
        )
        resp = await auth_client.get("/api/diagrams")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    async def test_list_pagination(self, auth_client):
        for i in range(3):
            await auth_client.post(
                "/api/diagrams", json={"title": f"D{i}", "diagram_type": "generic"}
            )
        resp = await auth_client.get("/api/diagrams?page=1&limit=2")
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 3
        assert data["pages"] == 2

    async def test_list_search(self, auth_client):
        await auth_client.post(
            "/api/diagrams", json={"title": "Alpha", "diagram_type": "generic"}
        )
        await auth_client.post(
            "/api/diagrams", json={"title": "Beta", "diagram_type": "generic"}
        )
        resp = await auth_client.get("/api/diagrams?q=Alpha")
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Alpha"

    async def test_list_filter_type(self, auth_client):
        await auth_client.post(
            "/api/diagrams", json={"title": "A", "diagram_type": "erd"}
        )
        await auth_client.post(
            "/api/diagrams", json={"title": "B", "diagram_type": "flowchart"}
        )
        resp = await auth_client.get("/api/diagrams?type=erd")
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["diagram_type"] == "erd"


class TestCreateDiagram:
    async def test_create_requires_auth(self, client):
        resp = await client.post(
            "/api/diagrams", json={"title": "Test", "diagram_type": "generic"}
        )
        assert resp.status_code == 401

    async def test_create_success(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams",
            json={"title": "My Diagram", "diagram_type": "flowchart"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My Diagram"
        assert data["diagram_type"] == "flowchart"
        assert "id" in data

    async def test_create_minimal(self, auth_client):
        resp = await auth_client.post("/api/diagrams", json={"title": "Min"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagram_type"] == "generic"

    async def test_create_invalid_title(self, auth_client):
        resp = await auth_client.post("/api/diagrams", json={"title": ""})
        assert resp.status_code == 422


class TestGetDiagram:
    async def test_get_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.get(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 401

    async def test_get_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Get Me", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "Get Me"

    async def test_get_not_found(self, auth_client):
        import uuid

        resp = await auth_client.get(f"/api/diagrams/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestUpdateDiagram:
    async def test_update_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Old Title", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.put(
            f"/api/diagrams/{diagram_id}", json={"title": "New Title"}
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "New Title"

    async def test_update_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/diagrams/{diagram_id}", json={"title": "Hacked"}
        )
        assert resp.status_code == 401


class TestDeleteDiagram:
    async def test_delete_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Delete Me", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 204

        # Verify it's gone
        get_resp = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert get_resp.status_code == 404

    async def test_delete_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.delete(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 401


class TestDuplicateDiagram:
    async def test_duplicate_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Original", "diagram_type": "erd"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.post(f"/api/diagrams/{diagram_id}/duplicate")
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Original (copy)"
        assert data["id"] != diagram_id

    async def test_duplicate_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.post(f"/api/diagrams/{diagram_id}/duplicate")
        assert resp.status_code == 401
