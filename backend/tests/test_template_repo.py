import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.diagram import DiagramRepository
from app.repositories.template import TemplateRepository


@pytest_asyncio.fixture
async def repo(db_session: AsyncSession) -> TemplateRepository:
    return TemplateRepository(db_session)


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
async def test_list_templates_empty(
    repo: TemplateRepository, test_user_id: uuid.UUID
):
    templates = await repo.list_templates(user_id=test_user_id)
    assert templates == []


@pytest.mark.asyncio
async def test_list_templates_returns_user_templates(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    await diagram_repo.create(
        user_id=test_user_id, title="My Template", is_template=True
    )
    await diagram_repo.create(
        user_id=test_user_id, title="Not a template", is_template=False
    )
    templates = await repo.list_templates(user_id=test_user_id)
    assert len(templates) == 1
    assert templates[0].title == "My Template"


@pytest.mark.asyncio
async def test_list_templates_includes_system_and_user(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
    system_user: User,
):
    await diagram_repo.create(
        user_id=system_user.id, title="System Template", is_template=True
    )
    await diagram_repo.create(
        user_id=test_user_id, title="User Template", is_template=True
    )
    templates = await repo.list_templates(
        user_id=test_user_id, system_user_id=system_user.id
    )
    assert len(templates) == 2


@pytest.mark.asyncio
async def test_list_templates_excludes_deleted(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    t = await diagram_repo.create(
        user_id=test_user_id, title="Deleted Template", is_template=True
    )
    await diagram_repo.soft_delete(t.id)
    templates = await repo.list_templates(user_id=test_user_id)
    assert templates == []


# ---------------------------------------------------------------------------
# get_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    t = await diagram_repo.create(
        user_id=test_user_id, title="Template", is_template=True
    )
    result = await repo.get_template(t.id)
    assert result is not None
    assert result.title == "Template"


@pytest.mark.asyncio
async def test_get_template_not_found(repo: TemplateRepository):
    result = await repo.get_template(uuid.uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_get_template_rejects_non_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    d = await diagram_repo.create(
        user_id=test_user_id, title="Regular", is_template=False
    )
    result = await repo.get_template(d.id)
    assert result is None


# ---------------------------------------------------------------------------
# save_as_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_as_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    diagram = await diagram_repo.create(
        user_id=test_user_id, title="Original", description="Orig desc"
    )
    template = await repo.save_as_template(
        diagram.id, test_user_id, "My Template", description="Template desc"
    )
    assert template is not None
    assert template.is_template is True
    assert template.title == "My Template"
    assert template.description == "Template desc"
    assert template.template_id is None


@pytest.mark.asyncio
async def test_save_as_template_not_found(
    repo: TemplateRepository, test_user_id: uuid.UUID
):
    result = await repo.save_as_template(
        uuid.uuid4(), test_user_id, "Nothing"
    )
    assert result is None


# ---------------------------------------------------------------------------
# create_from_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_from_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    template = await diagram_repo.create(
        user_id=test_user_id, title="Template", is_template=True
    )
    diagram = await repo.create_from_template(
        template.id, test_user_id, "New Diagram"
    )
    assert diagram is not None
    assert diagram.is_template is False
    assert diagram.template_id == template.id
    assert diagram.title == "New Diagram"


@pytest.mark.asyncio
async def test_create_from_template_not_found(
    repo: TemplateRepository, test_user_id: uuid.UUID
):
    result = await repo.create_from_template(
        uuid.uuid4(), test_user_id, "Nothing"
    )
    assert result is None


@pytest.mark.asyncio
async def test_create_from_template_rejects_non_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    diagram = await diagram_repo.create(
        user_id=test_user_id, title="Regular", is_template=False
    )
    result = await repo.create_from_template(
        diagram.id, test_user_id, "From Regular"
    )
    assert result is None


# ---------------------------------------------------------------------------
# delete_template
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_template(
    repo: TemplateRepository,
    diagram_repo: DiagramRepository,
    test_user_id: uuid.UUID,
):
    template = await diagram_repo.create(
        user_id=test_user_id, title="To Delete", is_template=True
    )
    deleted = await repo.delete_template(template.id)
    assert deleted is True

    result = await repo.get_template(template.id)
    assert result is None


@pytest.mark.asyncio
async def test_delete_template_not_found(repo: TemplateRepository):
    deleted = await repo.delete_template(uuid.uuid4())
    assert deleted is False
