import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.diagram import DiagramVersion
from app.services.version import VersionService, AUTO_SNAPSHOT_INTERVAL


def _make_version(
    version_number: int = 1,
    snapshot: dict | None = None,
    diff: dict | None = None,
    created_at: datetime | None = None,
    label: str | None = None,
) -> DiagramVersion:
    v = MagicMock(spec=DiagramVersion)
    v.id = uuid.uuid4()
    v.diagram_id = uuid.uuid4()
    v.version_number = version_number
    v.snapshot = snapshot or {"nodes": [], "edges": []}
    v.diff = diff
    v.label = label
    v.created_by = uuid.uuid4()
    v.created_at = created_at or datetime.now(tz=timezone.utc)
    return v


@pytest.fixture
def version_repo() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def canvas_repo() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def service(version_repo: AsyncMock, canvas_repo: AsyncMock) -> VersionService:
    return VersionService(version_repo=version_repo, canvas_repo=canvas_repo)


class TestShouldAutoSnapshot:
    @pytest.mark.asyncio
    async def test_true_when_no_versions(
        self, service: VersionService, version_repo: AsyncMock
    ):
        version_repo.get_latest_version.return_value = None
        assert await service.should_auto_snapshot(uuid.uuid4()) is True

    @pytest.mark.asyncio
    async def test_true_when_old_version(
        self, service: VersionService, version_repo: AsyncMock
    ):
        old_time = datetime.now(tz=timezone.utc) - timedelta(minutes=10)
        version_repo.get_latest_version.return_value = _make_version(
            created_at=old_time
        )
        assert await service.should_auto_snapshot(uuid.uuid4()) is True

    @pytest.mark.asyncio
    async def test_false_when_recent_version(
        self, service: VersionService, version_repo: AsyncMock
    ):
        recent_time = datetime.now(tz=timezone.utc) - timedelta(minutes=1)
        version_repo.get_latest_version.return_value = _make_version(
            created_at=recent_time
        )
        assert await service.should_auto_snapshot(uuid.uuid4()) is False


class TestCreateAutoSnapshot:
    @pytest.mark.asyncio
    async def test_creates_when_interval_met(
        self, service: VersionService, version_repo: AsyncMock, canvas_repo: AsyncMock
    ):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()
        version_repo.get_latest_version.return_value = None
        canvas_repo.get_current_snapshot.return_value = {"nodes": [], "edges": []}
        new_version = _make_version()
        version_repo.create_snapshot.return_value = new_version

        result = await service.create_auto_snapshot(diagram_id, user_id)
        assert result is not None
        version_repo.create_snapshot.assert_called_once()

    @pytest.mark.asyncio
    async def test_returns_none_when_recent(
        self, service: VersionService, version_repo: AsyncMock
    ):
        recent = _make_version(
            created_at=datetime.now(tz=timezone.utc) - timedelta(minutes=1)
        )
        version_repo.get_latest_version.return_value = recent

        result = await service.create_auto_snapshot(uuid.uuid4(), uuid.uuid4())
        assert result is None


class TestCreateManualSnapshot:
    @pytest.mark.asyncio
    async def test_always_creates(
        self, service: VersionService, version_repo: AsyncMock, canvas_repo: AsyncMock
    ):
        version_repo.get_latest_version.return_value = None
        canvas_repo.get_current_snapshot.return_value = {"nodes": [], "edges": []}
        new_version = _make_version(label="My save")
        version_repo.create_snapshot.return_value = new_version

        result = await service.create_manual_snapshot(
            uuid.uuid4(), uuid.uuid4(), label="My save"
        )
        assert result is not None
        version_repo.create_snapshot.assert_called_once()


class TestComputeDiff:
    def test_added_nodes(self, service: VersionService):
        snap_a = {"nodes": [], "edges": []}
        snap_b = {"nodes": [{"id": str(uuid.uuid4()), "type": "rect"}], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["added"] == 1
        assert result.summary["removed"] == 0
        assert result.summary["changed"] == 0

    def test_removed_edges(self, service: VersionService):
        edge_id = str(uuid.uuid4())
        snap_a = {"nodes": [], "edges": [{"id": edge_id, "type": "bezier"}]}
        snap_b = {"nodes": [], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["removed"] == 1
        assert len(result.entries) == 1
        assert result.entries[0].entity_type == "edge"

    def test_changed_node(self, service: VersionService):
        node_id = str(uuid.uuid4())
        snap_a = {"nodes": [{"id": node_id, "type": "rect", "x": 0}], "edges": []}
        snap_b = {"nodes": [{"id": node_id, "type": "rect", "x": 100}], "edges": []}
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["changed"] == 1
        assert result.entries[0].previous_data is not None

    def test_no_changes(self, service: VersionService):
        node_id = str(uuid.uuid4())
        snap = {"nodes": [{"id": node_id, "type": "rect"}], "edges": []}
        result = service.compute_diff(snap, snap, from_version=1, to_version=2)
        assert len(result.entries) == 0

    def test_mixed_changes(self, service: VersionService):
        n1 = str(uuid.uuid4())
        n2 = str(uuid.uuid4())
        n3 = str(uuid.uuid4())
        snap_a = {
            "nodes": [
                {"id": n1, "type": "rect"},
                {"id": n2, "type": "circle", "x": 0},
            ],
            "edges": [],
        }
        snap_b = {
            "nodes": [
                {"id": n2, "type": "circle", "x": 50},
                {"id": n3, "type": "diamond"},
            ],
            "edges": [],
        }
        result = service.compute_diff(snap_a, snap_b, from_version=1, to_version=2)
        assert result.summary["added"] == 1
        assert result.summary["removed"] == 1
        assert result.summary["changed"] == 1


class TestRestoreVersion:
    @pytest.mark.asyncio
    async def test_restore_creates_new_version(
        self, service: VersionService, version_repo: AsyncMock, canvas_repo: AsyncMock
    ):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()
        target_snapshot = {"nodes": [{"id": str(uuid.uuid4())}], "edges": []}
        target = _make_version(version_number=2, snapshot=target_snapshot)
        version_repo.get_by_version_number.return_value = target

        new_version = _make_version(version_number=5, label="Restored from version 2")
        version_repo.create_snapshot.return_value = new_version

        result, restored_num = await service.restore_version(
            diagram_id, 2, user_id
        )
        assert restored_num == 2
        canvas_repo.restore_snapshot.assert_called_once_with(
            diagram_id, target_snapshot
        )
        version_repo.create_snapshot.assert_called_once()

    @pytest.mark.asyncio
    async def test_restore_raises_if_not_found(
        self, service: VersionService, version_repo: AsyncMock
    ):
        version_repo.get_by_version_number.return_value = None
        with pytest.raises(ValueError, match="not found"):
            await service.restore_version(uuid.uuid4(), 99, uuid.uuid4())

    @pytest.mark.asyncio
    async def test_restore_raises_if_pruned(
        self, service: VersionService, version_repo: AsyncMock
    ):
        version_repo.get_by_version_number.return_value = _make_version(
            version_number=1, snapshot=None
        )
        # Mock spec has snapshot=None but we need to set it explicitly
        version_repo.get_by_version_number.return_value.snapshot = None
        with pytest.raises(ValueError, match="pruned"):
            await service.restore_version(uuid.uuid4(), 1, uuid.uuid4())


class TestCreateSnapshotHelper:
    @pytest.mark.asyncio
    async def test_computes_diff_from_latest(
        self, service: VersionService, version_repo: AsyncMock, canvas_repo: AsyncMock
    ):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()

        latest = _make_version(
            version_number=1,
            snapshot={"nodes": [], "edges": []},
        )
        version_repo.get_latest_version.return_value = latest
        canvas_repo.get_current_snapshot.return_value = {
            "nodes": [{"id": str(uuid.uuid4()), "type": "rect"}],
            "edges": [],
        }
        new_version = _make_version(version_number=2)
        version_repo.create_snapshot.return_value = new_version

        result = await service.create_manual_snapshot(diagram_id, user_id)
        call_args = version_repo.create_snapshot.call_args
        assert call_args.kwargs.get("diff") is not None or (
            len(call_args.args) > 3 and call_args.args[3] is not None
        )
        version_repo.prune_old_snapshots.assert_called_once()
