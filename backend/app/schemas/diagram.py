from __future__ import annotations

import math
import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class DiagramType(str, Enum):
    flowchart = "flowchart"
    erd = "erd"
    uml = "uml"
    network = "network"
    generic = "generic"


# ---------------------------------------------------------------------------
# Diagram CRUD schemas
# ---------------------------------------------------------------------------


class DiagramCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    diagram_type: DiagramType = DiagramType.generic


class DiagramUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    diagram_type: DiagramType | None = None
    thumbnail_url: str | None = None


class DiagramResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    description: str | None = None
    diagram_type: str
    thumbnail_url: str | None = None
    is_template: bool
    template_id: uuid.UUID | None = None
    is_deleted: bool
    created_at: datetime
    updated_at: datetime


class PaginatedDiagramResponse(BaseModel):
    items: list[DiagramResponse]
    total: int
    page: int
    limit: int
    pages: int

    @classmethod
    def build(
        cls,
        items: list[DiagramResponse],
        total: int,
        page: int,
        limit: int,
    ) -> PaginatedDiagramResponse:
        return cls(
            items=items,
            total=total,
            page=page,
            limit=limit,
            pages=max(1, math.ceil(total / limit)),
        )


# ---------------------------------------------------------------------------
# Canvas element schemas
# ---------------------------------------------------------------------------


class NodeData(BaseModel):
    id: uuid.UUID | None = None
    type: str
    position_x: float = 0.0
    position_y: float = 0.0
    width: float = 150.0
    height: float = 40.0
    data: dict = Field(default_factory=dict)
    style: dict = Field(default_factory=dict)
    z_index: int = 0


class NodeUpdateData(BaseModel):
    id: uuid.UUID
    type: str | None = None
    position_x: float | None = None
    position_y: float | None = None
    width: float | None = None
    height: float | None = None
    data: dict | None = None
    style: dict | None = None
    z_index: int | None = None


class EdgeData(BaseModel):
    id: uuid.UUID | None = None
    source_node_id: uuid.UUID
    target_node_id: uuid.UUID
    source_handle: str | None = None
    target_handle: str | None = None
    type: str = "bezier"
    data: dict = Field(default_factory=dict)
    style: dict = Field(default_factory=dict)
    animated: bool = False


class EdgeUpdateData(BaseModel):
    id: uuid.UUID
    source_node_id: uuid.UUID | None = None
    target_node_id: uuid.UUID | None = None
    source_handle: str | None = None
    target_handle: str | None = None
    type: str | None = None
    data: dict | None = None
    style: dict | None = None
    animated: bool | None = None


# ---------------------------------------------------------------------------
# Canvas patch / full payload schemas
# ---------------------------------------------------------------------------


class NodeChange(BaseModel):
    added: list[NodeData] = Field(default_factory=list)
    updated: list[NodeUpdateData] = Field(default_factory=list)
    removed: list[uuid.UUID] = Field(default_factory=list)


class EdgeChange(BaseModel):
    added: list[EdgeData] = Field(default_factory=list)
    updated: list[EdgeUpdateData] = Field(default_factory=list)
    removed: list[uuid.UUID] = Field(default_factory=list)


class CanvasPatchPayload(BaseModel):
    nodes: NodeChange = Field(default_factory=NodeChange)
    edges: EdgeChange = Field(default_factory=EdgeChange)


class CanvasFullPayload(BaseModel):
    nodes: list[NodeData] = Field(default_factory=list)
    edges: list[EdgeData] = Field(default_factory=list)
