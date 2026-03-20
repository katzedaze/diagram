from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram
from app.models.user import User
from app.repositories.template import SYSTEM_USER_EMAIL, TemplateRepository


class TemplateService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = TemplateRepository(session)

    async def _get_system_user_id(self) -> uuid.UUID | None:
        stmt = select(User).where(User.email == SYSTEM_USER_EMAIL)
        result = await self._session.execute(stmt)
        user = result.scalar_one_or_none()
        return user.id if user else None

    async def list_templates(
        self, user_id: uuid.UUID
    ) -> tuple[list[Diagram], int, int]:
        """Return (templates, system_count, user_count)."""
        system_user_id = await self._get_system_user_id()
        templates = await self._repo.list_templates(
            user_id=user_id, system_user_id=system_user_id
        )

        system_count = 0
        user_count = 0
        for t in templates:
            if system_user_id and t.user_id == system_user_id:
                system_count += 1
            else:
                user_count += 1

        return templates, system_count, user_count

    async def save_as_template(
        self,
        diagram_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
        description: str | None = None,
    ) -> Diagram:
        template = await self._repo.save_as_template(
            diagram_id=diagram_id,
            user_id=user_id,
            title=title,
            description=description,
        )
        if template is None:
            raise ValueError("Source diagram not found")
        return template

    async def create_from_template(
        self,
        template_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
    ) -> Diagram:
        diagram = await self._repo.create_from_template(
            template_id=template_id,
            user_id=user_id,
            title=title,
        )
        if diagram is None:
            raise ValueError("Template not found")
        return diagram

    async def delete_template(
        self,
        template_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> bool:
        """Delete a template. Only the owner can delete; system templates cannot be deleted."""
        template = await self._repo.get_template(template_id)
        if template is None:
            raise ValueError("Template not found")

        system_user_id = await self._get_system_user_id()
        if system_user_id and template.user_id == system_user_id:
            raise PermissionError("System templates cannot be deleted")

        if template.user_id != user_id:
            raise PermissionError("Not authorized to delete this template")

        return await self._repo.delete_template(template_id)
