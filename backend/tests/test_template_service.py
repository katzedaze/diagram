import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.services.template import TemplateService


@pytest_asyncio.fixture
async def service(db_session: AsyncSession) -> TemplateService:
    return TemplateService(db_session)


@pytest_asyncio.fixture
async def diagram_repo(db_session: AsyncSession) -> DiagramRepository:
    return DiagramRepository(db_session)


@pytest_asyncio.fixture
async def system_user(db_session: AsyncSession) -> User:
    user = User(
        email="system@diagram.local",
        name="System",
        provider="email",
        password_hash="hashed",
    )
    db_session.add(user)
    await db_session.flush()
    return user


# ---------------------------------------------------------------------------
# list_templates
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_templates_counts(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
    system_user: User,
):
    await diagram_repo.create(
        user_id=system_user.id, title="System 1", is_template=True
    )
    await diagram_repo.create(
        user_id=system_user.id, title="System 2", is_template=True
    )
    await diagram_repo.create(
        user_id=test_user_id, title="User 1", is_template=True
    )

    templates, sys_count, usr_count = await service.list_templates(test_user_id)
    assert len(templates) == 3
    assert sys_count == 2
    assert usr_count == 1


@pytest.mark.asyncio
async def test_list_templates_no_system_user(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    await diagram_repo.create(
        user_id=test_user_id, title="User Template", is_template=True
    )
    templates, sys_count, usr_count = await service.list_templates(test_user_id)
    assert len(templates) == 1
    assert sys_count == 0
    assert usr_count == 1


# ---------------------------------------------------------------------------
# save_as_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_as_template(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    diagram = await diagram_repo.create(
        user_id=test_user_id, title="Original"
    )
    template = await service.save_as_template(
        diagram.id, test_user_id, "Template Title"
    )
    assert template.is_template is True
    assert template.title == "Template Title"


@pytest.mark.asyncio
async def test_save_as_template_not_found(
    service: TemplateService, test_user_id: uuid.UUID
):
    with pytest.raises(ValueError, match="Source diagram not found"):
        await service.save_as_template(uuid.uuid4(), test_user_id, "Nothing")


# ---------------------------------------------------------------------------
# create_from_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_from_template(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    template = await diagram_repo.create(
        user_id=test_user_id, title="Template", is_template=True
    )
    diagram = await service.create_from_template(
        template.id, test_user_id, "New Diagram"
    )
    assert diagram.is_template is False
    assert diagram.template_id == template.id


@pytest.mark.asyncio
async def test_create_from_template_not_found(
    service: TemplateService, test_user_id: uuid.UUID
):
    with pytest.raises(ValueError, match="Template not found"):
        await service.create_from_template(uuid.uuid4(), test_user_id, "X")


# ---------------------------------------------------------------------------
# delete_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_template_owner(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    template = await diagram_repo.create(
        user_id=test_user_id, title="My Tpl", is_template=True
    )
    result = await service.delete_template(template.id, test_user_id)
    assert result is True


@pytest.mark.asyncio
async def test_delete_template_not_found(
    service: TemplateService, test_user_id: uuid.UUID
):
    with pytest.raises(ValueError, match="Template not found"):
        await service.delete_template(uuid.uuid4(), test_user_id)


@pytest.mark.asyncio
async def test_delete_system_template_forbidden(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
    system_user: User,
):
    template = await diagram_repo.create(
        user_id=system_user.id, title="System", is_template=True
    )
    with pytest.raises(PermissionError, match="System templates cannot be deleted"):
        await service.delete_template(template.id, test_user_id)


@pytest.mark.asyncio
async def test_delete_template_not_owner(
    service: TemplateService,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
    db_session: AsyncSession,
):
    other_user = User(
        email="other@example.com",
        name="Other",
        provider="email",
        password_hash="hashed",
    )
    db_session.add(other_user)
    await db_session.flush()

    template = await diagram_repo.create(
        user_id=other_user.id, title="Other's Template", is_template=True
    )
    with pytest.raises(PermissionError, match="Not authorized"):
        await service.delete_template(template.id, test_user_id)
