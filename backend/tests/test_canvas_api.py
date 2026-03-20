import pytest

pytestmark = pytest.mark.asyncio


class TestCanvasPut:
    async def test_replace_canvas_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Canvas Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert resp.status_code == 401

    async def test_replace_canvas_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Canvas Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": [
                    {"type": "default", "position_x": 10, "position_y": 20},
                    {"type": "default", "position_x": 100, "position_y": 200},
                ],
                "edges": [],
            },
        )
        assert resp.status_code == 200

    async def test_replace_canvas_not_found(self, auth_client):
        import uuid

        resp = await auth_client.put(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert resp.status_code == 404


class TestCanvasPatch:
    async def test_patch_canvas_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Patch Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={"nodes": {"added": [], "updated": [], "removed": []}, "edges": {"added": [], "updated": [], "removed": []}},
        )
        assert resp.status_code == 401

    async def test_patch_canvas_add_nodes(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Patch Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [
                        {"type": "default", "position_x": 50, "position_y": 60}
                    ],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 200

    async def test_patch_canvas_not_found(self, auth_client):
        import uuid

        resp = await auth_client.patch(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={"nodes": {"added": [], "updated": [], "removed": []}, "edges": {"added": [], "updated": [], "removed": []}},
        )
        assert resp.status_code == 404
