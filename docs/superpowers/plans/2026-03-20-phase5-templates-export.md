# Phase 5: Templates & Export/Import Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement template system (preset + user-created), and full export (PNG, SVG, PDF, JSON, Mermaid, PlantUML) and import (JSON, Mermaid, PlantUML, CSV) functionality.

**Architecture:** Templates reuse the diagrams table with is_template flag. Export uses html-to-image (frontend) for images and backend converters for PDF/Mermaid/PlantUML. Import parses uploaded files on backend and converts to node/edge structures.

**Tech Stack:** FastAPI, html-to-image, weasyprint, Next.js 16, shadcn/ui, Zod

**Spec:** `docs/superpowers/specs/2026-03-20-diagram-tool-design.md`
**Depends on:** Phase 1-4

---

## File Structure

```text
diagram/
├── backend/
│   ├── app/
│   │   ├── schemas/
│   │   │   ├── template.py                    # Template Pydantic schemas
│   │   │   ├── export_import.py               # Export/Import request/response schemas
│   │   ├── repositories/
│   │   │   └── template.py                    # Template data access
│   │   ├── services/
│   │   │   ├── template.py                    # Template business logic
│   │   │   ├── export_service.py              # Export (JSON, Mermaid, PlantUML)
│   │   │   ├── import_service.py              # Import (JSON, Mermaid, PlantUML, CSV)
│   │   │   └── pdf_export.py                  # PDF export via weasyprint
│   │   ├── api/
│   │   │   ├── templates.py                   # Template API endpoints
│   │   │   ├── export_import.py               # Export/Import API endpoints
│   │   ├── seed/
│   │   │   ├── __init__.py
│   │   │   ├── templates.py                   # System template seed data
│   │   │   └── shape_libraries.py             # Shape library seed data
│   │   └── parsers/
│   │       ├── __init__.py
│   │       ├── mermaid_parser.py              # Mermaid syntax parser
│   │       ├── mermaid_generator.py           # Mermaid syntax generator
│   │       ├── plantuml_parser.py             # PlantUML syntax parser
│   │       ├── plantuml_generator.py          # PlantUML syntax generator
│   │       └── csv_parser.py                  # CSV to ER diagram parser
│   └── tests/
│       ├── test_template_repo.py
│       ├── test_template_service.py
│       ├── test_template_api.py
│       ├── test_export_service.py
│       ├── test_import_service.py
│       ├── test_pdf_export.py
│       ├── test_export_import_api.py
│       ├── test_mermaid_parser.py
│       ├── test_mermaid_generator.py
│       ├── test_plantuml_parser.py
│       ├── test_plantuml_generator.py
│       ├── test_csv_parser.py
│       └── test_seed_data.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── templates/
│   │   │   │   ├── template-gallery.tsx       # Template gallery grid
│   │   │   │   ├── template-card.tsx          # Individual template card
│   │   │   │   └── use-template-modal.tsx     # "Use Template" confirmation modal
│   │   │   └── export-import/
│   │   │       ├── export-dialog.tsx          # Export format selection dialog
│   │   │       ├── import-dialog.tsx          # Import file upload dialog
│   │   │       └── image-exporter.ts          # html-to-image PNG/SVG/JPEG export
│   │   ├── lib/
│   │   │   ├── api/
│   │   │   │   ├── templates.ts               # Template API client functions
│   │   │   │   └── export-import.ts           # Export/Import API client functions
│   │   └── types/
│   │       ├── template.ts                    # Template Zod schemas & types
│   │       └── export-import.ts               # Export/Import Zod schemas & types
│   └── tests/
│       ├── components/
│       │   ├── template-gallery.test.tsx
│       │   ├── export-dialog.test.tsx
│       │   └── import-dialog.test.tsx
│       └── lib/
│           ├── templates.test.ts
│           └── export-import.test.ts
```

---

### Task 1: Template Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/template.py`

- [ ] **Step 1: Write tests for template schemas**

Create `backend/tests/test_template_schemas.py`:

```python
import pytest
from uuid import uuid4
from app.schemas.template import (
    TemplateCreate,
    TemplateResponse,
    TemplateListResponse,
    TemplateUseRequest,
)


class TestTemplateCreate:
    def test_valid_template_from_diagram(self):
        schema = TemplateCreate(
            diagram_id=uuid4(),
            title="My Flowchart Template",
            description="A reusable flowchart template",
            diagram_type="flowchart",
        )
        assert schema.title == "My Flowchart Template"
        assert schema.diagram_type == "flowchart"

    def test_title_required(self):
        with pytest.raises(Exception):
            TemplateCreate(diagram_id=uuid4(), title="", diagram_type="flowchart")

    def test_title_max_length(self):
        with pytest.raises(Exception):
            TemplateCreate(
                diagram_id=uuid4(), title="x" * 256, diagram_type="flowchart"
            )

    def test_valid_diagram_types(self):
        for dtype in ["flowchart", "erd", "uml", "network", "generic"]:
            schema = TemplateCreate(
                diagram_id=uuid4(), title="Test", diagram_type=dtype
            )
            assert schema.diagram_type == dtype

    def test_invalid_diagram_type(self):
        with pytest.raises(Exception):
            TemplateCreate(
                diagram_id=uuid4(), title="Test", diagram_type="invalid"
            )


class TestTemplateUseRequest:
    def test_valid_use_request(self):
        schema = TemplateUseRequest(title="New Diagram from Template")
        assert schema.title == "New Diagram from Template"

    def test_optional_description(self):
        schema = TemplateUseRequest(title="Test")
        assert schema.description is None


class TestTemplateResponse:
    def test_response_includes_node_edge_counts(self):
        resp = TemplateResponse(
            id=uuid4(),
            title="Test",
            description="desc",
            diagram_type="flowchart",
            is_system=True,
            node_count=5,
            edge_count=3,
            thumbnail_url=None,
            created_at="2026-03-20T00:00:00Z",
        )
        assert resp.node_count == 5
        assert resp.is_system is True
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_template_schemas.py -v
```

- [ ] **Step 3: Create template schemas**

Create `backend/app/schemas/template.py`:

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


VALID_DIAGRAM_TYPES = {"flowchart", "erd", "uml", "network", "generic"}


class TemplateCreate(BaseModel):
    diagram_id: UUID
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    diagram_type: str

    @field_validator("diagram_type")
    @classmethod
    def validate_diagram_type(cls, v: str) -> str:
        if v not in VALID_DIAGRAM_TYPES:
            raise ValueError(f"diagram_type must be one of {VALID_DIAGRAM_TYPES}")
        return v


class TemplateUseRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None


class TemplateResponse(BaseModel):
    id: UUID
    title: str
    description: str | None
    diagram_type: str
    is_system: bool
    node_count: int
    edge_count: int
    thumbnail_url: str | None
    created_at: datetime | str

    model_config = {"from_attributes": True}


class TemplateListResponse(BaseModel):
    system_templates: list[TemplateResponse]
    user_templates: list[TemplateResponse]
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_template_schemas.py -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/template.py backend/tests/test_template_schemas.py
git commit -m "feat: add template Pydantic schemas with validation"
```

---

### Task 2: Template Repository & Service

**Files:**
- Create: `backend/app/repositories/template.py`
- Create: `backend/app/services/template.py`

- [ ] **Step 1: Write repository tests**

Create `backend/tests/test_template_repo.py`:

```python
import pytest
from uuid import uuid4
from app.repositories.template import TemplateRepository


@pytest.fixture
def template_repo(db_session):
    return TemplateRepository(db_session)


class TestTemplateRepository:
    async def test_list_system_templates(self, template_repo, seed_system_templates):
        templates = await template_repo.list_system_templates()
        assert len(templates) > 0
        assert all(t.is_template for t in templates)
        assert all(t.user_id is None for t in templates)

    async def test_list_user_templates(self, template_repo, test_user):
        templates = await template_repo.list_user_templates(test_user.id)
        assert isinstance(templates, list)

    async def test_save_as_template(self, template_repo, test_diagram):
        template = await template_repo.save_as_template(
            source_diagram_id=test_diagram.id,
            user_id=test_diagram.user_id,
            title="My Template",
            description="Test template",
            diagram_type=test_diagram.diagram_type,
        )
        assert template.is_template is True
        assert template.title == "My Template"

    async def test_create_from_template(self, template_repo, test_template, test_user):
        diagram = await template_repo.create_from_template(
            template_id=test_template.id,
            user_id=test_user.id,
            title="New from Template",
        )
        assert diagram.is_template is False
        assert diagram.template_id == test_template.id
        assert diagram.title == "New from Template"

    async def test_delete_user_template(self, template_repo, test_user_template):
        result = await template_repo.delete(test_user_template.id, test_user_template.user_id)
        assert result is True

    async def test_delete_system_template_fails_for_user(self, template_repo, test_system_template, test_user):
        with pytest.raises(Exception):
            await template_repo.delete(test_system_template.id, test_user.id)

    async def test_get_by_id(self, template_repo, test_template):
        template = await template_repo.get_by_id(test_template.id)
        assert template is not None
        assert template.id == test_template.id

    async def test_get_by_id_not_found(self, template_repo):
        template = await template_repo.get_by_id(uuid4())
        assert template is None
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_template_repo.py -v
```

- [ ] **Step 3: Create template repository**

Create `backend/app/repositories/template.py`:

```python
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.diagram import Diagram, DiagramNode, DiagramEdge


class TemplateRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_system_templates(self) -> list[Diagram]:
        stmt = (
            select(Diagram)
            .where(
                and_(
                    Diagram.is_template == True,
                    Diagram.user_id == None,
                    Diagram.is_deleted == False,
                )
            )
            .order_by(Diagram.diagram_type, Diagram.title)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_user_templates(self, user_id: UUID) -> list[Diagram]:
        stmt = (
            select(Diagram)
            .where(
                and_(
                    Diagram.is_template == True,
                    Diagram.user_id == user_id,
                    Diagram.is_deleted == False,
                )
            )
            .order_by(Diagram.updated_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, template_id: UUID) -> Diagram | None:
        stmt = (
            select(Diagram)
            .options(selectinload(Diagram.nodes), selectinload(Diagram.edges))
            .where(
                and_(
                    Diagram.id == template_id,
                    Diagram.is_template == True,
                    Diagram.is_deleted == False,
                )
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def save_as_template(
        self,
        source_diagram_id: UUID,
        user_id: UUID,
        title: str,
        description: str | None,
        diagram_type: str,
    ) -> Diagram:
        # Load source diagram with nodes and edges
        source_stmt = (
            select(Diagram)
            .options(selectinload(Diagram.nodes), selectinload(Diagram.edges))
            .where(and_(Diagram.id == source_diagram_id, Diagram.is_deleted == False))
        )
        result = await self._session.execute(source_stmt)
        source = result.scalar_one()

        # Create template diagram
        template = Diagram(
            title=title,
            description=description,
            diagram_type=diagram_type,
            user_id=user_id,
            is_template=True,
            thumbnail_url=source.thumbnail_url,
        )
        self._session.add(template)
        await self._session.flush()

        # Copy nodes with new IDs, maintain ID mapping for edges
        node_id_map: dict[UUID, UUID] = {}
        for node in source.nodes:
            new_node = DiagramNode(
                diagram_id=template.id,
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

        # Copy edges with remapped node IDs
        for edge in source.edges:
            new_edge = DiagramEdge(
                diagram_id=template.id,
                source_node_id=node_id_map.get(edge.source_node_id),
                target_node_id=node_id_map.get(edge.target_node_id),
                source_handle=edge.source_handle,
                target_handle=edge.target_handle,
                type=edge.type,
                data=edge.data,
                style=edge.style,
                animated=edge.animated,
            )
            self._session.add(new_edge)

        await self._session.commit()
        await self._session.refresh(template)
        return template

    async def create_from_template(
        self,
        template_id: UUID,
        user_id: UUID,
        title: str,
        description: str | None = None,
    ) -> Diagram:
        template = await self.get_by_id(template_id)
        if template is None:
            raise ValueError(f"Template {template_id} not found")

        # Create new diagram from template
        diagram = Diagram(
            title=title,
            description=description or template.description,
            diagram_type=template.diagram_type,
            user_id=user_id,
            is_template=False,
            template_id=template_id,
        )
        self._session.add(diagram)
        await self._session.flush()

        # Copy nodes
        node_id_map: dict[UUID, UUID] = {}
        for node in template.nodes:
            new_node = DiagramNode(
                diagram_id=diagram.id,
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

        # Copy edges
        for edge in template.edges:
            new_edge = DiagramEdge(
                diagram_id=diagram.id,
                source_node_id=node_id_map.get(edge.source_node_id),
                target_node_id=node_id_map.get(edge.target_node_id),
                source_handle=edge.source_handle,
                target_handle=edge.target_handle,
                type=edge.type,
                data=edge.data,
                style=edge.style,
                animated=edge.animated,
            )
            self._session.add(new_edge)

        await self._session.commit()
        await self._session.refresh(diagram)
        return diagram

    async def delete(self, template_id: UUID, user_id: UUID) -> bool:
        template = await self.get_by_id(template_id)
        if template is None:
            raise ValueError(f"Template {template_id} not found")
        if template.user_id is None:
            raise PermissionError("Cannot delete system templates")
        if template.user_id != user_id:
            raise PermissionError("Cannot delete another user's template")

        template.is_deleted = True
        await self._session.commit()
        return True
```

- [ ] **Step 4: Write service tests**

Create `backend/tests/test_template_service.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from app.services.template import TemplateService


@pytest.fixture
def mock_repo():
    return AsyncMock()


@pytest.fixture
def template_service(mock_repo):
    return TemplateService(mock_repo)


class TestTemplateService:
    async def test_list_templates_returns_system_and_user(self, template_service, mock_repo):
        mock_repo.list_system_templates.return_value = [MagicMock(id=uuid4())]
        mock_repo.list_user_templates.return_value = [MagicMock(id=uuid4())]
        result = await template_service.list_templates(user_id=uuid4())
        assert "system_templates" in result
        assert "user_templates" in result

    async def test_save_as_template_validates_ownership(self, template_service, mock_repo):
        user_id = uuid4()
        diagram_id = uuid4()
        mock_repo.save_as_template.return_value = MagicMock(id=uuid4())
        result = await template_service.save_as_template(
            diagram_id=diagram_id,
            user_id=user_id,
            title="Test",
            description=None,
            diagram_type="flowchart",
        )
        mock_repo.save_as_template.assert_called_once()

    async def test_use_template_creates_diagram(self, template_service, mock_repo):
        template_id = uuid4()
        user_id = uuid4()
        mock_repo.create_from_template.return_value = MagicMock(id=uuid4())
        result = await template_service.use_template(
            template_id=template_id,
            user_id=user_id,
            title="New Diagram",
        )
        mock_repo.create_from_template.assert_called_once_with(
            template_id=template_id,
            user_id=user_id,
            title="New Diagram",
            description=None,
        )

    async def test_delete_template(self, template_service, mock_repo):
        template_id = uuid4()
        user_id = uuid4()
        mock_repo.delete.return_value = True
        result = await template_service.delete_template(template_id, user_id)
        assert result is True
```

- [ ] **Step 5: Create template service**

Create `backend/app/services/template.py`:

```python
from uuid import UUID

from app.repositories.template import TemplateRepository


class TemplateService:
    def __init__(self, repository: TemplateRepository) -> None:
        self._repo = repository

    async def list_templates(self, user_id: UUID) -> dict:
        system_templates = await self._repo.list_system_templates()
        user_templates = await self._repo.list_user_templates(user_id)
        return {
            "system_templates": system_templates,
            "user_templates": user_templates,
        }

    async def save_as_template(
        self,
        diagram_id: UUID,
        user_id: UUID,
        title: str,
        description: str | None,
        diagram_type: str,
    ):
        return await self._repo.save_as_template(
            source_diagram_id=diagram_id,
            user_id=user_id,
            title=title,
            description=description,
            diagram_type=diagram_type,
        )

    async def use_template(
        self,
        template_id: UUID,
        user_id: UUID,
        title: str,
        description: str | None = None,
    ):
        return await self._repo.create_from_template(
            template_id=template_id,
            user_id=user_id,
            title=title,
            description=description,
        )

    async def delete_template(self, template_id: UUID, user_id: UUID) -> bool:
        return await self._repo.delete(template_id, user_id)
```

- [ ] **Step 6: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_template_repo.py tests/test_template_service.py -v
```

- [ ] **Step 7: Commit**

```bash
git add backend/app/repositories/template.py backend/app/services/template.py backend/tests/test_template_repo.py backend/tests/test_template_service.py
git commit -m "feat: add template repository and service with copy logic"
```

---

### Task 3: Template API Endpoints

**Files:**
- Create: `backend/app/api/templates.py`
- Update: `backend/app/main.py`

- [ ] **Step 1: Write API tests**

Create `backend/tests/test_template_api.py`:

```python
import pytest
from uuid import uuid4
from httpx import AsyncClient


class TestTemplateAPI:
    async def test_list_templates(self, client: AsyncClient, auth_headers):
        resp = await client.get("/api/templates", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "system_templates" in data
        assert "user_templates" in data

    async def test_list_templates_unauthorized(self, client: AsyncClient):
        resp = await client.get("/api/templates")
        assert resp.status_code == 401

    async def test_save_as_template(self, client: AsyncClient, auth_headers, test_diagram):
        resp = await client.post(
            "/api/templates",
            json={
                "diagram_id": str(test_diagram.id),
                "title": "My Template",
                "description": "A test template",
                "diagram_type": "flowchart",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My Template"
        assert data["is_system"] is False

    async def test_save_template_invalid_diagram(self, client: AsyncClient, auth_headers):
        resp = await client.post(
            "/api/templates",
            json={
                "diagram_id": str(uuid4()),
                "title": "Bad Template",
                "diagram_type": "flowchart",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_use_template(self, client: AsyncClient, auth_headers, test_template):
        resp = await client.post(
            f"/api/templates/{test_template.id}/use",
            json={"title": "New from Template"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "New from Template"

    async def test_use_nonexistent_template(self, client: AsyncClient, auth_headers):
        resp = await client.post(
            f"/api/templates/{uuid4()}/use",
            json={"title": "Bad"},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_delete_user_template(self, client: AsyncClient, auth_headers, test_user_template):
        resp = await client.delete(
            f"/api/templates/{test_user_template.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 204

    async def test_delete_system_template_forbidden(self, client: AsyncClient, auth_headers, test_system_template):
        resp = await client.delete(
            f"/api/templates/{test_system_template.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 403

    async def test_delete_other_users_template_forbidden(self, client: AsyncClient, auth_headers, other_user_template):
        resp = await client.delete(
            f"/api/templates/{other_user_template.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 403
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_template_api.py -v
```

- [ ] **Step 3: Create template API router**

Create `backend/app/api/templates.py`:

```python
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.template import TemplateRepository
from app.schemas.template import (
    TemplateCreate,
    TemplateListResponse,
    TemplateResponse,
    TemplateUseRequest,
)
from app.services.template import TemplateService


router = APIRouter(prefix="/api/templates", tags=["templates"])


def _get_service(session: AsyncSession = Depends(get_db)) -> TemplateService:
    return TemplateService(TemplateRepository(session))


def _to_response(diagram, node_count: int = 0, edge_count: int = 0) -> TemplateResponse:
    return TemplateResponse(
        id=diagram.id,
        title=diagram.title,
        description=diagram.description,
        diagram_type=diagram.diagram_type,
        is_system=diagram.user_id is None,
        node_count=node_count if node_count else len(getattr(diagram, "nodes", [])),
        edge_count=edge_count if edge_count else len(getattr(diagram, "edges", [])),
        thumbnail_url=diagram.thumbnail_url,
        created_at=diagram.created_at,
    )


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    service: TemplateService = Depends(_get_service),
    current_user: User = Depends(get_current_user),
):
    result = await service.list_templates(current_user.id)
    return TemplateListResponse(
        system_templates=[_to_response(t) for t in result["system_templates"]],
        user_templates=[_to_response(t) for t in result["user_templates"]],
    )


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def save_as_template(
    body: TemplateCreate,
    service: TemplateService = Depends(_get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        template = await service.save_as_template(
            diagram_id=body.diagram_id,
            user_id=current_user.id,
            title=body.title,
            description=body.description,
            diagram_type=body.diagram_type,
        )
    except Exception:
        raise HTTPException(status_code=404, detail="Source diagram not found")
    return _to_response(template)


@router.post("/{template_id}/use", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def use_template(
    template_id: UUID,
    body: TemplateUseRequest,
    service: TemplateService = Depends(_get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        diagram = await service.use_template(
            template_id=template_id,
            user_id=current_user.id,
            title=body.title,
            description=body.description,
        )
    except ValueError:
        raise HTTPException(status_code=404, detail="Template not found")
    return _to_response(diagram)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: UUID,
    service: TemplateService = Depends(_get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        await service.delete_template(template_id, current_user.id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Template not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.templates import router as templates_router

app.include_router(templates_router)
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_template_api.py -v
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/templates.py backend/app/main.py backend/tests/test_template_api.py
git commit -m "feat: add template API endpoints (list, save, use, delete)"
```

---

### Task 4: System Template Seed Data

**Files:**
- Create: `backend/app/seed/__init__.py`
- Create: `backend/app/seed/templates.py`

- [ ] **Step 1: Write seed data tests**

Create `backend/tests/test_seed_data.py`:

```python
import pytest
from app.seed.templates import SYSTEM_TEMPLATES, seed_system_templates


class TestSystemTemplates:
    def test_all_diagram_types_have_templates(self):
        types = {t["diagram_type"] for t in SYSTEM_TEMPLATES}
        assert types == {"flowchart", "erd", "uml", "network"}

    def test_each_template_has_required_fields(self):
        for template in SYSTEM_TEMPLATES:
            assert "title" in template
            assert "description" in template
            assert "diagram_type" in template
            assert "nodes" in template
            assert "edges" in template
            assert len(template["title"]) > 0

    def test_each_template_has_nodes(self):
        for template in SYSTEM_TEMPLATES:
            assert len(template["nodes"]) >= 2, f"{template['title']} needs at least 2 nodes"

    def test_node_structure(self):
        for template in SYSTEM_TEMPLATES:
            for node in template["nodes"]:
                assert "type" in node
                assert "position_x" in node
                assert "position_y" in node
                assert "data" in node

    def test_edge_references_valid_nodes(self):
        for template in SYSTEM_TEMPLATES:
            node_indices = set(range(len(template["nodes"])))
            for edge in template["edges"]:
                assert edge["source_index"] in node_indices
                assert edge["target_index"] in node_indices

    async def test_seed_creates_templates(self, db_session):
        count = await seed_system_templates(db_session)
        assert count == len(SYSTEM_TEMPLATES)

    async def test_seed_is_idempotent(self, db_session):
        await seed_system_templates(db_session)
        count = await seed_system_templates(db_session)
        assert count == 0  # No duplicates created
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_seed_data.py -v
```

- [ ] **Step 3: Create system template seed data**

Create `backend/app/seed/__init__.py` (empty).

Create `backend/app/seed/templates.py`:

```python
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram, DiagramNode, DiagramEdge


SYSTEM_TEMPLATES = [
    # ---- Flowchart: Basic Process Flow ----
    {
        "title": "Basic Process Flow",
        "description": "A simple start-to-end process flowchart with decision branching",
        "diagram_type": "flowchart",
        "nodes": [
            {"type": "start_end", "position_x": 250, "position_y": 0, "data": {"label": "Start"}, "style": {"backgroundColor": "#d4edda"}},
            {"type": "process", "position_x": 250, "position_y": 100, "data": {"label": "Process Step"}, "style": {}},
            {"type": "decision", "position_x": 250, "position_y": 220, "data": {"label": "Condition?"}, "style": {}},
            {"type": "process", "position_x": 450, "position_y": 220, "data": {"label": "Yes Path"}, "style": {}},
            {"type": "process", "position_x": 50, "position_y": 220, "data": {"label": "No Path"}, "style": {}},
            {"type": "start_end", "position_x": 250, "position_y": 360, "data": {"label": "End"}, "style": {"backgroundColor": "#f8d7da"}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "step", "data": {}},
            {"source_index": 1, "target_index": 2, "type": "step", "data": {}},
            {"source_index": 2, "target_index": 3, "type": "step", "data": {"label": "Yes"}},
            {"source_index": 2, "target_index": 4, "type": "step", "data": {"label": "No"}},
            {"source_index": 3, "target_index": 5, "type": "step", "data": {}},
            {"source_index": 4, "target_index": 5, "type": "step", "data": {}},
        ],
    },
    # ---- Flowchart: Approval Workflow ----
    {
        "title": "Approval Workflow",
        "description": "Multi-level approval process with rejection loop",
        "diagram_type": "flowchart",
        "nodes": [
            {"type": "start_end", "position_x": 250, "position_y": 0, "data": {"label": "Submit Request"}, "style": {"backgroundColor": "#d4edda"}},
            {"type": "process", "position_x": 250, "position_y": 100, "data": {"label": "Manager Review"}, "style": {}},
            {"type": "decision", "position_x": 250, "position_y": 220, "data": {"label": "Approved?"}, "style": {}},
            {"type": "process", "position_x": 450, "position_y": 220, "data": {"label": "Execute"}, "style": {}},
            {"type": "process", "position_x": 50, "position_y": 220, "data": {"label": "Revise"}, "style": {}},
            {"type": "start_end", "position_x": 450, "position_y": 340, "data": {"label": "Done"}, "style": {"backgroundColor": "#f8d7da"}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "step", "data": {}},
            {"source_index": 1, "target_index": 2, "type": "step", "data": {}},
            {"source_index": 2, "target_index": 3, "type": "step", "data": {"label": "Yes"}},
            {"source_index": 2, "target_index": 4, "type": "step", "data": {"label": "No"}},
            {"source_index": 3, "target_index": 5, "type": "step", "data": {}},
            {"source_index": 4, "target_index": 1, "type": "step", "data": {}},
        ],
    },
    # ---- ERD: User-Post-Comment ----
    {
        "title": "Blog Database Schema",
        "description": "Classic blog ERD with users, posts, and comments",
        "diagram_type": "erd",
        "nodes": [
            {"type": "entity", "position_x": 0, "position_y": 0, "data": {"label": "users", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "email", "type": "VARCHAR", "unique": True}, {"name": "name", "type": "VARCHAR"}, {"name": "created_at", "type": "TIMESTAMP"}]}, "style": {}},
            {"type": "entity", "position_x": 350, "position_y": 0, "data": {"label": "posts", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "user_id", "type": "UUID", "fk": "users.id"}, {"name": "title", "type": "VARCHAR"}, {"name": "body", "type": "TEXT"}, {"name": "published_at", "type": "TIMESTAMP"}]}, "style": {}},
            {"type": "entity", "position_x": 700, "position_y": 0, "data": {"label": "comments", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "post_id", "type": "UUID", "fk": "posts.id"}, {"name": "user_id", "type": "UUID", "fk": "users.id"}, {"name": "body", "type": "TEXT"}, {"name": "created_at", "type": "TIMESTAMP"}]}, "style": {}},
            {"type": "entity", "position_x": 350, "position_y": 300, "data": {"label": "tags", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "name", "type": "VARCHAR", "unique": True}]}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "er_relation", "data": {"label": "1:N", "cardinality": "one-to-many"}},
            {"source_index": 1, "target_index": 2, "type": "er_relation", "data": {"label": "1:N", "cardinality": "one-to-many"}},
            {"source_index": 0, "target_index": 2, "type": "er_relation", "data": {"label": "1:N", "cardinality": "one-to-many"}},
            {"source_index": 1, "target_index": 3, "type": "er_relation", "data": {"label": "M:N", "cardinality": "many-to-many"}},
        ],
    },
    # ---- ERD: E-commerce ----
    {
        "title": "E-commerce Schema",
        "description": "Product catalog and order management ERD",
        "diagram_type": "erd",
        "nodes": [
            {"type": "entity", "position_x": 0, "position_y": 0, "data": {"label": "customers", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "email", "type": "VARCHAR"}, {"name": "name", "type": "VARCHAR"}]}, "style": {}},
            {"type": "entity", "position_x": 350, "position_y": 0, "data": {"label": "orders", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "customer_id", "type": "UUID", "fk": "customers.id"}, {"name": "total", "type": "DECIMAL"}, {"name": "status", "type": "VARCHAR"}]}, "style": {}},
            {"type": "entity", "position_x": 700, "position_y": 0, "data": {"label": "order_items", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "order_id", "type": "UUID", "fk": "orders.id"}, {"name": "product_id", "type": "UUID", "fk": "products.id"}, {"name": "quantity", "type": "INTEGER"}]}, "style": {}},
            {"type": "entity", "position_x": 700, "position_y": 300, "data": {"label": "products", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "name", "type": "VARCHAR"}, {"name": "price", "type": "DECIMAL"}, {"name": "category_id", "type": "UUID"}]}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "er_relation", "data": {"label": "1:N"}},
            {"source_index": 1, "target_index": 2, "type": "er_relation", "data": {"label": "1:N"}},
            {"source_index": 3, "target_index": 2, "type": "er_relation", "data": {"label": "1:N"}},
        ],
    },
    # ---- UML: Class Diagram ----
    {
        "title": "MVC Class Diagram",
        "description": "Model-View-Controller pattern class diagram",
        "diagram_type": "uml",
        "nodes": [
            {"type": "class", "position_x": 250, "position_y": 0, "data": {"label": "Controller", "attributes": ["- service: Service"], "methods": ["+handleRequest(req): Response", "+validate(input): bool"]}, "style": {}},
            {"type": "class", "position_x": 0, "position_y": 200, "data": {"label": "Service", "attributes": ["- repository: Repository"], "methods": ["+execute(cmd): Result", "+findAll(): List"]}, "style": {}},
            {"type": "class", "position_x": 500, "position_y": 200, "data": {"label": "View", "attributes": ["- template: string"], "methods": ["+render(data): HTML"]}, "style": {}},
            {"type": "class", "position_x": 0, "position_y": 400, "data": {"label": "Repository", "attributes": ["- db: Database"], "methods": ["+find(id): Entity", "+save(entity): void"]}, "style": {}},
            {"type": "class", "position_x": 250, "position_y": 400, "data": {"label": "Entity", "attributes": ["- id: UUID", "- createdAt: Date"], "methods": ["+validate(): bool"]}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "uml_association", "data": {"label": "uses", "arrow": "dependency"}},
            {"source_index": 0, "target_index": 2, "type": "uml_association", "data": {"label": "renders", "arrow": "dependency"}},
            {"source_index": 1, "target_index": 3, "type": "uml_association", "data": {"label": "uses", "arrow": "dependency"}},
            {"source_index": 3, "target_index": 4, "type": "uml_association", "data": {"label": "manages", "arrow": "association"}},
        ],
    },
    # ---- UML: Sequence Diagram ----
    {
        "title": "API Request Sequence",
        "description": "HTTP request lifecycle sequence diagram",
        "diagram_type": "uml",
        "nodes": [
            {"type": "actor", "position_x": 0, "position_y": 0, "data": {"label": "Client"}, "style": {}},
            {"type": "lifeline", "position_x": 200, "position_y": 0, "data": {"label": "API Gateway"}, "style": {}},
            {"type": "lifeline", "position_x": 400, "position_y": 0, "data": {"label": "Auth Service"}, "style": {}},
            {"type": "lifeline", "position_x": 600, "position_y": 0, "data": {"label": "Backend"}, "style": {}},
            {"type": "lifeline", "position_x": 800, "position_y": 0, "data": {"label": "Database"}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "uml_association", "data": {"label": "HTTP Request"}},
            {"source_index": 1, "target_index": 2, "type": "uml_association", "data": {"label": "Verify Token"}},
            {"source_index": 1, "target_index": 3, "type": "uml_association", "data": {"label": "Forward Request"}},
            {"source_index": 3, "target_index": 4, "type": "uml_association", "data": {"label": "Query"}},
        ],
    },
    # ---- Network: Basic Web Architecture ----
    {
        "title": "Web Application Architecture",
        "description": "Three-tier web architecture with load balancer",
        "diagram_type": "network",
        "nodes": [
            {"type": "cloud", "position_x": 250, "position_y": 0, "data": {"label": "Internet"}, "style": {}},
            {"type": "firewall", "position_x": 250, "position_y": 120, "data": {"label": "Firewall"}, "style": {}},
            {"type": "router", "position_x": 250, "position_y": 240, "data": {"label": "Load Balancer"}, "style": {}},
            {"type": "server", "position_x": 100, "position_y": 380, "data": {"label": "Web Server 1"}, "style": {}},
            {"type": "server", "position_x": 400, "position_y": 380, "data": {"label": "Web Server 2"}, "style": {}},
            {"type": "server", "position_x": 250, "position_y": 520, "data": {"label": "App Server"}, "style": {}},
            {"type": "database", "position_x": 100, "position_y": 660, "data": {"label": "Primary DB"}, "style": {}},
            {"type": "database", "position_x": 400, "position_y": 660, "data": {"label": "Replica DB"}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "straight", "data": {}},
            {"source_index": 1, "target_index": 2, "type": "straight", "data": {}},
            {"source_index": 2, "target_index": 3, "type": "straight", "data": {}},
            {"source_index": 2, "target_index": 4, "type": "straight", "data": {}},
            {"source_index": 3, "target_index": 5, "type": "straight", "data": {}},
            {"source_index": 4, "target_index": 5, "type": "straight", "data": {}},
            {"source_index": 5, "target_index": 6, "type": "straight", "data": {}},
            {"source_index": 6, "target_index": 7, "type": "straight", "data": {"label": "Replication"}},
        ],
    },
    # ---- Network: Microservices ----
    {
        "title": "Microservices Architecture",
        "description": "Event-driven microservices with message queue",
        "diagram_type": "network",
        "nodes": [
            {"type": "cloud", "position_x": 250, "position_y": 0, "data": {"label": "API Gateway"}, "style": {}},
            {"type": "server", "position_x": 0, "position_y": 150, "data": {"label": "User Service"}, "style": {}},
            {"type": "server", "position_x": 250, "position_y": 150, "data": {"label": "Order Service"}, "style": {}},
            {"type": "server", "position_x": 500, "position_y": 150, "data": {"label": "Payment Service"}, "style": {}},
            {"type": "router", "position_x": 250, "position_y": 300, "data": {"label": "Message Queue"}, "style": {}},
            {"type": "database", "position_x": 0, "position_y": 450, "data": {"label": "User DB"}, "style": {}},
            {"type": "database", "position_x": 250, "position_y": 450, "data": {"label": "Order DB"}, "style": {}},
            {"type": "database", "position_x": 500, "position_y": 450, "data": {"label": "Payment DB"}, "style": {}},
        ],
        "edges": [
            {"source_index": 0, "target_index": 1, "type": "straight", "data": {}},
            {"source_index": 0, "target_index": 2, "type": "straight", "data": {}},
            {"source_index": 0, "target_index": 3, "type": "straight", "data": {}},
            {"source_index": 1, "target_index": 4, "type": "straight", "data": {"label": "events"}},
            {"source_index": 2, "target_index": 4, "type": "straight", "data": {"label": "events"}},
            {"source_index": 3, "target_index": 4, "type": "straight", "data": {"label": "events"}},
            {"source_index": 1, "target_index": 5, "type": "straight", "data": {}},
            {"source_index": 2, "target_index": 6, "type": "straight", "data": {}},
            {"source_index": 3, "target_index": 7, "type": "straight", "data": {}},
        ],
    },
]


async def seed_system_templates(session: AsyncSession) -> int:
    """Seed system templates. Returns count of templates created (0 if already seeded)."""
    # Check if system templates already exist
    stmt = select(Diagram).where(
        and_(Diagram.is_template == True, Diagram.user_id == None)
    )
    result = await session.execute(stmt)
    existing = result.scalars().all()
    if existing:
        return 0

    created = 0
    for tpl_data in SYSTEM_TEMPLATES:
        # Create template diagram (no user_id = system template)
        diagram = Diagram(
            title=tpl_data["title"],
            description=tpl_data["description"],
            diagram_type=tpl_data["diagram_type"],
            user_id=None,
            is_template=True,
        )
        session.add(diagram)
        await session.flush()

        # Create nodes and track by index
        node_map: dict[int, DiagramNode] = {}
        for idx, node_data in enumerate(tpl_data["nodes"]):
            node = DiagramNode(
                diagram_id=diagram.id,
                type=node_data["type"],
                position_x=node_data["position_x"],
                position_y=node_data["position_y"],
                width=node_data.get("width", 150),
                height=node_data.get("height", 40),
                data=node_data["data"],
                style=node_data.get("style", {}),
                z_index=idx,
            )
            session.add(node)
            await session.flush()
            node_map[idx] = node

        # Create edges with resolved node IDs
        for edge_data in tpl_data["edges"]:
            edge = DiagramEdge(
                diagram_id=diagram.id,
                source_node_id=node_map[edge_data["source_index"]].id,
                target_node_id=node_map[edge_data["target_index"]].id,
                type=edge_data.get("type", "step"),
                data=edge_data.get("data", {}),
                style=edge_data.get("style", {}),
                animated=edge_data.get("animated", False),
            )
            session.add(edge)

        created += 1

    await session.commit()
    return created
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_seed_data.py -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/seed/ backend/tests/test_seed_data.py
git commit -m "feat: add system template seed data for all diagram types"
```

---

### Task 5: Template Gallery UI

**Files:**
- Create: `frontend/src/types/template.ts`
- Create: `frontend/src/lib/api/templates.ts`
- Create: `frontend/src/components/templates/template-card.tsx`
- Create: `frontend/src/components/templates/template-gallery.tsx`
- Create: `frontend/src/components/templates/use-template-modal.tsx`
- Update: `frontend/src/app/(dashboard)/dashboard/page.tsx`

- [ ] **Step 1: Write Zod schemas and API client tests**

Create `frontend/src/types/template.ts`:

```typescript
import { z } from "zod";

export const templateResponseSchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  description: z.string().nullable(),
  diagram_type: z.enum(["flowchart", "erd", "uml", "network", "generic"]),
  is_system: z.boolean(),
  node_count: z.number().int(),
  edge_count: z.number().int(),
  thumbnail_url: z.string().nullable(),
  created_at: z.string(),
});

export const templateListResponseSchema = z.object({
  system_templates: z.array(templateResponseSchema),
  user_templates: z.array(templateResponseSchema),
});

export const templateCreateSchema = z.object({
  diagram_id: z.string().uuid(),
  title: z.string().min(1).max(255),
  description: z.string().nullable().optional(),
  diagram_type: z.enum(["flowchart", "erd", "uml", "network", "generic"]),
});

export const templateUseRequestSchema = z.object({
  title: z.string().min(1).max(255),
  description: z.string().nullable().optional(),
});

export type TemplateResponse = z.infer<typeof templateResponseSchema>;
export type TemplateListResponse = z.infer<typeof templateListResponseSchema>;
export type TemplateCreate = z.infer<typeof templateCreateSchema>;
export type TemplateUseRequest = z.infer<typeof templateUseRequestSchema>;
```

Create `frontend/tests/lib/templates.test.ts`:

```typescript
import { describe, it, expect, vi, beforeEach } from "vitest";
import { fetchTemplates, saveAsTemplate, useTemplate, deleteTemplate } from "@/lib/api/templates";

// Mock the api-client
vi.mock("@/lib/api-client", () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

import { apiClient } from "@/lib/api-client";

describe("Template API client", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("fetchTemplates calls GET /api/templates", async () => {
    const mockData = { system_templates: [], user_templates: [] };
    (apiClient.get as ReturnType<typeof vi.fn>).mockResolvedValue(mockData);

    const result = await fetchTemplates();
    expect(apiClient.get).toHaveBeenCalledWith("/api/templates");
    expect(result).toEqual(mockData);
  });

  it("saveAsTemplate calls POST /api/templates", async () => {
    const body = { diagram_id: "uuid", title: "Test", diagram_type: "flowchart" };
    (apiClient.post as ReturnType<typeof vi.fn>).mockResolvedValue({ id: "new-uuid" });

    await saveAsTemplate(body);
    expect(apiClient.post).toHaveBeenCalledWith("/api/templates", body);
  });

  it("useTemplate calls POST /api/templates/{id}/use", async () => {
    const templateId = "tpl-uuid";
    const body = { title: "New Diagram" };
    (apiClient.post as ReturnType<typeof vi.fn>).mockResolvedValue({ id: "diag-uuid" });

    await useTemplate(templateId, body);
    expect(apiClient.post).toHaveBeenCalledWith(`/api/templates/${templateId}/use`, body);
  });

  it("deleteTemplate calls DELETE /api/templates/{id}", async () => {
    (apiClient.delete as ReturnType<typeof vi.fn>).mockResolvedValue(undefined);

    await deleteTemplate("tpl-uuid");
    expect(apiClient.delete).toHaveBeenCalledWith("/api/templates/tpl-uuid");
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd frontend && bun test tests/lib/templates.test.ts
```

- [ ] **Step 3: Create template API client**

Create `frontend/src/lib/api/templates.ts`:

```typescript
import { apiClient } from "@/lib/api-client";
import type { TemplateCreate, TemplateListResponse, TemplateResponse, TemplateUseRequest } from "@/types/template";

export async function fetchTemplates(): Promise<TemplateListResponse> {
  return apiClient.get("/api/templates");
}

export async function saveAsTemplate(body: TemplateCreate): Promise<TemplateResponse> {
  return apiClient.post("/api/templates", body);
}

export async function useTemplate(templateId: string, body: TemplateUseRequest): Promise<TemplateResponse> {
  return apiClient.post(`/api/templates/${templateId}/use`, body);
}

export async function deleteTemplate(templateId: string): Promise<void> {
  return apiClient.delete(`/api/templates/${templateId}`);
}
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

```bash
cd frontend && bun test tests/lib/templates.test.ts
```

- [ ] **Step 5: Create template card component**

Create `frontend/src/components/templates/template-card.tsx`:

```tsx
"use client";

import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Trash2 } from "lucide-react";
import type { TemplateResponse } from "@/types/template";

interface TemplateCardProps {
  readonly template: TemplateResponse;
  readonly onUse: (template: TemplateResponse) => void;
  readonly onDelete?: (template: TemplateResponse) => void;
}

const DIAGRAM_TYPE_COLORS: Record<string, string> = {
  flowchart: "bg-blue-100 text-blue-800",
  erd: "bg-green-100 text-green-800",
  uml: "bg-purple-100 text-purple-800",
  network: "bg-orange-100 text-orange-800",
  generic: "bg-gray-100 text-gray-800",
};

export function TemplateCard({ template, onUse, onDelete }: TemplateCardProps) {
  return (
    <Card className="hover:shadow-md transition-shadow cursor-pointer group">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium truncate">{template.title}</CardTitle>
          <Badge variant="secondary" className={DIAGRAM_TYPE_COLORS[template.diagram_type] ?? ""}>
            {template.diagram_type}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="pb-2">
        {template.thumbnail_url ? (
          <img
            src={template.thumbnail_url}
            alt={template.title}
            className="w-full h-32 object-cover rounded border"
          />
        ) : (
          <div className="w-full h-32 bg-muted rounded border flex items-center justify-center text-muted-foreground text-xs">
            {template.node_count} nodes, {template.edge_count} edges
          </div>
        )}
        {template.description && (
          <p className="text-xs text-muted-foreground mt-2 line-clamp-2">{template.description}</p>
        )}
      </CardContent>
      <CardFooter className="pt-0 flex justify-between">
        <Button size="sm" variant="default" onClick={() => onUse(template)}>
          Use Template
        </Button>
        {onDelete && !template.is_system && (
          <Button
            size="sm"
            variant="ghost"
            className="opacity-0 group-hover:opacity-100 transition-opacity text-destructive"
            onClick={(e) => {
              e.stopPropagation();
              onDelete(template);
            }}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
```

- [ ] **Step 6: Create use-template modal**

Create `frontend/src/components/templates/use-template-modal.tsx`:

```tsx
"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import type { TemplateResponse } from "@/types/template";

interface UseTemplateModalProps {
  readonly template: TemplateResponse | null;
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
  readonly onConfirm: (title: string, description: string) => void;
  readonly isLoading?: boolean;
}

export function UseTemplateModal({
  template,
  open,
  onOpenChange,
  onConfirm,
  isLoading = false,
}: UseTemplateModalProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  const handleConfirm = () => {
    if (title.trim().length === 0) return;
    onConfirm(title.trim(), description.trim());
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create from Template</DialogTitle>
          <DialogDescription>
            Create a new diagram based on "{template?.title}". Enter a name for your new diagram.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          <div className="grid gap-2">
            <Label htmlFor="diagram-title">Diagram Title</Label>
            <Input
              id="diagram-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="My new diagram"
              autoFocus
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="diagram-description">Description (optional)</Label>
            <Input
              id="diagram-description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional description"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={isLoading}>
            Cancel
          </Button>
          <Button onClick={handleConfirm} disabled={title.trim().length === 0 || isLoading}>
            {isLoading ? "Creating..." : "Create Diagram"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 7: Create template gallery**

Create `frontend/src/components/templates/template-gallery.tsx`:

```tsx
"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { TemplateCard } from "./template-card";
import { UseTemplateModal } from "./use-template-modal";
import { fetchTemplates, useTemplate, deleteTemplate } from "@/lib/api/templates";
import type { TemplateListResponse, TemplateResponse } from "@/types/template";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export function TemplateGallery() {
  const router = useRouter();
  const [templates, setTemplates] = useState<TemplateListResponse | null>(null);
  const [selectedTemplate, setSelectedTemplate] = useState<TemplateResponse | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    fetchTemplates().then(setTemplates).catch(console.error);
  }, []);

  const handleUseClick = useCallback((template: TemplateResponse) => {
    setSelectedTemplate(template);
    setModalOpen(true);
  }, []);

  const handleConfirm = useCallback(
    async (title: string, description: string) => {
      if (!selectedTemplate) return;
      setIsLoading(true);
      try {
        const diagram = await useTemplate(selectedTemplate.id, { title, description: description || null });
        setModalOpen(false);
        router.push(`/editor/${diagram.id}`);
      } catch (error) {
        console.error("Failed to create diagram from template:", error);
      } finally {
        setIsLoading(false);
      }
    },
    [selectedTemplate, router],
  );

  const handleDelete = useCallback(
    async (template: TemplateResponse) => {
      if (!confirm(`Delete template "${template.title}"?`)) return;
      try {
        await deleteTemplate(template.id);
        setTemplates((prev) =>
          prev
            ? {
                ...prev,
                user_templates: prev.user_templates.filter((t) => t.id !== template.id),
              }
            : prev,
        );
      } catch (error) {
        console.error("Failed to delete template:", error);
      }
    },
    [],
  );

  if (!templates) return <div className="text-muted-foreground text-sm">Loading templates...</div>;

  return (
    <div>
      <Tabs defaultValue="system">
        <TabsList>
          <TabsTrigger value="system">System Templates</TabsTrigger>
          <TabsTrigger value="user">My Templates ({templates.user_templates.length})</TabsTrigger>
        </TabsList>
        <TabsContent value="system">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 mt-4">
            {templates.system_templates.map((t) => (
              <TemplateCard key={t.id} template={t} onUse={handleUseClick} />
            ))}
          </div>
        </TabsContent>
        <TabsContent value="user">
          {templates.user_templates.length === 0 ? (
            <p className="text-muted-foreground text-sm mt-4">
              No user templates yet. Save a diagram as a template from the editor.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 mt-4">
              {templates.user_templates.map((t) => (
                <TemplateCard key={t.id} template={t} onUse={handleUseClick} onDelete={handleDelete} />
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
      <UseTemplateModal
        template={selectedTemplate}
        open={modalOpen}
        onOpenChange={setModalOpen}
        onConfirm={handleConfirm}
        isLoading={isLoading}
      />
    </div>
  );
}
```

- [ ] **Step 8: Add template gallery to dashboard page**

Update `frontend/src/app/(dashboard)/dashboard/page.tsx` — add a "Templates" section below the recent diagrams:

```tsx
import { TemplateGallery } from "@/components/templates/template-gallery";

// Inside the dashboard page component, add:
<section className="mt-8">
  <h2 className="text-xl font-semibold mb-4">Templates</h2>
  <TemplateGallery />
</section>
```

- [ ] **Step 9: Write component tests**

Create `frontend/tests/components/template-gallery.test.tsx`:

```tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TemplateCard } from "@/components/templates/template-card";
import type { TemplateResponse } from "@/types/template";

const mockTemplate: TemplateResponse = {
  id: "tpl-1",
  title: "Test Template",
  description: "A test template",
  diagram_type: "flowchart",
  is_system: true,
  node_count: 5,
  edge_count: 3,
  thumbnail_url: null,
  created_at: "2026-03-20T00:00:00Z",
};

describe("TemplateCard", () => {
  it("renders template title and type badge", () => {
    render(<TemplateCard template={mockTemplate} onUse={vi.fn()} />);
    expect(screen.getByText("Test Template")).toBeInTheDocument();
    expect(screen.getByText("flowchart")).toBeInTheDocument();
  });

  it("calls onUse when 'Use Template' button is clicked", async () => {
    const onUse = vi.fn();
    render(<TemplateCard template={mockTemplate} onUse={onUse} />);
    await userEvent.click(screen.getByText("Use Template"));
    expect(onUse).toHaveBeenCalledWith(mockTemplate);
  });

  it("does not show delete button for system templates", () => {
    const onDelete = vi.fn();
    render(<TemplateCard template={mockTemplate} onUse={vi.fn()} onDelete={onDelete} />);
    expect(screen.queryByRole("button", { name: /trash/i })).not.toBeInTheDocument();
  });

  it("shows delete button for user templates", () => {
    const userTemplate = { ...mockTemplate, is_system: false };
    const onDelete = vi.fn();
    render(<TemplateCard template={userTemplate} onUse={vi.fn()} onDelete={onDelete} />);
    // Delete button exists (may be hidden via opacity, but is in DOM)
    const buttons = screen.getAllByRole("button");
    expect(buttons.length).toBeGreaterThan(1);
  });

  it("shows node/edge counts when no thumbnail", () => {
    render(<TemplateCard template={mockTemplate} onUse={vi.fn()} />);
    expect(screen.getByText("5 nodes, 3 edges")).toBeInTheDocument();
  });
});
```

- [ ] **Step 10: Run tests — expect PASS (GREEN)**

```bash
cd frontend && bun test tests/lib/templates.test.ts tests/components/template-gallery.test.tsx
```

- [ ] **Step 11: Commit**

```bash
git add frontend/src/types/template.ts frontend/src/lib/api/templates.ts frontend/src/components/templates/ frontend/tests/lib/templates.test.ts frontend/tests/components/template-gallery.test.tsx frontend/src/app/\(dashboard\)/dashboard/page.tsx
git commit -m "feat: add template gallery UI with card, modal, and dashboard integration"
```

---

### Task 6: Export Service (JSON, Mermaid, PlantUML)

**Files:**
- Create: `backend/app/schemas/export_import.py`
- Create: `backend/app/parsers/__init__.py`
- Create: `backend/app/parsers/mermaid_generator.py`
- Create: `backend/app/parsers/plantuml_generator.py`
- Create: `backend/app/services/export_service.py`

- [ ] **Step 1: Write export schema**

Create `backend/app/schemas/export_import.py`:

```python
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class ExportFormat(str, Enum):
    JSON = "json"
    MERMAID = "mermaid"
    PLANTUML = "plantuml"
    PNG = "png"
    SVG = "svg"
    JPEG = "jpeg"
    PDF = "pdf"


class ImportFormat(str, Enum):
    JSON = "json"
    MERMAID = "mermaid"
    PLANTUML = "plantuml"
    CSV = "csv"


class ExportRequest(BaseModel):
    format: ExportFormat


class ExportResponse(BaseModel):
    format: ExportFormat
    content: str  # text content or base64 for binary
    filename: str
    content_type: str


class ImportRequest(BaseModel):
    format: ImportFormat
    title: str = Field(..., min_length=1, max_length=255)
    diagram_type: str | None = None  # Auto-detected for Mermaid/PlantUML


class ImportedDiagram(BaseModel):
    title: str
    diagram_type: str
    nodes: list[dict]
    edges: list[dict]
```

- [ ] **Step 2: Write Mermaid generator tests**

Create `backend/tests/test_mermaid_generator.py`:

```python
import pytest
from app.parsers.mermaid_generator import MermaidGenerator


class TestMermaidGenerator:
    def test_flowchart_generation(self):
        nodes = [
            {"id": "n1", "type": "start_end", "data": {"label": "Start"}},
            {"id": "n2", "type": "process", "data": {"label": "Process"}},
            {"id": "n3", "type": "decision", "data": {"label": "Decision?"}},
            {"id": "n4", "type": "start_end", "data": {"label": "End"}},
        ]
        edges = [
            {"source_node_id": "n1", "target_node_id": "n2", "data": {}},
            {"source_node_id": "n2", "target_node_id": "n3", "data": {}},
            {"source_node_id": "n3", "target_node_id": "n4", "data": {"label": "Yes"}},
        ]
        result = MermaidGenerator.generate(nodes, edges, "flowchart")
        assert result.startswith("flowchart TD")
        assert "Start" in result
        assert "Process" in result
        assert "Decision?" in result
        assert "-->|Yes|" in result

    def test_erd_generation(self):
        nodes = [
            {"id": "n1", "type": "entity", "data": {"label": "users", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "email", "type": "VARCHAR"}]}},
            {"id": "n2", "type": "entity", "data": {"label": "posts", "columns": [{"name": "id", "type": "UUID", "pk": True}, {"name": "user_id", "type": "UUID"}]}},
        ]
        edges = [
            {"source_node_id": "n1", "target_node_id": "n2", "data": {"cardinality": "one-to-many"}},
        ]
        result = MermaidGenerator.generate(nodes, edges, "erd")
        assert "erDiagram" in result
        assert "users" in result
        assert "posts" in result

    def test_class_diagram_generation(self):
        nodes = [
            {"id": "n1", "type": "class", "data": {"label": "Animal", "attributes": ["- name: string"], "methods": ["+speak(): void"]}},
            {"id": "n2", "type": "class", "data": {"label": "Dog", "attributes": ["- breed: string"], "methods": ["+fetch(): void"]}},
        ]
        edges = [
            {"source_node_id": "n2", "target_node_id": "n1", "data": {"arrow": "inheritance"}},
        ]
        result = MermaidGenerator.generate(nodes, edges, "uml")
        assert "classDiagram" in result
        assert "Animal" in result
        assert "Dog" in result

    def test_empty_diagram(self):
        result = MermaidGenerator.generate([], [], "flowchart")
        assert "flowchart TD" in result
```

- [ ] **Step 3: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_mermaid_generator.py -v
```

- [ ] **Step 4: Create Mermaid generator**

Create `backend/app/parsers/__init__.py` (empty).

Create `backend/app/parsers/mermaid_generator.py`:

```python
class MermaidGenerator:
    """Generates Mermaid diagram syntax from node/edge structures."""

    @staticmethod
    def generate(nodes: list[dict], edges: list[dict], diagram_type: str) -> str:
        generators = {
            "flowchart": MermaidGenerator._flowchart,
            "erd": MermaidGenerator._erd,
            "uml": MermaidGenerator._class_diagram,
            "network": MermaidGenerator._flowchart,  # Network uses flowchart syntax
            "generic": MermaidGenerator._flowchart,
        }
        generator = generators.get(diagram_type, MermaidGenerator._flowchart)
        return generator(nodes, edges)

    @staticmethod
    def _flowchart(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["flowchart TD"]
        node_id_map: dict[str, str] = {}

        for i, node in enumerate(nodes):
            safe_id = f"N{i}"
            node_id_map[node["id"]] = safe_id
            label = node.get("data", {}).get("label", f"Node {i}")
            node_type = node.get("type", "process")

            if node_type == "decision":
                lines.append(f"    {safe_id}{{{{{label}}}}}")
            elif node_type == "start_end":
                lines.append(f"    {safe_id}([{label}])")
            elif node_type == "io":
                lines.append(f"    {safe_id}[/{label}/]")
            elif node_type == "subprocess":
                lines.append(f"    {safe_id}[[{label}]]")
            else:
                lines.append(f"    {safe_id}[{label}]")

        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            label = edge.get("data", {}).get("label")
            if label:
                lines.append(f"    {src} -->|{label}| {tgt}")
            else:
                lines.append(f"    {src} --> {tgt}")

        return "\n".join(lines)

    @staticmethod
    def _erd(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["erDiagram"]
        node_id_map: dict[str, str] = {}

        for node in nodes:
            table_name = node.get("data", {}).get("label", "unknown")
            node_id_map[node["id"]] = table_name
            columns = node.get("data", {}).get("columns", [])
            lines.append(f"    {table_name} {{")
            for col in columns:
                pk_marker = " PK" if col.get("pk") else ""
                fk_marker = " FK" if col.get("fk") else ""
                lines.append(f"        {col['type']} {col['name']}{pk_marker}{fk_marker}")
            lines.append("    }")

        cardinality_map = {
            "one-to-one": "||--||",
            "one-to-many": "||--o{",
            "many-to-one": "}o--||",
            "many-to-many": "}o--o{",
        }
        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            card = edge.get("data", {}).get("cardinality", "one-to-many")
            rel = cardinality_map.get(card, "||--o{")
            label = edge.get("data", {}).get("label", "relates")
            lines.append(f"    {src} {rel} {tgt} : {label}")

        return "\n".join(lines)

    @staticmethod
    def _class_diagram(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["classDiagram"]
        node_id_map: dict[str, str] = {}

        for node in nodes:
            class_name = node.get("data", {}).get("label", "Unknown")
            node_id_map[node["id"]] = class_name
            attributes = node.get("data", {}).get("attributes", [])
            methods = node.get("data", {}).get("methods", [])
            lines.append(f"    class {class_name} {{")
            for attr in attributes:
                lines.append(f"        {attr}")
            for method in methods:
                lines.append(f"        {method}")
            lines.append("    }")

        arrow_map = {
            "inheritance": "<|--",
            "composition": "*--",
            "aggregation": "o--",
            "dependency": "<...",
            "association": "-->",
        }
        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            arrow_type = edge.get("data", {}).get("arrow", "association")
            arrow = arrow_map.get(arrow_type, "-->")
            label = edge.get("data", {}).get("label")
            if label:
                lines.append(f"    {src} {arrow} {tgt} : {label}")
            else:
                lines.append(f"    {src} {arrow} {tgt}")

        return "\n".join(lines)
```

- [ ] **Step 5: Run Mermaid generator tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_mermaid_generator.py -v
```

- [ ] **Step 6: Write PlantUML generator tests**

Create `backend/tests/test_plantuml_generator.py`:

```python
import pytest
from app.parsers.plantuml_generator import PlantUMLGenerator


class TestPlantUMLGenerator:
    def test_flowchart_generation(self):
        nodes = [
            {"id": "n1", "type": "start_end", "data": {"label": "Start"}},
            {"id": "n2", "type": "process", "data": {"label": "Process"}},
            {"id": "n3", "type": "decision", "data": {"label": "OK?"}},
            {"id": "n4", "type": "start_end", "data": {"label": "End"}},
        ]
        edges = [
            {"source_node_id": "n1", "target_node_id": "n2", "data": {}},
            {"source_node_id": "n2", "target_node_id": "n3", "data": {}},
            {"source_node_id": "n3", "target_node_id": "n4", "data": {"label": "Yes"}},
        ]
        result = PlantUMLGenerator.generate(nodes, edges, "flowchart")
        assert "@startuml" in result
        assert "@enduml" in result
        assert "Start" in result or "start" in result

    def test_class_diagram(self):
        nodes = [
            {"id": "n1", "type": "class", "data": {"label": "User", "attributes": ["- id: UUID"], "methods": ["+getName(): string"]}},
        ]
        result = PlantUMLGenerator.generate(nodes, [], "uml")
        assert "@startuml" in result
        assert "class User" in result

    def test_erd_generation(self):
        nodes = [
            {"id": "n1", "type": "entity", "data": {"label": "users", "columns": [{"name": "id", "type": "UUID", "pk": True}]}},
            {"id": "n2", "type": "entity", "data": {"label": "posts", "columns": [{"name": "id", "type": "UUID", "pk": True}]}},
        ]
        edges = [
            {"source_node_id": "n1", "target_node_id": "n2", "data": {"cardinality": "one-to-many"}},
        ]
        result = PlantUMLGenerator.generate(nodes, edges, "erd")
        assert "@startuml" in result
        assert "entity" in result.lower() or "users" in result
```

- [ ] **Step 7: Create PlantUML generator**

Create `backend/app/parsers/plantuml_generator.py`:

```python
class PlantUMLGenerator:
    """Generates PlantUML diagram syntax from node/edge structures."""

    @staticmethod
    def generate(nodes: list[dict], edges: list[dict], diagram_type: str) -> str:
        generators = {
            "flowchart": PlantUMLGenerator._activity,
            "erd": PlantUMLGenerator._erd,
            "uml": PlantUMLGenerator._class_diagram,
            "network": PlantUMLGenerator._deployment,
            "generic": PlantUMLGenerator._activity,
        }
        generator = generators.get(diagram_type, PlantUMLGenerator._activity)
        return generator(nodes, edges)

    @staticmethod
    def _activity(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        node_id_map: dict[str, dict] = {n["id"]: n for n in nodes}

        # Build adjacency for sequential ordering
        adj: dict[str, list[tuple[str, str | None]]] = {}
        for edge in edges:
            src = edge["source_node_id"]
            tgt = edge["target_node_id"]
            label = edge.get("data", {}).get("label")
            adj.setdefault(src, []).append((tgt, label))

        # Find start node
        targets = {e["target_node_id"] for e in edges}
        start_nodes = [n["id"] for n in nodes if n["id"] not in targets]
        if not start_nodes and nodes:
            start_nodes = [nodes[0]["id"]]

        visited: set[str] = set()

        def emit(node_id: str, indent: int = 0) -> None:
            if node_id in visited:
                return
            visited.add(node_id)
            node = node_id_map.get(node_id)
            if not node:
                return
            prefix = "  " * indent
            label = node.get("data", {}).get("label", "")
            node_type = node.get("type", "process")

            if node_type == "start_end" and len(visited) == 1:
                lines.append(f"{prefix}start")
            elif node_type == "start_end":
                lines.append(f"{prefix}stop")
                return
            elif node_type == "decision":
                children = adj.get(node_id, [])
                lines.append(f"{prefix}if ({label}) then")
                for i, (child_id, edge_label) in enumerate(children):
                    if i == 0:
                        if edge_label:
                            lines[-1] = f"{prefix}if ({label}) then ({edge_label})"
                        emit(child_id, indent + 1)
                    elif i == 1:
                        edge_lbl = f" ({edge_label})" if edge_label else ""
                        lines.append(f"{prefix}else{edge_lbl}")
                        emit(child_id, indent + 1)
                lines.append(f"{prefix}endif")
                return
            else:
                lines.append(f"{prefix}:{label};")

            children = adj.get(node_id, [])
            for child_id, _ in children:
                emit(child_id, indent)

        for start in start_nodes:
            emit(start)

        lines.append("@enduml")
        return "\n".join(lines)

    @staticmethod
    def _erd(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        node_id_map: dict[str, str] = {}

        for node in nodes:
            table_name = node.get("data", {}).get("label", "unknown")
            node_id_map[node["id"]] = table_name
            columns = node.get("data", {}).get("columns", [])
            lines.append(f"entity {table_name} {{")
            for col in columns:
                pk = " <<PK>>" if col.get("pk") else ""
                fk = " <<FK>>" if col.get("fk") else ""
                lines.append(f"  {col['name']} : {col['type']}{pk}{fk}")
            lines.append("}")

        cardinality_map = {
            "one-to-one": '"1" -- "1"',
            "one-to-many": '"1" -- "*"',
            "many-to-one": '"*" -- "1"',
            "many-to-many": '"*" -- "*"',
        }
        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            card = edge.get("data", {}).get("cardinality", "one-to-many")
            rel = cardinality_map.get(card, '"1" -- "*"')
            lines.append(f"{src} {rel} {tgt}")

        lines.append("@enduml")
        return "\n".join(lines)

    @staticmethod
    def _class_diagram(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        node_id_map: dict[str, str] = {}

        for node in nodes:
            class_name = node.get("data", {}).get("label", "Unknown")
            node_id_map[node["id"]] = class_name
            attributes = node.get("data", {}).get("attributes", [])
            methods = node.get("data", {}).get("methods", [])
            lines.append(f"class {class_name} {{")
            for attr in attributes:
                lines.append(f"  {attr}")
            for method in methods:
                lines.append(f"  {method}")
            lines.append("}")

        arrow_map = {
            "inheritance": "<|--",
            "composition": "*--",
            "aggregation": "o--",
            "dependency": "..>",
            "association": "-->",
        }
        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            arrow_type = edge.get("data", {}).get("arrow", "association")
            arrow = arrow_map.get(arrow_type, "-->")
            label = edge.get("data", {}).get("label")
            if label:
                lines.append(f"{tgt} {arrow} {src} : {label}")
            else:
                lines.append(f"{tgt} {arrow} {src}")

        lines.append("@enduml")
        return "\n".join(lines)

    @staticmethod
    def _deployment(nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        node_id_map: dict[str, str] = {}

        type_map = {
            "server": "node",
            "database": "database",
            "cloud": "cloud",
            "router": "node",
            "firewall": "node",
        }
        for node in nodes:
            label = node.get("data", {}).get("label", "Unknown")
            safe_name = label.replace(" ", "_")
            node_id_map[node["id"]] = safe_name
            uml_type = type_map.get(node.get("type", "server"), "node")
            lines.append(f'{uml_type} "{label}" as {safe_name}')

        for edge in edges:
            src = node_id_map.get(edge["source_node_id"], "?")
            tgt = node_id_map.get(edge["target_node_id"], "?")
            label = edge.get("data", {}).get("label")
            if label:
                lines.append(f"{src} --> {tgt} : {label}")
            else:
                lines.append(f"{src} --> {tgt}")

        lines.append("@enduml")
        return "\n".join(lines)
```

- [ ] **Step 8: Run PlantUML tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_plantuml_generator.py -v
```

- [ ] **Step 9: Write export service tests**

Create `backend/tests/test_export_service.py`:

```python
import pytest
import json
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from app.services.export_service import ExportService


@pytest.fixture
def mock_diagram():
    diagram = MagicMock()
    diagram.id = uuid4()
    diagram.title = "Test Diagram"
    diagram.description = "A test"
    diagram.diagram_type = "flowchart"
    diagram.nodes = [
        MagicMock(
            id=uuid4(), type="process", position_x=0, position_y=0,
            width=150, height=40, data={"label": "Step 1"},
            style={}, z_index=0,
        ),
    ]
    diagram.edges = []
    return diagram


class TestExportService:
    def test_export_json(self, mock_diagram):
        result = ExportService.export_json(mock_diagram)
        parsed = json.loads(result)
        assert parsed["title"] == "Test Diagram"
        assert len(parsed["nodes"]) == 1
        assert parsed["diagram_type"] == "flowchart"

    def test_export_mermaid(self, mock_diagram):
        result = ExportService.export_mermaid(mock_diagram)
        assert "flowchart TD" in result
        assert "Step 1" in result

    def test_export_plantuml(self, mock_diagram):
        result = ExportService.export_plantuml(mock_diagram)
        assert "@startuml" in result
        assert "@enduml" in result

    def test_json_export_is_valid_json(self, mock_diagram):
        result = ExportService.export_json(mock_diagram)
        parsed = json.loads(result)
        assert "nodes" in parsed
        assert "edges" in parsed
        assert "metadata" in parsed
```

- [ ] **Step 10: Create export service**

Create `backend/app/services/export_service.py`:

```python
import json
from datetime import datetime, timezone

from app.parsers.mermaid_generator import MermaidGenerator
from app.parsers.plantuml_generator import PlantUMLGenerator


class ExportService:
    @staticmethod
    def _serialize_node(node) -> dict:
        return {
            "id": str(node.id),
            "type": node.type,
            "position": {"x": node.position_x, "y": node.position_y},
            "width": node.width,
            "height": node.height,
            "data": node.data,
            "style": node.style,
            "z_index": node.z_index,
        }

    @staticmethod
    def _serialize_edge(edge) -> dict:
        return {
            "id": str(edge.id),
            "source_node_id": str(edge.source_node_id),
            "target_node_id": str(edge.target_node_id),
            "source_handle": edge.source_handle,
            "target_handle": edge.target_handle,
            "type": edge.type,
            "data": edge.data,
            "style": edge.style,
            "animated": edge.animated,
        }

    @staticmethod
    def export_json(diagram) -> str:
        nodes = [ExportService._serialize_node(n) for n in diagram.nodes]
        edges = [ExportService._serialize_edge(e) for e in diagram.edges]
        payload = {
            "metadata": {
                "id": str(diagram.id),
                "title": diagram.title,
                "description": diagram.description,
                "diagram_type": diagram.diagram_type,
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "version": "1.0",
            },
            "diagram_type": diagram.diagram_type,
            "nodes": nodes,
            "edges": edges,
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)

    @staticmethod
    def export_mermaid(diagram) -> str:
        nodes = [
            {"id": str(n.id), "type": n.type, "data": n.data}
            for n in diagram.nodes
        ]
        edges = [
            {"source_node_id": str(e.source_node_id), "target_node_id": str(e.target_node_id), "data": e.data}
            for e in diagram.edges
        ]
        return MermaidGenerator.generate(nodes, edges, diagram.diagram_type)

    @staticmethod
    def export_plantuml(diagram) -> str:
        nodes = [
            {"id": str(n.id), "type": n.type, "data": n.data}
            for n in diagram.nodes
        ]
        edges = [
            {"source_node_id": str(e.source_node_id), "target_node_id": str(e.target_node_id), "data": e.data}
            for e in diagram.edges
        ]
        return PlantUMLGenerator.generate(nodes, edges, diagram.diagram_type)
```

- [ ] **Step 11: Run export service tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_export_service.py -v
```

- [ ] **Step 12: Commit**

```bash
git add backend/app/schemas/export_import.py backend/app/parsers/ backend/app/services/export_service.py backend/tests/test_mermaid_generator.py backend/tests/test_plantuml_generator.py backend/tests/test_export_service.py
git commit -m "feat: add export service with JSON, Mermaid, and PlantUML generators"
```

---

### Task 7: Export API Endpoint

**Files:**
- Create: `backend/app/api/export_import.py`
- Update: `backend/app/main.py`

- [ ] **Step 1: Write export API tests**

Create `backend/tests/test_export_import_api.py`:

```python
import pytest
from httpx import AsyncClient


class TestExportAPI:
    async def test_export_json(self, client: AsyncClient, auth_headers, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "json"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["format"] == "json"
        assert data["content_type"] == "application/json"
        assert len(data["content"]) > 0

    async def test_export_mermaid(self, client: AsyncClient, auth_headers, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "mermaid"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["format"] == "mermaid"
        assert data["content_type"] == "text/plain"

    async def test_export_plantuml(self, client: AsyncClient, auth_headers, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "plantuml"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["format"] == "plantuml"
        assert "@startuml" in data["content"]

    async def test_export_pdf_returns_base64(self, client: AsyncClient, auth_headers, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "pdf"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["format"] == "pdf"
        assert data["content_type"] == "application/pdf"

    async def test_export_not_found(self, client: AsyncClient, auth_headers):
        from uuid import uuid4
        resp = await client.post(
            f"/api/diagrams/{uuid4()}/export",
            json={"format": "json"},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_export_unauthorized(self, client: AsyncClient, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "json"},
        )
        assert resp.status_code == 401

    async def test_export_other_users_diagram_forbidden(self, client: AsyncClient, auth_headers, other_user_diagram):
        resp = await client.post(
            f"/api/diagrams/{other_user_diagram.id}/export",
            json={"format": "json"},
            headers=auth_headers,
        )
        assert resp.status_code == 403

    async def test_export_invalid_format(self, client: AsyncClient, auth_headers, test_diagram_with_nodes):
        resp = await client.post(
            f"/api/diagrams/{test_diagram_with_nodes.id}/export",
            json={"format": "docx"},
            headers=auth_headers,
        )
        assert resp.status_code == 422
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_export_import_api.py::TestExportAPI -v
```

- [ ] **Step 3: Create export/import API router**

Create `backend/app/api/export_import.py`:

```python
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.schemas.export_import import ExportFormat, ExportRequest, ExportResponse
from app.services.export_service import ExportService
from app.services.pdf_export import PDFExportService


router = APIRouter(tags=["export-import"])


@router.post("/api/diagrams/{diagram_id}/export", response_model=ExportResponse)
async def export_diagram(
    diagram_id: UUID,
    body: ExportRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DiagramRepository(session)
    diagram = await repo.get_with_nodes_edges(diagram_id)

    if diagram is None:
        raise HTTPException(status_code=404, detail="Diagram not found")
    if diagram.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to export this diagram")

    format_handlers = {
        ExportFormat.JSON: lambda: ExportResponse(
            format=ExportFormat.JSON,
            content=ExportService.export_json(diagram),
            filename=f"{diagram.title}.json",
            content_type="application/json",
        ),
        ExportFormat.MERMAID: lambda: ExportResponse(
            format=ExportFormat.MERMAID,
            content=ExportService.export_mermaid(diagram),
            filename=f"{diagram.title}.mmd",
            content_type="text/plain",
        ),
        ExportFormat.PLANTUML: lambda: ExportResponse(
            format=ExportFormat.PLANTUML,
            content=ExportService.export_plantuml(diagram),
            filename=f"{diagram.title}.puml",
            content_type="text/plain",
        ),
        ExportFormat.PDF: lambda: ExportResponse(
            format=ExportFormat.PDF,
            content=PDFExportService.export_pdf_base64(diagram),
            filename=f"{diagram.title}.pdf",
            content_type="application/pdf",
        ),
        ExportFormat.SVG: lambda: ExportResponse(
            format=ExportFormat.SVG,
            content=ExportService.export_mermaid(diagram),  # Frontend handles actual SVG
            filename=f"{diagram.title}.svg",
            content_type="image/svg+xml",
        ),
    }

    handler = format_handlers.get(body.format)
    if handler is None:
        raise HTTPException(
            status_code=400,
            detail=f"Format '{body.format}' must be exported from the frontend (PNG/JPEG use html-to-image)",
        )

    return handler()
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.export_import import router as export_import_router

app.include_router(export_import_router)
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_export_import_api.py::TestExportAPI -v
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/export_import.py backend/app/main.py backend/tests/test_export_import_api.py
git commit -m "feat: add export API endpoint with JSON, Mermaid, PlantUML, and PDF formats"
```

---

### Task 8: Frontend Image Export (PNG/SVG/JPEG)

**Files:**
- Create: `frontend/src/components/export-import/image-exporter.ts`

- [ ] **Step 1: Install html-to-image dependency**

```bash
cd frontend && bun add html-to-image
```

- [ ] **Step 2: Write image exporter tests**

Create `frontend/tests/lib/export-import.test.ts`:

```typescript
import { describe, it, expect, vi } from "vitest";
import { generateImageBlob, downloadBlob } from "@/components/export-import/image-exporter";

// Mock html-to-image
vi.mock("html-to-image", () => ({
  toPng: vi.fn().mockResolvedValue("data:image/png;base64,abc"),
  toSvg: vi.fn().mockResolvedValue("data:image/svg+xml;base64,abc"),
  toJpeg: vi.fn().mockResolvedValue("data:image/jpeg;base64,abc"),
}));

describe("Image Exporter", () => {
  it("exports PNG from a DOM element", async () => {
    const element = document.createElement("div");
    const result = await generateImageBlob(element, "png");
    expect(result).toBeDefined();
  });

  it("exports SVG from a DOM element", async () => {
    const element = document.createElement("div");
    const result = await generateImageBlob(element, "svg");
    expect(result).toBeDefined();
  });

  it("exports JPEG from a DOM element", async () => {
    const element = document.createElement("div");
    const result = await generateImageBlob(element, "jpeg");
    expect(result).toBeDefined();
  });

  it("triggers download with correct filename", () => {
    const mockCreateElement = vi.spyOn(document, "createElement");
    const mockClick = vi.fn();
    const mockAnchor = { href: "", download: "", click: mockClick, style: {} } as unknown as HTMLAnchorElement;
    mockCreateElement.mockReturnValue(mockAnchor);

    downloadBlob("data:image/png;base64,abc", "test-diagram.png");
    expect(mockAnchor.download).toBe("test-diagram.png");
    expect(mockClick).toHaveBeenCalled();
    mockCreateElement.mockRestore();
  });
});
```

- [ ] **Step 3: Run tests — expect FAIL (RED)**

```bash
cd frontend && bun test tests/lib/export-import.test.ts
```

- [ ] **Step 4: Create image exporter**

Create `frontend/src/components/export-import/image-exporter.ts`:

```typescript
import { toPng, toSvg, toJpeg } from "html-to-image";

export type ImageFormat = "png" | "svg" | "jpeg";

const FORMAT_CONFIG: Record<ImageFormat, { fn: typeof toPng; mimeType: string }> = {
  png: { fn: toPng, mimeType: "image/png" },
  svg: { fn: toSvg, mimeType: "image/svg+xml" },
  jpeg: { fn: toJpeg, mimeType: "image/jpeg" },
};

export async function generateImageBlob(
  element: HTMLElement,
  format: ImageFormat,
  options?: { quality?: number; backgroundColor?: string },
): Promise<string> {
  const config = FORMAT_CONFIG[format];
  const dataUrl = await config.fn(element, {
    quality: options?.quality ?? 0.95,
    backgroundColor: options?.backgroundColor ?? "#ffffff",
    cacheBust: true,
  });
  return dataUrl;
}

export function downloadBlob(dataUrl: string, filename: string): void {
  const link = document.createElement("a");
  link.href = dataUrl;
  link.download = filename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

export async function exportCanvasAsImage(
  canvasElement: HTMLElement,
  filename: string,
  format: ImageFormat,
): Promise<void> {
  const dataUrl = await generateImageBlob(canvasElement, format);
  downloadBlob(dataUrl, filename);
}
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

```bash
cd frontend && bun test tests/lib/export-import.test.ts
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/export-import/image-exporter.ts frontend/tests/lib/export-import.test.ts frontend/package.json frontend/bun.lock
git commit -m "feat: add frontend image export with html-to-image (PNG, SVG, JPEG)"
```

---

### Task 9: PDF Export (Backend)

**Files:**
- Create: `backend/app/services/pdf_export.py`

- [ ] **Step 1: Install weasyprint dependency**

Add `weasyprint>=62.0` to `backend/pyproject.toml` dependencies.

```bash
cd backend && uv pip install weasyprint
```

- [ ] **Step 2: Write PDF export tests**

Create `backend/tests/test_pdf_export.py`:

```python
import pytest
import base64
from unittest.mock import MagicMock, patch
from uuid import uuid4
from app.services.pdf_export import PDFExportService


@pytest.fixture
def mock_diagram():
    diagram = MagicMock()
    diagram.id = uuid4()
    diagram.title = "Test Diagram"
    diagram.diagram_type = "flowchart"
    diagram.nodes = [
        MagicMock(
            id=uuid4(), type="process",
            position_x=100, position_y=50,
            width=150, height=40,
            data={"label": "Step 1"}, style={},
        ),
        MagicMock(
            id=uuid4(), type="process",
            position_x=100, position_y=150,
            width=150, height=40,
            data={"label": "Step 2"}, style={},
        ),
    ]
    diagram.edges = [
        MagicMock(
            source_node_id=diagram.nodes[0].id,
            target_node_id=diagram.nodes[1].id,
            type="step", data={}, style={},
        ),
    ]
    return diagram


class TestPDFExportService:
    def test_generate_svg_content(self, mock_diagram):
        svg = PDFExportService._generate_svg(mock_diagram)
        assert "<svg" in svg
        assert "</svg>" in svg
        assert "Step 1" in svg
        assert "Step 2" in svg

    @patch("app.services.pdf_export.HTML")
    def test_export_pdf_base64_returns_valid_base64(self, mock_html_class, mock_diagram):
        mock_doc = MagicMock()
        mock_doc.write_pdf.return_value = b"%PDF-1.4 fake content"
        mock_html_class.return_value = mock_doc

        result = PDFExportService.export_pdf_base64(mock_diagram)
        decoded = base64.b64decode(result)
        assert decoded == b"%PDF-1.4 fake content"

    def test_svg_has_correct_viewbox(self, mock_diagram):
        svg = PDFExportService._generate_svg(mock_diagram)
        assert "viewBox" in svg
```

- [ ] **Step 3: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_pdf_export.py -v
```

- [ ] **Step 4: Create PDF export service**

Create `backend/app/services/pdf_export.py`:

```python
import base64
from weasyprint import HTML


class PDFExportService:
    @staticmethod
    def _generate_svg(diagram) -> str:
        """Generate an SVG representation of the diagram for PDF conversion."""
        # Calculate bounding box
        if not diagram.nodes:
            return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"></svg>'

        min_x = min(n.position_x for n in diagram.nodes)
        min_y = min(n.position_y for n in diagram.nodes)
        max_x = max(n.position_x + n.width for n in diagram.nodes)
        max_y = max(n.position_y + n.height for n in diagram.nodes)

        padding = 40
        width = max_x - min_x + padding * 2
        height = max_y - min_y + padding * 2

        elements: list[str] = []

        # Draw edges first (behind nodes)
        node_centers: dict[str, tuple[float, float]] = {}
        for node in diagram.nodes:
            cx = node.position_x - min_x + padding + node.width / 2
            cy = node.position_y - min_y + padding + node.height / 2
            node_centers[str(node.id)] = (cx, cy)

        for edge in diagram.edges:
            src = node_centers.get(str(edge.source_node_id))
            tgt = node_centers.get(str(edge.target_node_id))
            if src and tgt:
                elements.append(
                    f'<line x1="{src[0]}" y1="{src[1]}" x2="{tgt[0]}" y2="{tgt[1]}" '
                    f'stroke="#666" stroke-width="2" marker-end="url(#arrow)"/>'
                )

        # Draw nodes
        for node in diagram.nodes:
            x = node.position_x - min_x + padding
            y = node.position_y - min_y + padding
            w = node.width
            h = node.height
            label = node.data.get("label", "")

            bg_color = node.style.get("backgroundColor", "#ffffff") if node.style else "#ffffff"
            border_color = node.style.get("borderColor", "#333333") if node.style else "#333333"

            if node.type == "decision":
                cx, cy = x + w / 2, y + h / 2
                points = f"{cx},{y} {x + w},{cy} {cx},{y + h} {x},{cy}"
                elements.append(
                    f'<polygon points="{points}" fill="{bg_color}" stroke="{border_color}" stroke-width="2"/>'
                )
            elif node.type in ("start_end",):
                elements.append(
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" ry="20" '
                    f'fill="{bg_color}" stroke="{border_color}" stroke-width="2"/>'
                )
            else:
                elements.append(
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                    f'fill="{bg_color}" stroke="{border_color}" stroke-width="2"/>'
                )

            # Label
            text_x = x + w / 2
            text_y = y + h / 2 + 5
            elements.append(
                f'<text x="{text_x}" y="{text_y}" text-anchor="middle" '
                f'font-family="Arial, sans-serif" font-size="12" fill="#333">{label}</text>'
            )

        svg_content = "\n    ".join(elements)
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <marker id="arrow" markerWidth="10" markerHeight="7" refX="10" refY="3.5" orient="auto">
      <polygon points="0 0, 10 3.5, 0 7" fill="#666"/>
    </marker>
  </defs>
  <rect width="100%" height="100%" fill="white"/>
  {svg_content}
</svg>"""

    @staticmethod
    def export_pdf_base64(diagram) -> str:
        """Export diagram as a PDF, returned as a base64-encoded string."""
        svg = PDFExportService._generate_svg(diagram)
        html_content = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>{diagram.title}</title></head>
<body style="margin:0;padding:20px;">{svg}</body>
</html>"""
        pdf_bytes = HTML(string=html_content).write_pdf()
        return base64.b64encode(pdf_bytes).decode("utf-8")
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_pdf_export.py -v
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/pdf_export.py backend/tests/test_pdf_export.py backend/pyproject.toml
git commit -m "feat: add PDF export via weasyprint with SVG rendering"
```

---

### Task 10: Import Service (JSON, Mermaid, PlantUML, CSV)

**Files:**
- Create: `backend/app/parsers/mermaid_parser.py`
- Create: `backend/app/parsers/plantuml_parser.py`
- Create: `backend/app/parsers/csv_parser.py`
- Create: `backend/app/services/import_service.py`

- [ ] **Step 1: Write Mermaid parser tests**

Create `backend/tests/test_mermaid_parser.py`:

```python
import pytest
from app.parsers.mermaid_parser import MermaidParser


class TestMermaidParser:
    def test_parse_flowchart(self):
        mermaid = """flowchart TD
    A[Start] --> B[Process]
    B --> C{Decision?}
    C -->|Yes| D[End]
    C -->|No| B"""
        result = MermaidParser.parse(mermaid)
        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) == 4
        assert len(result["edges"]) == 4
        labels = {n["data"]["label"] for n in result["nodes"]}
        assert "Start" in labels
        assert "Process" in labels
        assert "Decision?" in labels

    def test_parse_erd(self):
        mermaid = """erDiagram
    users {
        UUID id PK
        VARCHAR email
    }
    posts {
        UUID id PK
        UUID user_id FK
    }
    users ||--o{ posts : has"""
        result = MermaidParser.parse(mermaid)
        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2
        assert len(result["edges"]) == 1

    def test_parse_class_diagram(self):
        mermaid = """classDiagram
    class Animal {
        -name: string
        +speak(): void
    }
    class Dog {
        -breed: string
    }
    Dog <|-- Animal"""
        result = MermaidParser.parse(mermaid)
        assert result["diagram_type"] == "uml"
        assert len(result["nodes"]) == 2

    def test_parse_empty_returns_empty(self):
        result = MermaidParser.parse("")
        assert result["nodes"] == []
        assert result["edges"] == []

    def test_invalid_syntax_raises(self):
        with pytest.raises(ValueError):
            MermaidParser.parse("not valid mermaid @#$%")
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_mermaid_parser.py -v
```

- [ ] **Step 3: Create Mermaid parser**

Create `backend/app/parsers/mermaid_parser.py`:

```python
import re
from uuid import uuid4


class MermaidParser:
    """Parses Mermaid diagram syntax into node/edge structures."""

    @staticmethod
    def parse(content: str) -> dict:
        content = content.strip()
        if not content:
            return {"diagram_type": "generic", "nodes": [], "edges": []}

        first_line = content.split("\n")[0].strip().lower()

        if first_line.startswith("flowchart") or first_line.startswith("graph"):
            return MermaidParser._parse_flowchart(content)
        elif first_line.startswith("erdiagram"):
            return MermaidParser._parse_erd(content)
        elif first_line.startswith("classdiagram"):
            return MermaidParser._parse_class(content)
        else:
            raise ValueError(f"Unsupported or invalid Mermaid diagram type: {first_line}")

    @staticmethod
    def _parse_flowchart(content: str) -> dict:
        lines = content.strip().split("\n")[1:]  # Skip header
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        y_pos = 0

        # Node patterns: A[Label], A{Label}, A([Label]), A[/Label/], A[[Label]]
        node_patterns = [
            (r"(\w+)\(\[(.+?)\]\)", "start_end"),
            (r"(\w+)\[\[(.+?)\]\]", "subprocess"),
            (r"(\w+)\{(.+?)\}", "decision"),
            (r"(\w+)\[/(.+?)/\]", "io"),
            (r"(\w+)\[(.+?)\]", "process"),
            (r"(\w+)\((.+?)\)", "process"),
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Parse edges: A -->|label| B or A --> B
            edge_match = re.search(
                r"(\w+)\s*-->\|(.+?)\|\s*(\w+)", line
            )
            if not edge_match:
                edge_match = re.search(r"(\w+)\s*-->\s*(\w+)", line)
                if edge_match:
                    src, tgt = edge_match.group(1), edge_match.group(2)
                    edges.append({
                        "source_id": src,
                        "target_id": tgt,
                        "data": {},
                    })
            else:
                src, label, tgt = edge_match.group(1), edge_match.group(2), edge_match.group(3)
                edges.append({
                    "source_id": src,
                    "target_id": tgt,
                    "data": {"label": label},
                })

            # Parse nodes from the line
            for pattern, node_type in node_patterns:
                for match in re.finditer(pattern, line):
                    node_id = match.group(1)
                    label = match.group(2)
                    if node_id not in nodes:
                        nodes[node_id] = {
                            "id": str(uuid4()),
                            "type": node_type,
                            "position_x": 250,
                            "position_y": y_pos,
                            "data": {"label": label},
                        }
                        y_pos += 120

        # Ensure referenced nodes exist
        for edge in edges:
            for key in ("source_id", "target_id"):
                nid = edge[key]
                if nid not in nodes:
                    nodes[nid] = {
                        "id": str(uuid4()),
                        "type": "process",
                        "position_x": 250,
                        "position_y": y_pos,
                        "data": {"label": nid},
                    }
                    y_pos += 120

        # Remap edge IDs
        resolved_edges = []
        for edge in edges:
            resolved_edges.append({
                "source_node_id": nodes[edge["source_id"]]["id"],
                "target_node_id": nodes[edge["target_id"]]["id"],
                "type": "step",
                "data": edge["data"],
            })

        return {
            "diagram_type": "flowchart",
            "nodes": list(nodes.values()),
            "edges": resolved_edges,
        }

    @staticmethod
    def _parse_erd(content: str) -> dict:
        lines = content.strip().split("\n")[1:]
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        current_entity: str | None = None
        current_columns: list[dict] = []
        x_pos = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Entity start
            entity_match = re.match(r"(\w+)\s*\{", line)
            if entity_match:
                current_entity = entity_match.group(1)
                current_columns = []
                continue

            # Entity end
            if line == "}" and current_entity:
                nodes[current_entity] = {
                    "id": str(uuid4()),
                    "type": "entity",
                    "position_x": x_pos,
                    "position_y": 0,
                    "data": {"label": current_entity, "columns": current_columns},
                }
                x_pos += 350
                current_entity = None
                continue

            # Column definition
            if current_entity:
                parts = line.split()
                if len(parts) >= 2:
                    col: dict[str, str | bool] = {"type": parts[0], "name": parts[1]}
                    if "PK" in parts:
                        col["pk"] = True
                    if "FK" in parts:
                        col["fk"] = True
                    current_columns.append(col)
                continue

            # Relationship line
            rel_match = re.match(r"(\w+)\s+(\S+)\s+(\w+)\s*:\s*(.*)", line)
            if rel_match:
                src, rel_type, tgt, label = rel_match.groups()
                cardinality = "one-to-many"  # Default
                if "||" in rel_type and "||" == rel_type.replace("-", ""):
                    cardinality = "one-to-one"
                elif "}o" in rel_type or "o{" in rel_type:
                    if rel_type.count("o") >= 2:
                        cardinality = "many-to-many"
                    elif rel_type.startswith("}"):
                        cardinality = "many-to-one"

                # Ensure entities exist
                for name in (src, tgt):
                    if name not in nodes:
                        nodes[name] = {
                            "id": str(uuid4()),
                            "type": "entity",
                            "position_x": x_pos,
                            "position_y": 0,
                            "data": {"label": name, "columns": []},
                        }
                        x_pos += 350

                edges.append({
                    "source_node_id": nodes[src]["id"],
                    "target_node_id": nodes[tgt]["id"],
                    "type": "er_relation",
                    "data": {"label": label.strip(), "cardinality": cardinality},
                })

        return {
            "diagram_type": "erd",
            "nodes": list(nodes.values()),
            "edges": edges,
        }

    @staticmethod
    def _parse_class(content: str) -> dict:
        lines = content.strip().split("\n")[1:]
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        current_class: str | None = None
        current_attrs: list[str] = []
        current_methods: list[str] = []
        x_pos = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Class start
            class_match = re.match(r"class\s+(\w+)\s*\{", line)
            if class_match:
                current_class = class_match.group(1)
                current_attrs = []
                current_methods = []
                continue

            # Class end
            if line == "}" and current_class:
                nodes[current_class] = {
                    "id": str(uuid4()),
                    "type": "class",
                    "position_x": x_pos,
                    "position_y": 0,
                    "data": {"label": current_class, "attributes": current_attrs, "methods": current_methods},
                }
                x_pos += 250
                current_class = None
                continue

            # Members
            if current_class:
                if "(" in line and ")" in line:
                    current_methods.append(line)
                else:
                    current_attrs.append(line)
                continue

            # Relationship
            rel_match = re.match(r"(\w+)\s+(<\|--|--\*|--o|\.\.\>|-->)\s+(\w+)", line)
            if rel_match:
                src, arrow, tgt = rel_match.groups()
                arrow_map = {"<|--": "inheritance", "--*": "composition", "--o": "aggregation", "..>": "dependency", "-->": "association"}
                for name in (src, tgt):
                    if name not in nodes:
                        nodes[name] = {
                            "id": str(uuid4()),
                            "type": "class",
                            "position_x": x_pos,
                            "position_y": 0,
                            "data": {"label": name, "attributes": [], "methods": []},
                        }
                        x_pos += 250

                edges.append({
                    "source_node_id": nodes[src]["id"],
                    "target_node_id": nodes[tgt]["id"],
                    "type": "uml_association",
                    "data": {"arrow": arrow_map.get(arrow, "association")},
                })

        return {
            "diagram_type": "uml",
            "nodes": list(nodes.values()),
            "edges": edges,
        }
```

- [ ] **Step 4: Run Mermaid parser tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_mermaid_parser.py -v
```

- [ ] **Step 5: Write PlantUML parser tests**

Create `backend/tests/test_plantuml_parser.py`:

```python
import pytest
from app.parsers.plantuml_parser import PlantUMLParser


class TestPlantUMLParser:
    def test_parse_activity(self):
        puml = """@startuml
start
:Step 1;
if (Condition?) then (yes)
  :Step 2;
else (no)
  :Step 3;
endif
stop
@enduml"""
        result = PlantUMLParser.parse(puml)
        assert result["diagram_type"] in ("flowchart", "generic")
        assert len(result["nodes"]) >= 4

    def test_parse_class(self):
        puml = """@startuml
class User {
  - id: UUID
  + getName(): string
}
class Post {
  - title: string
}
User --> Post
@enduml"""
        result = PlantUMLParser.parse(puml)
        assert result["diagram_type"] == "uml"
        assert len(result["nodes"]) == 2
        assert len(result["edges"]) == 1

    def test_parse_entity(self):
        puml = """@startuml
entity users {
  id : UUID <<PK>>
  email : VARCHAR
}
entity posts {
  id : UUID <<PK>>
}
users "1" -- "*" posts
@enduml"""
        result = PlantUMLParser.parse(puml)
        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2

    def test_empty_returns_empty(self):
        result = PlantUMLParser.parse("")
        assert result["nodes"] == []

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            PlantUMLParser.parse("not plantuml at all")
```

- [ ] **Step 6: Create PlantUML parser**

Create `backend/app/parsers/plantuml_parser.py`:

```python
import re
from uuid import uuid4


class PlantUMLParser:
    """Parses PlantUML syntax into node/edge structures."""

    @staticmethod
    def parse(content: str) -> dict:
        content = content.strip()
        if not content:
            return {"diagram_type": "generic", "nodes": [], "edges": []}

        if "@startuml" not in content:
            raise ValueError("Invalid PlantUML: missing @startuml")

        # Extract content between @startuml and @enduml
        match = re.search(r"@startuml\s*(.*?)\s*@enduml", content, re.DOTALL)
        if not match:
            raise ValueError("Invalid PlantUML: missing @enduml")

        body = match.group(1).strip()

        # Detect diagram type
        if "entity " in body:
            return PlantUMLParser._parse_entity(body)
        elif "class " in body:
            return PlantUMLParser._parse_class(body)
        else:
            return PlantUMLParser._parse_activity(body)

    @staticmethod
    def _parse_activity(body: str) -> dict:
        lines = body.split("\n")
        nodes: list[dict] = []
        edges: list[dict] = []
        y_pos = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line == "start":
                nodes.append({
                    "id": str(uuid4()), "type": "start_end",
                    "position_x": 250, "position_y": y_pos,
                    "data": {"label": "Start"},
                })
                y_pos += 120
            elif line == "stop":
                nodes.append({
                    "id": str(uuid4()), "type": "start_end",
                    "position_x": 250, "position_y": y_pos,
                    "data": {"label": "End"},
                })
                if len(nodes) >= 2:
                    edges.append({
                        "source_node_id": nodes[-2]["id"],
                        "target_node_id": nodes[-1]["id"],
                        "type": "step", "data": {},
                    })
                y_pos += 120
            elif line.startswith(":") and line.endswith(";"):
                label = line[1:-1].strip()
                nodes.append({
                    "id": str(uuid4()), "type": "process",
                    "position_x": 250, "position_y": y_pos,
                    "data": {"label": label},
                })
                if len(nodes) >= 2:
                    edges.append({
                        "source_node_id": nodes[-2]["id"],
                        "target_node_id": nodes[-1]["id"],
                        "type": "step", "data": {},
                    })
                y_pos += 120
            elif line.startswith("if ("):
                cond_match = re.match(r"if \((.+?)\) then(?: \((.+?)\))?", line)
                if cond_match:
                    label = cond_match.group(1)
                    nodes.append({
                        "id": str(uuid4()), "type": "decision",
                        "position_x": 250, "position_y": y_pos,
                        "data": {"label": label},
                    })
                    if len(nodes) >= 2:
                        edges.append({
                            "source_node_id": nodes[-2]["id"],
                            "target_node_id": nodes[-1]["id"],
                            "type": "step", "data": {},
                        })
                    y_pos += 120

        return {"diagram_type": "flowchart", "nodes": nodes, "edges": edges}

    @staticmethod
    def _parse_class(body: str) -> dict:
        lines = body.split("\n")
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        current_class: str | None = None
        current_attrs: list[str] = []
        current_methods: list[str] = []
        x_pos = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            class_match = re.match(r"class\s+(\w+)\s*\{", line)
            if class_match:
                current_class = class_match.group(1)
                current_attrs = []
                current_methods = []
                continue

            if line == "}" and current_class:
                nodes[current_class] = {
                    "id": str(uuid4()), "type": "class",
                    "position_x": x_pos, "position_y": 0,
                    "data": {"label": current_class, "attributes": current_attrs, "methods": current_methods},
                }
                x_pos += 250
                current_class = None
                continue

            if current_class:
                if "(" in line and ")" in line:
                    current_methods.append(line)
                else:
                    current_attrs.append(line)
                continue

            # Relationships
            rel_match = re.match(r"(\w+)\s+(-->|<\|--|\*--|o--|\.\.\>)\s+(\w+)(?:\s*:\s*(.+))?", line)
            if rel_match:
                src, arrow, tgt = rel_match.group(1), rel_match.group(2), rel_match.group(3)
                label = rel_match.group(4)
                arrow_map = {"-->": "association", "<|--": "inheritance", "*--": "composition", "o--": "aggregation", "..>": "dependency"}

                for name in (src, tgt):
                    if name not in nodes:
                        nodes[name] = {
                            "id": str(uuid4()), "type": "class",
                            "position_x": x_pos, "position_y": 0,
                            "data": {"label": name, "attributes": [], "methods": []},
                        }
                        x_pos += 250

                edge_data: dict = {"arrow": arrow_map.get(arrow, "association")}
                if label:
                    edge_data["label"] = label.strip()
                edges.append({
                    "source_node_id": nodes[src]["id"],
                    "target_node_id": nodes[tgt]["id"],
                    "type": "uml_association",
                    "data": edge_data,
                })

        return {"diagram_type": "uml", "nodes": list(nodes.values()), "edges": edges}

    @staticmethod
    def _parse_entity(body: str) -> dict:
        lines = body.split("\n")
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        current_entity: str | None = None
        current_columns: list[dict] = []
        x_pos = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            entity_match = re.match(r"entity\s+(\w+)\s*\{", line)
            if entity_match:
                current_entity = entity_match.group(1)
                current_columns = []
                continue

            if line == "}" and current_entity:
                nodes[current_entity] = {
                    "id": str(uuid4()), "type": "entity",
                    "position_x": x_pos, "position_y": 0,
                    "data": {"label": current_entity, "columns": current_columns},
                }
                x_pos += 350
                current_entity = None
                continue

            if current_entity:
                col_match = re.match(r"(\w+)\s*:\s*(\w+)(.*)", line)
                if col_match:
                    col: dict[str, str | bool] = {"name": col_match.group(1), "type": col_match.group(2)}
                    extra = col_match.group(3)
                    if "<<PK>>" in extra:
                        col["pk"] = True
                    if "<<FK>>" in extra:
                        col["fk"] = True
                    current_columns.append(col)
                continue

            # Relationships
            rel_match = re.match(r'(\w+)\s+"(.+?)"\s+--\s+"(.+?)"\s+(\w+)', line)
            if rel_match:
                src, src_card, tgt_card, tgt = rel_match.groups()
                cardinality = "one-to-many"
                if src_card == "1" and tgt_card == "1":
                    cardinality = "one-to-one"
                elif src_card == "*" and tgt_card == "*":
                    cardinality = "many-to-many"
                elif src_card == "*":
                    cardinality = "many-to-one"

                for name in (src, tgt):
                    if name not in nodes:
                        nodes[name] = {
                            "id": str(uuid4()), "type": "entity",
                            "position_x": x_pos, "position_y": 0,
                            "data": {"label": name, "columns": []},
                        }
                        x_pos += 350

                edges.append({
                    "source_node_id": nodes[src]["id"],
                    "target_node_id": nodes[tgt]["id"],
                    "type": "er_relation",
                    "data": {"cardinality": cardinality},
                })

        return {"diagram_type": "erd", "nodes": list(nodes.values()), "edges": edges}
```

- [ ] **Step 7: Run PlantUML parser tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_plantuml_parser.py -v
```

- [ ] **Step 8: Write CSV parser tests**

Create `backend/tests/test_csv_parser.py`:

```python
import pytest
from app.parsers.csv_parser import CSVParser


class TestCSVParser:
    def test_parse_basic_csv(self):
        csv_content = """table_name,column_name,data_type,is_pk,is_fk,fk_reference
users,id,UUID,true,false,
users,email,VARCHAR,false,false,
users,name,VARCHAR,false,false,
posts,id,UUID,true,false,
posts,user_id,UUID,false,true,users.id
posts,title,VARCHAR,false,false,"""
        result = CSVParser.parse(csv_content)
        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2
        users_node = next(n for n in result["nodes"] if n["data"]["label"] == "users")
        assert len(users_node["data"]["columns"]) == 3
        assert len(result["edges"]) == 1

    def test_empty_csv(self):
        result = CSVParser.parse("table_name,column_name,data_type,is_pk,is_fk,fk_reference\n")
        assert result["nodes"] == []

    def test_missing_header_raises(self):
        with pytest.raises(ValueError):
            CSVParser.parse("col1,col2\nval1,val2")

    def test_single_table_no_edges(self):
        csv_content = """table_name,column_name,data_type,is_pk,is_fk,fk_reference
users,id,UUID,true,false,
users,email,VARCHAR,false,false,"""
        result = CSVParser.parse(csv_content)
        assert len(result["nodes"]) == 1
        assert len(result["edges"]) == 0
```

- [ ] **Step 9: Create CSV parser**

Create `backend/app/parsers/csv_parser.py`:

```python
import csv
import io
from uuid import uuid4


REQUIRED_HEADERS = {"table_name", "column_name", "data_type"}


class CSVParser:
    """Parses CSV table definitions into ER diagram node/edge structures."""

    @staticmethod
    def parse(content: str) -> dict:
        reader = csv.DictReader(io.StringIO(content.strip()))
        headers = set(reader.fieldnames or [])

        if not REQUIRED_HEADERS.issubset(headers):
            raise ValueError(
                f"CSV must contain headers: {REQUIRED_HEADERS}. Got: {headers}"
            )

        # Group columns by table
        tables: dict[str, list[dict]] = {}
        fk_relations: list[tuple[str, str]] = []

        for row in reader:
            table = row["table_name"].strip()
            if not table:
                continue

            col: dict[str, str | bool] = {
                "name": row["column_name"].strip(),
                "type": row["data_type"].strip(),
            }

            is_pk = row.get("is_pk", "").strip().lower()
            if is_pk in ("true", "1", "yes"):
                col["pk"] = True

            is_fk = row.get("is_fk", "").strip().lower()
            fk_ref = row.get("fk_reference", "").strip()
            if is_fk in ("true", "1", "yes") and fk_ref:
                col["fk"] = True
                ref_table = fk_ref.split(".")[0]
                fk_relations.append((table, ref_table))

            tables.setdefault(table, []).append(col)

        # Build nodes
        nodes: dict[str, dict] = {}
        x_pos = 0
        for table_name, columns in tables.items():
            nodes[table_name] = {
                "id": str(uuid4()),
                "type": "entity",
                "position_x": x_pos,
                "position_y": 0,
                "data": {"label": table_name, "columns": columns},
            }
            x_pos += 350

        # Build edges from FK relations
        edges: list[dict] = []
        seen: set[tuple[str, str]] = set()
        for src_table, tgt_table in fk_relations:
            if tgt_table not in nodes:
                continue
            pair = (src_table, tgt_table)
            if pair in seen:
                continue
            seen.add(pair)
            edges.append({
                "source_node_id": nodes[tgt_table]["id"],
                "target_node_id": nodes[src_table]["id"],
                "type": "er_relation",
                "data": {"cardinality": "one-to-many"},
            })

        return {
            "diagram_type": "erd",
            "nodes": list(nodes.values()),
            "edges": edges,
        }
```

- [ ] **Step 10: Run CSV parser tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_csv_parser.py -v
```

- [ ] **Step 11: Write import service tests**

Create `backend/tests/test_import_service.py`:

```python
import pytest
import json
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from app.services.import_service import ImportService


class TestImportService:
    def test_parse_json_format(self):
        json_content = json.dumps({
            "metadata": {"title": "Test", "diagram_type": "flowchart"},
            "diagram_type": "flowchart",
            "nodes": [{"id": "n1", "type": "process", "position": {"x": 0, "y": 0}, "width": 150, "height": 40, "data": {"label": "A"}, "style": {}, "z_index": 0}],
            "edges": [],
        })
        result = ImportService.parse("json", json_content)
        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) == 1

    def test_parse_mermaid_format(self):
        content = "flowchart TD\n    A[Start] --> B[End]"
        result = ImportService.parse("mermaid", content)
        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) >= 2

    def test_parse_plantuml_format(self):
        content = "@startuml\nstart\n:Step 1;\nstop\n@enduml"
        result = ImportService.parse("plantuml", content)
        assert len(result["nodes"]) >= 2

    def test_parse_csv_format(self):
        content = "table_name,column_name,data_type,is_pk,is_fk,fk_reference\nusers,id,UUID,true,false,\n"
        result = ImportService.parse("csv", content)
        assert result["diagram_type"] == "erd"

    def test_parse_invalid_format(self):
        with pytest.raises(ValueError):
            ImportService.parse("docx", "content")

    def test_parse_invalid_json(self):
        with pytest.raises(ValueError):
            ImportService.parse("json", "not json {{{")

    def test_json_validates_structure(self):
        with pytest.raises(ValueError):
            ImportService.parse("json", json.dumps({"no_nodes": True}))
```

- [ ] **Step 12: Create import service**

Create `backend/app/services/import_service.py`:

```python
import json

from app.parsers.mermaid_parser import MermaidParser
from app.parsers.plantuml_parser import PlantUMLParser
from app.parsers.csv_parser import CSVParser


class ImportService:
    @staticmethod
    def parse(format: str, content: str) -> dict:
        parsers = {
            "json": ImportService._parse_json,
            "mermaid": ImportService._parse_mermaid,
            "plantuml": ImportService._parse_plantuml,
            "csv": ImportService._parse_csv,
        }
        parser = parsers.get(format)
        if parser is None:
            raise ValueError(f"Unsupported import format: {format}")
        return parser(content)

    @staticmethod
    def _parse_json(content: str) -> dict:
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}") from e

        if "nodes" not in data or "edges" not in data:
            raise ValueError("JSON must contain 'nodes' and 'edges' fields")

        diagram_type = data.get("diagram_type") or data.get("metadata", {}).get("diagram_type", "generic")

        # Convert position format if needed
        nodes = []
        for node in data["nodes"]:
            pos = node.get("position", {})
            nodes.append({
                "type": node.get("type", "process"),
                "position_x": pos.get("x", node.get("position_x", 0)),
                "position_y": pos.get("y", node.get("position_y", 0)),
                "width": node.get("width", 150),
                "height": node.get("height", 40),
                "data": node.get("data", {}),
                "style": node.get("style", {}),
                "z_index": node.get("z_index", 0),
            })

        edges = []
        for edge in data["edges"]:
            edges.append({
                "source_node_id": edge.get("source_node_id"),
                "target_node_id": edge.get("target_node_id"),
                "source_handle": edge.get("source_handle"),
                "target_handle": edge.get("target_handle"),
                "type": edge.get("type", "step"),
                "data": edge.get("data", {}),
                "style": edge.get("style", {}),
                "animated": edge.get("animated", False),
            })

        return {"diagram_type": diagram_type, "nodes": nodes, "edges": edges}

    @staticmethod
    def _parse_mermaid(content: str) -> dict:
        return MermaidParser.parse(content)

    @staticmethod
    def _parse_plantuml(content: str) -> dict:
        return PlantUMLParser.parse(content)

    @staticmethod
    def _parse_csv(content: str) -> dict:
        return CSVParser.parse(content)
```

- [ ] **Step 13: Run all import tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_mermaid_parser.py tests/test_plantuml_parser.py tests/test_csv_parser.py tests/test_import_service.py -v
```

- [ ] **Step 14: Commit**

```bash
git add backend/app/parsers/ backend/app/services/import_service.py backend/tests/test_mermaid_parser.py backend/tests/test_plantuml_parser.py backend/tests/test_csv_parser.py backend/tests/test_import_service.py
git commit -m "feat: add import service with Mermaid, PlantUML, CSV, and JSON parsers"
```

---

### Task 11: Import API Endpoint

**Files:**
- Update: `backend/app/api/export_import.py`

- [ ] **Step 1: Write import API tests**

Add to `backend/tests/test_export_import_api.py`:

```python
import io


class TestImportAPI:
    async def test_import_json_file(self, client: AsyncClient, auth_headers):
        json_content = '{"diagram_type":"flowchart","nodes":[{"type":"process","position":{"x":0,"y":0},"width":150,"height":40,"data":{"label":"A"},"style":{},"z_index":0}],"edges":[]}'
        file = io.BytesIO(json_content.encode("utf-8"))
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "json", "title": "Imported Diagram"},
            files={"file": ("test.json", file, "application/json")},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Imported Diagram"

    async def test_import_mermaid_file(self, client: AsyncClient, auth_headers):
        mermaid_content = "flowchart TD\n    A[Start] --> B[End]"
        file = io.BytesIO(mermaid_content.encode("utf-8"))
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "mermaid", "title": "Mermaid Import"},
            files={"file": ("test.mmd", file, "text/plain")},
            headers=auth_headers,
        )
        assert resp.status_code == 201

    async def test_import_csv_file(self, client: AsyncClient, auth_headers):
        csv_content = "table_name,column_name,data_type,is_pk,is_fk,fk_reference\nusers,id,UUID,true,false,\nusers,email,VARCHAR,false,false,\n"
        file = io.BytesIO(csv_content.encode("utf-8"))
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "csv", "title": "CSV Import"},
            files={"file": ("test.csv", file, "text/csv")},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagram_type"] == "erd"

    async def test_import_too_large_file(self, client: AsyncClient, auth_headers):
        large_content = "x" * (10 * 1024 * 1024 + 1)  # 10MB + 1 byte
        file = io.BytesIO(large_content.encode("utf-8"))
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "json", "title": "Too Large"},
            files={"file": ("large.json", file, "application/json")},
            headers=auth_headers,
        )
        assert resp.status_code == 413

    async def test_import_unauthorized(self, client: AsyncClient):
        file = io.BytesIO(b'{"nodes":[],"edges":[]}')
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "json", "title": "Unauthorized"},
            files={"file": ("test.json", file, "application/json")},
        )
        assert resp.status_code == 401

    async def test_import_invalid_format(self, client: AsyncClient, auth_headers):
        file = io.BytesIO(b"content")
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "docx", "title": "Bad Format"},
            files={"file": ("test.docx", file, "application/octet-stream")},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    async def test_import_malformed_content(self, client: AsyncClient, auth_headers):
        file = io.BytesIO(b"not valid json {{{")
        resp = await client.post(
            "/api/diagrams/import",
            data={"format": "json", "title": "Malformed"},
            files={"file": ("test.json", file, "application/json")},
            headers=auth_headers,
        )
        assert resp.status_code == 400
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_export_import_api.py::TestImportAPI -v
```

- [ ] **Step 3: Add import endpoint to export_import router**

Update `backend/app/api/export_import.py` — add the import endpoint:

```python
from fastapi import UploadFile, File, Form

from app.schemas.export_import import ImportFormat
from app.services.import_service import ImportService
from app.repositories.diagram import DiagramRepository
from app.models.diagram import Diagram, DiagramNode, DiagramEdge

MAX_IMPORT_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/api/diagrams/import", status_code=status.HTTP_201_CREATED)
async def import_diagram(
    format: ImportFormat = Form(...),
    title: str = Form(..., min_length=1, max_length=255),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Check file size
    content = await file.read()
    if len(content) > MAX_IMPORT_SIZE:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size: {MAX_IMPORT_SIZE // (1024*1024)}MB")

    # Parse content
    try:
        parsed = ImportService.parse(format.value, content.decode("utf-8"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded text")

    # Create diagram
    diagram = Diagram(
        title=title,
        diagram_type=parsed["diagram_type"],
        user_id=current_user.id,
        is_template=False,
    )
    session.add(diagram)
    await session.flush()

    # Create nodes with ID mapping
    node_id_map: dict[str, str] = {}
    for node_data in parsed["nodes"]:
        old_id = node_data.get("id")
        node = DiagramNode(
            diagram_id=diagram.id,
            type=node_data.get("type", "process"),
            position_x=node_data.get("position_x", 0),
            position_y=node_data.get("position_y", 0),
            width=node_data.get("width", 150),
            height=node_data.get("height", 40),
            data=node_data.get("data", {}),
            style=node_data.get("style", {}),
            z_index=node_data.get("z_index", 0),
        )
        session.add(node)
        await session.flush()
        if old_id:
            node_id_map[old_id] = str(node.id)

    # Create edges
    for edge_data in parsed["edges"]:
        src_id = edge_data.get("source_node_id")
        tgt_id = edge_data.get("target_node_id")
        # Remap IDs if they were from the parsed content
        src_uuid = node_id_map.get(src_id, src_id) if src_id else None
        tgt_uuid = node_id_map.get(tgt_id, tgt_id) if tgt_id else None

        if src_uuid and tgt_uuid:
            edge = DiagramEdge(
                diagram_id=diagram.id,
                source_node_id=src_uuid,
                target_node_id=tgt_uuid,
                type=edge_data.get("type", "step"),
                data=edge_data.get("data", {}),
                style=edge_data.get("style", {}),
                animated=edge_data.get("animated", False),
            )
            session.add(edge)

    await session.commit()
    await session.refresh(diagram)

    return {
        "id": str(diagram.id),
        "title": diagram.title,
        "diagram_type": diagram.diagram_type,
        "created_at": diagram.created_at.isoformat() if diagram.created_at else None,
    }
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_export_import_api.py::TestImportAPI -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/export_import.py backend/tests/test_export_import_api.py
git commit -m "feat: add import API endpoint with multipart upload (max 10MB)"
```

---

### Task 12: Frontend Import/Export UI

**Files:**
- Create: `frontend/src/types/export-import.ts`
- Create: `frontend/src/lib/api/export-import.ts`
- Create: `frontend/src/components/export-import/export-dialog.tsx`
- Create: `frontend/src/components/export-import/import-dialog.tsx`

- [ ] **Step 1: Create Zod schemas for export/import**

Create `frontend/src/types/export-import.ts`:

```typescript
import { z } from "zod";

export const exportFormatSchema = z.enum(["png", "svg", "jpeg", "pdf", "json", "mermaid", "plantuml"]);
export type ExportFormat = z.infer<typeof exportFormatSchema>;

export const importFormatSchema = z.enum(["json", "mermaid", "plantuml", "csv"]);
export type ImportFormat = z.infer<typeof importFormatSchema>;

export const exportResponseSchema = z.object({
  format: exportFormatSchema,
  content: z.string(),
  filename: z.string(),
  content_type: z.string(),
});
export type ExportResponse = z.infer<typeof exportResponseSchema>;

export const EXPORT_FORMAT_LABELS: Record<ExportFormat, string> = {
  png: "PNG Image",
  svg: "SVG Vector",
  jpeg: "JPEG Image",
  pdf: "PDF Document",
  json: "JSON (re-importable)",
  mermaid: "Mermaid Code",
  plantuml: "PlantUML Code",
};

export const IMPORT_FORMAT_LABELS: Record<ImportFormat, string> = {
  json: "JSON",
  mermaid: "Mermaid (.mmd)",
  plantuml: "PlantUML (.puml)",
  csv: "CSV (ER diagram)",
};

export const IMPORT_ACCEPT_MAP: Record<ImportFormat, string> = {
  json: ".json,application/json",
  mermaid: ".mmd,.mermaid,text/plain",
  plantuml: ".puml,.plantuml,text/plain",
  csv: ".csv,text/csv",
};
```

- [ ] **Step 2: Write export/import API client tests**

Create `frontend/tests/lib/export-import-api.test.ts`:

```typescript
import { describe, it, expect, vi, beforeEach } from "vitest";
import { exportDiagram, importDiagram } from "@/lib/api/export-import";

vi.mock("@/lib/api-client", () => ({
  apiClient: {
    post: vi.fn(),
    postFormData: vi.fn(),
  },
}));

import { apiClient } from "@/lib/api-client";

describe("Export/Import API client", () => {
  beforeEach(() => vi.clearAllMocks());

  it("exportDiagram calls POST with format", async () => {
    (apiClient.post as ReturnType<typeof vi.fn>).mockResolvedValue({
      format: "json",
      content: "{}",
      filename: "test.json",
      content_type: "application/json",
    });

    const result = await exportDiagram("diag-id", "json");
    expect(apiClient.post).toHaveBeenCalledWith("/api/diagrams/diag-id/export", { format: "json" });
    expect(result.format).toBe("json");
  });

  it("importDiagram calls POST with FormData", async () => {
    const file = new File(["content"], "test.json", { type: "application/json" });
    (apiClient.postFormData as ReturnType<typeof vi.fn>).mockResolvedValue({ id: "new-id" });

    await importDiagram("json", "My Import", file);
    expect(apiClient.postFormData).toHaveBeenCalled();
  });
});
```

- [ ] **Step 3: Run tests — expect FAIL (RED)**

```bash
cd frontend && bun test tests/lib/export-import-api.test.ts
```

- [ ] **Step 4: Create export/import API client**

Create `frontend/src/lib/api/export-import.ts`:

```typescript
import { apiClient } from "@/lib/api-client";
import type { ExportFormat, ExportResponse, ImportFormat } from "@/types/export-import";

export async function exportDiagram(diagramId: string, format: ExportFormat): Promise<ExportResponse> {
  return apiClient.post(`/api/diagrams/${diagramId}/export`, { format });
}

export async function importDiagram(format: ImportFormat, title: string, file: File): Promise<{ id: string }> {
  const formData = new FormData();
  formData.append("format", format);
  formData.append("title", title);
  formData.append("file", file);
  return apiClient.postFormData("/api/diagrams/import", formData);
}
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

```bash
cd frontend && bun test tests/lib/export-import-api.test.ts
```

- [ ] **Step 6: Create export dialog**

Create `frontend/src/components/export-import/export-dialog.tsx`:

```tsx
"use client";

import { useState, useCallback } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Download } from "lucide-react";
import { exportDiagram } from "@/lib/api/export-import";
import { exportCanvasAsImage, type ImageFormat } from "./image-exporter";
import type { ExportFormat } from "@/types/export-import";
import { EXPORT_FORMAT_LABELS } from "@/types/export-import";

interface ExportDialogProps {
  readonly diagramId: string;
  readonly diagramTitle: string;
  readonly canvasRef: React.RefObject<HTMLElement | null>;
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
}

const IMAGE_FORMATS: Set<ExportFormat> = new Set(["png", "svg", "jpeg"]);

export function ExportDialog({ diagramId, diagramTitle, canvasRef, open, onOpenChange }: ExportDialogProps) {
  const [format, setFormat] = useState<ExportFormat>("png");
  const [isExporting, setIsExporting] = useState(false);

  const handleExport = useCallback(async () => {
    setIsExporting(true);
    try {
      if (IMAGE_FORMATS.has(format) && canvasRef.current) {
        // Frontend image export
        const filename = `${diagramTitle}.${format}`;
        await exportCanvasAsImage(canvasRef.current, filename, format as ImageFormat);
      } else {
        // Backend export
        const result = await exportDiagram(diagramId, format);
        const blob = format === "pdf"
          ? new Blob([Uint8Array.from(atob(result.content), (c) => c.charCodeAt(0))], { type: result.content_type })
          : new Blob([result.content], { type: result.content_type });

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = result.filename;
        link.click();
        URL.revokeObjectURL(url);
      }
      onOpenChange(false);
    } catch (error) {
      console.error("Export failed:", error);
    } finally {
      setIsExporting(false);
    }
  }, [format, diagramId, diagramTitle, canvasRef, onOpenChange]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Export Diagram</DialogTitle>
          <DialogDescription>Choose an export format for "{diagramTitle}".</DialogDescription>
        </DialogHeader>
        <RadioGroup value={format} onValueChange={(v) => setFormat(v as ExportFormat)} className="grid gap-2 py-4">
          {(Object.entries(EXPORT_FORMAT_LABELS) as [ExportFormat, string][]).map(([value, label]) => (
            <div key={value} className="flex items-center space-x-2">
              <RadioGroupItem value={value} id={`format-${value}`} />
              <Label htmlFor={`format-${value}`}>{label}</Label>
            </div>
          ))}
        </RadioGroup>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={isExporting}>
            Cancel
          </Button>
          <Button onClick={handleExport} disabled={isExporting}>
            <Download className="h-4 w-4 mr-2" />
            {isExporting ? "Exporting..." : "Export"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 7: Create import dialog**

Create `frontend/src/components/export-import/import-dialog.tsx`:

```tsx
"use client";

import { useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Upload } from "lucide-react";
import { importDiagram } from "@/lib/api/export-import";
import type { ImportFormat } from "@/types/export-import";
import { IMPORT_FORMAT_LABELS, IMPORT_ACCEPT_MAP } from "@/types/export-import";

interface ImportDialogProps {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
}

const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

export function ImportDialog({ open, onOpenChange }: ImportDialogProps) {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [format, setFormat] = useState<ImportFormat>("json");
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selected = e.target.files?.[0];
      setError(null);
      if (!selected) {
        setFile(null);
        return;
      }
      if (selected.size > MAX_FILE_SIZE) {
        setError("File too large. Maximum size: 10MB");
        setFile(null);
        return;
      }
      setFile(selected);
      if (!title) {
        setTitle(selected.name.replace(/\.[^.]+$/, ""));
      }
    },
    [title],
  );

  const handleImport = useCallback(async () => {
    if (!file || !title.trim()) return;
    setIsImporting(true);
    setError(null);
    try {
      const result = await importDiagram(format, title.trim(), file);
      onOpenChange(false);
      router.push(`/editor/${result.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    } finally {
      setIsImporting(false);
    }
  }, [file, title, format, onOpenChange, router]);

  const canImport = file !== null && title.trim().length > 0 && !isImporting;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Import Diagram</DialogTitle>
          <DialogDescription>Upload a file to create a new diagram.</DialogDescription>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          <div className="grid gap-2">
            <Label htmlFor="import-format">Format</Label>
            <Select value={format} onValueChange={(v) => setFormat(v as ImportFormat)}>
              <SelectTrigger id="import-format">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {(Object.entries(IMPORT_FORMAT_LABELS) as [ImportFormat, string][]).map(([value, label]) => (
                  <SelectItem key={value} value={value}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="import-title">Diagram Title</Label>
            <Input
              id="import-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="My imported diagram"
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="import-file">File</Label>
            <Input
              ref={fileInputRef}
              id="import-file"
              type="file"
              accept={IMPORT_ACCEPT_MAP[format]}
              onChange={handleFileChange}
            />
            {file && <p className="text-xs text-muted-foreground">{file.name} ({(file.size / 1024).toFixed(1)} KB)</p>}
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={isImporting}>
            Cancel
          </Button>
          <Button onClick={handleImport} disabled={!canImport}>
            <Upload className="h-4 w-4 mr-2" />
            {isImporting ? "Importing..." : "Import"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 8: Write component tests**

Create `frontend/tests/components/export-dialog.test.tsx`:

```tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ExportDialog } from "@/components/export-import/export-dialog";

describe("ExportDialog", () => {
  const defaultProps = {
    diagramId: "diag-1",
    diagramTitle: "Test Diagram",
    canvasRef: { current: document.createElement("div") },
    open: true,
    onOpenChange: vi.fn(),
  };

  it("renders all export format options", () => {
    render(<ExportDialog {...defaultProps} />);
    expect(screen.getByText("PNG Image")).toBeInTheDocument();
    expect(screen.getByText("SVG Vector")).toBeInTheDocument();
    expect(screen.getByText("PDF Document")).toBeInTheDocument();
    expect(screen.getByText("JSON (re-importable)")).toBeInTheDocument();
    expect(screen.getByText("Mermaid Code")).toBeInTheDocument();
    expect(screen.getByText("PlantUML Code")).toBeInTheDocument();
  });

  it("shows diagram title in description", () => {
    render(<ExportDialog {...defaultProps} />);
    expect(screen.getByText(/Test Diagram/)).toBeInTheDocument();
  });

  it("has Export and Cancel buttons", () => {
    render(<ExportDialog {...defaultProps} />);
    expect(screen.getByText("Export")).toBeInTheDocument();
    expect(screen.getByText("Cancel")).toBeInTheDocument();
  });
});
```

Create `frontend/tests/components/import-dialog.test.tsx`:

```tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ImportDialog } from "@/components/export-import/import-dialog";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

describe("ImportDialog", () => {
  it("renders format selector and file input", () => {
    render(<ImportDialog open={true} onOpenChange={vi.fn()} />);
    expect(screen.getByText("Import Diagram")).toBeInTheDocument();
    expect(screen.getByLabelText("Diagram Title")).toBeInTheDocument();
    expect(screen.getByLabelText("File")).toBeInTheDocument();
  });

  it("import button is disabled without file and title", () => {
    render(<ImportDialog open={true} onOpenChange={vi.fn()} />);
    const importBtn = screen.getByText("Import");
    expect(importBtn).toBeDisabled();
  });
});
```

- [ ] **Step 9: Run tests — expect PASS (GREEN)**

```bash
cd frontend && bun test tests/lib/export-import-api.test.ts tests/components/export-dialog.test.tsx tests/components/import-dialog.test.tsx
```

- [ ] **Step 10: Commit**

```bash
git add frontend/src/types/export-import.ts frontend/src/lib/api/export-import.ts frontend/src/components/export-import/ frontend/tests/lib/export-import-api.test.ts frontend/tests/components/export-dialog.test.tsx frontend/tests/components/import-dialog.test.tsx
git commit -m "feat: add frontend export/import UI with format selection and file upload"
```

---

### Task 13: Shape Libraries Seed Data

**Files:**
- Create: `backend/app/seed/shape_libraries.py`

- [ ] **Step 1: Write shape library seed tests**

Add to `backend/tests/test_seed_data.py`:

```python
from app.seed.shape_libraries import SHAPE_LIBRARY_DATA, seed_shape_libraries


class TestShapeLibraries:
    def test_all_diagram_types_covered(self):
        types = {s["diagram_type"] for s in SHAPE_LIBRARY_DATA}
        assert types >= {"flowchart", "erd", "uml", "network", "generic"}

    def test_each_entry_has_required_fields(self):
        for entry in SHAPE_LIBRARY_DATA:
            assert "diagram_type" in entry
            assert "name" in entry
            assert "icon" in entry
            assert "category" in entry
            assert "default_data" in entry
            assert "default_style" in entry

    def test_flowchart_has_standard_shapes(self):
        fc_names = {s["name"] for s in SHAPE_LIBRARY_DATA if s["diagram_type"] == "flowchart"}
        assert "Process" in fc_names
        assert "Decision" in fc_names
        assert "Start/End" in fc_names

    def test_erd_has_entity_shape(self):
        erd_names = {s["name"] for s in SHAPE_LIBRARY_DATA if s["diagram_type"] == "erd"}
        assert "Entity" in erd_names

    async def test_seed_creates_entries(self, db_session):
        count = await seed_shape_libraries(db_session)
        assert count == len(SHAPE_LIBRARY_DATA)

    async def test_seed_is_idempotent(self, db_session):
        await seed_shape_libraries(db_session)
        count = await seed_shape_libraries(db_session)
        assert count == 0
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

```bash
cd backend && python -m pytest tests/test_seed_data.py::TestShapeLibraries -v
```

- [ ] **Step 3: Create shape library seed data**

Create `backend/app/seed/shape_libraries.py`:

```python
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import ShapeLibrary


SHAPE_LIBRARY_DATA = [
    # ---- Flowchart ----
    {"diagram_type": "flowchart", "name": "Process", "icon": "square", "category": "Basic", "default_data": {"label": "Process"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "flowchart", "name": "Decision", "icon": "diamond", "category": "Basic", "default_data": {"label": "Condition?"}, "default_style": {"backgroundColor": "#fff3cd", "borderColor": "#856404"}},
    {"diagram_type": "flowchart", "name": "Start/End", "icon": "circle", "category": "Basic", "default_data": {"label": "Start"}, "default_style": {"backgroundColor": "#d4edda", "borderColor": "#155724"}},
    {"diagram_type": "flowchart", "name": "Input/Output", "icon": "parallelogram", "category": "Basic", "default_data": {"label": "I/O"}, "default_style": {"backgroundColor": "#cce5ff", "borderColor": "#004085"}},
    {"diagram_type": "flowchart", "name": "Subprocess", "icon": "square-dashed", "category": "Basic", "default_data": {"label": "Subprocess"}, "default_style": {"backgroundColor": "#e2e3e5", "borderColor": "#383d41"}},
    {"diagram_type": "flowchart", "name": "Document", "icon": "file-text", "category": "Extended", "default_data": {"label": "Document"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "flowchart", "name": "Database", "icon": "database", "category": "Extended", "default_data": {"label": "Database"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},

    # ---- ERD ----
    {"diagram_type": "erd", "name": "Entity", "icon": "table", "category": "Tables", "default_data": {"label": "table_name", "columns": [{"name": "id", "type": "UUID", "pk": True}]}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "erd", "name": "Relationship", "icon": "diamond", "category": "Connections", "default_data": {"label": "relates"}, "default_style": {}},

    # ---- UML ----
    {"diagram_type": "uml", "name": "Class", "icon": "box", "category": "Class Diagram", "default_data": {"label": "ClassName", "attributes": [], "methods": []}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "uml", "name": "Interface", "icon": "box-dashed", "category": "Class Diagram", "default_data": {"label": "<<interface>>\nInterfaceName", "attributes": [], "methods": []}, "default_style": {"backgroundColor": "#f0f0ff", "borderColor": "#333333"}},
    {"diagram_type": "uml", "name": "Actor", "icon": "user", "category": "Use Case", "default_data": {"label": "Actor"}, "default_style": {}},
    {"diagram_type": "uml", "name": "Use Case", "icon": "circle", "category": "Use Case", "default_data": {"label": "Use Case"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "uml", "name": "Lifeline", "icon": "align-vertical", "category": "Sequence", "default_data": {"label": "Object"}, "default_style": {}},

    # ---- Network ----
    {"diagram_type": "network", "name": "Server", "icon": "server", "category": "Devices", "default_data": {"label": "Server"}, "default_style": {"backgroundColor": "#e8f4f8", "borderColor": "#2c7fb8"}},
    {"diagram_type": "network", "name": "Database", "icon": "database", "category": "Devices", "default_data": {"label": "Database"}, "default_style": {"backgroundColor": "#fef3e2", "borderColor": "#d48806"}},
    {"diagram_type": "network", "name": "Cloud", "icon": "cloud", "category": "Infrastructure", "default_data": {"label": "Cloud"}, "default_style": {"backgroundColor": "#e6f7ff", "borderColor": "#1890ff"}},
    {"diagram_type": "network", "name": "Router", "icon": "router", "category": "Devices", "default_data": {"label": "Router"}, "default_style": {"backgroundColor": "#f6ffed", "borderColor": "#52c41a"}},
    {"diagram_type": "network", "name": "Firewall", "icon": "shield", "category": "Security", "default_data": {"label": "Firewall"}, "default_style": {"backgroundColor": "#fff1f0", "borderColor": "#cf1322"}},
    {"diagram_type": "network", "name": "Switch", "icon": "git-branch", "category": "Devices", "default_data": {"label": "Switch"}, "default_style": {"backgroundColor": "#f9f0ff", "borderColor": "#722ed1"}},
    {"diagram_type": "network", "name": "Client", "icon": "monitor", "category": "Endpoints", "default_data": {"label": "Client"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},

    # ---- Generic ----
    {"diagram_type": "generic", "name": "Rectangle", "icon": "square", "category": "Shapes", "default_data": {"label": "Text"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "generic", "name": "Circle", "icon": "circle", "category": "Shapes", "default_data": {"label": "Text"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "generic", "name": "Diamond", "icon": "diamond", "category": "Shapes", "default_data": {"label": "Text"}, "default_style": {"backgroundColor": "#ffffff", "borderColor": "#333333"}},
    {"diagram_type": "generic", "name": "Text", "icon": "type", "category": "Basic", "default_data": {"label": "Text block"}, "default_style": {"backgroundColor": "transparent", "borderColor": "transparent"}},
    {"diagram_type": "generic", "name": "Image", "icon": "image", "category": "Media", "default_data": {"label": "", "src": ""}, "default_style": {}},
]


async def seed_shape_libraries(session: AsyncSession) -> int:
    """Seed shape library entries. Returns count created (0 if already seeded)."""
    stmt = select(func.count()).select_from(ShapeLibrary)
    result = await session.execute(stmt)
    existing_count = result.scalar() or 0
    if existing_count > 0:
        return 0

    for entry in SHAPE_LIBRARY_DATA:
        shape = ShapeLibrary(
            diagram_type=entry["diagram_type"],
            name=entry["name"],
            icon=entry["icon"],
            category=entry["category"],
            default_data=entry["default_data"],
            default_style=entry["default_style"],
        )
        session.add(shape)

    await session.commit()
    return len(SHAPE_LIBRARY_DATA)
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

```bash
cd backend && python -m pytest tests/test_seed_data.py::TestShapeLibraries -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/seed/shape_libraries.py backend/tests/test_seed_data.py
git commit -m "feat: add shape library seed data for all diagram types"
```

---

## Final Verification

- [ ] **Run full backend test suite**

```bash
cd backend && python -m pytest --tb=short -q
```

- [ ] **Run full frontend test suite**

```bash
cd frontend && bun test
```

- [ ] **Verify Docker services start**

```bash
docker compose up --build -d && docker compose ps
```

- [ ] **Run seed scripts**

```bash
docker compose exec backend python -c "
import asyncio
from app.core.database import async_session
from app.seed.templates import seed_system_templates
from app.seed.shape_libraries import seed_shape_libraries

async def seed():
    async with async_session() as session:
        t = await seed_system_templates(session)
        s = await seed_shape_libraries(session)
        print(f'Seeded {t} templates, {s} shapes')

asyncio.run(seed())
"
```
