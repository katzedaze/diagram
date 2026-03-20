from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.repositories.version import VersionRepository
from app.schemas.version import (
    DiffResult,
    VersionCreate,
    VersionListItem,
    VersionResponse,
    VersionRestoreResponse,
)
from app.services.version import VersionService

router = APIRouter(
    prefix="/api/diagrams/{diagram_id}/versions",
    tags=["versions"],
)


def _get_service(db: AsyncSession = Depends(get_db)) -> VersionService:
    return VersionService(
        version_repo=VersionRepository(db),
        canvas_repo=DiagramRepository(db),
    )


@router.get("", response_model=list[VersionListItem])
async def list_versions(
    diagram_id: uuid.UUID,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: VersionService = Depends(_get_service),
):
    versions = await service._version_repo.list_versions(
        diagram_id, limit=limit, offset=offset
    )
    items = []
    for v in versions:
        snapshot = v.snapshot or {"nodes": [], "edges": []}
        items.append(
            VersionListItem(
                id=v.id,
                version_number=v.version_number,
                label=v.label,
                created_by=v.created_by,
                created_at=v.created_at,
                node_count=len(snapshot.get("nodes", [])),
                edge_count=len(snapshot.get("edges", [])),
            )
        )
    return items


@router.get("/{version_number}", response_model=VersionResponse)
async def get_version(
    diagram_id: uuid.UUID,
    version_number: int,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: VersionService = Depends(_get_service),
):
    version = await service._version_repo.get_by_version_number(
        diagram_id, version_number
    )
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version_number} not found",
        )
    return version


@router.post("", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
async def create_manual_snapshot(
    diagram_id: uuid.UUID,
    payload: VersionCreate,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: VersionService = Depends(_get_service),
):
    version = await service.create_manual_snapshot(
        diagram_id=diagram_id,
        created_by=current_user.id,
        label=payload.label,
    )
    return version


@router.get("/{v1}/diff/{v2}", response_model=DiffResult)
async def compute_diff(
    diagram_id: uuid.UUID,
    v1: int,
    v2: int,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: VersionService = Depends(_get_service),
):
    version_a = await service._version_repo.get_by_version_number(diagram_id, v1)
    if version_a is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {v1} not found",
        )
    version_b = await service._version_repo.get_by_version_number(diagram_id, v2)
    if version_b is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {v2} not found",
        )
    if version_a.snapshot is None or version_b.snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot diff versions with pruned snapshots",
        )
    return service.compute_diff(
        version_a.snapshot, version_b.snapshot,
        from_version=v1, to_version=v2,
    )


@router.post("/{version_number}/restore", response_model=VersionRestoreResponse)
async def restore_version(
    diagram_id: uuid.UUID,
    version_number: int,
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    service: VersionService = Depends(_get_service),
):
    try:
        new_version, restored_num = await service.restore_version(
            diagram_id=diagram_id,
            version_number=version_number,
            restored_by=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return VersionRestoreResponse(
        restored_version=restored_num,
        new_version_number=new_version.version_number,
        message=f"Restored to version {restored_num}",
    )
