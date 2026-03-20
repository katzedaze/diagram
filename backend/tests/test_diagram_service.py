import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.diagram import DiagramCreate, DiagramType, DiagramUpdate
from app.services.diagram import DiagramService


def _make_diagram(**overrides):
    defaults = dict(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        title="Test",
        description=None,
        diagram_type="generic",
        thumbnail_url=None,
        is_template=False,
        template_id=None,
        is_deleted=False,
    )
    defaults.update(overrides)
    obj = MagicMock(**defaults)
    for k, v in defaults.items():
        setattr(obj, k, v)
    return obj


@pytest.fixture
def mock_repo():
    with patch(
        "app.services.diagram.DiagramRepository", autospec=True
    ) as cls:
        repo_instance = cls.return_value
        yield repo_instance


@pytest.fixture
def service(mock_repo) -> DiagramService:
    session = AsyncMock()
    svc = DiagramService(session)
    svc._repo = mock_repo
    return svc


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create(service: DiagramService, mock_repo):
    diagram = _make_diagram(title="New")
    mock_repo.create = AsyncMock(return_value=diagram)

    payload = DiagramCreate(title="New")
    result = await service.create(uuid.uuid4(), payload)

    assert result.title == "New"
    mock_repo.create.assert_awaited_once()


# ---------------------------------------------------------------------------
# Get
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_found(service: DiagramService, mock_repo):
    diagram = _make_diagram()
    mock_repo.get_by_id = AsyncMock(return_value=diagram)

    result = await service.get(diagram.id)
    assert result.id == diagram.id


@pytest.mark.asyncio
async def test_get_not_found(service: DiagramService, mock_repo):
    mock_repo.get_by_id = AsyncMock(return_value=None)

    with pytest.raises(ValueError, match="not found"):
        await service.get(uuid.uuid4())


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list(service: DiagramService, mock_repo):
    diagrams = [_make_diagram(), _make_diagram()]
    mock_repo.list_by_user = AsyncMock(return_value=(diagrams, 2))

    items, total = await service.list(uuid.uuid4())
    assert total == 2
    assert len(items) == 2


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update(service: DiagramService, mock_repo):
    diagram = _make_diagram(title="Updated")
    mock_repo.update = AsyncMock(return_value=diagram)

    payload = DiagramUpdate(title="Updated")
    result = await service.update(uuid.uuid4(), payload)
    assert result.title == "Updated"


@pytest.mark.asyncio
async def test_update_with_type(service: DiagramService, mock_repo):
    diagram = _make_diagram(diagram_type="erd")
    mock_repo.update = AsyncMock(return_value=diagram)

    payload = DiagramUpdate(diagram_type=DiagramType.erd)
    result = await service.update(uuid.uuid4(), payload)
    assert result.diagram_type == "erd"
    call_kwargs = mock_repo.update.call_args
    assert call_kwargs[1]["diagram_type"] == "erd"


@pytest.mark.asyncio
async def test_update_not_found(service: DiagramService, mock_repo):
    mock_repo.update = AsyncMock(return_value=None)

    with pytest.raises(ValueError, match="not found"):
        await service.update(uuid.uuid4(), DiagramUpdate(title="X"))


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete(service: DiagramService, mock_repo):
    mock_repo.soft_delete = AsyncMock(return_value=True)

    result = await service.delete(uuid.uuid4())
    assert result is True


@pytest.mark.asyncio
async def test_delete_not_found(service: DiagramService, mock_repo):
    mock_repo.soft_delete = AsyncMock(return_value=False)

    with pytest.raises(ValueError, match="not found"):
        await service.delete(uuid.uuid4())


# ---------------------------------------------------------------------------
# Duplicate
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_duplicate(service: DiagramService, mock_repo):
    copy = _make_diagram(title="Copy")
    mock_repo.duplicate = AsyncMock(return_value=copy)

    result = await service.duplicate(uuid.uuid4(), uuid.uuid4())
    assert result.title == "Copy"


@pytest.mark.asyncio
async def test_duplicate_not_found(service: DiagramService, mock_repo):
    mock_repo.duplicate = AsyncMock(return_value=None)

    with pytest.raises(ValueError, match="not found"):
        await service.duplicate(uuid.uuid4(), uuid.uuid4())
