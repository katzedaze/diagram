from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.diagram import Diagram, DiagramEdge, DiagramNode


class DiagramRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    async def create(
        self,
        user_id: uuid.UUID,
        title: str = "Untitled",
        diagram_type: str = "generic",
        description: str | None = None,
        is_template: bool = False,
        template_id: uuid.UUID | None = None,
    ) -> Diagram:
        diagram = Diagram(
            user_id=user_id,
            title=title,
            diagram_type=diagram_type,
            description=description,
            is_template=is_template,
            template_id=template_id,
        )
        self._session.add(diagram)
        await self._session.flush()
        await self._session.refresh(diagram)
        return diagram

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_by_id(
        self,
        diagram_id: uuid.UUID,
        include_canvas: bool = False,
    ) -> Diagram | None:
        stmt = select(Diagram).where(
            Diagram.id == diagram_id,
            Diagram.is_deleted.is_(False),
        )
        if include_canvas:
            stmt = stmt.options(
                selectinload(Diagram.nodes),
                selectinload(Diagram.edges),
            )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        search: str | None = None,
        diagram_type: str | None = None,
        sort: str = "updated_at_desc",
    ) -> tuple[list[Diagram], int]:
        base = select(Diagram).where(
            Diagram.user_id == user_id,
            Diagram.is_deleted.is_(False),
            Diagram.is_template.is_(False),
        )

        if search:
            pattern = f"%{search}%"
            base = base.where(Diagram.title.ilike(pattern))

        if diagram_type:
            base = base.where(Diagram.diagram_type == diagram_type)

        # Count
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self._session.execute(count_stmt)).scalar_one()

        # Sort
        order_col, order_dir = self._parse_sort(sort)
        base = base.order_by(order_col.desc() if order_dir == "desc" else order_col.asc())

        # Paginate
        base = base.offset((page - 1) * limit).limit(limit)

        result = await self._session.execute(base)
        items = list(result.scalars().all())
        return items, total

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    async def update(self, diagram_id: uuid.UUID, **kwargs) -> Diagram | None:
        diagram = await self.get_by_id(diagram_id)
        if diagram is None:
            return None
        for key, value in kwargs.items():
            if hasattr(diagram, key):
                setattr(diagram, key, value)
        await self._session.flush()
        await self._session.refresh(diagram)
        return diagram

    # ------------------------------------------------------------------
    # Soft delete
    # ------------------------------------------------------------------

    async def soft_delete(self, diagram_id: uuid.UUID) -> bool:
        diagram = await self.get_by_id(diagram_id)
        if diagram is None:
            return False
        diagram.is_deleted = True
        await self._session.flush()
        return True

    # ------------------------------------------------------------------
    # Duplicate
    # ------------------------------------------------------------------

    async def duplicate(
        self,
        diagram_id: uuid.UUID,
        user_id: uuid.UUID,
        new_title: str | None = None,
    ) -> Diagram | None:
        original = await self.get_by_id(diagram_id, include_canvas=True)
        if original is None:
            return None

        copy = Diagram(
            user_id=user_id,
            title=new_title or f"{original.title} (copy)",
            diagram_type=original.diagram_type,
            description=original.description,
            template_id=original.template_id,
        )
        self._session.add(copy)
        await self._session.flush()

        # Map old node ids to new node ids for edge re-linking
        node_id_map: dict[uuid.UUID, uuid.UUID] = {}
        for node in original.nodes:
            new_node = DiagramNode(
                diagram_id=copy.id,
                type=node.type,
                position_x=node.position_x,
                position_y=node.position_y,
                width=node.width,
                height=node.height,
                data=node.data,
                style=node.style,
                z_index=node.z_index,
            )
            self._session.add(new_node)
            await self._session.flush()
            node_id_map[node.id] = new_node.id

        for edge in original.edges:
            new_source = node_id_map.get(edge.source_node_id)
            new_target = node_id_map.get(edge.target_node_id)
            if new_source is None or new_target is None:
                continue
            new_edge = DiagramEdge(
                diagram_id=copy.id,
                source_node_id=new_source,
                target_node_id=new_target,
                source_handle=edge.source_handle,
                target_handle=edge.target_handle,
                type=edge.type,
                data=edge.data,
                style=edge.style,
                animated=edge.animated,
            )
            self._session.add(new_edge)

        await self._session.flush()
        await self._session.refresh(copy)
        return copy

    # ------------------------------------------------------------------
    # Canvas operations
    # ------------------------------------------------------------------

    async def replace_canvas(
        self,
        diagram_id: uuid.UUID,
        nodes: list[dict],
        edges: list[dict],
    ) -> Diagram | None:
        diagram = await self.get_by_id(diagram_id, include_canvas=True)
        if diagram is None:
            return None

        # Remove existing
        for edge in list(diagram.edges):
            await self._session.delete(edge)
        for node in list(diagram.nodes):
            await self._session.delete(node)
        await self._session.flush()

        # Add new nodes
        node_id_map: dict[uuid.UUID | str, uuid.UUID] = {}
        for n in nodes:
            client_id = n.get("id")
            new_node = DiagramNode(
                diagram_id=diagram_id,
                type=n["type"],
                position_x=n.get("position_x", 0.0),
                position_y=n.get("position_y", 0.0),
                width=n.get("width", 150.0),
                height=n.get("height", 40.0),
                data=n.get("data", {}),
                style=n.get("style", {}),
                z_index=n.get("z_index", 0),
            )
            self._session.add(new_node)
            await self._session.flush()
            if client_id:
                node_id_map[client_id] = new_node.id

        # Add new edges
        for e in edges:
            src = e["source_node_id"]
            tgt = e["target_node_id"]
            resolved_src = node_id_map.get(src, src)
            resolved_tgt = node_id_map.get(tgt, tgt)
            new_edge = DiagramEdge(
                diagram_id=diagram_id,
                source_node_id=resolved_src,
                target_node_id=resolved_tgt,
                source_handle=e.get("source_handle"),
                target_handle=e.get("target_handle"),
                type=e.get("type", "bezier"),
                data=e.get("data", {}),
                style=e.get("style", {}),
                animated=e.get("animated", False),
            )
            self._session.add(new_edge)

        await self._session.flush()
        await self._session.refresh(diagram)
        return diagram

    async def patch_canvas(
        self,
        diagram_id: uuid.UUID,
        nodes_added: list[dict] | None = None,
        nodes_updated: list[dict] | None = None,
        nodes_removed: list[uuid.UUID] | None = None,
        edges_added: list[dict] | None = None,
        edges_updated: list[dict] | None = None,
        edges_removed: list[uuid.UUID] | None = None,
    ) -> Diagram | None:
        diagram = await self.get_by_id(diagram_id)
        if diagram is None:
            return None

        # Remove edges first (FK to nodes)
        for edge_id in (edges_removed or []):
            edge = await self._session.get(DiagramEdge, edge_id)
            if edge and edge.diagram_id == diagram_id:
                await self._session.delete(edge)

        # Remove nodes
        for node_id in (nodes_removed or []):
            node = await self._session.get(DiagramNode, node_id)
            if node and node.diagram_id == diagram_id:
                await self._session.delete(node)

        await self._session.flush()

        # Add nodes
        new_node_ids: dict[uuid.UUID | str, uuid.UUID] = {}
        for n in (nodes_added or []):
            client_id = n.get("id")
            new_node = DiagramNode(
                diagram_id=diagram_id,
                type=n["type"],
                position_x=n.get("position_x", 0.0),
                position_y=n.get("position_y", 0.0),
                width=n.get("width", 150.0),
                height=n.get("height", 40.0),
                data=n.get("data", {}),
                style=n.get("style", {}),
                z_index=n.get("z_index", 0),
            )
            self._session.add(new_node)
            await self._session.flush()
            if client_id:
                new_node_ids[client_id] = new_node.id

        # Update nodes
        for n in (nodes_updated or []):
            node = await self._session.get(DiagramNode, n["id"])
            if node and node.diagram_id == diagram_id:
                for key, value in n.items():
                    if key != "id" and hasattr(node, key):
                        setattr(node, key, value)

        # Add edges
        for e in (edges_added or []):
            src = e["source_node_id"]
            tgt = e["target_node_id"]
            resolved_src = new_node_ids.get(src, src)
            resolved_tgt = new_node_ids.get(tgt, tgt)
            new_edge = DiagramEdge(
                diagram_id=diagram_id,
                source_node_id=resolved_src,
                target_node_id=resolved_tgt,
                source_handle=e.get("source_handle"),
                target_handle=e.get("target_handle"),
                type=e.get("type", "bezier"),
                data=e.get("data", {}),
                style=e.get("style", {}),
                animated=e.get("animated", False),
            )
            self._session.add(new_edge)

        # Update edges
        for e in (edges_updated or []):
            edge = await self._session.get(DiagramEdge, e["id"])
            if edge and edge.diagram_id == diagram_id:
                for key, value in e.items():
                    if key != "id" and hasattr(edge, key):
                        setattr(edge, key, value)

        await self._session.flush()
        return diagram

    # ------------------------------------------------------------------
    # Snapshot helpers (used by version service)
    # ------------------------------------------------------------------

    async def get_current_snapshot(self, diagram_id: uuid.UUID) -> dict:
        diagram = await self.get_by_id(diagram_id, include_canvas=True)
        if not diagram:
            return {"nodes": [], "edges": []}
        nodes = [
            {
                "id": str(n.id),
                "type": n.type,
                "position_x": n.position_x,
                "position_y": n.position_y,
                "width": n.width,
                "height": n.height,
                "data": n.data,
                "style": n.style,
                "z_index": n.z_index,
            }
            for n in diagram.nodes
        ]
        edges = [
            {
                "id": str(e.id),
                "source_node_id": str(e.source_node_id),
                "target_node_id": str(e.target_node_id),
                "source_handle": e.source_handle,
                "target_handle": e.target_handle,
                "type": e.type,
                "data": e.data,
                "style": e.style,
                "animated": e.animated,
            }
            for e in diagram.edges
        ]
        return {"nodes": nodes, "edges": edges}

    async def restore_snapshot(
        self, diagram_id: uuid.UUID, snapshot: dict
    ) -> Diagram | None:
        return await self.replace_canvas(
            diagram_id,
            snapshot.get("nodes", []),
            snapshot.get("edges", []),
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_sort(sort: str):
        parts = sort.rsplit("_", 1)
        direction = "desc"
        field_name = sort
        if len(parts) == 2 and parts[1] in ("asc", "desc"):
            field_name, direction = parts
        # Handle combined field names like "updated_at"
        col = getattr(Diagram, field_name, None)
        if col is None:
            # Try common patterns
            if sort.startswith("updated_at"):
                col = Diagram.updated_at
                direction = "desc" if sort.endswith("desc") else "asc"
            elif sort.startswith("created_at"):
                col = Diagram.created_at
                direction = "desc" if sort.endswith("desc") else "asc"
            elif sort.startswith("title"):
                col = Diagram.title
                direction = "desc" if sort.endswith("desc") else "asc"
            else:
                col = Diagram.updated_at
        return col, direction
