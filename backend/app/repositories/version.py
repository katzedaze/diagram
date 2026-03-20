from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import DiagramVersion


class VersionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_snapshot(
        self,
        diagram_id: uuid.UUID,
        snapshot: dict,
        created_by: uuid.UUID,
        diff: dict | None = None,
        label: str | None = None,
    ) -> DiagramVersion:
        next_version = await self._next_version_number(diagram_id)
        version = DiagramVersion(
            diagram_id=diagram_id,
            version_number=next_version,
            snapshot=snapshot,
            diff=diff,
            label=label,
            created_by=created_by,
        )
        self._session.add(version)
        await self._session.flush()
        await self._session.refresh(version)
        return version

    async def list_versions(
        self,
        diagram_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DiagramVersion]:
        stmt = (
            select(DiagramVersion)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(DiagramVersion.version_number.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_version_number(
        self,
        diagram_id: uuid.UUID,
        version_number: int,
    ) -> DiagramVersion | None:
        stmt = select(DiagramVersion).where(
            DiagramVersion.diagram_id == diagram_id,
            DiagramVersion.version_number == version_number,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_version(
        self, diagram_id: uuid.UUID
    ) -> DiagramVersion | None:
        stmt = (
            select(DiagramVersion)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(DiagramVersion.version_number.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def prune_old_snapshots(
        self,
        diagram_id: uuid.UUID,
        keep_latest: int = 100,
    ) -> int:
        """Nullify snapshot on old versions beyond keep_latest, keeping diff."""
        # Find the cutoff version number
        stmt = (
            select(DiagramVersion.version_number)
            .where(DiagramVersion.diagram_id == diagram_id)
            .order_by(DiagramVersion.version_number.desc())
            .offset(keep_latest)
            .limit(1)
        )
        result = await self._session.execute(stmt)
        cutoff = result.scalar_one_or_none()
        if cutoff is None:
            return 0

        update_stmt = (
            update(DiagramVersion)
            .where(
                DiagramVersion.diagram_id == diagram_id,
                DiagramVersion.version_number <= cutoff,
                DiagramVersion.snapshot.isnot(None),
            )
            .values(snapshot=None)
        )
        result = await self._session.execute(update_stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[return-value]

    async def _next_version_number(self, diagram_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(DiagramVersion.version_number), 0)).where(
            DiagramVersion.diagram_id == diagram_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one() + 1
