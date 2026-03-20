import uuid

import pytest
from pydantic import ValidationError

from app.schemas.diagram import (
    CanvasFullPayload,
    CanvasPatchPayload,
    DiagramCreate,
    DiagramResponse,
    DiagramType,
    DiagramUpdate,
    EdgeChange,
    EdgeData,
    EdgeUpdateData,
    NodeChange,
    NodeData,
    NodeUpdateData,
    PaginatedDiagramResponse,
)


# ---------------------------------------------------------------------------
# DiagramCreate
# ---------------------------------------------------------------------------


class TestDiagramCreate:
    def test_minimal(self):
        d = DiagramCreate(title="My Diagram")
        assert d.title == "My Diagram"
        assert d.description is None
        assert d.diagram_type == DiagramType.generic

    def test_all_fields(self):
        d = DiagramCreate(
            title="ERD",
            description="Entity-relationship diagram",
            diagram_type=DiagramType.erd,
        )
        assert d.diagram_type == DiagramType.erd

    def test_title_empty_rejected(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="")

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="x" * 256)

    def test_invalid_diagram_type_rejected(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="T", diagram_type="invalid_type")


# ---------------------------------------------------------------------------
# DiagramUpdate
# ---------------------------------------------------------------------------


class TestDiagramUpdate:
    def test_all_none(self):
        d = DiagramUpdate()
        assert d.title is None
        assert d.description is None
        assert d.diagram_type is None

    def test_partial(self):
        d = DiagramUpdate(title="New Title")
        assert d.title == "New Title"
        assert d.diagram_type is None

    def test_title_empty_rejected(self):
        with pytest.raises(ValidationError):
            DiagramUpdate(title="")


# ---------------------------------------------------------------------------
# DiagramResponse
# ---------------------------------------------------------------------------


class TestDiagramResponse:
    def test_from_dict(self):
        now_str = "2025-01-01T00:00:00+00:00"
        uid = uuid.uuid4()
        resp = DiagramResponse(
            id=uid,
            user_id=uid,
            title="Test",
            diagram_type="generic",
            is_template=False,
            is_deleted=False,
            created_at=now_str,
            updated_at=now_str,
        )
        assert resp.id == uid
        assert resp.title == "Test"


# ---------------------------------------------------------------------------
# PaginatedDiagramResponse
# ---------------------------------------------------------------------------


class TestPaginatedDiagramResponse:
    def test_build(self):
        p = PaginatedDiagramResponse.build(items=[], total=25, page=1, limit=10)
        assert p.pages == 3
        assert p.total == 25

    def test_build_single_page(self):
        p = PaginatedDiagramResponse.build(items=[], total=5, page=1, limit=10)
        assert p.pages == 1


# ---------------------------------------------------------------------------
# NodeData / NodeUpdateData
# ---------------------------------------------------------------------------


class TestNodeData:
    def test_defaults(self):
        n = NodeData(type="rectangle")
        assert n.position_x == 0.0
        assert n.width == 150.0
        assert n.data == {}

    def test_with_id(self):
        uid = uuid.uuid4()
        n = NodeData(id=uid, type="rectangle")
        assert n.id == uid


class TestNodeUpdateData:
    def test_only_id_required(self):
        uid = uuid.uuid4()
        n = NodeUpdateData(id=uid)
        assert n.type is None


# ---------------------------------------------------------------------------
# EdgeData / EdgeUpdateData
# ---------------------------------------------------------------------------


class TestEdgeData:
    def test_minimal(self):
        src, tgt = uuid.uuid4(), uuid.uuid4()
        e = EdgeData(source_node_id=src, target_node_id=tgt)
        assert e.type == "bezier"
        assert e.animated is False

    def test_missing_source_rejected(self):
        with pytest.raises(ValidationError):
            EdgeData(target_node_id=uuid.uuid4())


class TestEdgeUpdateData:
    def test_only_id_required(self):
        uid = uuid.uuid4()
        e = EdgeUpdateData(id=uid)
        assert e.source_node_id is None


# ---------------------------------------------------------------------------
# Canvas payload schemas
# ---------------------------------------------------------------------------


class TestCanvasPatchPayload:
    def test_empty(self):
        p = CanvasPatchPayload()
        assert p.nodes.added == []
        assert p.edges.removed == []

    def test_with_changes(self):
        uid = uuid.uuid4()
        p = CanvasPatchPayload(
            nodes=NodeChange(
                added=[NodeData(type="circle")],
                removed=[uid],
            ),
            edges=EdgeChange(),
        )
        assert len(p.nodes.added) == 1
        assert p.nodes.removed == [uid]


class TestCanvasFullPayload:
    def test_empty(self):
        p = CanvasFullPayload()
        assert p.nodes == []

    def test_with_data(self):
        src, tgt = uuid.uuid4(), uuid.uuid4()
        p = CanvasFullPayload(
            nodes=[NodeData(type="box")],
            edges=[EdgeData(source_node_id=src, target_node_id=tgt)],
        )
        assert len(p.nodes) == 1
        assert len(p.edges) == 1
