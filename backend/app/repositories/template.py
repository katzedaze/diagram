from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram
from app.repositories.diagram import DiagramRepository

SYSTEM_USER_EMAIL = "system@diagram.local"


class TemplateRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._diagram_repo = DiagramRepository(session)

    async def list_templates(
        self,
        user_id: uuid.UUID | None = None,
        system_user_id: uuid.UUID | None = None,
    ) -> list[Diagram]:
        """Return all non-deleted templates visible to the user.

        Includes system templates (owned by system_user_id) and, if
        user_id is provided, that user's own templates.
        """
        stmt = select(Diagram).where(
            Diagram.is_template.is_(True),
            Diagram.is_deleted.is_(False),
        )

        if user_id is not None and system_user_id is not None:
            stmt = stmt.where(
                Diagram.user_id.in_([user_id, system_user_id])
            )
        elif user_id is not None:
            stmt = stmt.where(Diagram.user_id == user_id)
        elif system_user_id is not None:
            stmt = stmt.where(Diagram.user_id == system_user_id)

        stmt = stmt.order_by(Diagram.created_at.asc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_template(self, template_id: uuid.UUID) -> Diagram | None:
        """Return a single non-deleted template by ID."""
        stmt = select(Diagram).where(
            Diagram.id == template_id,
            Diagram.is_template.is_(True),
            Diagram.is_deleted.is_(False),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def save_as_template(
        self,
        diagram_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
        description: str | None = None,
    ) -> Diagram | None:
        """Duplicate an existing diagram as a template."""
        copy = await self._diagram_repo.duplicate(
            diagram_id, user_id, new_title=title
        )
        if copy is None:
            return None
        copy.is_template = True
        copy.template_id = None
        if description is not None:
            copy.description = description
        await self._session.flush()
        await self._session.refresh(copy)
        return copy

    async def create_from_template(
        self,
        template_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
    ) -> Diagram | None:
        """Create a regular diagram from a template."""
        template = await self.get_template(template_id)
        if template is None:
            return None

        copy = await self._diagram_repo.duplicate(
            template_id, user_id, new_title=title
        )
        if copy is None:
            return None
        copy.is_template = False
        copy.template_id = template_id
        await self._session.flush()
        await self._session.refresh(copy)
        return copy

    async def delete_template(self, template_id: uuid.UUID) -> bool:
        """Soft-delete a template."""
        template = await self.get_template(template_id)
        if template is None:
            return False
        template.is_deleted = True
        await self._session.flush()
        return True
