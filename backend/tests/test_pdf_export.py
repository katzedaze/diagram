import pytest

from app.services.pdf_export import generate_diagram_pdf


class TestGenerateDiagramPDF:
    def test_returns_bytes(self):
        data = {
            "title": "Test Diagram",
            "description": "A test",
            "diagram_type": "flowchart",
            "nodes": [],
            "edges": [],
        }
        result = generate_diagram_pdf(data)
        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_pdf_starts_with_header(self):
        data = {
            "title": "Test",
            "diagram_type": "generic",
            "nodes": [],
            "edges": [],
        }
        result = generate_diagram_pdf(data)
        assert result[:5] == b"%PDF-"

    def test_pdf_with_nodes_is_larger_than_empty(self):
        empty_data = {
            "title": "Empty",
            "diagram_type": "flowchart",
            "nodes": [],
            "edges": [],
        }
        node_data = {
            "title": "Node Test",
            "diagram_type": "flowchart",
            "nodes": [
                {"id": "1", "type": "process", "data": {"label": "First Step"}},
                {"id": "2", "type": "decision", "data": {"label": "Check"}},
            ],
            "edges": [],
        }
        empty_result = generate_diagram_pdf(empty_data)
        node_result = generate_diagram_pdf(node_data)
        assert node_result[:5] == b"%PDF-"
        # PDF with nodes should be larger than empty PDF
        assert len(node_result) > len(empty_result)

    def test_pdf_with_edges_is_larger_than_nodes_only(self):
        nodes_only = {
            "title": "Nodes Only",
            "diagram_type": "flowchart",
            "nodes": [
                {"id": "n1", "type": "process", "data": {"label": "Start"}},
                {"id": "n2", "type": "process", "data": {"label": "End"}},
            ],
            "edges": [],
        }
        with_edges = {
            "title": "With Edges",
            "diagram_type": "flowchart",
            "nodes": [
                {"id": "n1", "type": "process", "data": {"label": "Start"}},
                {"id": "n2", "type": "process", "data": {"label": "End"}},
            ],
            "edges": [
                {
                    "source_node_id": "n1",
                    "target_node_id": "n2",
                    "data": {"label": "next"},
                }
            ],
        }
        nodes_result = generate_diagram_pdf(nodes_only)
        edges_result = generate_diagram_pdf(with_edges)
        assert edges_result[:5] == b"%PDF-"
        assert len(edges_result) > len(nodes_result)

    def test_pdf_with_many_nodes_paginates(self):
        """Ensure many nodes don't crash (page breaks should occur)."""
        nodes = [
            {"id": str(i), "type": "process", "data": {"label": f"Node {i}"}}
            for i in range(50)
        ]
        data = {
            "title": "Big Diagram",
            "diagram_type": "flowchart",
            "nodes": nodes,
            "edges": [],
        }
        result = generate_diagram_pdf(data)
        assert result[:5] == b"%PDF-"
        assert len(result) > 100

    def test_pdf_empty_diagram(self):
        data = {
            "title": "Empty",
            "diagram_type": "generic",
            "nodes": [],
            "edges": [],
        }
        result = generate_diagram_pdf(data)
        assert result[:5] == b"%PDF-"

    def test_pdf_with_description_is_larger(self):
        no_desc = {
            "title": "No Desc",
            "diagram_type": "erd",
            "nodes": [],
            "edges": [],
        }
        with_desc = {
            "title": "Described",
            "description": "Important diagram description that adds content",
            "diagram_type": "erd",
            "nodes": [],
            "edges": [],
        }
        no_desc_result = generate_diagram_pdf(no_desc)
        with_desc_result = generate_diagram_pdf(with_desc)
        assert with_desc_result[:5] == b"%PDF-"
        assert len(with_desc_result) > len(no_desc_result)

    def test_pdf_with_missing_optional_fields(self):
        """Gracefully handle missing optional fields."""
        data = {
            "title": "Minimal",
            "diagram_type": "generic",
            "nodes": [
                {"id": "1", "type": "process", "data": {}},
            ],
            "edges": [
                {
                    "source_node_id": "1",
                    "target_node_id": "2",
                    "data": {},
                }
            ],
        }
        result = generate_diagram_pdf(data)
        assert result[:5] == b"%PDF-"


pytestmark_async = pytest.mark.asyncio


@pytest.mark.asyncio
class TestExportAPIPDF:
    """Test PDF export through the API endpoint."""

    async def test_export_pdf_returns_pdf(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams",
            json={"title": "PDF Test", "diagram_type": "flowchart"},
        )
        assert resp.status_code == 201
        diagram_id = resp.json()["id"]

        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=pdf"
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert "attachment" in resp.headers.get("content-disposition", "")
        assert resp.content[:5] == b"%PDF-"

    async def test_export_pdf_filename_matches_title(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams",
            json={"title": "My Cool Diagram", "diagram_type": "generic"},
        )
        diagram_id = resp.json()["id"]

        resp = await auth_client.post(
            f"/api/diagrams/{diagram_id}/export?format=pdf"
        )
        assert resp.status_code == 200
        assert "My Cool Diagram.pdf" in resp.headers.get("content-disposition", "")

    async def test_export_pdf_requires_auth(self, client):
        resp = await client.post(
            "/api/diagrams/00000000-0000-0000-0000-000000000000/export?format=pdf"
        )
        assert resp.status_code == 401
