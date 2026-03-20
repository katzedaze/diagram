import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.version import (
    DiffEntry,
    DiffResult,
    VersionCreate,
    VersionListItem,
    VersionResponse,
    VersionRestoreResponse,
)


class TestVersionCreate:
    def test_default_label_none(self):
        schema = VersionCreate()
        assert schema.label is None

    def test_with_label(self):
        schema = VersionCreate(label="Manual save")
        assert schema.label == "Manual save"


class TestVersionListItem:
    def test_valid(self):
        item = VersionListItem(
            id=uuid.uuid4(),
            version_number=1,
            label="v1",
            created_by=uuid.uuid4(),
            created_at=datetime.now(tz=timezone.utc),
            node_count=5,
            edge_count=3,
        )
        assert item.version_number == 1
        assert item.node_count == 5

    def test_version_number_must_be_positive(self):
        with pytest.raises(ValidationError):
            VersionListItem(
                id=uuid.uuid4(),
                version_number=0,
                created_by=uuid.uuid4(),
                created_at=datetime.now(tz=timezone.utc),
                node_count=0,
                edge_count=0,
            )

    def test_node_count_cannot_be_negative(self):
        with pytest.raises(ValidationError):
            VersionListItem(
                id=uuid.uuid4(),
                version_number=1,
                created_by=uuid.uuid4(),
                created_at=datetime.now(tz=timezone.utc),
                node_count=-1,
                edge_count=0,
            )


class TestVersionResponse:
    def test_valid(self):
        resp = VersionResponse(
            id=uuid.uuid4(),
            version_number=3,
            label=None,
            snapshot={"nodes": [], "edges": []},
            diff=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(tz=timezone.utc),
        )
        assert resp.version_number == 3
        assert resp.snapshot == {"nodes": [], "edges": []}


class TestDiffEntry:
    def test_valid_added(self):
        entry = DiffEntry(
            id=uuid.uuid4(),
            change_type="added",
            entity_type="node",
            data={"type": "rect"},
        )
        assert entry.change_type == "added"
        assert entry.previous_data is None

    def test_valid_changed(self):
        entry = DiffEntry(
            id=uuid.uuid4(),
            change_type="changed",
            entity_type="edge",
            data={"type": "bezier"},
            previous_data={"type": "straight"},
        )
        assert entry.previous_data is not None

    def test_invalid_change_type(self):
        with pytest.raises(ValidationError):
            DiffEntry(
                id=uuid.uuid4(),
                change_type="modified",
                entity_type="node",
                data={},
            )

    def test_invalid_entity_type(self):
        with pytest.raises(ValidationError):
            DiffEntry(
                id=uuid.uuid4(),
                change_type="added",
                entity_type="diagram",
                data={},
            )


class TestDiffResult:
    def test_valid(self):
        result = DiffResult(
            from_version=1,
            to_version=2,
            entries=[],
            summary={"added": 1, "removed": 0, "changed": 2},
        )
        assert result.from_version == 1
        assert result.summary["added"] == 1


class TestVersionRestoreResponse:
    def test_valid(self):
        resp = VersionRestoreResponse(
            restored_version=2,
            new_version_number=5,
            message="Restored to version 2",
        )
        assert resp.restored_version == 2
