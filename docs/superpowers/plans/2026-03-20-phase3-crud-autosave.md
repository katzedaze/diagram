# Phase 3: CRUD & Auto-save Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement diagram CRUD API, canvas save/load endpoints, auto-save with debounce, and the dashboard page with diagram listing.

**Architecture:** FastAPI REST endpoints for diagram CRUD + canvas batch/patch operations. Frontend auto-save via Zustand store with 300ms debounce. Dashboard shows diagram cards with thumbnails.

**Tech Stack:** FastAPI, SQLAlchemy 2.0, Pydantic v2, Next.js 16, Zustand, Zod, shadcn/ui

**Spec:** `docs/superpowers/specs/2026-03-20-diagram-tool-design.md`
**Depends on:** Phase 1 (auth), Phase 2 (canvas engine)

---

## File Structure

```text
diagram/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py                            # Add verify_diagram_owner dependency
│   │   │   ├── diagrams.py                        # Diagram CRUD endpoints
│   │   │   └── canvas.py                          # Canvas PUT/PATCH endpoints
│   │   ├── schemas/
│   │   │   └── diagram.py                         # Diagram Pydantic schemas
│   │   ├── services/
│   │   │   └── diagram.py                         # Diagram business logic
│   │   ├── repositories/
│   │   │   └── diagram.py                         # Diagram data access
│   │   └── main.py                                # Register new routers
│   └── tests/
│       ├── test_diagram_schemas.py                # Schema validation tests
│       ├── test_diagram_repo.py                   # Repository tests
│       ├── test_diagram_service.py                # Service tests
│       ├── test_diagram_api.py                    # CRUD endpoint tests
│       ├── test_canvas_api.py                     # Canvas endpoint tests
│       └── test_owner_auth.py                     # Owner authorization tests
├── frontend/
│   ├── src/
│   │   ├── lib/
│   │   │   └── api/
│   │   │       └── diagrams.ts                    # Diagram API client functions
│   │   ├── hooks/
│   │   │   └── use-diagrams.ts                    # React Query hooks for diagrams
│   │   ├── stores/
│   │   │   └── canvas-store.ts                    # Add auto-save integration
│   │   ├── types/
│   │   │   └── diagram.ts                         # Zod schemas & TS types
│   │   ├── components/
│   │   │   └── dashboard/
│   │   │       ├── diagram-card.tsx               # Single diagram card
│   │   │       ├── diagram-grid.tsx               # Card grid with filters
│   │   │       ├── create-diagram-dialog.tsx      # New diagram dialog
│   │   │       └── auto-save-indicator.tsx         # "Auto-saved Xs ago" display
│   │   └── app/
│   │       └── (dashboard)/
│   │           └── dashboard/
│   │               └── page.tsx                   # Dashboard page
│   └── tests/
│       ├── hooks/
│       │   └── use-diagrams.test.ts               # Hook tests
│       ├── stores/
│       │   └── canvas-store-autosave.test.ts      # Auto-save tests
│       └── components/
│           └── dashboard/
│               ├── diagram-card.test.tsx           # Card component tests
│               └── auto-save-indicator.test.tsx    # Indicator tests
```

---

### Task 1: Diagram Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/diagram.py`
- Create: `backend/tests/test_diagram_schemas.py`

- [ ] **Step 1: Write failing tests for diagram schemas**

```python
# backend/tests/test_diagram_schemas.py
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.diagram import (
    CanvasPatchPayload,
    DiagramCreate,
    DiagramResponse,
    DiagramUpdate,
    EdgeChange,
    NodeChange,
    PaginatedDiagramResponse,
)


class TestDiagramCreate:
    def test_valid_minimal(self):
        schema = DiagramCreate(title="My Diagram")
        assert schema.title == "My Diagram"
        assert schema.diagram_type == "generic"
        assert schema.description is None

    def test_valid_full(self):
        schema = DiagramCreate(
            title="ER Diagram",
            description="Database schema",
            diagram_type="erd",
        )
        assert schema.diagram_type == "erd"

    def test_invalid_empty_title(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="")

    def test_invalid_title_too_long(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="x" * 256)

    def test_invalid_diagram_type(self):
        with pytest.raises(ValidationError):
            DiagramCreate(title="Test", diagram_type="invalid_type")


class TestDiagramUpdate:
    def test_partial_update_title_only(self):
        schema = DiagramUpdate(title="New Title")
        assert schema.title == "New Title"
        assert schema.description is None
        assert schema.diagram_type is None

    def test_partial_update_description_only(self):
        schema = DiagramUpdate(description="Updated desc")
        assert schema.description == "Updated desc"


class TestDiagramResponse:
    def test_from_attributes(self):
        diagram_id = uuid.uuid4()
        user_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        resp = DiagramResponse(
            id=diagram_id,
            user_id=user_id,
            title="Test",
            description=None,
            diagram_type="generic",
            thumbnail_url=None,
            is_template=False,
            template_id=None,
            created_at=now,
            updated_at=now,
        )
        assert resp.id == diagram_id
        assert resp.is_template is False


class TestCanvasPatchPayload:
    def test_valid_patch_with_added_nodes(self):
        payload = CanvasPatchPayload(
            nodes=NodeChange(
                added=[
                    {
                        "id": str(uuid.uuid4()),
                        "type": "process",
                        "position_x": 100.0,
                        "position_y": 200.0,
                        "width": 150.0,
                        "height": 40.0,
                        "data": {"label": "Start"},
                        "style": {},
                    }
                ],
                updated=[],
                removed=[],
            ),
            edges=EdgeChange(added=[], updated=[], removed=[]),
        )
        assert len(payload.nodes.added) == 1

    def test_valid_patch_with_removed_edges(self):
        edge_id = str(uuid.uuid4())
        payload = CanvasPatchPayload(
            nodes=NodeChange(added=[], updated=[], removed=[]),
            edges=EdgeChange(added=[], updated=[], removed=[edge_id]),
        )
        assert len(payload.edges.removed) == 1

    def test_empty_patch_is_valid(self):
        payload = CanvasPatchPayload(
            nodes=NodeChange(added=[], updated=[], removed=[]),
            edges=EdgeChange(added=[], updated=[], removed=[]),
        )
        assert len(payload.nodes.added) == 0


class TestPaginatedDiagramResponse:
    def test_pagination_fields(self):
        resp = PaginatedDiagramResponse(
            items=[], total=42, page=1, limit=20, pages=3
        )
        assert resp.total == 42
        assert resp.pages == 3
```

- [ ] **Step 2: Run tests — expect FAIL (modules not found)**

Run: `docker compose exec backend python -m pytest tests/test_diagram_schemas.py -v`
Expected: `ModuleNotFoundError` — schemas module does not exist yet.

- [ ] **Step 3: Create diagram schemas**

```python
# backend/app/schemas/diagram.py
import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class DiagramType(str, Enum):
    FLOWCHART = "flowchart"
    ERD = "erd"
    UML = "uml"
    NETWORK = "network"
    GENERIC = "generic"


# --- Diagram CRUD schemas ---


class DiagramCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    diagram_type: DiagramType = DiagramType.GENERIC


class DiagramUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    diagram_type: DiagramType | None = None


class DiagramResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    description: str | None
    diagram_type: str
    thumbnail_url: str | None
    is_template: bool
    template_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class PaginatedDiagramResponse(BaseModel):
    items: list[DiagramResponse]
    total: int
    page: int
    limit: int
    pages: int


# --- Canvas node/edge data schemas ---


class NodeData(BaseModel):
    id: str
    type: str
    position_x: float
    position_y: float
    width: float = 150.0
    height: float = 40.0
    data: dict = Field(default_factory=dict)
    style: dict = Field(default_factory=dict)
    z_index: int = 0


class NodeUpdateData(BaseModel):
    id: str
    type: str | None = None
    position_x: float | None = None
    position_y: float | None = None
    width: float | None = None
    height: float | None = None
    data: dict | None = None
    style: dict | None = None
    z_index: int | None = None


class EdgeData(BaseModel):
    id: str
    source_node_id: str
    target_node_id: str
    source_handle: str | None = None
    target_handle: str | None = None
    type: str = "bezier"
    data: dict = Field(default_factory=dict)
    style: dict = Field(default_factory=dict)
    animated: bool = False


class EdgeUpdateData(BaseModel):
    id: str
    source_handle: str | None = None
    target_handle: str | None = None
    type: str | None = None
    data: dict | None = None
    style: dict | None = None
    animated: bool | None = None


class NodeChange(BaseModel):
    added: list[NodeData] = Field(default_factory=list)
    updated: list[NodeUpdateData] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)


class EdgeChange(BaseModel):
    added: list[EdgeData] = Field(default_factory=list)
    updated: list[EdgeUpdateData] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)


class CanvasPatchPayload(BaseModel):
    nodes: NodeChange = Field(default_factory=NodeChange)
    edges: EdgeChange = Field(default_factory=EdgeChange)


class CanvasFullPayload(BaseModel):
    nodes: list[NodeData] = Field(default_factory=list)
    edges: list[EdgeData] = Field(default_factory=list)
```

- [ ] **Step 4: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_diagram_schemas.py -v`
Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/diagram.py backend/tests/test_diagram_schemas.py
git commit -m "feat: add diagram Pydantic schemas with validation"
```

---

### Task 2: Diagram Repository

**Files:**
- Create: `backend/app/repositories/diagram.py`
- Create: `backend/tests/test_diagram_repo.py`

- [ ] **Step 1: Write failing tests for diagram repository**

```python
# backend/tests/test_diagram_repo.py
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram
from app.repositories.diagram import DiagramRepository


@pytest_asyncio.fixture
async def repo(db_session: AsyncSession) -> DiagramRepository:
    return DiagramRepository(db_session)


@pytest_asyncio.fixture
async def sample_diagram(repo: DiagramRepository, test_user_id: uuid.UUID) -> Diagram:
    return await repo.create(
        user_id=test_user_id,
        title="Test Diagram",
        description="A test diagram",
        diagram_type="flowchart",
    )


class TestDiagramRepositoryCreate:
    @pytest.mark.asyncio
    async def test_create_diagram(self, repo: DiagramRepository, test_user_id: uuid.UUID):
        diagram = await repo.create(
            user_id=test_user_id,
            title="New Diagram",
            diagram_type="generic",
        )
        assert diagram.id is not None
        assert diagram.title == "New Diagram"
        assert diagram.user_id == test_user_id
        assert diagram.is_deleted is False

    @pytest.mark.asyncio
    async def test_create_diagram_with_description(
        self, repo: DiagramRepository, test_user_id: uuid.UUID
    ):
        diagram = await repo.create(
            user_id=test_user_id,
            title="With Desc",
            description="Some description",
            diagram_type="erd",
        )
        assert diagram.description == "Some description"
        assert diagram.diagram_type == "erd"


class TestDiagramRepositoryGet:
    @pytest.mark.asyncio
    async def test_get_by_id(self, repo: DiagramRepository, sample_diagram: Diagram):
        found = await repo.get_by_id(sample_diagram.id)
        assert found is not None
        assert found.id == sample_diagram.id

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repo: DiagramRepository):
        found = await repo.get_by_id(uuid.uuid4())
        assert found is None

    @pytest.mark.asyncio
    async def test_get_by_id_excludes_soft_deleted(
        self, repo: DiagramRepository, sample_diagram: Diagram
    ):
        await repo.soft_delete(sample_diagram.id)
        found = await repo.get_by_id(sample_diagram.id)
        assert found is None


class TestDiagramRepositoryList:
    @pytest.mark.asyncio
    async def test_list_user_diagrams(
        self, repo: DiagramRepository, test_user_id: uuid.UUID
    ):
        await repo.create(user_id=test_user_id, title="D1", diagram_type="generic")
        await repo.create(user_id=test_user_id, title="D2", diagram_type="erd")

        items, total = await repo.list_by_user(
            user_id=test_user_id, page=1, limit=20
        )
        assert total == 2
        assert len(items) == 2

    @pytest.mark.asyncio
    async def test_list_with_pagination(
        self, repo: DiagramRepository, test_user_id: uuid.UUID
    ):
        for i in range(5):
            await repo.create(
                user_id=test_user_id, title=f"D{i}", diagram_type="generic"
            )

        items, total = await repo.list_by_user(
            user_id=test_user_id, page=1, limit=2
        )
        assert total == 5
        assert len(items) == 2

    @pytest.mark.asyncio
    async def test_list_with_search(
        self, repo: DiagramRepository, test_user_id: uuid.UUID
    ):
        await repo.create(user_id=test_user_id, title="Login Flow", diagram_type="flowchart")
        await repo.create(user_id=test_user_id, title="DB Schema", diagram_type="erd")

        items, total = await repo.list_by_user(
            user_id=test_user_id, page=1, limit=20, search="Login"
        )
        assert total == 1
        assert items[0].title == "Login Flow"

    @pytest.mark.asyncio
    async def test_list_with_type_filter(
        self, repo: DiagramRepository, test_user_id: uuid.UUID
    ):
        await repo.create(user_id=test_user_id, title="Flow", diagram_type="flowchart")
        await repo.create(user_id=test_user_id, title="ERD", diagram_type="erd")

        items, total = await repo.list_by_user(
            user_id=test_user_id, page=1, limit=20, diagram_type="erd"
        )
        assert total == 1
        assert items[0].diagram_type == "erd"

    @pytest.mark.asyncio
    async def test_list_excludes_soft_deleted(
        self, repo: DiagramRepository, test_user_id: uuid.UUID, sample_diagram: Diagram
    ):
        await repo.soft_delete(sample_diagram.id)
        items, total = await repo.list_by_user(
            user_id=test_user_id, page=1, limit=20
        )
        assert total == 0


class TestDiagramRepositoryUpdate:
    @pytest.mark.asyncio
    async def test_update_title(self, repo: DiagramRepository, sample_diagram: Diagram):
        updated = await repo.update(sample_diagram.id, title="Updated Title")
        assert updated is not None
        assert updated.title == "Updated Title"

    @pytest.mark.asyncio
    async def test_update_description(
        self, repo: DiagramRepository, sample_diagram: Diagram
    ):
        updated = await repo.update(sample_diagram.id, description="New desc")
        assert updated is not None
        assert updated.description == "New desc"


class TestDiagramRepositorySoftDelete:
    @pytest.mark.asyncio
    async def test_soft_delete(self, repo: DiagramRepository, sample_diagram: Diagram):
        result = await repo.soft_delete(sample_diagram.id)
        assert result is True

    @pytest.mark.asyncio
    async def test_soft_delete_nonexistent(self, repo: DiagramRepository):
        result = await repo.soft_delete(uuid.uuid4())
        assert result is False
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `docker compose exec backend python -m pytest tests/test_diagram_repo.py -v`
Expected: `ModuleNotFoundError` — repository does not exist yet.

- [ ] **Step 3: Create diagram repository**

```python
# backend/app/repositories/diagram.py
import uuid
from typing import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.diagram import Diagram, DiagramEdge, DiagramNode


class DiagramRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        user_id: uuid.UUID,
        title: str,
        diagram_type: str = "generic",
        description: str | None = None,
        is_template: bool = False,
        template_id: uuid.UUID | None = None,
    ) -> Diagram:
        diagram = Diagram(
            user_id=user_id,
            title=title,
            description=description,
            diagram_type=diagram_type,
            is_template=is_template,
            template_id=template_id,
        )
        self._session.add(diagram)
        await self._session.flush()
        await self._session.refresh(diagram)
        return diagram

    async def get_by_id(
        self, diagram_id: uuid.UUID, *, include_canvas: bool = False
    ) -> Diagram | None:
        stmt = select(Diagram).where(
            Diagram.id == diagram_id,
            Diagram.is_deleted == False,  # noqa: E712
        )
        if include_canvas:
            stmt = stmt.options(
                selectinload(Diagram.nodes),
                selectinload(Diagram.edges),
            )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        search: str | None = None,
        diagram_type: str | None = None,
        sort: str = "updated_at",
    ) -> tuple[Sequence[Diagram], int]:
        base = select(Diagram).where(
            Diagram.user_id == user_id,
            Diagram.is_deleted == False,  # noqa: E712
            Diagram.is_template == False,  # noqa: E712
        )

        if search:
            base = base.where(Diagram.title.ilike(f"%{search}%"))
        if diagram_type:
            base = base.where(Diagram.diagram_type == diagram_type)

        # Count total
        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self._session.execute(count_stmt)
        total = total_result.scalar_one()

        # Sort
        sort_column = getattr(Diagram, sort, Diagram.updated_at)
        stmt = base.order_by(sort_column.desc())

        # Paginate
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        result = await self._session.execute(stmt)
        items = result.scalars().all()

        return items, total

    async def update(self, diagram_id: uuid.UUID, **kwargs) -> Diagram | None:
        # Filter out None values to support partial updates
        updates = {k: v for k, v in kwargs.items() if v is not None}
        if not updates:
            return await self.get_by_id(diagram_id)

        stmt = (
            update(Diagram)
            .where(Diagram.id == diagram_id, Diagram.is_deleted == False)  # noqa: E712
            .values(**updates)
            .returning(Diagram)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        row = result.scalar_one_or_none()
        if row:
            await self._session.refresh(row)
        return row

    async def soft_delete(self, diagram_id: uuid.UUID) -> bool:
        stmt = (
            update(Diagram)
            .where(Diagram.id == diagram_id, Diagram.is_deleted == False)  # noqa: E712
            .values(is_deleted=True)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount > 0

    async def duplicate(
        self, diagram_id: uuid.UUID, user_id: uuid.UUID, new_title: str
    ) -> Diagram | None:
        source = await self.get_by_id(diagram_id, include_canvas=True)
        if source is None:
            return None

        new_diagram = Diagram(
            user_id=user_id,
            title=new_title,
            description=source.description,
            diagram_type=source.diagram_type,
            template_id=source.id if source.is_template else source.template_id,
        )
        self._session.add(new_diagram)
        await self._session.flush()

        # Map old node IDs to new node IDs for edge re-linking
        node_id_map: dict[uuid.UUID, uuid.UUID] = {}

        for node in source.nodes:
            new_node = DiagramNode(
                diagram_id=new_diagram.id,
                type=node.type,
                position_x=node.position_x,
                position_y=node.position_y,
                width=node.width,
                height=node.height,
                data=node.data,
                style=node.style,
                z_index=node.z_index,
            )
            self._session.add(new_node)
            await self._session.flush()
            node_id_map[node.id] = new_node.id

        for edge in source.edges:
            new_source_id = node_id_map.get(edge.source_node_id)
            new_target_id = node_id_map.get(edge.target_node_id)
            if new_source_id and new_target_id:
                new_edge = DiagramEdge(
                    diagram_id=new_diagram.id,
                    source_node_id=new_source_id,
                    target_node_id=new_target_id,
                    source_handle=edge.source_handle,
                    target_handle=edge.target_handle,
                    type=edge.type,
                    data=edge.data,
                    style=edge.style,
                    animated=edge.animated,
                )
                self._session.add(new_edge)

        await self._session.flush()
        await self._session.refresh(new_diagram)
        return new_diagram

    async def replace_canvas(
        self, diagram_id: uuid.UUID, nodes: list[dict], edges: list[dict]
    ) -> bool:
        """Full canvas replacement (PUT). Deletes all existing nodes/edges and inserts new ones."""
        # Delete existing
        existing = await self.get_by_id(diagram_id, include_canvas=True)
        if existing is None:
            return False

        for edge in existing.edges:
            await self._session.delete(edge)
        for node in existing.nodes:
            await self._session.delete(node)
        await self._session.flush()

        # Insert new nodes
        node_id_map: dict[str, uuid.UUID] = {}
        for node_data in nodes:
            node = DiagramNode(
                diagram_id=diagram_id,
                type=node_data["type"],
                position_x=node_data["position_x"],
                position_y=node_data["position_y"],
                width=node_data.get("width", 150.0),
                height=node_data.get("height", 40.0),
                data=node_data.get("data", {}),
                style=node_data.get("style", {}),
                z_index=node_data.get("z_index", 0),
            )
            self._session.add(node)
            await self._session.flush()
            node_id_map[node_data["id"]] = node.id

        # Insert new edges
        for edge_data in edges:
            source_id = node_id_map.get(edge_data["source_node_id"])
            target_id = node_id_map.get(edge_data["target_node_id"])
            if source_id and target_id:
                edge = DiagramEdge(
                    diagram_id=diagram_id,
                    source_node_id=source_id,
                    target_node_id=target_id,
                    source_handle=edge_data.get("source_handle"),
                    target_handle=edge_data.get("target_handle"),
                    type=edge_data.get("type", "bezier"),
                    data=edge_data.get("data", {}),
                    style=edge_data.get("style", {}),
                    animated=edge_data.get("animated", False),
                )
                self._session.add(edge)

        await self._session.flush()
        return True

    async def patch_canvas(
        self,
        diagram_id: uuid.UUID,
        nodes_added: list[dict],
        nodes_updated: list[dict],
        nodes_removed: list[str],
        edges_added: list[dict],
        edges_updated: list[dict],
        edges_removed: list[str],
    ) -> bool:
        """Diff-based canvas update (PATCH). Applies incremental changes."""
        existing = await self.get_by_id(diagram_id)
        if existing is None:
            return False

        # Remove edges first (foreign key constraint)
        if edges_removed:
            for edge_id_str in edges_removed:
                edge_id = uuid.UUID(edge_id_str)
                stmt = select(DiagramEdge).where(
                    DiagramEdge.id == edge_id,
                    DiagramEdge.diagram_id == diagram_id,
                )
                result = await self._session.execute(stmt)
                edge = result.scalar_one_or_none()
                if edge:
                    await self._session.delete(edge)

        # Remove nodes
        if nodes_removed:
            for node_id_str in nodes_removed:
                node_id = uuid.UUID(node_id_str)
                # Delete edges referencing this node first
                edge_stmt = select(DiagramEdge).where(
                    DiagramEdge.diagram_id == diagram_id,
                    (DiagramEdge.source_node_id == node_id)
                    | (DiagramEdge.target_node_id == node_id),
                )
                edge_result = await self._session.execute(edge_stmt)
                for orphan_edge in edge_result.scalars().all():
                    await self._session.delete(orphan_edge)

                stmt = select(DiagramNode).where(
                    DiagramNode.id == node_id,
                    DiagramNode.diagram_id == diagram_id,
                )
                result = await self._session.execute(stmt)
                node = result.scalar_one_or_none()
                if node:
                    await self._session.delete(node)

        await self._session.flush()

        # Add nodes
        node_id_map: dict[str, uuid.UUID] = {}
        for node_data in nodes_added:
            node = DiagramNode(
                diagram_id=diagram_id,
                type=node_data["type"],
                position_x=node_data["position_x"],
                position_y=node_data["position_y"],
                width=node_data.get("width", 150.0),
                height=node_data.get("height", 40.0),
                data=node_data.get("data", {}),
                style=node_data.get("style", {}),
                z_index=node_data.get("z_index", 0),
            )
            self._session.add(node)
            await self._session.flush()
            node_id_map[node_data["id"]] = node.id

        # Update nodes
        for node_data in nodes_updated:
            node_id = uuid.UUID(node_data["id"])
            stmt = select(DiagramNode).where(
                DiagramNode.id == node_id,
                DiagramNode.diagram_id == diagram_id,
            )
            result = await self._session.execute(stmt)
            node = result.scalar_one_or_none()
            if node:
                for key, value in node_data.items():
                    if key != "id" and value is not None:
                        setattr(node, key, value)

        # Add edges
        for edge_data in edges_added:
            source_id_str = edge_data["source_node_id"]
            target_id_str = edge_data["target_node_id"]
            # Resolve newly added node IDs or use existing UUIDs
            source_id = node_id_map.get(source_id_str) or uuid.UUID(source_id_str)
            target_id = node_id_map.get(target_id_str) or uuid.UUID(target_id_str)
            edge = DiagramEdge(
                diagram_id=diagram_id,
                source_node_id=source_id,
                target_node_id=target_id,
                source_handle=edge_data.get("source_handle"),
                target_handle=edge_data.get("target_handle"),
                type=edge_data.get("type", "bezier"),
                data=edge_data.get("data", {}),
                style=edge_data.get("style", {}),
                animated=edge_data.get("animated", False),
            )
            self._session.add(edge)

        # Update edges
        for edge_data in edges_updated:
            edge_id = uuid.UUID(edge_data["id"])
            stmt = select(DiagramEdge).where(
                DiagramEdge.id == edge_id,
                DiagramEdge.diagram_id == diagram_id,
            )
            result = await self._session.execute(stmt)
            edge = result.scalar_one_or_none()
            if edge:
                for key, value in edge_data.items():
                    if key != "id" and value is not None:
                        setattr(edge, key, value)

        await self._session.flush()
        return True
```

- [ ] **Step 4: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_diagram_repo.py -v`
Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/app/repositories/diagram.py backend/tests/test_diagram_repo.py
git commit -m "feat: add diagram repository with CRUD, pagination, search, soft delete"
```

---

### Task 3: Diagram Service

**Files:**
- Create: `backend/app/services/diagram.py`
- Create: `backend/tests/test_diagram_service.py`

- [ ] **Step 1: Write failing tests for diagram service**

```python
# backend/tests/test_diagram_service.py
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.schemas.diagram import DiagramCreate, DiagramUpdate
from app.services.diagram import DiagramService


@pytest.fixture
def mock_repo() -> AsyncMock:
    repo = AsyncMock()
    return repo


@pytest.fixture
def service(mock_repo: AsyncMock) -> DiagramService:
    return DiagramService(repo=mock_repo)


class TestDiagramServiceCreate:
    @pytest.mark.asyncio
    async def test_create_diagram(self, service: DiagramService, mock_repo: AsyncMock):
        user_id = uuid.uuid4()
        payload = DiagramCreate(title="Test", diagram_type="flowchart")

        mock_diagram = MagicMock()
        mock_diagram.id = uuid.uuid4()
        mock_diagram.title = "Test"
        mock_repo.create.return_value = mock_diagram

        result = await service.create(user_id=user_id, payload=payload)

        mock_repo.create.assert_called_once_with(
            user_id=user_id,
            title="Test",
            description=None,
            diagram_type="flowchart",
        )
        assert result.title == "Test"


class TestDiagramServiceUpdate:
    @pytest.mark.asyncio
    async def test_update_diagram(self, service: DiagramService, mock_repo: AsyncMock):
        diagram_id = uuid.uuid4()
        payload = DiagramUpdate(title="Updated")

        mock_diagram = MagicMock()
        mock_diagram.title = "Updated"
        mock_repo.update.return_value = mock_diagram

        result = await service.update(diagram_id=diagram_id, payload=payload)

        mock_repo.update.assert_called_once_with(diagram_id, title="Updated")
        assert result.title == "Updated"

    @pytest.mark.asyncio
    async def test_update_not_found(self, service: DiagramService, mock_repo: AsyncMock):
        mock_repo.update.return_value = None

        result = await service.update(
            diagram_id=uuid.uuid4(), payload=DiagramUpdate(title="X")
        )
        assert result is None


class TestDiagramServiceDelete:
    @pytest.mark.asyncio
    async def test_delete_diagram(self, service: DiagramService, mock_repo: AsyncMock):
        mock_repo.soft_delete.return_value = True
        result = await service.delete(diagram_id=uuid.uuid4())
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_not_found(self, service: DiagramService, mock_repo: AsyncMock):
        mock_repo.soft_delete.return_value = False
        result = await service.delete(diagram_id=uuid.uuid4())
        assert result is False


class TestDiagramServiceDuplicate:
    @pytest.mark.asyncio
    async def test_duplicate_diagram(
        self, service: DiagramService, mock_repo: AsyncMock
    ):
        user_id = uuid.uuid4()
        diagram_id = uuid.uuid4()

        mock_original = MagicMock()
        mock_original.title = "Original"
        mock_repo.get_by_id.return_value = mock_original

        mock_copy = MagicMock()
        mock_copy.title = "Original (Copy)"
        mock_repo.duplicate.return_value = mock_copy

        result = await service.duplicate(diagram_id=diagram_id, user_id=user_id)

        mock_repo.duplicate.assert_called_once_with(
            diagram_id, user_id, "Original (Copy)"
        )
        assert result.title == "Original (Copy)"


class TestDiagramServiceCanvasSave:
    @pytest.mark.asyncio
    async def test_save_canvas_full(
        self, service: DiagramService, mock_repo: AsyncMock
    ):
        mock_repo.replace_canvas.return_value = True
        result = await service.save_canvas_full(
            diagram_id=uuid.uuid4(), nodes=[], edges=[]
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_save_canvas_patch(
        self, service: DiagramService, mock_repo: AsyncMock
    ):
        mock_repo.patch_canvas.return_value = True
        result = await service.save_canvas_patch(
            diagram_id=uuid.uuid4(),
            nodes_added=[],
            nodes_updated=[],
            nodes_removed=[],
            edges_added=[],
            edges_updated=[],
            edges_removed=[],
        )
        assert result is True
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `docker compose exec backend python -m pytest tests/test_diagram_service.py -v`
Expected: `ModuleNotFoundError` — service does not exist yet.

- [ ] **Step 3: Create diagram service**

```python
# backend/app/services/diagram.py
import math
import uuid
from typing import Sequence

from app.models.diagram import Diagram
from app.repositories.diagram import DiagramRepository
from app.schemas.diagram import DiagramCreate, DiagramUpdate, PaginatedDiagramResponse


class DiagramService:
    def __init__(self, repo: DiagramRepository) -> None:
        self._repo = repo

    async def create(self, user_id: uuid.UUID, payload: DiagramCreate) -> Diagram:
        return await self._repo.create(
            user_id=user_id,
            title=payload.title,
            description=payload.description,
            diagram_type=payload.diagram_type.value,
        )

    async def get(self, diagram_id: uuid.UUID, *, include_canvas: bool = False) -> Diagram | None:
        return await self._repo.get_by_id(diagram_id, include_canvas=include_canvas)

    async def list(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        search: str | None = None,
        diagram_type: str | None = None,
        sort: str = "updated_at",
    ) -> PaginatedDiagramResponse:
        items, total = await self._repo.list_by_user(
            user_id=user_id,
            page=page,
            limit=limit,
            search=search,
            diagram_type=diagram_type,
            sort=sort,
        )
        pages = math.ceil(total / limit) if limit > 0 else 0
        return PaginatedDiagramResponse(
            items=items,  # type: ignore[arg-type]
            total=total,
            page=page,
            limit=limit,
            pages=pages,
        )

    async def update(
        self, diagram_id: uuid.UUID, payload: DiagramUpdate
    ) -> Diagram | None:
        update_data = payload.model_dump(exclude_none=True)
        if not update_data:
            return await self._repo.get_by_id(diagram_id)
        return await self._repo.update(diagram_id, **update_data)

    async def delete(self, diagram_id: uuid.UUID) -> bool:
        return await self._repo.soft_delete(diagram_id)

    async def duplicate(
        self, diagram_id: uuid.UUID, user_id: uuid.UUID
    ) -> Diagram | None:
        original = await self._repo.get_by_id(diagram_id)
        if original is None:
            return None
        new_title = f"{original.title} (Copy)"
        return await self._repo.duplicate(diagram_id, user_id, new_title)

    async def save_canvas_full(
        self, diagram_id: uuid.UUID, nodes: list[dict], edges: list[dict]
    ) -> bool:
        return await self._repo.replace_canvas(diagram_id, nodes, edges)

    async def save_canvas_patch(
        self,
        diagram_id: uuid.UUID,
        nodes_added: list[dict],
        nodes_updated: list[dict],
        nodes_removed: list[str],
        edges_added: list[dict],
        edges_updated: list[dict],
        edges_removed: list[str],
    ) -> bool:
        return await self._repo.patch_canvas(
            diagram_id,
            nodes_added=nodes_added,
            nodes_updated=nodes_updated,
            nodes_removed=nodes_removed,
            edges_added=edges_added,
            edges_updated=edges_updated,
            edges_removed=edges_removed,
        )
```

- [ ] **Step 4: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_diagram_service.py -v`
Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/diagram.py backend/tests/test_diagram_service.py
git commit -m "feat: add diagram service with business logic"
```

---

### Task 4: Diagram CRUD API Endpoints

**Files:**
- Create: `backend/app/api/diagrams.py`
- Create: `backend/tests/test_diagram_api.py`
- Update: `backend/app/main.py`

- [ ] **Step 1: Write failing tests for diagram API**

```python
# backend/tests/test_diagram_api.py
import uuid

import pytest
from httpx import AsyncClient


class TestCreateDiagram:
    @pytest.mark.asyncio
    async def test_create_diagram(self, auth_client: AsyncClient):
        response = await auth_client.post(
            "/api/diagrams",
            json={"title": "Test Diagram", "diagram_type": "flowchart"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Diagram"
        assert data["diagram_type"] == "flowchart"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_diagram_minimal(self, auth_client: AsyncClient):
        response = await auth_client.post(
            "/api/diagrams",
            json={"title": "Minimal"},
        )
        assert response.status_code == 201
        assert response.json()["diagram_type"] == "generic"

    @pytest.mark.asyncio
    async def test_create_diagram_invalid_title(self, auth_client: AsyncClient):
        response = await auth_client.post(
            "/api/diagrams",
            json={"title": ""},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_diagram_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/diagrams",
            json={"title": "Test"},
        )
        assert response.status_code == 401


class TestListDiagrams:
    @pytest.mark.asyncio
    async def test_list_empty(self, auth_client: AsyncClient):
        response = await auth_client.get("/api/diagrams")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_list_with_items(self, auth_client: AsyncClient):
        await auth_client.post("/api/diagrams", json={"title": "D1"})
        await auth_client.post("/api/diagrams", json={"title": "D2"})

        response = await auth_client.get("/api/diagrams")
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_with_search(self, auth_client: AsyncClient):
        await auth_client.post("/api/diagrams", json={"title": "Login Flow"})
        await auth_client.post("/api/diagrams", json={"title": "DB Schema"})

        response = await auth_client.get("/api/diagrams?q=Login")
        data = response.json()
        assert data["total"] == 1

    @pytest.mark.asyncio
    async def test_list_with_type_filter(self, auth_client: AsyncClient):
        await auth_client.post(
            "/api/diagrams", json={"title": "Flow", "diagram_type": "flowchart"}
        )
        await auth_client.post(
            "/api/diagrams", json={"title": "ERD", "diagram_type": "erd"}
        )

        response = await auth_client.get("/api/diagrams?type=erd")
        data = response.json()
        assert data["total"] == 1

    @pytest.mark.asyncio
    async def test_list_pagination(self, auth_client: AsyncClient):
        for i in range(5):
            await auth_client.post("/api/diagrams", json={"title": f"D{i}"})

        response = await auth_client.get("/api/diagrams?page=1&limit=2")
        data = response.json()
        assert data["total"] == 5
        assert len(data["items"]) == 2
        assert data["pages"] == 3


class TestGetDiagram:
    @pytest.mark.asyncio
    async def test_get_diagram(self, auth_client: AsyncClient):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Test"}
        )
        diagram_id = create_resp.json()["id"]

        response = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert response.status_code == 200
        assert response.json()["title"] == "Test"

    @pytest.mark.asyncio
    async def test_get_not_found(self, auth_client: AsyncClient):
        response = await auth_client.get(f"/api/diagrams/{uuid.uuid4()}")
        assert response.status_code == 404


class TestUpdateDiagram:
    @pytest.mark.asyncio
    async def test_update_title(self, auth_client: AsyncClient):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Old"}
        )
        diagram_id = create_resp.json()["id"]

        response = await auth_client.put(
            f"/api/diagrams/{diagram_id}",
            json={"title": "New Title"},
        )
        assert response.status_code == 200
        assert response.json()["title"] == "New Title"

    @pytest.mark.asyncio
    async def test_update_not_found(self, auth_client: AsyncClient):
        response = await auth_client.put(
            f"/api/diagrams/{uuid.uuid4()}",
            json={"title": "X"},
        )
        assert response.status_code == 404


class TestDeleteDiagram:
    @pytest.mark.asyncio
    async def test_delete_diagram(self, auth_client: AsyncClient):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "ToDelete"}
        )
        diagram_id = create_resp.json()["id"]

        response = await auth_client.delete(f"/api/diagrams/{diagram_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_resp = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_not_found(self, auth_client: AsyncClient):
        response = await auth_client.delete(f"/api/diagrams/{uuid.uuid4()}")
        assert response.status_code == 404


class TestDuplicateDiagram:
    @pytest.mark.asyncio
    async def test_duplicate_diagram(self, auth_client: AsyncClient):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Original"}
        )
        diagram_id = create_resp.json()["id"]

        response = await auth_client.post(f"/api/diagrams/{diagram_id}/duplicate")
        assert response.status_code == 201
        assert response.json()["title"] == "Original (Copy)"

    @pytest.mark.asyncio
    async def test_duplicate_not_found(self, auth_client: AsyncClient):
        response = await auth_client.post(f"/api/diagrams/{uuid.uuid4()}/duplicate")
        assert response.status_code == 404
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `docker compose exec backend python -m pytest tests/test_diagram_api.py -v`
Expected: `404` for all routes — endpoints not registered yet.

- [ ] **Step 3: Create diagram API router**

```python
# backend/app/api/diagrams.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.schemas.diagram import (
    DiagramCreate,
    DiagramResponse,
    DiagramUpdate,
    PaginatedDiagramResponse,
)
from app.services.diagram import DiagramService

router = APIRouter(prefix="/api/diagrams", tags=["diagrams"])


def _get_service(db: AsyncSession = Depends(get_db)) -> DiagramService:
    return DiagramService(repo=DiagramRepository(db))


@router.get("", response_model=PaginatedDiagramResponse)
async def list_diagrams(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    q: str | None = Query(None),
    type: str | None = Query(None),
    sort: str = Query("updated_at"),
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
):
    return await service.list(
        user_id=current_user.id,
        page=page,
        limit=limit,
        search=q,
        diagram_type=type,
        sort=sort,
    )


@router.post("", response_model=DiagramResponse, status_code=status.HTTP_201_CREATED)
async def create_diagram(
    payload: DiagramCreate,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
):
    return await service.create(user_id=current_user.id, payload=payload)


@router.get("/{diagram_id}", response_model=DiagramResponse)
async def get_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    diagram = await service.get(diagram_id, include_canvas=True)
    if diagram is None:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return diagram


@router.put("/{diagram_id}", response_model=DiagramResponse)
async def update_diagram(
    diagram_id: uuid.UUID,
    payload: DiagramUpdate,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    diagram = await service.update(diagram_id=diagram_id, payload=payload)
    if diagram is None:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return diagram


@router.delete("/{diagram_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    deleted = await service.delete(diagram_id=diagram_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Diagram not found")


@router.post(
    "/{diagram_id}/duplicate",
    response_model=DiagramResponse,
    status_code=status.HTTP_201_CREATED,
)
async def duplicate_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    diagram = await service.duplicate(diagram_id=diagram_id, user_id=current_user.id)
    if diagram is None:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return diagram
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.diagrams import router as diagrams_router

app.include_router(diagrams_router)
```

- [ ] **Step 5: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_diagram_api.py -v`
Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/diagrams.py backend/app/main.py backend/tests/test_diagram_api.py
git commit -m "feat: add diagram CRUD API endpoints"
```

---

### Task 5: Canvas API Endpoints

**Files:**
- Create: `backend/app/api/canvas.py`
- Create: `backend/tests/test_canvas_api.py`
- Update: `backend/app/main.py`

- [ ] **Step 1: Write failing tests for canvas endpoints**

```python
# backend/tests/test_canvas_api.py
import uuid

import pytest
from httpx import AsyncClient


@pytest.fixture
async def diagram_id(auth_client: AsyncClient) -> str:
    resp = await auth_client.post(
        "/api/diagrams", json={"title": "Canvas Test", "diagram_type": "flowchart"}
    )
    return resp.json()["id"]


class TestCanvasPut:
    @pytest.mark.asyncio
    async def test_full_canvas_update(
        self, auth_client: AsyncClient, diagram_id: str
    ):
        node_id = str(uuid.uuid4())
        response = await auth_client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": [
                    {
                        "id": node_id,
                        "type": "process",
                        "position_x": 100.0,
                        "position_y": 200.0,
                        "width": 150.0,
                        "height": 40.0,
                        "data": {"label": "Start"},
                        "style": {},
                    }
                ],
                "edges": [],
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_full_canvas_not_found(self, auth_client: AsyncClient):
        response = await auth_client.put(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert response.status_code == 404


class TestCanvasPatch:
    @pytest.mark.asyncio
    async def test_patch_add_node(self, auth_client: AsyncClient, diagram_id: str):
        node_id = str(uuid.uuid4())
        response = await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [
                        {
                            "id": node_id,
                            "type": "process",
                            "position_x": 50.0,
                            "position_y": 50.0,
                            "data": {"label": "New Node"},
                            "style": {},
                        }
                    ],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_patch_remove_node(self, auth_client: AsyncClient, diagram_id: str):
        # First add a node via PUT
        node_id = str(uuid.uuid4())
        await auth_client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": [
                    {
                        "id": node_id,
                        "type": "process",
                        "position_x": 0,
                        "position_y": 0,
                        "data": {},
                        "style": {},
                    }
                ],
                "edges": [],
            },
        )

        # Then remove it via PATCH
        response = await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {"added": [], "updated": [], "removed": [node_id]},
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_patch_not_found(self, auth_client: AsyncClient):
        response = await auth_client.patch(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={
                "nodes": {"added": [], "updated": [], "removed": []},
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_patch_unauthenticated(self, client: AsyncClient, diagram_id: str):
        response = await client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {"added": [], "updated": [], "removed": []},
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert response.status_code == 401
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `docker compose exec backend python -m pytest tests/test_canvas_api.py -v`
Expected: `404` — canvas routes not registered.

- [ ] **Step 3: Create canvas API router**

```python
# backend/app/api/canvas.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.schemas.diagram import CanvasFullPayload, CanvasPatchPayload
from app.services.diagram import DiagramService

router = APIRouter(prefix="/api/diagrams/{diagram_id}/canvas", tags=["canvas"])


def _get_service(db: AsyncSession = Depends(get_db)) -> DiagramService:
    return DiagramService(repo=DiagramRepository(db))


@router.put("")
async def canvas_full_update(
    diagram_id: uuid.UUID,
    payload: CanvasFullPayload,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    nodes = [n.model_dump() for n in payload.nodes]
    edges = [e.model_dump() for e in payload.edges]
    success = await service.save_canvas_full(
        diagram_id=diagram_id, nodes=nodes, edges=edges
    )
    if not success:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return {"status": "ok"}


@router.patch("")
async def canvas_patch_update(
    diagram_id: uuid.UUID,
    payload: CanvasPatchPayload,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
    _owner: None = Depends(verify_diagram_owner),
):
    success = await service.save_canvas_patch(
        diagram_id=diagram_id,
        nodes_added=[n.model_dump() for n in payload.nodes.added],
        nodes_updated=[n.model_dump(exclude_none=True) for n in payload.nodes.updated],
        nodes_removed=payload.nodes.removed,
        edges_added=[e.model_dump() for e in payload.edges.added],
        edges_updated=[e.model_dump(exclude_none=True) for e in payload.edges.updated],
        edges_removed=payload.edges.removed,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return {"status": "ok"}
```

- [ ] **Step 4: Register canvas router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.canvas import router as canvas_router

app.include_router(canvas_router)
```

- [ ] **Step 5: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_canvas_api.py -v`
Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/canvas.py backend/app/main.py backend/tests/test_canvas_api.py
git commit -m "feat: add canvas PUT/PATCH endpoints for full and diff updates"
```

---

### Task 6: Owner Authorization Dependency

**Files:**
- Update: `backend/app/api/deps.py`
- Create: `backend/tests/test_owner_auth.py`

- [ ] **Step 1: Write failing tests for owner authorization**

```python
# backend/tests/test_owner_auth.py
import uuid

import pytest
from httpx import AsyncClient


class TestOwnerAuthorization:
    @pytest.mark.asyncio
    async def test_owner_can_access(self, auth_client: AsyncClient):
        """Owner can read their own diagram."""
        resp = await auth_client.post(
            "/api/diagrams", json={"title": "My Diagram"}
        )
        diagram_id = resp.json()["id"]

        get_resp = await auth_client.get(f"/api/diagrams/{diagram_id}")
        assert get_resp.status_code == 200

    @pytest.mark.asyncio
    async def test_non_owner_cannot_access(
        self, auth_client: AsyncClient, other_auth_client: AsyncClient
    ):
        """Another user cannot access a diagram they don't own."""
        resp = await auth_client.post(
            "/api/diagrams", json={"title": "Private Diagram"}
        )
        diagram_id = resp.json()["id"]

        get_resp = await other_auth_client.get(f"/api/diagrams/{diagram_id}")
        assert get_resp.status_code == 403

    @pytest.mark.asyncio
    async def test_non_owner_cannot_update(
        self, auth_client: AsyncClient, other_auth_client: AsyncClient
    ):
        resp = await auth_client.post(
            "/api/diagrams", json={"title": "Protected"}
        )
        diagram_id = resp.json()["id"]

        put_resp = await other_auth_client.put(
            f"/api/diagrams/{diagram_id}", json={"title": "Hacked"}
        )
        assert put_resp.status_code == 403

    @pytest.mark.asyncio
    async def test_non_owner_cannot_delete(
        self, auth_client: AsyncClient, other_auth_client: AsyncClient
    ):
        resp = await auth_client.post(
            "/api/diagrams", json={"title": "Protected"}
        )
        diagram_id = resp.json()["id"]

        del_resp = await other_auth_client.delete(f"/api/diagrams/{diagram_id}")
        assert del_resp.status_code == 403

    @pytest.mark.asyncio
    async def test_non_owner_cannot_patch_canvas(
        self, auth_client: AsyncClient, other_auth_client: AsyncClient
    ):
        resp = await auth_client.post(
            "/api/diagrams", json={"title": "Protected Canvas"}
        )
        diagram_id = resp.json()["id"]

        patch_resp = await other_auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {"added": [], "updated": [], "removed": []},
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert patch_resp.status_code == 403
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `docker compose exec backend python -m pytest tests/test_owner_auth.py -v`
Expected: Missing `verify_diagram_owner` or `other_auth_client` fixture.

- [ ] **Step 3: Add verify_diagram_owner dependency to deps.py**

Add to `backend/app/api/deps.py`:

```python
import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.diagram import Diagram
from app.models.user import User


async def verify_diagram_owner(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """FastAPI dependency that verifies the current user owns the diagram.

    Extracts `diagram_id` from the path parameters.
    Raises 404 if diagram not found, 403 if user is not the owner.
    """
    diagram_id_str = request.path_params.get("diagram_id")
    if diagram_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing diagram_id in path",
        )

    try:
        diagram_id = uuid.UUID(diagram_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid diagram_id format",
        )

    stmt = select(Diagram).where(
        Diagram.id == diagram_id,
        Diagram.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    diagram = result.scalar_one_or_none()

    if diagram is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Diagram not found",
        )

    if diagram.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this diagram",
        )
```

- [ ] **Step 4: Add `other_auth_client` fixture to conftest.py**

Add to `backend/tests/conftest.py`:

```python
@pytest_asyncio.fixture
async def other_test_user(db_session: AsyncSession) -> User:
    """Create a second test user for authorization tests."""
    user = User(
        email="other@example.com",
        name="Other User",
        password_hash=get_password_hash("otherpassword"),
        provider="email",
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_auth_client(
    client: AsyncClient, other_test_user: User
) -> AsyncClient:
    """Authenticated client for the second test user."""
    response = await client.post(
        "/api/auth/login",
        json={"email": "other@example.com", "password": "otherpassword"},
    )
    # Client automatically stores httpOnly cookies
    return client  # or create a new client with the other user's cookie
```

Note: The exact conftest fixture structure depends on the Phase 1 auth implementation. Adjust the `other_auth_client` fixture to match your project's cookie-based auth pattern (may need a separate `AsyncClient` instance with different cookies).

- [ ] **Step 5: Run tests — expect PASS**

Run: `docker compose exec backend python -m pytest tests/test_owner_auth.py -v`
Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/deps.py backend/tests/test_owner_auth.py backend/tests/conftest.py
git commit -m "feat: add verify_diagram_owner authorization dependency"
```

---

### Task 7: Frontend Diagram API Hooks

**Files:**
- Create: `frontend/src/types/diagram.ts`
- Create: `frontend/src/lib/api/diagrams.ts`
- Create: `frontend/src/hooks/use-diagrams.ts`
- Create: `frontend/tests/hooks/use-diagrams.test.ts`

- [ ] **Step 1: Write failing tests for diagram hooks**

```typescript
// frontend/tests/hooks/use-diagrams.test.ts
import { renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";

import {
  useDiagrams,
  useDiagram,
  useCreateDiagram,
  useDeleteDiagram,
} from "@/hooks/use-diagrams";
import * as api from "@/lib/api/diagrams";
import { createQueryWrapper } from "../test-utils";

vi.mock("@/lib/api/diagrams");

const mockDiagram = {
  id: "uuid-1",
  user_id: "user-uuid",
  title: "Test Diagram",
  description: null,
  diagram_type: "generic",
  thumbnail_url: null,
  is_template: false,
  template_id: null,
  created_at: "2026-03-20T00:00:00Z",
  updated_at: "2026-03-20T00:00:00Z",
};

describe("useDiagrams", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("fetches diagram list", async () => {
    vi.mocked(api.fetchDiagrams).mockResolvedValue({
      items: [mockDiagram],
      total: 1,
      page: 1,
      limit: 20,
      pages: 1,
    });

    const { result } = renderHook(() => useDiagrams(), {
      wrapper: createQueryWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.items).toHaveLength(1);
    expect(result.current.data?.items[0].title).toBe("Test Diagram");
  });

  it("passes search and filter params", async () => {
    vi.mocked(api.fetchDiagrams).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      limit: 20,
      pages: 0,
    });

    renderHook(
      () => useDiagrams({ search: "flow", type: "flowchart", page: 2 }),
      { wrapper: createQueryWrapper() },
    );

    await waitFor(() =>
      expect(api.fetchDiagrams).toHaveBeenCalledWith({
        search: "flow",
        type: "flowchart",
        page: 2,
      }),
    );
  });
});

describe("useDiagram", () => {
  it("fetches single diagram by id", async () => {
    vi.mocked(api.fetchDiagram).mockResolvedValue(mockDiagram);

    const { result } = renderHook(() => useDiagram("uuid-1"), {
      wrapper: createQueryWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.title).toBe("Test Diagram");
  });
});

describe("useCreateDiagram", () => {
  it("creates a diagram and returns it", async () => {
    vi.mocked(api.createDiagram).mockResolvedValue(mockDiagram);

    const { result } = renderHook(() => useCreateDiagram(), {
      wrapper: createQueryWrapper(),
    });

    result.current.mutate({ title: "Test Diagram", diagram_type: "generic" });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.id).toBe("uuid-1");
  });
});

describe("useDeleteDiagram", () => {
  it("deletes a diagram", async () => {
    vi.mocked(api.deleteDiagram).mockResolvedValue(undefined);

    const { result } = renderHook(() => useDeleteDiagram(), {
      wrapper: createQueryWrapper(),
    });

    result.current.mutate("uuid-1");

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(api.deleteDiagram).toHaveBeenCalledWith("uuid-1");
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `cd frontend && bun test tests/hooks/use-diagrams.test.ts`
Expected: Module not found errors.

- [ ] **Step 3: Create Zod schemas and TypeScript types**

```typescript
// frontend/src/types/diagram.ts
import { z } from "zod";

export const diagramTypeSchema = z.enum([
  "flowchart",
  "erd",
  "uml",
  "network",
  "generic",
]);
export type DiagramType = z.infer<typeof diagramTypeSchema>;

export const diagramSchema = z.object({
  id: z.string().uuid(),
  user_id: z.string().uuid(),
  title: z.string().min(1).max(255),
  description: z.string().nullable(),
  diagram_type: diagramTypeSchema,
  thumbnail_url: z.string().nullable(),
  is_template: z.boolean(),
  template_id: z.string().uuid().nullable(),
  created_at: z.string().datetime(),
  updated_at: z.string().datetime(),
});
export type Diagram = z.infer<typeof diagramSchema>;

export const paginatedDiagramsSchema = z.object({
  items: z.array(diagramSchema),
  total: z.number(),
  page: z.number(),
  limit: z.number(),
  pages: z.number(),
});
export type PaginatedDiagrams = z.infer<typeof paginatedDiagramsSchema>;

export const diagramCreateSchema = z.object({
  title: z.string().min(1).max(255),
  description: z.string().optional(),
  diagram_type: diagramTypeSchema.default("generic"),
});
export type DiagramCreate = z.infer<typeof diagramCreateSchema>;

export const diagramUpdateSchema = z.object({
  title: z.string().min(1).max(255).optional(),
  description: z.string().optional(),
  diagram_type: diagramTypeSchema.optional(),
});
export type DiagramUpdate = z.infer<typeof diagramUpdateSchema>;

export const nodeDataSchema = z.object({
  id: z.string(),
  type: z.string(),
  position_x: z.number(),
  position_y: z.number(),
  width: z.number().default(150),
  height: z.number().default(40),
  data: z.record(z.unknown()).default({}),
  style: z.record(z.unknown()).default({}),
  z_index: z.number().default(0),
});

export const edgeDataSchema = z.object({
  id: z.string(),
  source_node_id: z.string(),
  target_node_id: z.string(),
  source_handle: z.string().nullable().default(null),
  target_handle: z.string().nullable().default(null),
  type: z.string().default("bezier"),
  data: z.record(z.unknown()).default({}),
  style: z.record(z.unknown()).default({}),
  animated: z.boolean().default(false),
});

export const canvasPatchPayloadSchema = z.object({
  nodes: z.object({
    added: z.array(nodeDataSchema).default([]),
    updated: z.array(z.record(z.unknown())).default([]),
    removed: z.array(z.string()).default([]),
  }),
  edges: z.object({
    added: z.array(edgeDataSchema).default([]),
    updated: z.array(z.record(z.unknown())).default([]),
    removed: z.array(z.string()).default([]),
  }),
});
export type CanvasPatchPayload = z.infer<typeof canvasPatchPayloadSchema>;
```

- [ ] **Step 4: Create API client functions**

```typescript
// frontend/src/lib/api/diagrams.ts
import { apiClient } from "@/lib/api-client";
import type {
  Diagram,
  DiagramCreate,
  DiagramUpdate,
  PaginatedDiagrams,
  CanvasPatchPayload,
} from "@/types/diagram";

interface DiagramListParams {
  page?: number;
  limit?: number;
  search?: string;
  type?: string;
  sort?: string;
}

export async function fetchDiagrams(
  params: DiagramListParams = {},
): Promise<PaginatedDiagrams> {
  const searchParams = new URLSearchParams();
  if (params.page) searchParams.set("page", String(params.page));
  if (params.limit) searchParams.set("limit", String(params.limit));
  if (params.search) searchParams.set("q", params.search);
  if (params.type) searchParams.set("type", params.type);
  if (params.sort) searchParams.set("sort", params.sort);

  const query = searchParams.toString();
  return apiClient<PaginatedDiagrams>(
    `/api/diagrams${query ? `?${query}` : ""}`,
  );
}

export async function fetchDiagram(id: string): Promise<Diagram> {
  return apiClient<Diagram>(`/api/diagrams/${id}`);
}

export async function createDiagram(data: DiagramCreate): Promise<Diagram> {
  return apiClient<Diagram>("/api/diagrams", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateDiagram(
  id: string,
  data: DiagramUpdate,
): Promise<Diagram> {
  return apiClient<Diagram>(`/api/diagrams/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteDiagram(id: string): Promise<void> {
  await apiClient(`/api/diagrams/${id}`, { method: "DELETE" });
}

export async function duplicateDiagram(id: string): Promise<Diagram> {
  return apiClient<Diagram>(`/api/diagrams/${id}/duplicate`, {
    method: "POST",
  });
}

export async function saveCanvasFull(
  diagramId: string,
  payload: { nodes: unknown[]; edges: unknown[] },
): Promise<void> {
  await apiClient(`/api/diagrams/${diagramId}/canvas`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function saveCanvasPatch(
  diagramId: string,
  payload: CanvasPatchPayload,
): Promise<void> {
  await apiClient(`/api/diagrams/${diagramId}/canvas`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
```

- [ ] **Step 5: Create React Query hooks**

```typescript
// frontend/src/hooks/use-diagrams.ts
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import * as api from "@/lib/api/diagrams";
import type { DiagramCreate, DiagramUpdate } from "@/types/diagram";

interface UseDiagramsParams {
  page?: number;
  limit?: number;
  search?: string;
  type?: string;
  sort?: string;
}

export function useDiagrams(params: UseDiagramsParams = {}) {
  return useQuery({
    queryKey: ["diagrams", params],
    queryFn: () => api.fetchDiagrams(params),
  });
}

export function useDiagram(id: string) {
  return useQuery({
    queryKey: ["diagram", id],
    queryFn: () => api.fetchDiagram(id),
    enabled: !!id,
  });
}

export function useCreateDiagram() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: DiagramCreate) => api.createDiagram(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["diagrams"] });
    },
  });
}

export function useUpdateDiagram(id: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: DiagramUpdate) => api.updateDiagram(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["diagrams"] });
      queryClient.invalidateQueries({ queryKey: ["diagram", id] });
    },
  });
}

export function useDeleteDiagram() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => api.deleteDiagram(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["diagrams"] });
    },
  });
}

export function useDuplicateDiagram() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => api.duplicateDiagram(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["diagrams"] });
    },
  });
}
```

- [ ] **Step 6: Run tests — expect PASS**

Run: `cd frontend && bun test tests/hooks/use-diagrams.test.ts`
Expected: All tests pass.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/types/diagram.ts frontend/src/lib/api/diagrams.ts frontend/src/hooks/use-diagrams.ts frontend/tests/hooks/use-diagrams.test.ts
git commit -m "feat: add frontend diagram API hooks with React Query"
```

---

### Task 8: Auto-save Integration

**Files:**
- Update: `frontend/src/stores/canvas-store.ts`
- Create: `frontend/src/components/dashboard/auto-save-indicator.tsx`
- Create: `frontend/tests/stores/canvas-store-autosave.test.ts`
- Create: `frontend/tests/components/dashboard/auto-save-indicator.test.tsx`

- [ ] **Step 1: Write failing tests for auto-save store logic**

```typescript
// frontend/tests/stores/canvas-store-autosave.test.ts
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useCanvasStore } from "@/stores/canvas-store";
import * as api from "@/lib/api/diagrams";

vi.mock("@/lib/api/diagrams");

describe("Canvas Store Auto-save", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    useCanvasStore.setState({
      diagramId: "test-diagram-id",
      isDirty: false,
      lastSavedAt: null,
      nodes: [],
      edges: [],
    });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("sets isDirty to true when nodes change", () => {
    const store = useCanvasStore.getState();
    store.addNode("process", { x: 100, y: 200 });

    expect(useCanvasStore.getState().isDirty).toBe(true);
  });

  it("debounces auto-save by 300ms", async () => {
    vi.mocked(api.saveCanvasPatch).mockResolvedValue(undefined);

    const store = useCanvasStore.getState();
    store.addNode("process", { x: 100, y: 200 });

    // Not called immediately
    expect(api.saveCanvasPatch).not.toHaveBeenCalled();

    // Advance 200ms — still not called
    vi.advanceTimersByTime(200);
    expect(api.saveCanvasPatch).not.toHaveBeenCalled();

    // Advance another 100ms (total 300ms) — now called
    vi.advanceTimersByTime(100);
    await vi.runAllTimersAsync();
    expect(api.saveCanvasPatch).toHaveBeenCalledTimes(1);
  });

  it("resets isDirty and sets lastSavedAt after successful save", async () => {
    vi.mocked(api.saveCanvasPatch).mockResolvedValue(undefined);

    const store = useCanvasStore.getState();
    store.addNode("process", { x: 100, y: 200 });

    vi.advanceTimersByTime(300);
    await vi.runAllTimersAsync();

    const state = useCanvasStore.getState();
    expect(state.isDirty).toBe(false);
    expect(state.lastSavedAt).not.toBeNull();
  });

  it("batches multiple rapid changes into one save", async () => {
    vi.mocked(api.saveCanvasPatch).mockResolvedValue(undefined);

    const store = useCanvasStore.getState();
    store.addNode("process", { x: 100, y: 200 });
    vi.advanceTimersByTime(100);
    store.addNode("decision", { x: 300, y: 400 });
    vi.advanceTimersByTime(100);
    store.addNode("process", { x: 500, y: 600 });

    // 300ms after last change
    vi.advanceTimersByTime(300);
    await vi.runAllTimersAsync();

    // Should only call once with accumulated changes
    expect(api.saveCanvasPatch).toHaveBeenCalledTimes(1);
  });

  it("keeps isDirty true if save fails", async () => {
    vi.mocked(api.saveCanvasPatch).mockRejectedValue(new Error("Network error"));

    const store = useCanvasStore.getState();
    store.addNode("process", { x: 100, y: 200 });

    vi.advanceTimersByTime(300);
    await vi.runAllTimersAsync();

    expect(useCanvasStore.getState().isDirty).toBe(true);
    expect(useCanvasStore.getState().lastSavedAt).toBeNull();
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `cd frontend && bun test tests/stores/canvas-store-autosave.test.ts`
Expected: Fails — auto-save logic not implemented.

- [ ] **Step 3: Add auto-save logic to canvas store**

Update `frontend/src/stores/canvas-store.ts` to add auto-save integration. Add the following to the existing store:

```typescript
// Add to frontend/src/stores/canvas-store.ts
import { saveCanvasPatch } from "@/lib/api/diagrams";
import type { CanvasPatchPayload } from "@/types/diagram";

// Add to CanvasStore interface:
//   diagramId: string | null
//   isDirty: boolean
//   lastSavedAt: Date | null
//   pendingChanges: CanvasPatchPayload
//   _autoSaveTimer: ReturnType<typeof setTimeout> | null
//   _scheduleAutoSave: () => void
//   _flushAutoSave: () => Promise<void>

const AUTOSAVE_DEBOUNCE_MS = 300;

// Inside the create() call, add these state fields and methods:

/*
  diagramId: null,
  isDirty: false,
  lastSavedAt: null,
  pendingChanges: {
    nodes: { added: [], updated: [], removed: [] },
    edges: { added: [], updated: [], removed: [] },
  },
  _autoSaveTimer: null,

  _scheduleAutoSave: () => {
    const state = get();
    if (state._autoSaveTimer) {
      clearTimeout(state._autoSaveTimer);
    }
    const timer = setTimeout(() => {
      get()._flushAutoSave();
    }, AUTOSAVE_DEBOUNCE_MS);
    set({ _autoSaveTimer: timer, isDirty: true });
  },

  _flushAutoSave: async () => {
    const state = get();
    if (!state.diagramId) return;

    const payload = { ...state.pendingChanges };

    // Reset pending changes before the API call
    set({
      pendingChanges: {
        nodes: { added: [], updated: [], removed: [] },
        edges: { added: [], updated: [], removed: [] },
      },
      _autoSaveTimer: null,
    });

    try {
      await saveCanvasPatch(state.diagramId, payload);
      set({ isDirty: false, lastSavedAt: new Date() });
    } catch (error) {
      // Restore pending changes on failure
      console.error("Auto-save failed:", error);
      const current = get();
      set({
        isDirty: true,
        pendingChanges: {
          nodes: {
            added: [...payload.nodes.added, ...current.pendingChanges.nodes.added],
            updated: [...payload.nodes.updated, ...current.pendingChanges.nodes.updated],
            removed: [...payload.nodes.removed, ...current.pendingChanges.nodes.removed],
          },
          edges: {
            added: [...payload.edges.added, ...current.pendingChanges.edges.added],
            updated: [...payload.edges.updated, ...current.pendingChanges.edges.updated],
            removed: [...payload.edges.removed, ...current.pendingChanges.edges.removed],
          },
        },
      });
    }
  },
*/

// Modify addNode to track pending changes and trigger auto-save:
/*
  addNode: (type, position) => {
    const id = crypto.randomUUID();
    const newNode = { id, type, position, data: { label: type }, ...defaults };
    set((state) => ({
      nodes: [...state.nodes, newNode],
      pendingChanges: {
        ...state.pendingChanges,
        nodes: {
          ...state.pendingChanges.nodes,
          added: [...state.pendingChanges.nodes.added, {
            id, type, position_x: position.x, position_y: position.y,
            width: 150, height: 40, data: { label: type }, style: {},
          }],
        },
      },
    }));
    get()._scheduleAutoSave();
  },
*/

// Similarly update updateNodeData, deleteSelected, onNodesChange, onEdgesChange, onConnect
// to accumulate changes in pendingChanges and call _scheduleAutoSave()
```

- [ ] **Step 4: Write failing test for auto-save indicator**

```typescript
// frontend/tests/components/dashboard/auto-save-indicator.test.tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { AutoSaveIndicator } from "@/components/dashboard/auto-save-indicator";
import { useCanvasStore } from "@/stores/canvas-store";

vi.mock("@/stores/canvas-store");

describe("AutoSaveIndicator", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows saving state when dirty", () => {
    vi.mocked(useCanvasStore).mockReturnValue({
      isDirty: true,
      lastSavedAt: null,
    } as never);

    render(<AutoSaveIndicator />);
    expect(screen.getByText(/saving/i)).toBeInTheDocument();
  });

  it('shows "Auto-saved Xs ago" after save', () => {
    const twoSecondsAgo = new Date(Date.now() - 2000);
    vi.mocked(useCanvasStore).mockReturnValue({
      isDirty: false,
      lastSavedAt: twoSecondsAgo,
    } as never);

    render(<AutoSaveIndicator />);
    expect(screen.getByText(/auto-saved/i)).toBeInTheDocument();
  });

  it("shows nothing when no save has occurred and not dirty", () => {
    vi.mocked(useCanvasStore).mockReturnValue({
      isDirty: false,
      lastSavedAt: null,
    } as never);

    render(<AutoSaveIndicator />);
    expect(screen.queryByText(/saving/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/auto-saved/i)).not.toBeInTheDocument();
  });
});
```

- [ ] **Step 5: Create auto-save indicator component**

```typescript
// frontend/src/components/dashboard/auto-save-indicator.tsx
"use client";

import { useEffect, useState } from "react";
import { useCanvasStore } from "@/stores/canvas-store";
import { Cloud, CloudOff, Loader2 } from "lucide-react";

function formatTimeAgo(date: Date): string {
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (seconds < 5) return "just now";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  return `${Math.floor(minutes / 60)}h ago`;
}

export function AutoSaveIndicator() {
  const isDirty = useCanvasStore((s) => s.isDirty);
  const lastSavedAt = useCanvasStore((s) => s.lastSavedAt);
  const [, setTick] = useState(0);

  // Re-render periodically to update "Xs ago" display
  useEffect(() => {
    if (!lastSavedAt) return;
    const interval = setInterval(() => setTick((t) => t + 1), 5000);
    return () => clearInterval(interval);
  }, [lastSavedAt]);

  if (isDirty) {
    return (
      <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        <span>Saving...</span>
      </div>
    );
  }

  if (lastSavedAt) {
    return (
      <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
        <Cloud className="h-3.5 w-3.5" />
        <span>Auto-saved {formatTimeAgo(lastSavedAt)}</span>
      </div>
    );
  }

  return null;
}
```

- [ ] **Step 6: Run all auto-save tests — expect PASS**

Run: `cd frontend && bun test tests/stores/canvas-store-autosave.test.ts tests/components/dashboard/auto-save-indicator.test.tsx`
Expected: All tests pass.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/stores/canvas-store.ts frontend/src/components/dashboard/auto-save-indicator.tsx frontend/tests/stores/canvas-store-autosave.test.ts frontend/tests/components/dashboard/auto-save-indicator.test.tsx
git commit -m "feat: add auto-save with 300ms debounce and status indicator"
```

---

### Task 9: Dashboard Page

**Files:**
- Create: `frontend/src/components/dashboard/diagram-card.tsx`
- Create: `frontend/src/components/dashboard/diagram-grid.tsx`
- Create: `frontend/src/components/dashboard/create-diagram-dialog.tsx`
- Update: `frontend/src/app/(dashboard)/dashboard/page.tsx`
- Create: `frontend/tests/components/dashboard/diagram-card.test.tsx`

- [ ] **Step 1: Write failing tests for diagram card**

```typescript
// frontend/tests/components/dashboard/diagram-card.test.tsx
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DiagramCard } from "@/components/dashboard/diagram-card";

const mockDiagram = {
  id: "uuid-1",
  user_id: "user-uuid",
  title: "Test Diagram",
  description: "A test diagram",
  diagram_type: "flowchart" as const,
  thumbnail_url: null,
  is_template: false,
  template_id: null,
  created_at: "2026-03-20T00:00:00Z",
  updated_at: "2026-03-20T10:30:00Z",
};

describe("DiagramCard", () => {
  it("renders diagram title", () => {
    render(<DiagramCard diagram={mockDiagram} />);
    expect(screen.getByText("Test Diagram")).toBeInTheDocument();
  });

  it("renders diagram type badge", () => {
    render(<DiagramCard diagram={mockDiagram} />);
    expect(screen.getByText("flowchart")).toBeInTheDocument();
  });

  it("renders placeholder when no thumbnail", () => {
    render(<DiagramCard diagram={mockDiagram} />);
    // Should show a placeholder SVG or icon
    expect(screen.getByTestId("diagram-thumbnail-placeholder")).toBeInTheDocument();
  });

  it("calls onOpen when clicked", () => {
    const onOpen = vi.fn();
    render(<DiagramCard diagram={mockDiagram} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole("article"));
    expect(onOpen).toHaveBeenCalledWith("uuid-1");
  });

  it("calls onDelete from dropdown menu", () => {
    const onDelete = vi.fn();
    render(<DiagramCard diagram={mockDiagram} onDelete={onDelete} />);
    // Open dropdown and click delete
    fireEvent.click(screen.getByTestId("diagram-menu-trigger"));
    fireEvent.click(screen.getByText("Delete"));
    expect(onDelete).toHaveBeenCalledWith("uuid-1");
  });

  it("calls onDuplicate from dropdown menu", () => {
    const onDuplicate = vi.fn();
    render(<DiagramCard diagram={mockDiagram} onDuplicate={onDuplicate} />);
    fireEvent.click(screen.getByTestId("diagram-menu-trigger"));
    fireEvent.click(screen.getByText("Duplicate"));
    expect(onDuplicate).toHaveBeenCalledWith("uuid-1");
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `cd frontend && bun test tests/components/dashboard/diagram-card.test.tsx`
Expected: Component not found.

- [ ] **Step 3: Create diagram card component**

```typescript
// frontend/src/components/dashboard/diagram-card.tsx
"use client";

import { MoreHorizontal, Copy, Trash2, FileEdit } from "lucide-react";

import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { Diagram } from "@/types/diagram";

interface DiagramCardProps {
  readonly diagram: Diagram;
  readonly onOpen?: (id: string) => void;
  readonly onDelete?: (id: string) => void;
  readonly onDuplicate?: (id: string) => void;
}

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function DiagramCard({
  diagram,
  onOpen,
  onDelete,
  onDuplicate,
}: DiagramCardProps) {
  return (
    <Card
      role="article"
      className="group cursor-pointer transition-shadow hover:shadow-md"
      onClick={() => onOpen?.(diagram.id)}
    >
      <CardHeader className="relative p-0">
        <div className="relative aspect-video overflow-hidden rounded-t-lg bg-muted">
          {diagram.thumbnail_url ? (
            <img
              src={diagram.thumbnail_url}
              alt={diagram.title}
              className="h-full w-full object-cover"
            />
          ) : (
            <div
              data-testid="diagram-thumbnail-placeholder"
              className="flex h-full w-full items-center justify-center text-muted-foreground"
            >
              <FileEdit className="h-12 w-12 opacity-20" />
            </div>
          )}
        </div>
        <div className="absolute right-2 top-2 opacity-0 transition-opacity group-hover:opacity-100">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="secondary"
                size="icon"
                className="h-8 w-8"
                data-testid="diagram-menu-trigger"
                onClick={(e) => e.stopPropagation()}
              >
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem
                onClick={(e) => {
                  e.stopPropagation();
                  onDuplicate?.(diagram.id);
                }}
              >
                <Copy className="mr-2 h-4 w-4" />
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuItem
                className="text-destructive"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete?.(diagram.id);
                }}
              >
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>
      <CardContent className="p-3">
        <h3 className="truncate font-medium">{diagram.title}</h3>
      </CardContent>
      <CardFooter className="flex items-center justify-between px-3 pb-3 pt-0">
        <Badge variant="secondary" className="text-xs">
          {diagram.diagram_type}
        </Badge>
        <span className="text-xs text-muted-foreground">
          {formatDate(diagram.updated_at)}
        </span>
      </CardFooter>
    </Card>
  );
}
```

- [ ] **Step 4: Create diagram grid component**

```typescript
// frontend/src/components/dashboard/diagram-grid.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";

import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { DiagramCard } from "./diagram-card";
import {
  useDiagrams,
  useDeleteDiagram,
  useDuplicateDiagram,
} from "@/hooks/use-diagrams";

const DIAGRAM_TYPES = [
  { value: "all", label: "All Types" },
  { value: "flowchart", label: "Flowchart" },
  { value: "erd", label: "ERD" },
  { value: "uml", label: "UML" },
  { value: "network", label: "Network" },
  { value: "generic", label: "Generic" },
] as const;

const SORT_OPTIONS = [
  { value: "updated_at", label: "Last Modified" },
  { value: "created_at", label: "Date Created" },
  { value: "title", label: "Name" },
] as const;

export function DiagramGrid() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [sort, setSort] = useState("updated_at");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useDiagrams({
    search: search || undefined,
    type: typeFilter === "all" ? undefined : typeFilter,
    sort,
    page,
  });

  const deleteMutation = useDeleteDiagram();
  const duplicateMutation = useDuplicateDiagram();

  const handleOpen = (id: string) => {
    router.push(`/editor/${id}`);
  };

  const handleDelete = (id: string) => {
    deleteMutation.mutate(id);
  };

  const handleDuplicate = (id: string) => {
    duplicateMutation.mutate(id);
  };

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search diagrams..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="pl-10"
          />
        </div>
        <Select
          value={typeFilter}
          onValueChange={(v) => {
            setTypeFilter(v);
            setPage(1);
          }}
        >
          <SelectTrigger className="w-[150px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {DIAGRAM_TYPES.map((t) => (
              <SelectItem key={t.value} value={t.value}>
                {t.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={sort} onValueChange={setSort}>
          <SelectTrigger className="w-[160px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {SORT_OPTIONS.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div
              key={i}
              className="aspect-[4/3] animate-pulse rounded-lg bg-muted"
            />
          ))}
        </div>
      ) : data?.items.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center text-muted-foreground">
          <p className="text-lg font-medium">No diagrams yet</p>
          <p className="text-sm">
            Create your first diagram to get started.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {data?.items.map((diagram) => (
            <DiagramCard
              key={diagram.id}
              diagram={diagram}
              onOpen={handleOpen}
              onDelete={handleDelete}
              onDuplicate={handleDuplicate}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {data && data.pages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            className="rounded px-3 py-1 text-sm hover:bg-muted disabled:opacity-50"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
          >
            Previous
          </button>
          <span className="text-sm text-muted-foreground">
            Page {data.page} of {data.pages}
          </span>
          <button
            className="rounded px-3 py-1 text-sm hover:bg-muted disabled:opacity-50"
            disabled={page >= data.pages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 5: Create "Create Diagram" dialog**

```typescript
// frontend/src/components/dashboard/create-diagram-dialog.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCreateDiagram } from "@/hooks/use-diagrams";
import type { DiagramType } from "@/types/diagram";

const DIAGRAM_TYPES: { value: DiagramType; label: string }[] = [
  { value: "flowchart", label: "Flowchart" },
  { value: "erd", label: "ER Diagram" },
  { value: "uml", label: "UML Diagram" },
  { value: "network", label: "Network Diagram" },
  { value: "generic", label: "Generic" },
];

export function CreateDiagramDialog() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [type, setType] = useState<DiagramType>("generic");
  const createMutation = useCreateDiagram();

  const handleCreate = () => {
    createMutation.mutate(
      { title: title || "Untitled Diagram", diagram_type: type },
      {
        onSuccess: (diagram) => {
          setOpen(false);
          setTitle("");
          setType("generic");
          router.push(`/editor/${diagram.id}`);
        },
      },
    );
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="mr-2 h-4 w-4" />
          New Diagram
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create New Diagram</DialogTitle>
          <DialogDescription>
            Choose a name and type for your new diagram.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-4">
          <div className="space-y-2">
            <Label htmlFor="title">Title</Label>
            <Input
              id="title"
              placeholder="Untitled Diagram"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label>Diagram Type</Label>
            <Select
              value={type}
              onValueChange={(v) => setType(v as DiagramType)}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {DIAGRAM_TYPES.map((t) => (
                  <SelectItem key={t.value} value={t.value}>
                    {t.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button
            onClick={handleCreate}
            disabled={createMutation.isPending}
          >
            {createMutation.isPending ? "Creating..." : "Create"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 6: Update dashboard page**

```typescript
// frontend/src/app/(dashboard)/dashboard/page.tsx
import { DiagramGrid } from "@/components/dashboard/diagram-grid";
import { CreateDiagramDialog } from "@/components/dashboard/create-diagram-dialog";

export default function DashboardPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">My Diagrams</h1>
          <p className="text-muted-foreground">
            Create and manage your diagrams
          </p>
        </div>
        <CreateDiagramDialog />
      </div>
      <DiagramGrid />
    </div>
  );
}
```

- [ ] **Step 7: Run tests — expect PASS**

Run: `cd frontend && bun test tests/components/dashboard/diagram-card.test.tsx`
Expected: All tests pass.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/dashboard/ frontend/src/app/\(dashboard\)/dashboard/page.tsx frontend/tests/components/dashboard/
git commit -m "feat: add dashboard page with diagram cards, search, filter, and create dialog"
```

---

### Task 10: End-to-End Test

**Files:**
- Create: `frontend/tests/e2e/diagram-crud-autosave.spec.ts`

- [ ] **Step 1: Write E2E test**

```typescript
// frontend/tests/e2e/diagram-crud-autosave.spec.ts
import { test, expect } from "@playwright/test";

test.describe("Diagram CRUD & Auto-save", () => {
  test.beforeEach(async ({ page }) => {
    // Login with test credentials
    await page.goto("/login");
    await page.fill('input[name="email"]', "test@example.com");
    await page.fill('input[name="password"]', "testpassword");
    await page.click('button[type="submit"]');
    await page.waitForURL("/dashboard");
  });

  test("create diagram, add nodes, auto-save fires, reload shows saved state", async ({
    page,
  }) => {
    // Step 1: Create a new diagram from dashboard
    await page.click("text=New Diagram");
    await page.fill('input[id="title"]', "E2E Test Diagram");
    await page.getByRole("combobox").click();
    await page.click("text=Flowchart");
    await page.click("text=Create");

    // Should navigate to editor
    await page.waitForURL(/\/editor\/.+/);
    const editorUrl = page.url();

    // Step 2: Add a node by dragging from shape library or using toolbar
    // (Implementation depends on Phase 2 canvas engine setup)
    // Using keyboard shortcut or toolbar button to add a node
    await page.click('[data-testid="add-process-node"]');

    // Step 3: Wait for auto-save indicator
    await expect(page.getByText(/saving/i)).toBeVisible({ timeout: 1000 });
    await expect(page.getByText(/auto-saved/i)).toBeVisible({ timeout: 5000 });

    // Step 4: Verify the node exists on canvas
    const nodeCount = await page.locator(".react-flow__node").count();
    expect(nodeCount).toBeGreaterThanOrEqual(1);

    // Step 5: Reload the page
    await page.reload();
    await page.waitForLoadState("networkidle");

    // Step 6: Verify saved state is restored
    const restoredNodeCount = await page.locator(".react-flow__node").count();
    expect(restoredNodeCount).toBeGreaterThanOrEqual(1);

    // Step 7: Go back to dashboard and verify diagram appears
    await page.goto("/dashboard");
    await expect(page.getByText("E2E Test Diagram")).toBeVisible();
  });

  test("delete diagram from dashboard", async ({ page }) => {
    // Create a diagram first
    await page.click("text=New Diagram");
    await page.fill('input[id="title"]', "To Delete");
    await page.click("text=Create");
    await page.waitForURL(/\/editor\/.+/);

    // Go back to dashboard
    await page.goto("/dashboard");
    await expect(page.getByText("To Delete")).toBeVisible();

    // Open context menu and delete
    const card = page.locator("article", { hasText: "To Delete" });
    await card.hover();
    await card.locator('[data-testid="diagram-menu-trigger"]').click();
    await page.click("text=Delete");

    // Verify it's gone
    await expect(page.getByText("To Delete")).not.toBeVisible();
  });

  test("duplicate diagram from dashboard", async ({ page }) => {
    // Create a diagram first
    await page.click("text=New Diagram");
    await page.fill('input[id="title"]', "Original Diagram");
    await page.click("text=Create");
    await page.waitForURL(/\/editor\/.+/);

    // Go back to dashboard
    await page.goto("/dashboard");
    await expect(page.getByText("Original Diagram")).toBeVisible();

    // Duplicate
    const card = page.locator("article", { hasText: "Original Diagram" });
    await card.hover();
    await card.locator('[data-testid="diagram-menu-trigger"]').click();
    await page.click("text=Duplicate");

    // Verify copy exists
    await expect(page.getByText("Original Diagram (Copy)")).toBeVisible();
  });

  test("search and filter diagrams", async ({ page }) => {
    // Create multiple diagrams
    for (const name of ["Login Flow", "DB Schema", "API Design"]) {
      await page.click("text=New Diagram");
      await page.fill('input[id="title"]', name);
      await page.click("text=Create");
      await page.waitForURL(/\/editor\/.+/);
      await page.goto("/dashboard");
    }

    // Search
    await page.fill('input[placeholder="Search diagrams..."]', "Login");
    await expect(page.getByText("Login Flow")).toBeVisible();
    await expect(page.getByText("DB Schema")).not.toBeVisible();

    // Clear search
    await page.fill('input[placeholder="Search diagrams..."]', "");
    await expect(page.getByText("DB Schema")).toBeVisible();
  });
});
```

- [ ] **Step 2: Run E2E tests**

Run: `cd frontend && bunx playwright test tests/e2e/diagram-crud-autosave.spec.ts --headed`
Expected: All E2E tests pass. If any fail due to Phase 2 dependencies (canvas interactions), mark those steps as pending and verify the dashboard/CRUD portions pass.

- [ ] **Step 3: Run full backend test suite to verify no regressions**

Run: `docker compose exec backend python -m pytest -v --tb=short`
Expected: All backend tests pass (Phase 1 + Phase 3).

- [ ] **Step 4: Run full frontend test suite**

Run: `cd frontend && bun test`
Expected: All frontend tests pass.

- [ ] **Step 5: Commit**

```bash
git add frontend/tests/e2e/diagram-crud-autosave.spec.ts
git commit -m "test: add E2E tests for diagram CRUD, auto-save, and dashboard"
```

- [ ] **Step 6: Final commit — register all Phase 3 routers and verify**

Verify `backend/app/main.py` includes both routers:

```python
from app.api.diagrams import router as diagrams_router
from app.api.canvas import router as canvas_router

app.include_router(diagrams_router)
app.include_router(canvas_router)
```

Run: `docker compose up -d && curl http://localhost:8000/api/health`
Expected: `{"status":"ok"}`

Run: `curl http://localhost:8000/docs`
Expected: Swagger UI shows all diagram and canvas endpoints.

```bash
git add -A
git commit -m "feat: complete Phase 3 — diagram CRUD, canvas auto-save, dashboard"
```
