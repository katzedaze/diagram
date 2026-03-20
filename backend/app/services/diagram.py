from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram
from app.repositories.diagram import DiagramRepository
from app.schemas.diagram import DiagramCreate, DiagramUpdate


class DiagramService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = DiagramRepository(session)

    async def create(self, user_id: uuid.UUID, payload: DiagramCreate) -> Diagram:
        return await self._repo.create(
            user_id=user_id,
            title=payload.title,
            diagram_type=payload.diagram_type.value,
            description=payload.description,
        )

    async def get(
        self, diagram_id: uuid.UUID, include_canvas: bool = False
    ) -> Diagram:
        diagram = await self._repo.get_by_id(diagram_id, include_canvas=include_canvas)
        if diagram is None:
            raise ValueError("Diagram not found")
        return diagram

    async def list(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        search: str | None = None,
        diagram_type: str | None = None,
        sort: str = "updated_at_desc",
    ) -> tuple[list[Diagram], int]:
        return await self._repo.list_by_user(
            user_id=user_id,
            page=page,
            limit=limit,
            search=search,
            diagram_type=diagram_type,
            sort=sort,
        )

    async def update(
        self, diagram_id: uuid.UUID, payload: DiagramUpdate
    ) -> Diagram:
        update_data = payload.model_dump(exclude_unset=True)
        if "diagram_type" in update_data and update_data["diagram_type"] is not None:
            update_data["diagram_type"] = update_data["diagram_type"].value
        diagram = await self._repo.update(diagram_id, **update_data)
        if diagram is None:
            raise ValueError("Diagram not found")
        return diagram

    async def delete(self, diagram_id: uuid.UUID) -> bool:
        deleted = await self._repo.soft_delete(diagram_id)
        if not deleted:
            raise ValueError("Diagram not found")
        return True

    async def duplicate(
        self, diagram_id: uuid.UUID, user_id: uuid.UUID
    ) -> Diagram:
        copy = await self._repo.duplicate(diagram_id, user_id)
        if copy is None:
            raise ValueError("Diagram not found")
        return copy

    async def save_canvas_full(
        self,
        diagram_id: uuid.UUID,
        nodes: list[dict],
        edges: list[dict],
    ) -> Diagram:
        diagram = await self._repo.replace_canvas(diagram_id, nodes, edges)
        if diagram is None:
            raise ValueError("Diagram not found")
        return diagram

    async def save_canvas_patch(
        self,
        diagram_id: uuid.UUID,
        nodes_added: list[dict] | None = None,
        nodes_updated: list[dict] | None = None,
        nodes_removed: list[uuid.UUID] | None = None,
        edges_added: list[dict] | None = None,
        edges_updated: list[dict] | None = None,
        edges_removed: list[uuid.UUID] | None = None,
    ) -> Diagram:
        diagram = await self._repo.patch_canvas(
            diagram_id,
            nodes_added=nodes_added,
            nodes_updated=nodes_updated,
            nodes_removed=nodes_removed,
            edges_added=edges_added,
            edges_updated=edges_updated,
            edges_removed=edges_removed,
        )
        if diagram is None:
            raise ValueError("Diagram not found")
        return diagram
