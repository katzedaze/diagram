import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.diagram import DiagramType
from app.schemas.template import (
    TemplateCreate,
    TemplateListResponse,
    TemplateResponse,
    TemplateSaveRequest,
    TemplateUseRequest,
)


# ---------------------------------------------------------------------------
# TemplateCreate
# ---------------------------------------------------------------------------


class TestTemplateCreate:
    def test_minimal(self):
        t = TemplateCreate(title="My Template")
        assert t.title == "My Template"
        assert t.description is None
        assert t.diagram_type == DiagramType.generic

    def test_all_fields(self):
        t = TemplateCreate(
            title="ERD Template",
            description="A starter ERD",
            diagram_type=DiagramType.erd,
        )
        assert t.diagram_type == DiagramType.erd
        assert t.description == "A starter ERD"

    def test_title_empty_rejected(self):
        with pytest.raises(ValidationError):
            TemplateCreate(title="")

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            TemplateCreate(title="x" * 256)

    def test_invalid_diagram_type_rejected(self):
        with pytest.raises(ValidationError):
            TemplateCreate(title="T", diagram_type="invalid_type")


# ---------------------------------------------------------------------------
# TemplateSaveRequest
# ---------------------------------------------------------------------------


class TestTemplateSaveRequest:
    def test_valid(self):
        uid = uuid.uuid4()
        req = TemplateSaveRequest(diagram_id=uid, title="Saved Template")
        assert req.diagram_id == uid
        assert req.title == "Saved Template"
        assert req.description is None

    def test_with_description(self):
        uid = uuid.uuid4()
        req = TemplateSaveRequest(
            diagram_id=uid, title="T", description="Some desc"
        )
        assert req.description == "Some desc"

    def test_title_empty_rejected(self):
        with pytest.raises(ValidationError):
            TemplateSaveRequest(diagram_id=uuid.uuid4(), title="")

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            TemplateSaveRequest(diagram_id=uuid.uuid4(), title="x" * 256)

    def test_missing_diagram_id_rejected(self):
        with pytest.raises(ValidationError):
            TemplateSaveRequest(title="T")


# ---------------------------------------------------------------------------
# TemplateUseRequest
# ---------------------------------------------------------------------------


class TestTemplateUseRequest:
    def test_valid(self):
        req = TemplateUseRequest(title="New Diagram")
        assert req.title == "New Diagram"

    def test_title_empty_rejected(self):
        with pytest.raises(ValidationError):
            TemplateUseRequest(title="")

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            TemplateUseRequest(title="x" * 256)


# ---------------------------------------------------------------------------
# TemplateResponse
# ---------------------------------------------------------------------------


class TestTemplateResponse:
    def test_from_dict(self):
        now = datetime.now(tz=timezone.utc)
        uid = uuid.uuid4()
        resp = TemplateResponse(
            id=uid,
            title="Template",
            diagram_type="flowchart",
            created_at=now,
            updated_at=now,
        )
        assert resp.id == uid
        assert resp.title == "Template"
        assert resp.description is None
        assert resp.thumbnail_url is None

    def test_all_fields(self):
        now = datetime.now(tz=timezone.utc)
        uid = uuid.uuid4()
        resp = TemplateResponse(
            id=uid,
            title="Template",
            description="Desc",
            diagram_type="erd",
            thumbnail_url="https://example.com/thumb.png",
            created_at=now,
            updated_at=now,
        )
        assert resp.description == "Desc"
        assert resp.thumbnail_url == "https://example.com/thumb.png"


# ---------------------------------------------------------------------------
# TemplateListResponse
# ---------------------------------------------------------------------------


class TestTemplateListResponse:
    def test_empty(self):
        resp = TemplateListResponse(items=[], system_count=0, user_count=0)
        assert resp.items == []
        assert resp.system_count == 0
        assert resp.user_count == 0

    def test_with_items(self):
        now = datetime.now(tz=timezone.utc)
        item = TemplateResponse(
            id=uuid.uuid4(),
            title="T",
            diagram_type="flowchart",
            created_at=now,
            updated_at=now,
        )
        resp = TemplateListResponse(
            items=[item], system_count=1, user_count=0
        )
        assert len(resp.items) == 1
        assert resp.system_count == 1
