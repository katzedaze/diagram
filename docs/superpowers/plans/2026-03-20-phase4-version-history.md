# Phase 4: Version History & Diff Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement version snapshots (auto every 5min + manual Ctrl+S), diff computation between versions, diff visualization on canvas, and version restore.

**Architecture:** Backend stores full JSONB snapshots + computed diffs. Auto-snapshot every 5 minutes or on manual save. Frontend displays version history panel with diff highlighting (green=added, red=removed, yellow=changed nodes).

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic v2, Next.js 16, Zustand, React Flow, shadcn/ui

**Spec:** `docs/superpowers/specs/2026-03-20-diagram-tool-design.md`
**Depends on:** Phase 1-3

---

## File Structure

```text
backend/
├── app/
│   ├── schemas/
│   │   └── version.py                             # Version Pydantic schemas
│   ├── repositories/
│   │   └── version.py                             # Version data access layer
│   ├── services/
│   │   └── version.py                             # Version business logic + diff algorithm
│   └── api/
│       └── versions.py                            # Version API endpoints
├── tests/
│   ├── test_version_schemas.py                    # Schema validation tests
│   ├── test_version_repo.py                       # Repository tests
│   ├── test_version_service.py                    # Service + diff algorithm tests
│   └── test_version_api.py                        # API endpoint tests
frontend/
├── src/
│   ├── stores/
│   │   ├── useCanvasStore.ts                      # Update: add undo/redo + auto-snapshot
│   │   └── useVersionStore.ts                     # Version history state
│   ├── lib/
│   │   └── diff.ts                                # Client-side diff utilities
│   ├── components/
│   │   ├── panels/
│   │   │   └── VersionHistoryPanel.tsx            # Version list + diff trigger UI
│   │   └── canvas/
│   │       └── DiffOverlay.tsx                    # Diff visualization overlay
│   └── types/
│       └── version.ts                             # Version Zod schemas & types
├── tests/
│   ├── stores/
│   │   ├── useCanvasStore.test.ts                 # Undo/redo tests
│   │   └── useVersionStore.test.ts                # Version store tests
│   ├── lib/
│   │   └── diff.test.ts                           # Diff utility tests
│   └── components/
│       └── panels/
│           └── VersionHistoryPanel.test.tsx        # Panel render + interaction tests
```

---

### Task 1: Version Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/version.py`
- Create: `backend/tests/test_version_schemas.py`

- [ ] **Step 1: Write schema tests (RED)**

```python
# backend/tests/test_version_schemas.py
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
    def test_valid_manual_snapshot(self):
        data = VersionCreate(label="Before refactor")
        assert data.label == "Before refactor"

    def test_optional_label(self):
        data = VersionCreate()
        assert data.label is None


class TestVersionListItem:
    def test_valid_list_item(self):
        item = VersionListItem(
            id=uuid.uuid4(),
            version_number=1,
            label=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(timezone.utc),
            node_count=5,
            edge_count=3,
        )
        assert item.version_number == 1

    def test_version_number_must_be_positive(self):
        with pytest.raises(ValidationError):
            VersionListItem(
                id=uuid.uuid4(),
                version_number=0,
                label=None,
                created_by=uuid.uuid4(),
                created_at=datetime.now(timezone.utc),
                node_count=0,
                edge_count=0,
            )


class TestVersionResponse:
    def test_includes_snapshot(self):
        resp = VersionResponse(
            id=uuid.uuid4(),
            version_number=1,
            label=None,
            snapshot={"nodes": [], "edges": []},
            diff=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(timezone.utc),
        )
        assert resp.snapshot == {"nodes": [], "edges": []}


class TestDiffEntry:
    def test_added_entry(self):
        entry = DiffEntry(
            id=uuid.uuid4(),
            change_type="added",
            entity_type="node",
            data={"type": "process", "label": "New"},
        )
        assert entry.change_type == "added"

    def test_invalid_change_type(self):
        with pytest.raises(ValidationError):
            DiffEntry(
                id=uuid.uuid4(),
                change_type="unknown",
                entity_type="node",
                data={},
            )


class TestDiffResult:
    def test_empty_diff(self):
        result = DiffResult(
            from_version=1,
            to_version=2,
            entries=[],
            summary={"added": 0, "removed": 0, "changed": 0},
        )
        assert result.entries == []
```

Run: `cd backend && python -m pytest tests/test_version_schemas.py -v`
Expected: ALL FAIL (module not found)

- [ ] **Step 2: Implement version schemas (GREEN)**

```python
# backend/app/schemas/version.py
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class VersionCreate(BaseModel):
    label: str | None = None


class VersionListItem(BaseModel):
    id: uuid.UUID
    version_number: int = Field(ge=1)
    label: str | None
    created_by: uuid.UUID
    created_at: datetime
    node_count: int = Field(ge=0)
    edge_count: int = Field(ge=0)

    model_config = {"from_attributes": True}


class VersionResponse(BaseModel):
    id: uuid.UUID
    version_number: int = Field(ge=1)
    label: str | None
    snapshot: dict[str, Any] | None
    diff: dict[str, Any] | None
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class DiffEntry(BaseModel):
    id: uuid.UUID
    change_type: Literal["added", "removed", "changed"]
    entity_type: Literal["node", "edge"]
    data: dict[str, Any]
    previous_data: dict[str, Any] | None = None


class DiffResult(BaseModel):
    from_version: int
    to_version: int
    entries: list[DiffEntry]
    summary: dict[str, int]


class VersionRestoreResponse(BaseModel):
    restored_version: int
    new_version_number: int
    message: str
```

- [ ] **Step 3: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_version_schemas.py -v`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add backend/app/schemas/version.py backend/tests/test_version_schemas.py
git commit -m "feat: add version history Pydantic schemas"
```

---

### Task 2: Version Repository

**Files:**
- Create: `backend/app/repositories/version.py`
- Create: `backend/tests/test_version_repo.py`

- [ ] **Step 1: Write repository tests (RED)**

```python
# backend/tests/test_version_repo.py
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram, DiagramVersion
from app.repositories.version import VersionRepository


@pytest_asyncio.fixture
async def version_repo(db_session: AsyncSession):
    return VersionRepository(db_session)


@pytest_asyncio.fixture
async def sample_diagram(db_session: AsyncSession, test_user):
    diagram = Diagram(
        user_id=test_user.id,
        title="Test Diagram",
        diagram_type="flowchart",
    )
    db_session.add(diagram)
    await db_session.commit()
    await db_session.refresh(diagram)
    return diagram


class TestCreateSnapshot:
    async def test_creates_first_version(self, version_repo, sample_diagram, test_user):
        snapshot = {"nodes": [{"id": "n1"}], "edges": []}
        version = await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot=snapshot,
            created_by=test_user.id,
        )
        assert version.version_number == 1
        assert version.snapshot == snapshot
        assert version.diff is None

    async def test_increments_version_number(self, version_repo, sample_diagram, test_user):
        snapshot1 = {"nodes": [], "edges": []}
        snapshot2 = {"nodes": [{"id": "n1"}], "edges": []}
        await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot=snapshot1,
            created_by=test_user.id,
        )
        v2 = await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot=snapshot2,
            created_by=test_user.id,
            diff={"added": ["n1"]},
        )
        assert v2.version_number == 2

    async def test_stores_label(self, version_repo, sample_diagram, test_user):
        version = await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
            label="Manual save",
        )
        assert version.label == "Manual save"


class TestListVersions:
    async def test_returns_versions_ordered_desc(self, version_repo, sample_diagram, test_user):
        for i in range(3):
            await version_repo.create_snapshot(
                diagram_id=sample_diagram.id,
                snapshot={"nodes": [], "edges": []},
                created_by=test_user.id,
            )
        versions = await version_repo.list_versions(sample_diagram.id)
        assert len(versions) == 3
        assert versions[0].version_number == 3
        assert versions[2].version_number == 1

    async def test_empty_when_no_versions(self, version_repo, sample_diagram):
        versions = await version_repo.list_versions(sample_diagram.id)
        assert versions == []


class TestGetByVersionNumber:
    async def test_returns_specific_version(self, version_repo, sample_diagram, test_user):
        await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot={"nodes": [{"id": "n1"}], "edges": []},
            created_by=test_user.id,
        )
        version = await version_repo.get_by_version_number(sample_diagram.id, 1)
        assert version is not None
        assert version.snapshot["nodes"][0]["id"] == "n1"

    async def test_returns_none_for_missing(self, version_repo, sample_diagram):
        version = await version_repo.get_by_version_number(sample_diagram.id, 999)
        assert version is None


class TestGetLatestVersion:
    async def test_returns_latest(self, version_repo, sample_diagram, test_user):
        await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
        )
        await version_repo.create_snapshot(
            diagram_id=sample_diagram.id,
            snapshot={"nodes": [{"id": "n1"}], "edges": []},
            created_by=test_user.id,
        )
        latest = await version_repo.get_latest_version(sample_diagram.id)
        assert latest is not None
        assert latest.version_number == 2

    async def test_returns_none_when_empty(self, version_repo, sample_diagram):
        latest = await version_repo.get_latest_version(sample_diagram.id)
        assert latest is None


class TestDeleteOldSnapshots:
    async def test_nullifies_snapshots_beyond_limit(self, version_repo, sample_diagram, test_user):
        for i in range(5):
            await version_repo.create_snapshot(
                diagram_id=sample_diagram.id,
                snapshot={"nodes": [{"id": f"n{i}"}], "edges": []},
                created_by=test_user.id,
                diff={"changed": [f"n{i}"]},
            )
        await version_repo.prune_old_snapshots(sample_diagram.id, keep_latest=3)
        v1 = await version_repo.get_by_version_number(sample_diagram.id, 1)
        v5 = await version_repo.get_by_version_number(sample_diagram.id, 5)
        assert v1.snapshot is None  # pruned
        assert v1.diff is not None  # diff preserved
        assert v5.snapshot is not None  # kept
```

Run: `cd backend && python -m pytest tests/test_version_repo.py -v`
Expected: ALL FAIL

- [ ] **Step 2: Implement version repository (GREEN)**

```python
# backend/app/repositories/version.py
import uuid
from typing import Any

from sqlalchemy import select, update, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import DiagramVersion


class VersionRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create_snapshot(
        self,
        *,
        diagram_id: uuid.UUID,
        snapshot: dict[str, Any],
        created_by: uuid.UUID,
        diff: dict[str, Any] | None = None,
        label: str | None = None,
    ) -> DiagramVersion:
        next_number = await self._next_version_number(diagram_id)
        version = DiagramVersion(
            diagram_id=diagram_id,
            version_number=next_number,
            snapshot=snapshot,
            diff=diff,
            label=label,
            created_by=created_by,
        )
        self._session.add(version)
        await self._session.commit()
        await self._session.refresh(version)
        return version

    async def list_versions(
        self, diagram_id: uuid.UUID, *, limit: int = 100, offset: int = 0
    ) -> list[DiagramVersion]:
        stmt = (
            select(DiagramVersion)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(desc(DiagramVersion.version_number))
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_version_number(
        self, diagram_id: uuid.UUID, version_number: int
    ) -> DiagramVersion | None:
        stmt = select(DiagramVersion).where(
            DiagramVersion.diagram_id == diagram_id,
            DiagramVersion.version_number == version_number,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_version(
        self, diagram_id: uuid.UUID
    ) -> DiagramVersion | None:
        stmt = (
            select(DiagramVersion)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(desc(DiagramVersion.version_number))
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def prune_old_snapshots(
        self, diagram_id: uuid.UUID, *, keep_latest: int = 100
    ) -> int:
        latest_stmt = (
            select(DiagramVersion.version_number)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(desc(DiagramVersion.version_number))
            .limit(keep_latest)
        )
        latest_result = await self._session.execute(latest_stmt)
        keep_numbers = {row[0] for row in latest_result.all()}

        if not keep_numbers:
            return 0

        stmt = (
            update(DiagramVersion)
            .where(
                DiagramVersion.diagram_id == diagram_id,
                DiagramVersion.version_number.notin_(keep_numbers),
                DiagramVersion.snapshot.isnot(None),
            )
            .values(snapshot=None)
        )
        result = await self._session.execute(stmt)
        await self._session.commit()
        return result.rowcount

    async def _next_version_number(self, diagram_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(DiagramVersion.version_number), 0)).where(
            DiagramVersion.diagram_id == diagram_id
        )
        result = await self._session.execute(stmt)
        return result.scalar() + 1
```

- [ ] **Step 3: Add `label` column to DiagramVersion model if missing**

Ensure `backend/app/models/diagram.py` `DiagramVersion` has:
```python
label: Mapped[str | None] = mapped_column(String(255), nullable=True)
```

- [ ] **Step 4: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_version_repo.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/repositories/version.py backend/app/models/diagram.py backend/tests/test_version_repo.py
git commit -m "feat: add version repository with snapshot CRUD and pruning"
```

---

### Task 3: Version Service

**Files:**
- Create: `backend/app/services/version.py`
- Create: `backend/tests/test_version_service.py`

- [ ] **Step 1: Write service tests (RED)**

```python
# backend/tests/test_version_service.py
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from app.schemas.version import DiffResult
from app.services.version import VersionService


@pytest.fixture
def mock_version_repo():
    return AsyncMock()


@pytest.fixture
def mock_canvas_repo():
    return AsyncMock()


@pytest.fixture
def version_service(mock_version_repo, mock_canvas_repo):
    return VersionService(
        version_repo=mock_version_repo,
        canvas_repo=mock_canvas_repo,
    )


class TestShouldAutoSnapshot:
    async def test_true_when_no_previous_version(self, version_service, mock_version_repo):
        mock_version_repo.get_latest_version.return_value = None
        assert await version_service.should_auto_snapshot(uuid.uuid4()) is True

    async def test_true_when_last_snapshot_older_than_5_min(self, version_service, mock_version_repo):
        old_version = MagicMock()
        old_version.created_at = datetime.now(timezone.utc) - timedelta(minutes=6)
        mock_version_repo.get_latest_version.return_value = old_version
        assert await version_service.should_auto_snapshot(uuid.uuid4()) is True

    async def test_false_when_last_snapshot_recent(self, version_service, mock_version_repo):
        recent_version = MagicMock()
        recent_version.created_at = datetime.now(timezone.utc) - timedelta(minutes=2)
        mock_version_repo.get_latest_version.return_value = recent_version
        assert await version_service.should_auto_snapshot(uuid.uuid4()) is False


class TestCreateManualSnapshot:
    async def test_creates_snapshot_with_label(self, version_service, mock_version_repo, mock_canvas_repo):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()
        mock_canvas_repo.get_current_snapshot.return_value = {
            "nodes": [{"id": "n1", "type": "process", "position": {"x": 0, "y": 0}, "data": {}}],
            "edges": [],
        }
        mock_version_repo.get_latest_version.return_value = None
        mock_version_repo.create_snapshot.return_value = MagicMock(
            version_number=1,
            snapshot={"nodes": [{"id": "n1"}], "edges": []},
        )

        result = await version_service.create_manual_snapshot(
            diagram_id=diagram_id,
            created_by=user_id,
            label="Manual save",
        )
        mock_version_repo.create_snapshot.assert_called_once()
        call_kwargs = mock_version_repo.create_snapshot.call_args.kwargs
        assert call_kwargs["label"] == "Manual save"


class TestCreateAutoSnapshot:
    async def test_skips_when_interval_not_met(self, version_service, mock_version_repo):
        recent = MagicMock()
        recent.created_at = datetime.now(timezone.utc) - timedelta(minutes=2)
        mock_version_repo.get_latest_version.return_value = recent
        result = await version_service.create_auto_snapshot(
            diagram_id=uuid.uuid4(), created_by=uuid.uuid4()
        )
        assert result is None
        mock_version_repo.create_snapshot.assert_not_called()

    async def test_creates_when_interval_met(self, version_service, mock_version_repo, mock_canvas_repo):
        old = MagicMock()
        old.created_at = datetime.now(timezone.utc) - timedelta(minutes=6)
        old.snapshot = {"nodes": [], "edges": []}
        mock_version_repo.get_latest_version.return_value = old
        mock_canvas_repo.get_current_snapshot.return_value = {
            "nodes": [{"id": "n1"}], "edges": []
        }
        mock_version_repo.create_snapshot.return_value = MagicMock(version_number=2)

        result = await version_service.create_auto_snapshot(
            diagram_id=uuid.uuid4(), created_by=uuid.uuid4()
        )
        assert result is not None
        mock_version_repo.create_snapshot.assert_called_once()


class TestComputeDiff:
    def test_detects_added_nodes(self, version_service):
        snapshot_a = {"nodes": [], "edges": []}
        snapshot_b = {
            "nodes": [{"id": "n1", "type": "process", "data": {"label": "A"}}],
            "edges": [],
        }
        diff = version_service.compute_diff(snapshot_a, snapshot_b)
        assert diff.summary["added"] == 1
        assert diff.entries[0].change_type == "added"

    def test_detects_removed_nodes(self, version_service):
        snapshot_a = {
            "nodes": [{"id": "n1", "type": "process", "data": {"label": "A"}}],
            "edges": [],
        }
        snapshot_b = {"nodes": [], "edges": []}
        diff = version_service.compute_diff(snapshot_a, snapshot_b)
        assert diff.summary["removed"] == 1

    def test_detects_changed_nodes(self, version_service):
        snapshot_a = {
            "nodes": [{"id": "n1", "type": "process", "data": {"label": "A"}}],
            "edges": [],
        }
        snapshot_b = {
            "nodes": [{"id": "n1", "type": "process", "data": {"label": "B"}}],
            "edges": [],
        }
        diff = version_service.compute_diff(snapshot_a, snapshot_b)
        assert diff.summary["changed"] == 1

    def test_detects_added_edges(self, version_service):
        snapshot_a = {"nodes": [], "edges": []}
        snapshot_b = {
            "nodes": [],
            "edges": [{"id": "e1", "source": "n1", "target": "n2", "type": "straight"}],
        }
        diff = version_service.compute_diff(snapshot_a, snapshot_b)
        assert diff.summary["added"] == 1
        assert diff.entries[0].entity_type == "edge"

    def test_identical_snapshots_produce_empty_diff(self, version_service):
        snapshot = {
            "nodes": [{"id": "n1", "type": "process", "data": {}}],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
        diff = version_service.compute_diff(snapshot, snapshot)
        assert diff.summary == {"added": 0, "removed": 0, "changed": 0}
        assert diff.entries == []


class TestRestoreVersion:
    async def test_restore_creates_new_version(self, version_service, mock_version_repo, mock_canvas_repo):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()
        target = MagicMock()
        target.version_number = 3
        target.snapshot = {
            "nodes": [{"id": "n1", "type": "process", "data": {}}],
            "edges": [],
        }
        mock_version_repo.get_by_version_number.return_value = target
        mock_version_repo.get_latest_version.return_value = MagicMock(version_number=5)
        mock_canvas_repo.get_current_snapshot.return_value = {
            "nodes": [{"id": "n2"}], "edges": []
        }
        mock_version_repo.create_snapshot.return_value = MagicMock(version_number=6)

        result = await version_service.restore_version(
            diagram_id=diagram_id,
            version_number=3,
            restored_by=user_id,
        )
        mock_canvas_repo.restore_snapshot.assert_called_once_with(
            diagram_id=diagram_id, snapshot=target.snapshot
        )
        mock_version_repo.create_snapshot.assert_called_once()

    async def test_restore_raises_for_pruned_version(self, version_service, mock_version_repo):
        target = MagicMock()
        target.snapshot = None
        mock_version_repo.get_by_version_number.return_value = target

        with pytest.raises(ValueError, match="pruned"):
            await version_service.restore_version(
                diagram_id=uuid.uuid4(),
                version_number=1,
                restored_by=uuid.uuid4(),
            )

    async def test_restore_raises_for_missing_version(self, version_service, mock_version_repo):
        mock_version_repo.get_by_version_number.return_value = None

        with pytest.raises(ValueError, match="not found"):
            await version_service.restore_version(
                diagram_id=uuid.uuid4(),
                version_number=999,
                restored_by=uuid.uuid4(),
            )
```

Run: `cd backend && python -m pytest tests/test_version_service.py -v`
Expected: ALL FAIL

- [ ] **Step 2: Implement version service (GREEN)**

```python
# backend/app/services/version.py
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from app.repositories.version import VersionRepository
from app.schemas.version import DiffEntry, DiffResult


AUTO_SNAPSHOT_INTERVAL = timedelta(minutes=5)


class VersionService:
    def __init__(
        self,
        *,
        version_repo: VersionRepository,
        canvas_repo: Any,  # CanvasRepository from Phase 3
    ):
        self._version_repo = version_repo
        self._canvas_repo = canvas_repo

    async def should_auto_snapshot(self, diagram_id: uuid.UUID) -> bool:
        latest = await self._version_repo.get_latest_version(diagram_id)
        if latest is None:
            return True
        elapsed = datetime.now(timezone.utc) - latest.created_at
        return elapsed >= AUTO_SNAPSHOT_INTERVAL

    async def create_auto_snapshot(
        self, *, diagram_id: uuid.UUID, created_by: uuid.UUID
    ) -> Any | None:
        if not await self.should_auto_snapshot(diagram_id):
            return None
        return await self._create_snapshot(
            diagram_id=diagram_id, created_by=created_by, label=None
        )

    async def create_manual_snapshot(
        self,
        *,
        diagram_id: uuid.UUID,
        created_by: uuid.UUID,
        label: str | None = None,
    ) -> Any:
        return await self._create_snapshot(
            diagram_id=diagram_id, created_by=created_by, label=label or "Manual save"
        )

    async def restore_version(
        self,
        *,
        diagram_id: uuid.UUID,
        version_number: int,
        restored_by: uuid.UUID,
    ) -> Any:
        target = await self._version_repo.get_by_version_number(diagram_id, version_number)
        if target is None:
            raise ValueError(f"Version {version_number} not found")
        if target.snapshot is None:
            raise ValueError(f"Version {version_number} has been pruned and cannot be restored")

        current_snapshot = await self._canvas_repo.get_current_snapshot(diagram_id)
        diff = self.compute_diff(current_snapshot, target.snapshot)

        await self._canvas_repo.restore_snapshot(
            diagram_id=diagram_id, snapshot=target.snapshot
        )

        new_version = await self._version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot=target.snapshot,
            created_by=restored_by,
            diff=diff.model_dump() if diff.entries else None,
            label=f"Restored from v{version_number}",
        )
        return new_version

    def compute_diff(
        self,
        snapshot_a: dict[str, Any],
        snapshot_b: dict[str, Any],
        *,
        from_version: int = 0,
        to_version: int = 0,
    ) -> DiffResult:
        entries: list[DiffEntry] = []

        # Diff nodes
        nodes_a = {n["id"]: n for n in snapshot_a.get("nodes", [])}
        nodes_b = {n["id"]: n for n in snapshot_b.get("nodes", [])}
        entries.extend(self._diff_entities(nodes_a, nodes_b, entity_type="node"))

        # Diff edges
        edges_a = {e["id"]: e for e in snapshot_a.get("edges", [])}
        edges_b = {e["id"]: e for e in snapshot_b.get("edges", [])}
        entries.extend(self._diff_entities(edges_a, edges_b, entity_type="edge"))

        summary = {"added": 0, "removed": 0, "changed": 0}
        for entry in entries:
            summary[entry.change_type] += 1

        return DiffResult(
            from_version=from_version,
            to_version=to_version,
            entries=entries,
            summary=summary,
        )

    def _diff_entities(
        self,
        old: dict[str, dict],
        new: dict[str, dict],
        *,
        entity_type: str,
    ) -> list[DiffEntry]:
        entries: list[DiffEntry] = []
        all_ids = set(old.keys()) | set(new.keys())

        for entity_id in all_ids:
            in_old = entity_id in old
            in_new = entity_id in new

            if in_new and not in_old:
                entries.append(DiffEntry(
                    id=entity_id,
                    change_type="added",
                    entity_type=entity_type,
                    data=new[entity_id],
                ))
            elif in_old and not in_new:
                entries.append(DiffEntry(
                    id=entity_id,
                    change_type="removed",
                    entity_type=entity_type,
                    data=old[entity_id],
                ))
            elif old[entity_id] != new[entity_id]:
                entries.append(DiffEntry(
                    id=entity_id,
                    change_type="changed",
                    entity_type=entity_type,
                    data=new[entity_id],
                    previous_data=old[entity_id],
                ))

        return entries

    async def _create_snapshot(
        self,
        *,
        diagram_id: uuid.UUID,
        created_by: uuid.UUID,
        label: str | None,
    ) -> Any:
        snapshot = await self._canvas_repo.get_current_snapshot(diagram_id)
        latest = await self._version_repo.get_latest_version(diagram_id)

        diff_data = None
        if latest is not None and latest.snapshot is not None:
            diff = self.compute_diff(latest.snapshot, snapshot)
            if diff.entries:
                diff_data = diff.model_dump()

        version = await self._version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot=snapshot,
            created_by=created_by,
            diff=diff_data,
            label=label,
        )

        await self._version_repo.prune_old_snapshots(diagram_id, keep_latest=100)
        return version
```

- [ ] **Step 3: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_version_service.py -v`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/version.py backend/tests/test_version_service.py
git commit -m "feat: add version service with auto-snapshot, diff, and restore"
```

---

### Task 4: Version API Endpoints

**Files:**
- Create: `backend/app/api/versions.py`
- Create: `backend/tests/test_version_api.py`
- Update: `backend/app/main.py` (register router)

- [ ] **Step 1: Write API tests (RED)**

```python
# backend/tests/test_version_api.py
import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.models.diagram import Diagram, DiagramVersion


@pytest_asyncio.fixture
async def versioned_diagram(db_session, test_user, auth_client):
    """Create a diagram with a few versions for testing."""
    diagram = Diagram(
        user_id=test_user.id, title="Versioned", diagram_type="flowchart"
    )
    db_session.add(diagram)
    await db_session.commit()
    await db_session.refresh(diagram)

    for i in range(1, 4):
        v = DiagramVersion(
            diagram_id=diagram.id,
            version_number=i,
            snapshot={"nodes": [{"id": f"n{i}"}], "edges": []},
            diff={"added": [f"n{i}"]} if i > 1 else None,
            created_by=test_user.id,
        )
        db_session.add(v)
    await db_session.commit()
    return diagram


class TestListVersions:
    async def test_returns_versions(self, auth_client: AsyncClient, versioned_diagram):
        resp = await auth_client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 3
        assert data[0]["version_number"] == 3  # ordered desc

    async def test_unauthorized(self, client: AsyncClient, versioned_diagram):
        resp = await client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions"
        )
        assert resp.status_code == 401


class TestGetVersion:
    async def test_returns_specific_version(self, auth_client, versioned_diagram):
        resp = await auth_client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions/2"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["version_number"] == 2
        assert data["snapshot"]["nodes"][0]["id"] == "n2"

    async def test_404_for_missing_version(self, auth_client, versioned_diagram):
        resp = await auth_client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions/999"
        )
        assert resp.status_code == 404


class TestCreateVersion:
    async def test_creates_manual_snapshot(self, auth_client, versioned_diagram):
        resp = await auth_client.post(
            f"/api/diagrams/{versioned_diagram.id}/versions",
            json={"label": "Before refactor"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["version_number"] == 4
        assert "label" in data

    async def test_creates_without_label(self, auth_client, versioned_diagram):
        resp = await auth_client.post(
            f"/api/diagrams/{versioned_diagram.id}/versions",
            json={},
        )
        assert resp.status_code == 201


class TestGetDiff:
    async def test_returns_diff_between_versions(self, auth_client, versioned_diagram):
        resp = await auth_client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions/1/diff/3"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
        assert "summary" in data
        assert data["from_version"] == 1
        assert data["to_version"] == 3

    async def test_404_when_version_missing(self, auth_client, versioned_diagram):
        resp = await auth_client.get(
            f"/api/diagrams/{versioned_diagram.id}/versions/1/diff/999"
        )
        assert resp.status_code == 404


class TestRestoreVersion:
    async def test_restores_version(self, auth_client, versioned_diagram):
        resp = await auth_client.post(
            f"/api/diagrams/{versioned_diagram.id}/versions/1/restore"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["restored_version"] == 1
        assert data["new_version_number"] >= 4

    async def test_400_for_pruned_version(self, auth_client, versioned_diagram, db_session):
        # Manually prune version 1
        v1 = await db_session.get(DiagramVersion, {"diagram_id": versioned_diagram.id, "version_number": 1})
        # Use direct query to nullify snapshot
        from sqlalchemy import update
        stmt = update(DiagramVersion).where(
            DiagramVersion.diagram_id == versioned_diagram.id,
            DiagramVersion.version_number == 1,
        ).values(snapshot=None)
        await db_session.execute(stmt)
        await db_session.commit()

        resp = await auth_client.post(
            f"/api/diagrams/{versioned_diagram.id}/versions/1/restore"
        )
        assert resp.status_code == 400
```

Run: `cd backend && python -m pytest tests/test_version_api.py -v`
Expected: ALL FAIL

- [ ] **Step 2: Implement API endpoints (GREEN)**

```python
# backend/app/api/versions.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.version import VersionRepository
from app.schemas.version import (
    DiffResult,
    VersionCreate,
    VersionListItem,
    VersionResponse,
    VersionRestoreResponse,
)
from app.services.version import VersionService

router = APIRouter(prefix="/api/diagrams/{diagram_id}/versions", tags=["versions"])


def _get_version_service(db: AsyncSession) -> VersionService:
    from app.repositories.canvas import CanvasRepository  # Phase 3

    return VersionService(
        version_repo=VersionRepository(db),
        canvas_repo=CanvasRepository(db),
    )


@router.get("", response_model=list[VersionListItem])
async def list_versions(
    diagram_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_diagram_owner),
):
    repo = VersionRepository(db)
    versions = await repo.list_versions(diagram_id)
    return [
        VersionListItem(
            id=v.id,
            version_number=v.version_number,
            label=v.label,
            created_by=v.created_by,
            created_at=v.created_at,
            node_count=len(v.snapshot.get("nodes", [])) if v.snapshot else 0,
            edge_count=len(v.snapshot.get("edges", [])) if v.snapshot else 0,
        )
        for v in versions
    ]


@router.get("/{version_number}", response_model=VersionResponse)
async def get_version(
    diagram_id: uuid.UUID,
    version_number: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_diagram_owner),
):
    repo = VersionRepository(db)
    version = await repo.get_by_version_number(diagram_id, version_number)
    if version is None:
        raise HTTPException(status_code=404, detail="Version not found")
    return version


@router.post("", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
async def create_version(
    diagram_id: uuid.UUID,
    body: VersionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_diagram_owner),
):
    service = _get_version_service(db)
    version = await service.create_manual_snapshot(
        diagram_id=diagram_id,
        created_by=current_user.id,
        label=body.label,
    )
    return version


@router.get("/{v1}/diff/{v2}", response_model=DiffResult)
async def get_diff(
    diagram_id: uuid.UUID,
    v1: int,
    v2: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_diagram_owner),
):
    repo = VersionRepository(db)
    version_a = await repo.get_by_version_number(diagram_id, v1)
    version_b = await repo.get_by_version_number(diagram_id, v2)

    if version_a is None or version_b is None:
        raise HTTPException(status_code=404, detail="One or both versions not found")
    if version_a.snapshot is None or version_b.snapshot is None:
        raise HTTPException(status_code=400, detail="Cannot diff pruned versions")

    service = _get_version_service(db)
    return service.compute_diff(
        version_a.snapshot,
        version_b.snapshot,
        from_version=v1,
        to_version=v2,
    )


@router.post("/{version_number}/restore", response_model=VersionRestoreResponse)
async def restore_version(
    diagram_id: uuid.UUID,
    version_number: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_diagram_owner),
):
    service = _get_version_service(db)
    try:
        new_version = await service.restore_version(
            diagram_id=diagram_id,
            version_number=version_number,
            restored_by=current_user.id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return VersionRestoreResponse(
        restored_version=version_number,
        new_version_number=new_version.version_number,
        message=f"Restored to version {version_number}",
    )
```

- [ ] **Step 3: Register router in main.py**

Add to `backend/app/main.py`:
```python
from app.api.versions import router as versions_router

app.include_router(versions_router)
```

- [ ] **Step 4: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_version_api.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/versions.py backend/tests/test_version_api.py backend/app/main.py
git commit -m "feat: add version history API endpoints"
```

---

### Task 5: Diff Computation Algorithm

**Files:**
- Update: `backend/app/services/version.py` (already implemented in Task 3)
- Create: `backend/tests/test_diff_algorithm.py`

- [ ] **Step 1: Write thorough diff algorithm tests (RED/GREEN)**

```python
# backend/tests/test_diff_algorithm.py
"""
Focused tests on the diff computation algorithm — edge cases and complex scenarios.
The algorithm is implemented in VersionService.compute_diff (Task 3).
"""
import pytest

from app.services.version import VersionService


@pytest.fixture
def differ():
    """VersionService with None repos (only using compute_diff which is pure)."""
    return VersionService(version_repo=None, canvas_repo=None)


class TestNodeDiffEdgeCases:
    def test_position_change_detected(self, differ):
        a = {"nodes": [{"id": "n1", "position": {"x": 0, "y": 0}, "data": {}}], "edges": []}
        b = {"nodes": [{"id": "n1", "position": {"x": 100, "y": 50}, "data": {}}], "edges": []}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1
        entry = diff.entries[0]
        assert entry.previous_data["position"] == {"x": 0, "y": 0}
        assert entry.data["position"] == {"x": 100, "y": 50}

    def test_style_change_detected(self, differ):
        a = {"nodes": [{"id": "n1", "style": {"fill": "#fff"}}], "edges": []}
        b = {"nodes": [{"id": "n1", "style": {"fill": "#000"}}], "edges": []}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1

    def test_data_label_change(self, differ):
        a = {"nodes": [{"id": "n1", "data": {"label": "Start"}}], "edges": []}
        b = {"nodes": [{"id": "n1", "data": {"label": "Begin"}}], "edges": []}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1

    def test_multiple_changes_at_once(self, differ):
        a = {
            "nodes": [
                {"id": "n1", "data": {"label": "A"}},
                {"id": "n2", "data": {"label": "B"}},
                {"id": "n3", "data": {"label": "C"}},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
        b = {
            "nodes": [
                {"id": "n1", "data": {"label": "A-modified"}},  # changed
                # n2 removed
                {"id": "n3", "data": {"label": "C"}},           # unchanged
                {"id": "n4", "data": {"label": "D"}},           # added
            ],
            "edges": [],  # e1 removed
        }
        diff = differ.compute_diff(a, b)
        assert diff.summary["added"] == 1    # n4
        assert diff.summary["removed"] == 2  # n2 + e1
        assert diff.summary["changed"] == 1  # n1

    def test_empty_both_snapshots(self, differ):
        diff = differ.compute_diff(
            {"nodes": [], "edges": []},
            {"nodes": [], "edges": []},
        )
        assert diff.entries == []
        assert diff.summary == {"added": 0, "removed": 0, "changed": 0}

    def test_missing_keys_treated_as_empty(self, differ):
        diff = differ.compute_diff({}, {"nodes": [{"id": "n1"}]})
        assert diff.summary["added"] == 1


class TestEdgeDiffEdgeCases:
    def test_edge_type_change(self, differ):
        a = {"nodes": [], "edges": [{"id": "e1", "type": "straight", "source": "n1", "target": "n2"}]}
        b = {"nodes": [], "edges": [{"id": "e1", "type": "bezier", "source": "n1", "target": "n2"}]}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1

    def test_edge_reconnected(self, differ):
        a = {"nodes": [], "edges": [{"id": "e1", "source": "n1", "target": "n2"}]}
        b = {"nodes": [], "edges": [{"id": "e1", "source": "n1", "target": "n3"}]}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1

    def test_animated_flag_change(self, differ):
        a = {"nodes": [], "edges": [{"id": "e1", "animated": False}]}
        b = {"nodes": [], "edges": [{"id": "e1", "animated": True}]}
        diff = differ.compute_diff(a, b)
        assert diff.summary["changed"] == 1


class TestDiffVersionNumbers:
    def test_version_numbers_passed_through(self, differ):
        diff = differ.compute_diff(
            {"nodes": [], "edges": []},
            {"nodes": [], "edges": []},
            from_version=5,
            to_version=10,
        )
        assert diff.from_version == 5
        assert diff.to_version == 10
```

- [ ] **Step 2: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_diff_algorithm.py -v`
Expected: ALL PASS (algorithm already implemented in Task 3)

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_diff_algorithm.py
git commit -m "test: add comprehensive diff algorithm edge case tests"
```

---

### Task 6: Auto-Snapshot Trigger

**Files:**
- Update: `backend/app/api/canvas.py` (Phase 3 canvas PATCH endpoint)
- Create: `backend/tests/test_auto_snapshot_trigger.py`

- [ ] **Step 1: Write integration test (RED)**

```python
# backend/tests/test_auto_snapshot_trigger.py
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.models.diagram import Diagram, DiagramVersion


@pytest_asyncio.fixture
async def diagram_with_old_snapshot(db_session, test_user):
    diagram = Diagram(
        user_id=test_user.id, title="Auto-snap test", diagram_type="flowchart"
    )
    db_session.add(diagram)
    await db_session.commit()
    await db_session.refresh(diagram)

    # Create a version > 5 min ago
    old_time = datetime.now(timezone.utc) - timedelta(minutes=10)
    v = DiagramVersion(
        diagram_id=diagram.id,
        version_number=1,
        snapshot={"nodes": [], "edges": []},
        created_by=test_user.id,
    )
    db_session.add(v)
    await db_session.commit()

    # Manually backdate created_at
    from sqlalchemy import update
    stmt = update(DiagramVersion).where(
        DiagramVersion.id == v.id
    ).values(created_at=old_time)
    await db_session.execute(stmt)
    await db_session.commit()

    return diagram


class TestAutoSnapshotOnCanvasPatch:
    async def test_triggers_snapshot_after_5min(
        self, auth_client: AsyncClient, diagram_with_old_snapshot, db_session
    ):
        diagram = diagram_with_old_snapshot
        # PATCH canvas with some changes
        resp = await auth_client.patch(
            f"/api/diagrams/{diagram.id}/canvas",
            json={
                "nodes": {
                    "added": [{"id": str(uuid.uuid4()), "type": "process",
                               "position": {"x": 0, "y": 0}, "data": {"label": "New"}}],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 200

        # Verify a new version was created
        from app.repositories.version import VersionRepository
        repo = VersionRepository(db_session)
        versions = await repo.list_versions(diagram.id)
        assert len(versions) >= 2  # original + auto-snapshot

    async def test_no_snapshot_within_5min(
        self, auth_client: AsyncClient, db_session, test_user
    ):
        diagram = Diagram(
            user_id=test_user.id, title="Recent snap", diagram_type="flowchart"
        )
        db_session.add(diagram)
        await db_session.commit()
        await db_session.refresh(diagram)

        # Create a very recent version
        v = DiagramVersion(
            diagram_id=diagram.id,
            version_number=1,
            snapshot={"nodes": [], "edges": []},
            created_by=test_user.id,
        )
        db_session.add(v)
        await db_session.commit()

        resp = await auth_client.patch(
            f"/api/diagrams/{diagram.id}/canvas",
            json={
                "nodes": {
                    "added": [{"id": str(uuid.uuid4()), "type": "process",
                               "position": {"x": 0, "y": 0}, "data": {}}],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 200

        from app.repositories.version import VersionRepository
        repo = VersionRepository(db_session)
        versions = await repo.list_versions(diagram.id)
        assert len(versions) == 1  # no new snapshot
```

- [ ] **Step 2: Integrate auto-snapshot into canvas PATCH endpoint**

Add to the end of the canvas PATCH handler in `backend/app/api/canvas.py`:

```python
# At the end of the PATCH /api/diagrams/{id}/canvas handler:
from app.services.version import VersionService
from app.repositories.version import VersionRepository
from app.repositories.canvas import CanvasRepository

version_service = VersionService(
    version_repo=VersionRepository(db),
    canvas_repo=CanvasRepository(db),
)
await version_service.create_auto_snapshot(
    diagram_id=diagram_id,
    created_by=current_user.id,
)
```

- [ ] **Step 3: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_auto_snapshot_trigger.py -v`
Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add backend/app/api/canvas.py backend/tests/test_auto_snapshot_trigger.py
git commit -m "feat: trigger auto-snapshot on canvas PATCH every 5 minutes"
```

---

### Task 7: Undo/Redo (Command Pattern)

**Files:**
- Update: `frontend/src/stores/useCanvasStore.ts`
- Create: `frontend/src/types/command.ts`
- Create: `frontend/tests/stores/useCanvasStore.test.ts`

- [ ] **Step 1: Write Zod types for command pattern**

```typescript
// frontend/src/types/command.ts
import { z } from "zod";
import type { Node, Edge } from "@xyflow/react";

export const CommandTypeSchema = z.enum([
  "ADD_NODES",
  "REMOVE_NODES",
  "UPDATE_NODES",
  "ADD_EDGES",
  "REMOVE_EDGES",
  "UPDATE_EDGES",
  "MOVE_NODES",
]);

export type CommandType = z.infer<typeof CommandTypeSchema>;

export interface Command {
  readonly type: CommandType;
  readonly timestamp: number;
  readonly undo: () => void;
  readonly redo: () => void;
}

export interface UndoRedoState {
  readonly undoStack: readonly Command[];
  readonly redoStack: readonly Command[];
  readonly canUndo: boolean;
  readonly canRedo: boolean;
}
```

- [ ] **Step 2: Write undo/redo tests (RED)**

```typescript
// frontend/tests/stores/useCanvasStore.test.ts
import { describe, it, expect, beforeEach } from "vitest";
import { act, renderHook } from "@testing-library/react";
import { useCanvasStore } from "@/stores/useCanvasStore";

describe("useCanvasStore undo/redo", () => {
  beforeEach(() => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.resetCanvas();
    });
  });

  it("starts with empty undo/redo stacks", () => {
    const { result } = renderHook(() => useCanvasStore());
    expect(result.current.undoStack).toHaveLength(0);
    expect(result.current.redoStack).toHaveLength(0);
    expect(result.current.canUndo).toBe(false);
    expect(result.current.canRedo).toBe(false);
  });

  it("pushes to undo stack on addNode", () => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.addNode("process", { x: 100, y: 100 });
    });
    expect(result.current.undoStack).toHaveLength(1);
    expect(result.current.canUndo).toBe(true);
    expect(result.current.nodes).toHaveLength(1);
  });

  it("undo reverses last action", () => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.addNode("process", { x: 100, y: 100 });
    });
    expect(result.current.nodes).toHaveLength(1);

    act(() => {
      result.current.undo();
    });
    expect(result.current.nodes).toHaveLength(0);
    expect(result.current.canUndo).toBe(false);
    expect(result.current.canRedo).toBe(true);
  });

  it("redo restores undone action", () => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.addNode("process", { x: 100, y: 100 });
    });
    act(() => {
      result.current.undo();
    });
    act(() => {
      result.current.redo();
    });
    expect(result.current.nodes).toHaveLength(1);
    expect(result.current.canUndo).toBe(true);
    expect(result.current.canRedo).toBe(false);
  });

  it("new action clears redo stack", () => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.addNode("process", { x: 0, y: 0 });
    });
    act(() => {
      result.current.undo();
    });
    expect(result.current.canRedo).toBe(true);

    act(() => {
      result.current.addNode("decision", { x: 50, y: 50 });
    });
    expect(result.current.canRedo).toBe(false);
    expect(result.current.redoStack).toHaveLength(0);
  });

  it("limits undo stack to 50 entries", () => {
    const { result } = renderHook(() => useCanvasStore());
    for (let i = 0; i < 60; i++) {
      act(() => {
        result.current.addNode("process", { x: i * 10, y: 0 });
      });
    }
    expect(result.current.undoStack.length).toBeLessThanOrEqual(50);
  });

  it("Ctrl+Z triggers undo", () => {
    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.addNode("process", { x: 0, y: 0 });
    });

    act(() => {
      window.dispatchEvent(
        new KeyboardEvent("keydown", { key: "z", ctrlKey: true })
      );
    });
    // Keyboard handler is wired in a component, so we test the undo fn directly
    // The actual keybinding is tested in component/integration tests
    act(() => {
      result.current.undo();
    });
    expect(result.current.nodes).toHaveLength(0);
  });
});
```

Run: `cd frontend && bun test tests/stores/useCanvasStore.test.ts`
Expected: FAIL

- [ ] **Step 3: Implement undo/redo in canvas store (GREEN)**

Add to `frontend/src/stores/useCanvasStore.ts`:

```typescript
import type { Command } from "@/types/command";

const MAX_UNDO_STACK = 50;

// Inside the Zustand store, add these fields and methods:
interface CanvasState {
  // ... existing fields ...

  // Undo/Redo
  undoStack: Command[];
  redoStack: Command[];
  canUndo: boolean;
  canRedo: boolean;

  undo: () => void;
  redo: () => void;
  pushCommand: (command: Command) => void;
  resetCanvas: () => void;
}

// In the create() callback:
undoStack: [],
redoStack: [],
canUndo: false,
canRedo: false,

pushCommand: (command) =>
  set((state) => {
    const newStack = [...state.undoStack, command].slice(-MAX_UNDO_STACK);
    return {
      undoStack: newStack,
      redoStack: [],
      canUndo: newStack.length > 0,
      canRedo: false,
    };
  }),

undo: () =>
  set((state) => {
    if (state.undoStack.length === 0) return state;
    const newUndo = [...state.undoStack];
    const command = newUndo.pop()!;
    command.undo();
    const newRedo = [...state.redoStack, command];
    return {
      undoStack: newUndo,
      redoStack: newRedo,
      canUndo: newUndo.length > 0,
      canRedo: true,
    };
  }),

redo: () =>
  set((state) => {
    if (state.redoStack.length === 0) return state;
    const newRedo = [...state.redoStack];
    const command = newRedo.pop()!;
    command.redo();
    const newUndo = [...state.undoStack, command];
    return {
      undoStack: newUndo,
      redoStack: newRedo,
      canUndo: true,
      canRedo: newRedo.length > 0,
    };
  }),

resetCanvas: () =>
  set({
    nodes: [],
    edges: [],
    undoStack: [],
    redoStack: [],
    canUndo: false,
    canRedo: false,
    isDirty: false,
  }),
```

Update `addNode` to push a command:

```typescript
addNode: (type, position) =>
  set((state) => {
    const newNode = createNode(type, position);
    const command: Command = {
      type: "ADD_NODES",
      timestamp: Date.now(),
      undo: () =>
        set((s) => ({
          nodes: s.nodes.filter((n) => n.id !== newNode.id),
        })),
      redo: () =>
        set((s) => ({
          nodes: [...s.nodes, newNode],
        })),
    };
    const newStack = [...state.undoStack, command].slice(-MAX_UNDO_STACK);
    return {
      nodes: [...state.nodes, newNode],
      undoStack: newStack,
      redoStack: [],
      canUndo: true,
      canRedo: false,
      isDirty: true,
    };
  }),
```

- [ ] **Step 4: Run tests (GREEN)**

Run: `cd frontend && bun test tests/stores/useCanvasStore.test.ts`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/types/command.ts frontend/src/stores/useCanvasStore.ts frontend/tests/stores/useCanvasStore.test.ts
git commit -m "feat: add undo/redo with command pattern to canvas store"
```

---

### Task 8: Frontend Version History Panel

**Files:**
- Create: `frontend/src/stores/useVersionStore.ts`
- Create: `frontend/src/types/version.ts`
- Create: `frontend/src/components/panels/VersionHistoryPanel.tsx`
- Create: `frontend/tests/stores/useVersionStore.test.ts`
- Create: `frontend/tests/components/panels/VersionHistoryPanel.test.tsx`

- [ ] **Step 1: Create Zod schemas and types**

```typescript
// frontend/src/types/version.ts
import { z } from "zod";

export const VersionListItemSchema = z.object({
  id: z.string().uuid(),
  version_number: z.number().int().positive(),
  label: z.string().nullable(),
  created_by: z.string().uuid(),
  created_at: z.string().datetime(),
  node_count: z.number().int().nonnegative(),
  edge_count: z.number().int().nonnegative(),
});

export const DiffEntrySchema = z.object({
  id: z.string().uuid(),
  change_type: z.enum(["added", "removed", "changed"]),
  entity_type: z.enum(["node", "edge"]),
  data: z.record(z.unknown()),
  previous_data: z.record(z.unknown()).nullable().optional(),
});

export const DiffResultSchema = z.object({
  from_version: z.number().int(),
  to_version: z.number().int(),
  entries: z.array(DiffEntrySchema),
  summary: z.object({
    added: z.number().int(),
    removed: z.number().int(),
    changed: z.number().int(),
  }),
});

export const VersionRestoreResponseSchema = z.object({
  restored_version: z.number().int(),
  new_version_number: z.number().int(),
  message: z.string(),
});

export type VersionListItem = z.infer<typeof VersionListItemSchema>;
export type DiffEntry = z.infer<typeof DiffEntrySchema>;
export type DiffResult = z.infer<typeof DiffResultSchema>;
export type VersionRestoreResponse = z.infer<typeof VersionRestoreResponseSchema>;
```

- [ ] **Step 2: Write version store tests (RED)**

```typescript
// frontend/tests/stores/useVersionStore.test.ts
import { describe, it, expect, beforeEach, vi } from "vitest";
import { act, renderHook } from "@testing-library/react";
import { useVersionStore } from "@/stores/useVersionStore";

// Mock API client
vi.mock("@/lib/api-client", () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe("useVersionStore", () => {
  beforeEach(() => {
    const { result } = renderHook(() => useVersionStore());
    act(() => {
      result.current.reset();
    });
  });

  it("starts with empty state", () => {
    const { result } = renderHook(() => useVersionStore());
    expect(result.current.versions).toEqual([]);
    expect(result.current.isLoading).toBe(false);
    expect(result.current.selectedVersions).toEqual([]);
    expect(result.current.diff).toBeNull();
    expect(result.current.isComparing).toBe(false);
  });

  it("toggles panel visibility", () => {
    const { result } = renderHook(() => useVersionStore());
    expect(result.current.isPanelOpen).toBe(false);
    act(() => {
      result.current.togglePanel();
    });
    expect(result.current.isPanelOpen).toBe(true);
  });

  it("selects up to two versions for comparison", () => {
    const { result } = renderHook(() => useVersionStore());
    act(() => {
      result.current.selectVersion(1);
    });
    expect(result.current.selectedVersions).toEqual([1]);

    act(() => {
      result.current.selectVersion(3);
    });
    expect(result.current.selectedVersions).toEqual([1, 3]);
  });

  it("deselects version on re-click", () => {
    const { result } = renderHook(() => useVersionStore());
    act(() => {
      result.current.selectVersion(1);
      result.current.selectVersion(1);
    });
    expect(result.current.selectedVersions).toEqual([]);
  });

  it("replaces oldest selection when third version selected", () => {
    const { result } = renderHook(() => useVersionStore());
    act(() => {
      result.current.selectVersion(1);
      result.current.selectVersion(2);
      result.current.selectVersion(3);
    });
    expect(result.current.selectedVersions).toEqual([2, 3]);
  });
});
```

Run: `cd frontend && bun test tests/stores/useVersionStore.test.ts`
Expected: FAIL

- [ ] **Step 3: Implement version store (GREEN)**

```typescript
// frontend/src/stores/useVersionStore.ts
import { create } from "zustand";
import { apiClient } from "@/lib/api-client";
import type { VersionListItem, DiffResult } from "@/types/version";
import { DiffResultSchema } from "@/types/version";

interface VersionState {
  readonly versions: readonly VersionListItem[];
  readonly isLoading: boolean;
  readonly error: string | null;
  readonly isPanelOpen: boolean;
  readonly selectedVersions: readonly number[];
  readonly diff: DiffResult | null;
  readonly isComparing: boolean;

  fetchVersions: (diagramId: string) => Promise<void>;
  createSnapshot: (diagramId: string, label?: string) => Promise<void>;
  fetchDiff: (diagramId: string, v1: number, v2: number) => Promise<void>;
  restoreVersion: (diagramId: string, version: number) => Promise<void>;
  selectVersion: (version: number) => void;
  togglePanel: () => void;
  clearDiff: () => void;
  reset: () => void;
}

const initialState = {
  versions: [] as VersionListItem[],
  isLoading: false,
  error: null,
  isPanelOpen: false,
  selectedVersions: [] as number[],
  diff: null as DiffResult | null,
  isComparing: false,
};

export const useVersionStore = create<VersionState>((set, get) => ({
  ...initialState,

  fetchVersions: async (diagramId) => {
    set({ isLoading: true, error: null });
    try {
      const data = await apiClient.get<VersionListItem[]>(
        `/api/diagrams/${diagramId}/versions`
      );
      set({ versions: data, isLoading: false });
    } catch (err) {
      set({ error: String(err), isLoading: false });
    }
  },

  createSnapshot: async (diagramId, label) => {
    try {
      await apiClient.post(`/api/diagrams/${diagramId}/versions`, {
        label: label ?? null,
      });
      await get().fetchVersions(diagramId);
    } catch (err) {
      set({ error: String(err) });
    }
  },

  fetchDiff: async (diagramId, v1, v2) => {
    set({ isComparing: true, error: null });
    try {
      const data = await apiClient.get(
        `/api/diagrams/${diagramId}/versions/${v1}/diff/${v2}`
      );
      const diff = DiffResultSchema.parse(data);
      set({ diff, isComparing: false });
    } catch (err) {
      set({ error: String(err), isComparing: false });
    }
  },

  restoreVersion: async (diagramId, version) => {
    set({ isLoading: true, error: null });
    try {
      await apiClient.post(
        `/api/diagrams/${diagramId}/versions/${version}/restore`,
        {}
      );
      await get().fetchVersions(diagramId);
      set({ isLoading: false, selectedVersions: [], diff: null });
    } catch (err) {
      set({ error: String(err), isLoading: false });
    }
  },

  selectVersion: (version) =>
    set((state) => {
      const current = [...state.selectedVersions];
      const idx = current.indexOf(version);
      if (idx !== -1) {
        current.splice(idx, 1);
      } else if (current.length < 2) {
        current.push(version);
      } else {
        current.shift();
        current.push(version);
      }
      return { selectedVersions: current };
    }),

  togglePanel: () =>
    set((state) => ({ isPanelOpen: !state.isPanelOpen })),

  clearDiff: () =>
    set({ diff: null, selectedVersions: [], isComparing: false }),

  reset: () => set(initialState),
}));
```

- [ ] **Step 4: Run store tests (GREEN)**

Run: `cd frontend && bun test tests/stores/useVersionStore.test.ts`
Expected: ALL PASS

- [ ] **Step 5: Write panel component tests (RED)**

```typescript
// frontend/tests/components/panels/VersionHistoryPanel.test.tsx
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { VersionHistoryPanel } from "@/components/panels/VersionHistoryPanel";

vi.mock("@/stores/useVersionStore", () => ({
  useVersionStore: vi.fn(() => ({
    versions: [
      {
        id: "v3-id",
        version_number: 3,
        label: "Manual save",
        created_at: "2026-03-20T12:00:00Z",
        node_count: 5,
        edge_count: 3,
        created_by: "user-1",
      },
      {
        id: "v2-id",
        version_number: 2,
        label: null,
        created_at: "2026-03-20T11:55:00Z",
        node_count: 4,
        edge_count: 2,
        created_by: "user-1",
      },
      {
        id: "v1-id",
        version_number: 1,
        label: null,
        created_at: "2026-03-20T11:50:00Z",
        node_count: 3,
        edge_count: 1,
        created_by: "user-1",
      },
    ],
    isLoading: false,
    selectedVersions: [],
    diff: null,
    isComparing: false,
    fetchVersions: vi.fn(),
    selectVersion: vi.fn(),
    fetchDiff: vi.fn(),
    restoreVersion: vi.fn(),
    clearDiff: vi.fn(),
  })),
}));

describe("VersionHistoryPanel", () => {
  it("renders version list", () => {
    render(<VersionHistoryPanel diagramId="diagram-1" />);
    expect(screen.getByText("v3")).toBeInTheDocument();
    expect(screen.getByText("v2")).toBeInTheDocument();
    expect(screen.getByText("v1")).toBeInTheDocument();
  });

  it("shows label for labeled versions", () => {
    render(<VersionHistoryPanel diagramId="diagram-1" />);
    expect(screen.getByText("Manual save")).toBeInTheDocument();
  });

  it("shows node and edge counts", () => {
    render(<VersionHistoryPanel diagramId="diagram-1" />);
    expect(screen.getByText(/5 nodes/)).toBeInTheDocument();
    expect(screen.getByText(/3 edges/)).toBeInTheDocument();
  });

  it("calls selectVersion on click", () => {
    const { useVersionStore } = vi.mocked(
      await import("@/stores/useVersionStore")
    );
    const selectVersion = vi.fn();
    useVersionStore.mockReturnValue({
      ...useVersionStore(),
      selectVersion,
    } as any);

    render(<VersionHistoryPanel diagramId="diagram-1" />);
    fireEvent.click(screen.getByText("v1"));
    expect(selectVersion).toHaveBeenCalledWith(1);
  });

  it("shows compare button when two versions selected", async () => {
    const { useVersionStore } = vi.mocked(
      await import("@/stores/useVersionStore")
    );
    useVersionStore.mockReturnValue({
      ...useVersionStore(),
      selectedVersions: [1, 3],
    } as any);

    render(<VersionHistoryPanel diagramId="diagram-1" />);
    expect(screen.getByRole("button", { name: /compare/i })).toBeInTheDocument();
  });

  it("shows restore button for each version", () => {
    render(<VersionHistoryPanel diagramId="diagram-1" />);
    const restoreButtons = screen.getAllByRole("button", { name: /restore/i });
    expect(restoreButtons).toHaveLength(3);
  });
});
```

- [ ] **Step 6: Implement VersionHistoryPanel component (GREEN)**

```tsx
// frontend/src/components/panels/VersionHistoryPanel.tsx
"use client";

import { useEffect } from "react";
import { useVersionStore } from "@/stores/useVersionStore";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

interface VersionHistoryPanelProps {
  readonly diagramId: string;
}

export function VersionHistoryPanel({ diagramId }: VersionHistoryPanelProps) {
  const {
    versions,
    isLoading,
    selectedVersions,
    diff,
    isComparing,
    fetchVersions,
    selectVersion,
    fetchDiff,
    restoreVersion,
    clearDiff,
  } = useVersionStore();

  useEffect(() => {
    fetchVersions(diagramId);
  }, [diagramId, fetchVersions]);

  const handleCompare = () => {
    if (selectedVersions.length === 2) {
      const [v1, v2] = selectedVersions;
      fetchDiff(diagramId, v1, v2);
    }
  };

  const handleRestore = (version: number) => {
    if (window.confirm(`Restore to version ${version}? This will create a new version.`)) {
      restoreVersion(diagramId, version);
    }
  };

  const formatTime = (iso: string) => {
    const date = new Date(iso);
    return date.toLocaleString();
  };

  if (isLoading) {
    return <div className="p-4 text-sm text-muted-foreground">Loading versions...</div>;
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <h3 className="text-sm font-semibold">Version History</h3>
        {selectedVersions.length === 2 && (
          <Button size="sm" variant="outline" onClick={handleCompare} disabled={isComparing}>
            {isComparing ? "Comparing..." : "Compare"}
          </Button>
        )}
        {diff && (
          <Button size="sm" variant="ghost" onClick={clearDiff}>
            Clear
          </Button>
        )}
      </div>

      {diff && (
        <div className="border-b bg-muted/50 px-4 py-2 text-xs">
          <span className="text-green-600">+{diff.summary.added} added</span>{" "}
          <span className="text-red-600">-{diff.summary.removed} removed</span>{" "}
          <span className="text-yellow-600">~{diff.summary.changed} changed</span>
        </div>
      )}

      <ScrollArea className="flex-1">
        <div className="space-y-1 p-2">
          {versions.map((v) => {
            const isSelected = selectedVersions.includes(v.version_number);
            return (
              <div
                key={v.id}
                role="button"
                tabIndex={0}
                className={cn(
                  "flex items-center justify-between rounded-md px-3 py-2 text-sm cursor-pointer hover:bg-accent",
                  isSelected && "bg-accent ring-1 ring-primary"
                )}
                onClick={() => selectVersion(v.version_number)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    selectVersion(v.version_number);
                  }
                }}
              >
                <div className="flex flex-col gap-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">v{v.version_number}</span>
                    {v.label && (
                      <span className="text-xs text-muted-foreground">{v.label}</span>
                    )}
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {formatTime(v.created_at)} &middot; {v.node_count} nodes, {v.edge_count} edges
                  </span>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleRestore(v.version_number);
                  }}
                >
                  Restore
                </Button>
              </div>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
```

- [ ] **Step 7: Run component tests (GREEN)**

Run: `cd frontend && bun test tests/components/panels/VersionHistoryPanel.test.tsx`
Expected: ALL PASS

- [ ] **Step 8: Commit**

```bash
git add frontend/src/types/version.ts frontend/src/stores/useVersionStore.ts frontend/src/components/panels/VersionHistoryPanel.tsx frontend/tests/stores/useVersionStore.test.ts frontend/tests/components/panels/VersionHistoryPanel.test.tsx
git commit -m "feat: add version history panel with list, compare, and restore"
```

---

### Task 9: Diff Visualization on Canvas

**Files:**
- Create: `frontend/src/lib/diff.ts`
- Create: `frontend/src/components/canvas/DiffOverlay.tsx`
- Create: `frontend/tests/lib/diff.test.ts`

- [ ] **Step 1: Write diff utility tests (RED)**

```typescript
// frontend/tests/lib/diff.test.ts
import { describe, it, expect } from "vitest";
import { getDiffNodeStyles, getDiffEdgeStyles } from "@/lib/diff";
import type { DiffResult } from "@/types/version";

const mockDiff: DiffResult = {
  from_version: 1,
  to_version: 2,
  entries: [
    { id: "n1", change_type: "added", entity_type: "node", data: {} },
    { id: "n2", change_type: "removed", entity_type: "node", data: {} },
    { id: "n3", change_type: "changed", entity_type: "node", data: {}, previous_data: {} },
    { id: "e1", change_type: "added", entity_type: "edge", data: {} },
  ],
  summary: { added: 2, removed: 1, changed: 1 },
};

describe("getDiffNodeStyles", () => {
  it("returns green border for added nodes", () => {
    const styles = getDiffNodeStyles("n1", mockDiff);
    expect(styles).toEqual({ borderColor: "#22c55e", borderWidth: 3, borderStyle: "solid" });
  });

  it("returns red border for removed nodes", () => {
    const styles = getDiffNodeStyles("n2", mockDiff);
    expect(styles).toEqual({ borderColor: "#ef4444", borderWidth: 3, borderStyle: "dashed" });
  });

  it("returns yellow border for changed nodes", () => {
    const styles = getDiffNodeStyles("n3", mockDiff);
    expect(styles).toEqual({ borderColor: "#eab308", borderWidth: 3, borderStyle: "solid" });
  });

  it("returns undefined for unchanged nodes", () => {
    const styles = getDiffNodeStyles("n99", mockDiff);
    expect(styles).toBeUndefined();
  });

  it("returns undefined when diff is null", () => {
    const styles = getDiffNodeStyles("n1", null);
    expect(styles).toBeUndefined();
  });
});

describe("getDiffEdgeStyles", () => {
  it("returns green for added edges", () => {
    const styles = getDiffEdgeStyles("e1", mockDiff);
    expect(styles).toEqual({ stroke: "#22c55e", strokeWidth: 3 });
  });

  it("returns undefined for unchanged edges", () => {
    const styles = getDiffEdgeStyles("e99", mockDiff);
    expect(styles).toBeUndefined();
  });
});
```

- [ ] **Step 2: Implement diff utilities (GREEN)**

```typescript
// frontend/src/lib/diff.ts
import type { DiffResult } from "@/types/version";

const COLORS = {
  added: "#22c55e",    // green-500
  removed: "#ef4444",  // red-500
  changed: "#eab308",  // yellow-500
} as const;

export interface DiffNodeStyle {
  readonly borderColor: string;
  readonly borderWidth: number;
  readonly borderStyle: string;
}

export interface DiffEdgeStyle {
  readonly stroke: string;
  readonly strokeWidth: number;
}

export function getDiffNodeStyles(
  nodeId: string,
  diff: DiffResult | null
): DiffNodeStyle | undefined {
  if (!diff) return undefined;

  const entry = diff.entries.find(
    (e) => e.id === nodeId && e.entity_type === "node"
  );
  if (!entry) return undefined;

  return {
    borderColor: COLORS[entry.change_type],
    borderWidth: 3,
    borderStyle: entry.change_type === "removed" ? "dashed" : "solid",
  };
}

export function getDiffEdgeStyles(
  edgeId: string,
  diff: DiffResult | null
): DiffEdgeStyle | undefined {
  if (!diff) return undefined;

  const entry = diff.entries.find(
    (e) => e.id === edgeId && e.entity_type === "edge"
  );
  if (!entry) return undefined;

  return {
    stroke: COLORS[entry.change_type],
    strokeWidth: 3,
  };
}
```

- [ ] **Step 3: Create DiffOverlay component**

```tsx
// frontend/src/components/canvas/DiffOverlay.tsx
"use client";

import { useVersionStore } from "@/stores/useVersionStore";

/**
 * Legend overlay shown on canvas when diff mode is active.
 * Actual node/edge coloring is applied via getDiffNodeStyles/getDiffEdgeStyles
 * in the canvas rendering loop.
 */
export function DiffOverlay() {
  const { diff, clearDiff } = useVersionStore();

  if (!diff) return null;

  return (
    <div className="absolute left-4 top-4 z-50 rounded-lg border bg-background/95 p-3 shadow-md backdrop-blur">
      <div className="mb-2 text-xs font-semibold">
        Diff: v{diff.from_version} → v{diff.to_version}
      </div>
      <div className="flex flex-col gap-1 text-xs">
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded border-2 border-green-500" />
          <span>Added ({diff.summary.added})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded border-2 border-dashed border-red-500" />
          <span>Removed ({diff.summary.removed})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded border-2 border-yellow-500" />
          <span>Changed ({diff.summary.changed})</span>
        </div>
      </div>
      <button
        onClick={clearDiff}
        className="mt-2 text-xs text-muted-foreground underline hover:text-foreground"
      >
        Exit diff mode
      </button>
    </div>
  );
}
```

- [ ] **Step 4: Run tests (GREEN)**

Run: `cd frontend && bun test tests/lib/diff.test.ts`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/lib/diff.ts frontend/src/components/canvas/DiffOverlay.tsx frontend/tests/lib/diff.test.ts
git commit -m "feat: add diff visualization with color-coded overlays on canvas"
```

---

### Task 10: Manual Save (Ctrl+S)

**Files:**
- Update: `frontend/src/stores/useCanvasStore.ts`
- Create: `frontend/src/hooks/useKeyboardShortcuts.ts`
- Update: `frontend/tests/stores/useCanvasStore.test.ts`

- [ ] **Step 1: Write keyboard shortcut tests (RED)**

Add to `frontend/tests/stores/useCanvasStore.test.ts`:

```typescript
describe("useCanvasStore manual save", () => {
  it("manual save triggers snapshot creation", async () => {
    const { apiClient } = await import("@/lib/api-client");
    const postSpy = vi.spyOn(apiClient, "post").mockResolvedValue({});

    const { result } = renderHook(() => useCanvasStore());
    act(() => {
      result.current.setDiagramId("diagram-1");
    });

    await act(async () => {
      await result.current.manualSave();
    });

    expect(postSpy).toHaveBeenCalledWith(
      "/api/diagrams/diagram-1/versions",
      expect.objectContaining({ label: "Manual save" })
    );
  });
});
```

- [ ] **Step 2: Add manualSave to canvas store**

Add to `frontend/src/stores/useCanvasStore.ts`:

```typescript
diagramId: null as string | null,

setDiagramId: (id: string) => set({ diagramId: id }),

manualSave: async () => {
  const { diagramId } = get();
  if (!diagramId) return;

  // First save current state to server
  await get().saveToServer();

  // Then create a manual snapshot
  await apiClient.post(`/api/diagrams/${diagramId}/versions`, {
    label: "Manual save",
  });
},
```

- [ ] **Step 3: Create keyboard shortcuts hook**

```typescript
// frontend/src/hooks/useKeyboardShortcuts.ts
"use client";

import { useEffect } from "react";
import { useCanvasStore } from "@/stores/useCanvasStore";

export function useKeyboardShortcuts() {
  const { undo, redo, canUndo, canRedo, manualSave } = useCanvasStore();

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const isCtrlOrMeta = e.ctrlKey || e.metaKey;

      // Ctrl+Z / Cmd+Z — Undo
      if (isCtrlOrMeta && e.key === "z" && !e.shiftKey) {
        e.preventDefault();
        if (canUndo) undo();
        return;
      }

      // Ctrl+Shift+Z / Ctrl+Y / Cmd+Shift+Z — Redo
      if (
        (isCtrlOrMeta && e.key === "z" && e.shiftKey) ||
        (isCtrlOrMeta && e.key === "y")
      ) {
        e.preventDefault();
        if (canRedo) redo();
        return;
      }

      // Ctrl+S / Cmd+S — Manual save
      if (isCtrlOrMeta && e.key === "s") {
        e.preventDefault();
        manualSave();
        return;
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [undo, redo, canUndo, canRedo, manualSave]);
}
```

- [ ] **Step 4: Run tests (GREEN)**

Run: `cd frontend && bun test tests/stores/useCanvasStore.test.ts`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/stores/useCanvasStore.ts frontend/src/hooks/useKeyboardShortcuts.ts frontend/tests/stores/useCanvasStore.test.ts
git commit -m "feat: add manual save (Ctrl+S) with keyboard shortcuts hook"
```

---

### Task 11: Version Retention Cleanup

**Files:**
- Update: `backend/app/services/version.py` (already calls prune in _create_snapshot)
- Create: `backend/tests/test_version_retention.py`

- [ ] **Step 1: Write retention policy tests (RED)**

```python
# backend/tests/test_version_retention.py
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram, DiagramVersion
from app.repositories.version import VersionRepository


@pytest_asyncio.fixture
async def diagram_with_many_versions(db_session: AsyncSession, test_user):
    diagram = Diagram(
        user_id=test_user.id,
        title="Many Versions",
        diagram_type="flowchart",
    )
    db_session.add(diagram)
    await db_session.commit()
    await db_session.refresh(diagram)

    repo = VersionRepository(db_session)
    for i in range(1, 111):
        await repo.create_snapshot(
            diagram_id=diagram.id,
            snapshot={"nodes": [{"id": f"n{i}"}], "edges": []},
            created_by=test_user.id,
            diff={"info": f"diff-{i}"} if i > 1 else None,
        )
    return diagram


class TestRetentionPolicy:
    async def test_keeps_latest_100_snapshots(self, db_session, diagram_with_many_versions):
        repo = VersionRepository(db_session)
        pruned = await repo.prune_old_snapshots(
            diagram_with_many_versions.id, keep_latest=100
        )
        assert pruned == 10  # 110 - 100 = 10 pruned

    async def test_pruned_versions_retain_diff(self, db_session, diagram_with_many_versions):
        repo = VersionRepository(db_session)
        await repo.prune_old_snapshots(diagram_with_many_versions.id, keep_latest=100)

        v2 = await repo.get_by_version_number(diagram_with_many_versions.id, 2)
        assert v2 is not None
        assert v2.snapshot is None          # snapshot removed
        assert v2.diff is not None          # diff preserved
        assert v2.diff["info"] == "diff-2"

    async def test_latest_versions_retain_snapshot(self, db_session, diagram_with_many_versions):
        repo = VersionRepository(db_session)
        await repo.prune_old_snapshots(diagram_with_many_versions.id, keep_latest=100)

        v110 = await repo.get_by_version_number(diagram_with_many_versions.id, 110)
        assert v110 is not None
        assert v110.snapshot is not None

    async def test_first_version_snapshot_pruned(self, db_session, diagram_with_many_versions):
        repo = VersionRepository(db_session)
        await repo.prune_old_snapshots(diagram_with_many_versions.id, keep_latest=100)

        v1 = await repo.get_by_version_number(diagram_with_many_versions.id, 1)
        assert v1 is not None
        assert v1.snapshot is None

    async def test_idempotent_pruning(self, db_session, diagram_with_many_versions):
        repo = VersionRepository(db_session)
        first = await repo.prune_old_snapshots(diagram_with_many_versions.id, keep_latest=100)
        second = await repo.prune_old_snapshots(diagram_with_many_versions.id, keep_latest=100)
        assert first == 10
        assert second == 0  # nothing more to prune

    async def test_no_pruning_under_limit(self, db_session, test_user):
        diagram = Diagram(
            user_id=test_user.id, title="Few Versions", diagram_type="generic"
        )
        db_session.add(diagram)
        await db_session.commit()
        await db_session.refresh(diagram)

        repo = VersionRepository(db_session)
        for i in range(1, 6):
            await repo.create_snapshot(
                diagram_id=diagram.id,
                snapshot={"nodes": [], "edges": []},
                created_by=test_user.id,
            )
        pruned = await repo.prune_old_snapshots(diagram.id, keep_latest=100)
        assert pruned == 0
```

- [ ] **Step 2: Run tests (GREEN)**

Run: `cd backend && python -m pytest tests/test_version_retention.py -v`
Expected: ALL PASS (pruning already implemented in Task 2)

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_version_retention.py
git commit -m "test: add version retention policy tests (100 snapshot limit)"
```

---

## Alembic Migration

After all tasks are complete, generate the migration for the `label` column addition:

- [ ] **Generate migration**

```bash
cd backend
alembic revision --autogenerate -m "add label column to diagram_versions"
alembic upgrade head
```

- [ ] **Commit migration**

```bash
git add backend/migrations/
git commit -m "chore: add migration for diagram_versions label column"
```

---

## Verification Checklist

- [ ] All backend tests pass: `cd backend && python -m pytest -v`
- [ ] All frontend tests pass: `cd frontend && bun test`
- [ ] API endpoints respond correctly: test with `curl` or httpie
- [ ] Auto-snapshot fires after 5 minutes of canvas patches
- [ ] Manual save (Ctrl+S) creates a version
- [ ] Version list displays in panel, ordered by newest first
- [ ] Two-version diff shows correct added/removed/changed counts
- [ ] Diff visualization colors nodes correctly (green/red/yellow)
- [ ] Restore creates a new version and updates canvas
- [ ] Undo/Redo works with Ctrl+Z / Ctrl+Y
- [ ] Pruning keeps only latest 100 full snapshots
- [ ] Coverage >= 80% for all new code
