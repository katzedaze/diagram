"""Comprehensive edge-case tests for VersionService.compute_diff."""

import uuid

import pytest
from unittest.mock import AsyncMock

from app.services.version import VersionService


def _id() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def service() -> VersionService:
    return VersionService(
        version_repo=AsyncMock(),
        canvas_repo=AsyncMock(),
    )


class TestPositionOnlyChange:
    def test_node_moved_same_label(self, service: VersionService):
        node_id = _id()
        snap_a = {
            "nodes": [{"id": node_id, "label": "A", "position_x": 0, "position_y": 0}],
            "edges": [],
        }
        snap_b = {
            "nodes": [{"id": node_id, "label": "A", "position_x": 100, "position_y": 200}],
            "edges": [],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary == {"added": 0, "removed": 0, "changed": 1}
        entry = result.entries[0]
        assert entry.change_type == "changed"
        assert entry.entity_type == "node"
        assert entry.previous_data["position_x"] == 0
        assert entry.data["position_x"] == 100


class TestStyleOnlyChange:
    def test_color_changed(self, service: VersionService):
        node_id = _id()
        snap_a = {
            "nodes": [{"id": node_id, "label": "X", "color": "#ff0000"}],
            "edges": [],
        }
        snap_b = {
            "nodes": [{"id": node_id, "label": "X", "color": "#00ff00"}],
            "edges": [],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary == {"added": 0, "removed": 0, "changed": 1}
        assert result.entries[0].previous_data["color"] == "#ff0000"
        assert result.entries[0].data["color"] == "#00ff00"


class TestLabelChange:
    def test_node_label_changed(self, service: VersionService):
        node_id = _id()
        snap_a = {
            "nodes": [{"id": node_id, "label": "Old Label"}],
            "edges": [],
        }
        snap_b = {
            "nodes": [{"id": node_id, "label": "New Label"}],
            "edges": [],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["changed"] == 1
        assert result.entries[0].data["label"] == "New Label"
        assert result.entries[0].previous_data["label"] == "Old Label"


class TestMultipleSimultaneousChanges:
    def test_add_remove_and_change_in_one_diff(self, service: VersionService):
        kept_id = _id()
        removed_id = _id()
        added_id = _id()
        edge_removed_id = _id()
        edge_added_id = _id()

        snap_a = {
            "nodes": [
                {"id": kept_id, "label": "Kept", "x": 0},
                {"id": removed_id, "label": "ToRemove"},
            ],
            "edges": [
                {"id": edge_removed_id, "source": kept_id, "target": removed_id},
            ],
        }
        snap_b = {
            "nodes": [
                {"id": kept_id, "label": "Kept", "x": 50},
                {"id": added_id, "label": "New"},
            ],
            "edges": [
                {"id": edge_added_id, "source": kept_id, "target": added_id},
            ],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)

        assert result.summary["added"] == 2  # 1 node + 1 edge
        assert result.summary["removed"] == 2  # 1 node + 1 edge
        assert result.summary["changed"] == 1  # 1 node changed

        types = {(e.change_type, e.entity_type) for e in result.entries}
        assert ("added", "node") in types
        assert ("added", "edge") in types
        assert ("removed", "node") in types
        assert ("removed", "edge") in types
        assert ("changed", "node") in types


class TestEmptySnapshots:
    def test_both_empty_no_diff(self, service: VersionService):
        snap_a = {"nodes": [], "edges": []}
        snap_b = {"nodes": [], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert len(result.entries) == 0
        assert result.summary == {"added": 0, "removed": 0, "changed": 0}

    def test_missing_keys_treated_as_empty(self, service: VersionService):
        result = service.compute_diff({}, {}, from_version=1, to_version=2)
        assert len(result.entries) == 0
        assert result.summary == {"added": 0, "removed": 0, "changed": 0}

    def test_from_empty_to_populated(self, service: VersionService):
        node_id = _id()
        edge_id = _id()
        snap_a = {"nodes": [], "edges": []}
        snap_b = {
            "nodes": [{"id": node_id, "label": "N"}],
            "edges": [{"id": edge_id, "source": node_id, "target": node_id}],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary == {"added": 2, "removed": 0, "changed": 0}

    def test_from_populated_to_empty(self, service: VersionService):
        node_id = _id()
        snap_a = {"nodes": [{"id": node_id, "label": "N"}], "edges": []}
        snap_b = {"nodes": [], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary == {"added": 0, "removed": 1, "changed": 0}


class TestEdgeChanges:
    def test_edge_added(self, service: VersionService):
        edge_id = _id()
        snap_a = {"nodes": [], "edges": []}
        snap_b = {
            "nodes": [],
            "edges": [{"id": edge_id, "source": "a", "target": "b", "type": "bezier"}],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["added"] == 1
        assert result.entries[0].entity_type == "edge"

    def test_edge_removed(self, service: VersionService):
        edge_id = _id()
        snap_a = {
            "nodes": [],
            "edges": [{"id": edge_id, "source": "a", "target": "b"}],
        }
        snap_b = {"nodes": [], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["removed"] == 1
        assert result.entries[0].entity_type == "edge"

    def test_edge_changed(self, service: VersionService):
        edge_id = _id()
        snap_a = {
            "nodes": [],
            "edges": [{"id": edge_id, "source": "a", "target": "b", "label": "old"}],
        }
        snap_b = {
            "nodes": [],
            "edges": [{"id": edge_id, "source": "a", "target": "c", "label": "new"}],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["changed"] == 1
        entry = result.entries[0]
        assert entry.entity_type == "edge"
        assert entry.previous_data["target"] == "b"
        assert entry.data["target"] == "c"


class TestNodeAllFieldsChanged:
    def test_every_field_differs(self, service: VersionService):
        node_id = _id()
        snap_a = {
            "nodes": [
                {
                    "id": node_id,
                    "label": "Old",
                    "type": "rect",
                    "position_x": 0,
                    "position_y": 0,
                    "width": 100,
                    "height": 50,
                    "color": "#000",
                    "data": {"key": "val1"},
                }
            ],
            "edges": [],
        }
        snap_b = {
            "nodes": [
                {
                    "id": node_id,
                    "label": "New",
                    "type": "circle",
                    "position_x": 500,
                    "position_y": 600,
                    "width": 200,
                    "height": 200,
                    "color": "#fff",
                    "data": {"key": "val2"},
                }
            ],
            "edges": [],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary == {"added": 0, "removed": 0, "changed": 1}
        entry = result.entries[0]
        assert entry.change_type == "changed"
        assert entry.previous_data["label"] == "Old"
        assert entry.data["label"] == "New"
        assert entry.previous_data["color"] == "#000"
        assert entry.data["color"] == "#fff"


class TestLargeSnapshot:
    def test_only_changed_nodes_in_diff(self, service: VersionService):
        """Create 15 nodes; change 2, add 1, remove 1. Verify only those 4 appear."""
        node_ids = [_id() for _ in range(15)]
        nodes_a = [
            {"id": nid, "label": f"Node-{i}", "x": i * 10}
            for i, nid in enumerate(node_ids)
        ]
        # snap_b: keep 13 unchanged, change 2 (index 0, 1), remove 1 (index 14), add 1 new
        nodes_b = list(nodes_a)  # shallow copy of list
        # Change node 0
        nodes_b[0] = {**nodes_a[0], "label": "Changed-0"}
        # Change node 1
        nodes_b[1] = {**nodes_a[1], "x": 999}
        # Remove last node
        nodes_b = nodes_b[:-1]
        # Add a new node
        new_id = _id()
        nodes_b.append({"id": new_id, "label": "Brand New", "x": 0})

        edge_ids = [_id() for _ in range(5)]
        edges = [
            {"id": eid, "source": node_ids[0], "target": node_ids[1]}
            for eid in edge_ids
        ]

        snap_a = {"nodes": nodes_a, "edges": edges}
        snap_b = {"nodes": nodes_b, "edges": edges}

        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)

        assert result.summary["added"] == 1
        assert result.summary["removed"] == 1
        assert result.summary["changed"] == 2
        assert len(result.entries) == 4

        # Unchanged nodes/edges must NOT appear
        entry_ids = {str(e.id) for e in result.entries}
        for nid in node_ids[2:14]:
            assert nid not in entry_ids

    def test_version_numbers_pass_through(self, service: VersionService):
        result = service.compute_diff(
            {"nodes": [], "edges": []},
            {"nodes": [], "edges": []},
            from_version=42,
            to_version=43,
        )
        assert result.from_version == 42
        assert result.to_version == 43
