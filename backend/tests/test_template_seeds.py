import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram
from app.models.user import User
from app.seeds.templates import (
    SYSTEM_USER_EMAIL,
    TEMPLATE_DEFINITIONS,
    seed_templates,
)


@pytest.mark.asyncio
async def test_seed_creates_system_user(db_session: AsyncSession):
    await seed_templates(db_session)
    stmt = select(User).where(User.email == SYSTEM_USER_EMAIL)
    result = await db_session.execute(stmt)
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.name == "System"
    assert user.provider == "system"


@pytest.mark.asyncio
async def test_seed_creates_all_templates(db_session: AsyncSession):
    created = await seed_templates(db_session)
    assert len(created) == len(TEMPLATE_DEFINITIONS)
    for t in created:
        assert t.is_template is True
        assert t.is_deleted is False


@pytest.mark.asyncio
async def test_seed_template_titles(db_session: AsyncSession):
    created = await seed_templates(db_session)
    titles = {t.title for t in created}
    expected_titles = {d["title"] for d in TEMPLATE_DEFINITIONS}
    assert titles == expected_titles


@pytest.mark.asyncio
async def test_seed_template_types(db_session: AsyncSession):
    created = await seed_templates(db_session)
    type_counts: dict[str, int] = {}
    for t in created:
        type_counts[t.diagram_type] = type_counts.get(t.diagram_type, 0) + 1
    assert type_counts == {"flowchart": 2, "erd": 2, "uml": 2, "network": 2}


@pytest.mark.asyncio
async def test_seed_creates_nodes_and_edges(db_session: AsyncSession):
    from sqlalchemy.orm import selectinload

    await seed_templates(db_session)
    stmt = (
        select(Diagram)
        .where(Diagram.is_template.is_(True))
        .options(
            selectinload(Diagram.nodes),
            selectinload(Diagram.edges),
        )
    )
    result = await db_session.execute(stmt)
    templates = list(result.scalars().all())

    for template in templates:
        defn = next(
            d for d in TEMPLATE_DEFINITIONS if d["title"] == template.title
        )
        assert len(template.nodes) == len(defn["nodes"])
        assert len(template.edges) == len(defn["edges"])


@pytest.mark.asyncio
async def test_seed_is_idempotent(db_session: AsyncSession):
    first_run = await seed_templates(db_session)
    assert len(first_run) == len(TEMPLATE_DEFINITIONS)

    second_run = await seed_templates(db_session)
    assert len(second_run) == 0

    # Total templates should still be the original count
    stmt = select(Diagram).where(
        Diagram.is_template.is_(True), Diagram.is_deleted.is_(False)
    )
    result = await db_session.execute(stmt)
    all_templates = list(result.scalars().all())
    assert len(all_templates) == len(TEMPLATE_DEFINITIONS)


@pytest.mark.asyncio
async def test_seed_reuses_existing_system_user(db_session: AsyncSession):
    # Pre-create system user
    user = User(
        email=SYSTEM_USER_EMAIL,
        name="System",
        provider="system",
        password_hash=None,
    )
    db_session.add(user)
    await db_session.flush()
    original_id = user.id

    await seed_templates(db_session)

    stmt = select(User).where(User.email == SYSTEM_USER_EMAIL)
    result = await db_session.execute(stmt)
    system_user = result.scalar_one()
    assert system_user.id == original_id
