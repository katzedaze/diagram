from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VersionCreate(BaseModel):
    label: str | None = None


class VersionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int = Field(ge=1)
    label: str | None = None
    created_by: uuid.UUID
    created_at: datetime
    node_count: int = Field(ge=0)
    edge_count: int = Field(ge=0)


class VersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int
    label: str | None = None
    snapshot: dict | None = None
    diff: dict | None = None
    created_by: uuid.UUID
    created_at: datetime


class DiffEntry(BaseModel):
    id: uuid.UUID
    change_type: Literal["added", "removed", "changed"]
    entity_type: Literal["node", "edge"]
    data: dict
    previous_data: dict | None = None


class DiffResult(BaseModel):
    from_version: int
    to_version: int
    entries: list[DiffEntry]
    summary: dict[str, int]


class VersionRestoreResponse(BaseModel):
    restored_version: int
    new_version_number: int
    message: str
