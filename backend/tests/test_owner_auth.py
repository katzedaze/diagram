import pytest

pytestmark = pytest.mark.asyncio


class TestOwnerAuthorization:
    """Test that only the diagram owner can access their diagrams."""

    async def test_owner_can_get_diagram(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "My Diagram", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "My Diagram"

    async def test_non_owner_gets_403_on_get(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.get(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 403

    async def test_non_owner_gets_403_on_put(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.put(
            f"/api/diagrams/{diagram_id}", json={"title": "Hacked"}
        )
        assert resp.status_code == 403

    async def test_non_owner_gets_403_on_delete(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.delete(f"/api/diagrams/{diagram_id}")
        assert resp.status_code == 403

    async def test_non_owner_gets_403_on_duplicate(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.post(f"/api/diagrams/{diagram_id}/duplicate")
        assert resp.status_code == 403

    async def test_non_owner_gets_403_on_canvas_put(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert resp.status_code == 403

    async def test_non_owner_gets_403_on_canvas_patch(self, auth_client, other_auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await other_auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {"added": [], "updated": [], "removed": []},
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 403
