import uuid

import pytest

pytestmark = pytest.mark.asyncio

NODE_1_ID = "11111111-1111-1111-1111-111111111111"
NODE_2_ID = "22222222-2222-2222-2222-222222222222"


async def _create_diagram_with_nodes(auth_client, diagram_type="flowchart"):
    """Helper to create a diagram and add canvas data via API."""
    resp = await auth_client.post(
        "/api/diagrams",
        json={"title": "Export Test", "diagram_type": diagram_type},
    )
    assert resp.status_code == 201
    diagram_id = resp.json()["id"]

    # Save canvas
    canvas_resp = await auth_client.put(
        f"/api/diagrams/{diagram_id}/canvas",
        json={
            "nodes": [
                {
                    "id": NODE_1_ID,
                    "type": "process",
                    "position_x": 0,
                    "position_y": 0,
                    "data": {"label": "Step One"},
                },
                {
                    "id": NODE_2_ID,
                    "type": "decision",
                    "position_x": 0,
                    "position_y": 100,
                    "data": {"label": "Check"},
                },
            ],
            "edges": [
                {
                    "source_node_id": NODE_1_ID,
                    "target_node_id": NODE_2_ID,
                    "type": "bezier",
                    "data": {},
                }
            ],
        },
    )
    assert canvas_resp.status_code == 200, f"Canvas save failed: {canvas_resp.text}"
    return diagram_id


class TestExportEndpoint:
    async def test_export_requires_auth(self, client):
        resp = await client.post(
            "/api/diagrams/00000000-0000-0000-0000-000000000000/export?format=json"
        )
        assert resp.status_code == 401

    async def test_export_json(self, auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=json"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Export Test"
        assert data["diagram_type"] == "flowchart"
        assert len(data["nodes"]) == 2
        assert len(data["edges"]) == 1

    async def test_export_mermaid(self, auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=mermaid"
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/plain")
        text = resp.text
        assert "graph TD" in text
        assert "Step One" in text
        assert "Check" in text

    async def test_export_plantuml(self, auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=plantuml"
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/plain")
        text = resp.text
        assert "@startuml" in text
        assert "@enduml" in text
        assert "Step One" in text

    async def test_export_pdf(self, auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=pdf"
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content[:5] == b"%PDF-"

    async def test_export_unsupported_format(self, auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=xml"
        )
        assert resp.status_code == 400
        assert "Unsupported format" in resp.json()["detail"]

    async def test_export_other_user_forbidden(self, auth_client, other_auth_client):
        diagram_id = await _create_diagram_with_nodes(auth_client)
        resp = await other_auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=json"
        )
        assert resp.status_code == 403

    async def test_export_nonexistent_diagram(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams/00000000-0000-0000-0000-000000000001/export?format=json"
        )
        assert resp.status_code == 404
