import subprocess

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.canvas import router as canvas_router
from app.api.diagrams import router as diagrams_router
from app.api.exports import router as exports_router
from app.api.imports import router as imports_router
from app.api.templates import router as templates_router
from app.api.versions import router as versions_router
from app.core.config import settings


def _run_migrations() -> None:
    """Run Alembic migrations on startup so the schema is always up to date."""
    try:
        subprocess.run(
            ["alembic", "upgrade", "head"],
            check=True,
            capture_output=True,
            text=True,
        )
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning("Auto-migration failed: %s", exc)


_run_migrations()

app = FastAPI(title="Diagram Tool API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(diagrams_router)
app.include_router(canvas_router)
app.include_router(exports_router)
app.include_router(imports_router)
app.include_router(templates_router)
app.include_router(versions_router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
