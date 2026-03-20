from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.diagram import DiagramResponse
from app.schemas.template import (
    TemplateListResponse,
    TemplateResponse,
    TemplateSaveRequest,
    TemplateUseRequest,
)
from app.services.template import TemplateService

router = APIRouter(prefix="/api/templates", tags=["templates"])


def _get_service(db: AsyncSession = Depends(get_db)) -> TemplateService:
    return TemplateService(db)


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(_get_service),
):
    templates, system_count, user_count = await service.list_templates(
        current_user.id
    )
    return TemplateListResponse(
        items=[TemplateResponse.model_validate(t) for t in templates],
        system_count=system_count,
        user_count=user_count,
    )


@router.post(
    "",
    response_model=TemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def save_as_template(
    payload: TemplateSaveRequest,
    current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(_get_service),
):
    try:
        template = await service.save_as_template(
            diagram_id=payload.diagram_id,
            user_id=current_user.id,
            title=payload.title,
            description=payload.description,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source diagram not found",
        )
    return template


@router.post(
    "/{template_id}/use",
    response_model=DiagramResponse,
    status_code=status.HTTP_201_CREATED,
)
async def use_template(
    template_id: uuid.UUID,
    payload: TemplateUseRequest,
    current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(_get_service),
):
    try:
        diagram = await service.create_from_template(
            template_id=template_id,
            user_id=current_user.id,
            title=payload.title,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    return diagram


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(_get_service),
):
    try:
        await service.delete_template(template_id, current_user.id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
