from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.schemas.diagram import DiagramResponse
from app.services.import_service import ImportService

router = APIRouter(prefix="/api/diagrams", tags=["import"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/import", response_model=DiagramResponse, status_code=201)
async def import_diagram(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large (max 10MB)")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large (max 10MB)")

    service = ImportService(DiagramRepository(db))
    try:
        diagram = await service.import_file(
            user_id=current_user.id,
            filename=file.filename or "unknown.json",
            content=content,
        )
        return diagram
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(422, f"Failed to parse file: {e}")
