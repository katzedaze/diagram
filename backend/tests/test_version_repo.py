import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.repositories.version import VersionRepository


@pytest_asyncio.fixture
async def diagram_id(db_session: AsyncSession, test_user: User) -> uuid.UUID:
    repo = DiagramRepository(db_session)
    diagram = await repo.create(user_id=test_user.id, title="Test Diagram")
    return diagram.id


@pytest_asyncio.fixture
def version_repo(db_session: AsyncSession) -> VersionRepository:
    return VersionRepository(db_session)


@pytest.mark.asyncio
class TestCreateSnapshot:
    async def test_creates_first_version(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        snapshot = {"nodes": [{"id": "n1"}], "edges": []}
        version = await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot=snapshot,
            created_by=test_user.id,
        )
        assert version.version_number == 1
        assert version.snapshot == snapshot
        assert version.diff is None
        assert version.label is None

    async def test_auto_increments_version(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
        )
        v2 = await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot={"nodes": [{"id": "n1"}], "edges": []},
            created_by=test_user.id,
            label="Second version",
        )
        assert v2.version_number == 2
        assert v2.label == "Second version"

    async def test_with_diff(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        diff = {"entries": [{"change_type": "added"}]}
        version = await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
            diff=diff,
        )
        assert version.diff == diff


@pytest.mark.asyncio
class TestListVersions:
    async def test_list_empty(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID
    ):
        versions = await version_repo.list_versions(diagram_id)
        assert versions == []

    async def test_list_ordered_desc(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        for _ in range(3):
            await version_repo.create_snapshot(
                diagram_id=diagram_id,
                snapshot={"nodes": [], "edges": []},
                created_by=test_user.id,
            )
        versions = await version_repo.list_versions(diagram_id)
        assert len(versions) == 3
        assert versions[0].version_number == 3
        assert versions[2].version_number == 1

    async def test_list_with_limit_offset(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        for _ in range(5):
            await version_repo.create_snapshot(
                diagram_id=diagram_id,
                snapshot={"nodes": [], "edges": []},
                created_by=test_user.id,
            )
        versions = await version_repo.list_versions(diagram_id, limit=2, offset=1)
        assert len(versions) == 2
        assert versions[0].version_number == 4


@pytest.mark.asyncio
class TestGetByVersionNumber:
    async def test_found(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
        )
        version = await version_repo.get_by_version_number(diagram_id, 1)
        assert version is not None
        assert version.version_number == 1

    async def test_not_found(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID
    ):
        version = await version_repo.get_by_version_number(diagram_id, 99)
        assert version is None


@pytest.mark.asyncio
class TestGetLatestVersion:
    async def test_none_when_empty(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID
    ):
        latest = await version_repo.get_latest_version(diagram_id)
        assert latest is None

    async def test_returns_latest(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        for _ in range(3):
            await version_repo.create_snapshot(
                diagram_id=diagram_id,
                snapshot={"nodes": [], "edges": []},
                created_by=test_user.id,
            )
        latest = await version_repo.get_latest_version(diagram_id)
        assert latest is not None
        assert latest.version_number == 3


@pytest.mark.asyncio
class TestPruneOldSnapshots:
    async def test_prune_nullifies_old(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        for i in range(5):
            await version_repo.create_snapshot(
                diagram_id=diagram_id,
                snapshot={"nodes": [{"id": f"n{i}"}], "edges": []},
                created_by=test_user.id,
                diff={"entries": []},
            )
        pruned = await version_repo.prune_old_snapshots(diagram_id, keep_latest=2)
        assert pruned == 3

        # Check that old versions have snapshot=None but diff preserved
        v1 = await version_repo.get_by_version_number(diagram_id, 1)
        assert v1 is not None
        assert v1.snapshot is None
        assert v1.diff is not None

        # Check that recent versions still have snapshots
        v5 = await version_repo.get_by_version_number(diagram_id, 5)
        assert v5 is not None
        assert v5.snapshot is not None

    async def test_prune_nothing_when_under_limit(
        self, version_repo: VersionRepository, diagram_id: uuid.UUID, test_user: User
    ):
        await version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
        )
        pruned = await version_repo.prune_old_snapshots(diagram_id, keep_latest=100)
        assert pruned == 0
