import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.diagram import DiagramRepository


@pytest_asyncio.fixture
async def repo(db_session: AsyncSession) -> DiagramRepository:
    return DiagramRepository(db_session)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_default(repo: DiagramRepository, test_user_id: uuid.UUID):
    diagram = await repo.create(user_id=test_user_id, title="Test Diagram")
    assert diagram.id is not None
    assert diagram.title == "Test Diagram"
    assert diagram.diagram_type == "generic"
    assert diagram.is_deleted is False


@pytest.mark.asyncio
async def test_create_with_type(repo: DiagramRepository, test_user_id: uuid.UUID):
    diagram = await repo.create(
        user_id=test_user_id, title="ERD", diagram_type="erd", description="Desc"
    )
    assert diagram.diagram_type == "erd"
    assert diagram.description == "Desc"


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_by_id(repo: DiagramRepository, test_user_id: uuid.UUID):
    diagram = await repo.create(user_id=test_user_id, title="Find Me")
    fetched = await repo.get_by_id(diagram.id)
    assert fetched is not None
    assert fetched.title == "Find Me"


@pytest.mark.asyncio
async def test_get_by_id_not_found(repo: DiagramRepository):
    fetched = await repo.get_by_id(uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_get_by_id_excludes_deleted(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    diagram = await repo.create(user_id=test_user_id, title="Deleted")
    await repo.soft_delete(diagram.id)
    fetched = await repo.get_by_id(diagram.id)
    assert fetched is None


# ---------------------------------------------------------------------------
# List / pagination / search / filter
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_by_user_pagination(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    for i in range(5):
        await repo.create(user_id=test_user_id, title=f"Diagram {i}")

    items, total = await repo.list_by_user(test_user_id, page=1, limit=2)
    assert total == 5
    assert len(items) == 2

    items2, _ = await repo.list_by_user(test_user_id, page=3, limit=2)
    assert len(items2) == 1


@pytest.mark.asyncio
async def test_list_by_user_search(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    await repo.create(user_id=test_user_id, title="Alpha diagram")
    await repo.create(user_id=test_user_id, title="Beta diagram")
    await repo.create(user_id=test_user_id, title="Gamma chart")

    items, total = await repo.list_by_user(test_user_id, search="diagram")
    assert total == 2


@pytest.mark.asyncio
async def test_list_by_user_filter_type(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    await repo.create(user_id=test_user_id, title="A", diagram_type="erd")
    await repo.create(user_id=test_user_id, title="B", diagram_type="uml")
    await repo.create(user_id=test_user_id, title="C", diagram_type="erd")

    items, total = await repo.list_by_user(test_user_id, diagram_type="erd")
    assert total == 2


@pytest.mark.asyncio
async def test_list_excludes_deleted(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    d = await repo.create(user_id=test_user_id, title="Will delete")
    await repo.create(user_id=test_user_id, title="Keep")
    await repo.soft_delete(d.id)

    items, total = await repo.list_by_user(test_user_id)
    assert total == 1


@pytest.mark.asyncio
async def test_list_excludes_templates(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    await repo.create(user_id=test_user_id, title="Normal")
    await repo.create(user_id=test_user_id, title="Template", is_template=True)

    items, total = await repo.list_by_user(test_user_id)
    assert total == 1


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update(repo: DiagramRepository, test_user_id: uuid.UUID):
    diagram = await repo.create(user_id=test_user_id, title="Original")
    updated = await repo.update(diagram.id, title="Updated", description="New desc")
    assert updated is not None
    assert updated.title == "Updated"
    assert updated.description == "New desc"


@pytest.mark.asyncio
async def test_update_not_found(repo: DiagramRepository):
    result = await repo.update(uuid.uuid4(), title="Nothing")
    assert result is None


# ---------------------------------------------------------------------------
# Soft delete
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_soft_delete(repo: DiagramRepository, test_user_id: uuid.UUID):
    diagram = await repo.create(user_id=test_user_id, title="Delete me")
    deleted = await repo.soft_delete(diagram.id)
    assert deleted is True

    fetched = await repo.get_by_id(diagram.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_soft_delete_not_found(repo: DiagramRepository):
    result = await repo.soft_delete(uuid.uuid4())
    assert result is False


# ---------------------------------------------------------------------------
# Duplicate
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_duplicate(repo: DiagramRepository, test_user_id: uuid.UUID):
    original = await repo.create(
        user_id=test_user_id, title="Original", description="Desc"
    )
    copy = await repo.duplicate(original.id, test_user_id)
    assert copy is not None
    assert copy.id != original.id
    assert copy.title == "Original (copy)"
    assert copy.description == "Desc"


@pytest.mark.asyncio
async def test_duplicate_with_title(
    repo: DiagramRepository, test_user_id: uuid.UUID
):
    original = await repo.create(user_id=test_user_id, title="Original")
    copy = await repo.duplicate(original.id, test_user_id, new_title="My Copy")
    assert copy is not None
    assert copy.title == "My Copy"


@pytest.mark.asyncio
async def test_duplicate_not_found(repo: DiagramRepository, test_user_id: uuid.UUID):
    result = await repo.duplicate(uuid.uuid4(), test_user_id)
    assert result is None
