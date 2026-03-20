from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.schemas.diagram import (
    DiagramCreate,
    DiagramResponse,
    DiagramUpdate,
    PaginatedDiagramResponse,
)
from app.services.diagram import DiagramService

router = APIRouter(prefix="/api/diagrams", tags=["diagrams"])


def _get_service(db: AsyncSession = Depends(get_db)) -> DiagramService:
    return DiagramService(db)


@router.get("", response_model=PaginatedDiagramResponse)
async def list_diagrams(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    q: str | None = Query(None),
    type: str | None = Query(None),
    sort: str = Query("updated_at_desc"),
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
):
    items, total = await service.list(
        user_id=current_user.id,
        page=page,
        limit=limit,
        search=q,
        diagram_type=type,
        sort=sort,
    )
    return PaginatedDiagramResponse.build(
        items=items, total=total, page=page, limit=limit
    )


@router.post("", response_model=DiagramResponse, status_code=status.HTTP_201_CREATED)
async def create_diagram(
    payload: DiagramCreate,
    current_user: User = Depends(get_current_user),
    service: DiagramService = Depends(_get_service),
):
    diagram = await service.create(user_id=current_user.id, payload=payload)
    return diagram


@router.get("/{diagram_id}", response_model=DiagramResponse)
async def get_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
):
    diagram = await service.get(diagram_id)
    return diagram


@router.put("/{diagram_id}", response_model=DiagramResponse)
async def update_diagram(
    diagram_id: uuid.UUID,
    payload: DiagramUpdate,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
):
    try:
        diagram = await service.update(diagram_id, payload)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Diagram not found"
        )
    return diagram


@router.delete("/{diagram_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
):
    try:
        await service.delete(diagram_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Diagram not found"
        )


@router.post(
    "/{diagram_id}/duplicate",
    response_model=DiagramResponse,
    status_code=status.HTTP_201_CREATED,
)
async def duplicate_diagram(
    diagram_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: DiagramService = Depends(_get_service),
):
    try:
        copy = await service.duplicate(diagram_id, current_user.id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Diagram not found"
        )
    return copy
