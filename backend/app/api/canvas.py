from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.repositories.version import VersionRepository
from app.schemas.diagram import (
    CanvasFullPayload,
    CanvasPatchPayload,
    DiagramResponse,
)
from app.services.diagram import DiagramService
from app.services.version import VersionService

router = APIRouter(
    prefix="/api/diagrams/{diagram_id}/canvas", tags=["canvas"]
)


def _get_service(db: AsyncSession = Depends(get_db)) -> DiagramService:
    return DiagramService(db)


@router.put("", response_model=DiagramResponse)
async def replace_canvas(
    diagram_id: uuid.UUID,
    payload: CanvasFullPayload,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
):
    diagram = await service.save_canvas_full(
        diagram_id=diagram_id,
        nodes=[n.model_dump() for n in payload.nodes],
        edges=[e.model_dump() for e in payload.edges],
    )
    return diagram


@router.patch("", response_model=DiagramResponse)
async def patch_canvas(
    diagram_id: uuid.UUID,
    payload: CanvasPatchPayload,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
    db: AsyncSession = Depends(get_db),
):
    diagram = await service.save_canvas_patch(
        diagram_id=diagram_id,
        nodes_added=[n.model_dump() for n in payload.nodes.added],
        nodes_updated=[n.model_dump() for n in payload.nodes.updated],
        nodes_removed=payload.nodes.removed,
        edges_added=[e.model_dump() for e in payload.edges.added],
        edges_updated=[e.model_dump() for e in payload.edges.updated],
        edges_removed=payload.edges.removed,
    )

    # Fire-and-forget auto-snapshot after successful PATCH
    try:
        version_service = VersionService(
            version_repo=VersionRepository(db),
            canvas_repo=DiagramRepository(db),
        )
        await version_service.create_auto_snapshot(
            diagram_id=diagram_id, created_by=current_user.id
        )
    except Exception:
        pass  # Auto-snapshot is best-effort

    return diagram
