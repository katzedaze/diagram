from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_diagram_owner
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.services.export import ExportService
from app.services.pdf_export import generate_diagram_pdf

router = APIRouter(
    prefix="/api/diagrams/{diagram_id}/export",
    tags=["export"],
)


@router.post("")
async def export_diagram(
    diagram_id: uuid.UUID,
    format: str = Query(..., description="Export format: json, mermaid, plantuml, pdf"),
    current_user: User = Depends(get_current_user),
    _owner: None = Depends(verify_diagram_owner),
    db: AsyncSession = Depends(get_db),
):
    service = ExportService(DiagramRepository(db))

    if format == "json":
        data = await service.export_json(diagram_id)
        return JSONResponse(content=data)
    elif format == "mermaid":
        data = await service.export_json(diagram_id)
        code = service.export_mermaid(data)
        return PlainTextResponse(content=code, media_type="text/plain")
    elif format == "plantuml":
        data = await service.export_json(diagram_id)
        code = service.export_plantuml(data)
        return PlainTextResponse(content=code, media_type="text/plain")
    elif format == "pdf":
        data = await service.export_json(diagram_id)
        pdf_bytes = generate_diagram_pdf(data)
        filename = data.get("title", "diagram").replace('"', "'")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}.pdf"'
            },
        )
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")
