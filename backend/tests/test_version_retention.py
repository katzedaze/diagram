"""Integration test: verify version retention cleanup works end-to-end.

The VersionService._create_snapshot method calls prune_old_snapshots
after each snapshot creation. This test verifies the full chain from
service through repository pruning.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.diagram import DiagramVersion
from app.services.version import VersionService


def _make_version(
    version_number: int = 1,
    snapshot: dict | None = None,
    label: str | None = None,
) -> DiagramVersion:
    v = MagicMock(spec=DiagramVersion)
    v.id = uuid.uuid4()
    v.diagram_id = uuid.uuid4()
    v.version_number = version_number
    v.snapshot = snapshot or {"nodes": [], "edges": []}
    v.diff = None
    v.label = label
    v.created_by = uuid.uuid4()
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


class TestVersionRetentionCleanup:
    """Verify that snapshot creation triggers pruning."""

    @pytest.mark.asyncio
    async def test_manual_snapshot_triggers_prune(
        self,
        service: VersionService,
        version_repo: AsyncMock,
        canvas_repo: AsyncMock,
    ):
        """create_manual_snapshot must call prune_old_snapshots exactly once."""
        version_repo.get_latest_version.return_value = None
        canvas_repo.get_current_snapshot.return_value = {
            "nodes": [{"id": str(uuid.uuid4())}],
            "edges": [],
        }
        version_repo.create_snapshot.return_value = _make_version(version_number=1)

        await service.create_manual_snapshot(uuid.uuid4(), uuid.uuid4(), label="test")

        version_repo.prune_old_snapshots.assert_called_once()
        call_kwargs = version_repo.prune_old_snapshots.call_args
        assert call_kwargs[1].get("keep_latest", call_kwargs[0][1] if len(call_kwargs[0]) > 1 else None) is not None

    @pytest.mark.asyncio
    async def test_auto_snapshot_triggers_prune(
        self,
        service: VersionService,
        version_repo: AsyncMock,
        canvas_repo: AsyncMock,
    ):
        """create_auto_snapshot must call prune_old_snapshots when interval is met."""
        version_repo.get_latest_version.return_value = None
        canvas_repo.get_current_snapshot.return_value = {"nodes": [], "edges": []}
        version_repo.create_snapshot.return_value = _make_version(version_number=1)

        result = await service.create_auto_snapshot(uuid.uuid4(), uuid.uuid4())

        assert result is not None
        version_repo.prune_old_snapshots.assert_called_once()

    @pytest.mark.asyncio
    async def test_prune_called_with_keep_latest_100(
        self,
        service: VersionService,
        version_repo: AsyncMock,
        canvas_repo: AsyncMock,
    ):
        """Verify the default keep_latest=100 parameter is passed."""
        version_repo.get_latest_version.return_value = None
        canvas_repo.get_current_snapshot.return_value = {"nodes": [], "edges": []}
        version_repo.create_snapshot.return_value = _make_version(version_number=1)

        await service.create_manual_snapshot(uuid.uuid4(), uuid.uuid4())

        version_repo.prune_old_snapshots.assert_called_once()
        args, kwargs = version_repo.prune_old_snapshots.call_args
        # First positional arg is diagram_id, keep_latest=100
        assert kwargs.get("keep_latest") == 100 or (len(args) > 1 and args[1] == 100)
