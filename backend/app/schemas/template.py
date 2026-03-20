from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.diagram import DiagramType


class TemplateCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    diagram_type: DiagramType = DiagramType.generic


class TemplateSaveRequest(BaseModel):
    """Request body for saving an existing diagram as a template."""

    diagram_id: uuid.UUID
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None


class TemplateUseRequest(BaseModel):
    """Request body for creating a new diagram from a template."""

    title: str = Field(min_length=1, max_length=255)


class TemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None = None
    diagram_type: str
    thumbnail_url: str | None = None
    created_at: datetime
    updated_at: datetime


class TemplateListResponse(BaseModel):
    items: list[TemplateResponse]
    system_count: int
    user_count: int
