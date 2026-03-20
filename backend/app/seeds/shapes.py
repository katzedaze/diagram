"""Seed shape library entries.

Creates shape definitions for all supported diagram types.
Idempotent: skips creation if a shape with the same name and diagram_type exists.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import ShapeLibrary

# Each entry: (diagram_type, name, icon, category, default_data, default_style)
SHAPE_DEFINITIONS: list[dict] = [
    # Flowchart shapes
    {
        "diagram_type": "flowchart",
        "name": "Process",
        "icon": "\u25AD",
        "category": "flowchart",
        "default_data": {"label": "Process"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "flowchart",
        "name": "Decision",
        "icon": "\u25C7",
        "category": "flowchart",
        "default_data": {"label": "Decision"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 0,
        },
    },
    {
        "diagram_type": "flowchart",
        "name": "Start/End",
        "icon": "\u2B2D",
        "category": "flowchart",
        "default_data": {"label": "Start"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 20,
        },
    },
    {
        "diagram_type": "flowchart",
        "name": "I/O",
        "icon": "\u25B1",
        "category": "flowchart",
        "default_data": {"label": "Input/Output"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "flowchart",
        "name": "Subprocess",
        "icon": "\u25A3",
        "category": "flowchart",
        "default_data": {"label": "Subprocess"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 2,
            "borderRadius": 4,
        },
    },
    # ERD shapes
    {
        "diagram_type": "erd",
        "name": "Entity",
        "icon": "\u25A4",
        "category": "erd",
        "default_data": {"label": "Entity", "columns": []},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "erd",
        "name": "Relationship",
        "icon": "\u25C6",
        "category": "erd",
        "default_data": {"label": "Relationship"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 0,
        },
    },
    # UML shapes
    {
        "diagram_type": "uml",
        "name": "Class",
        "icon": "\u25A6",
        "category": "uml",
        "default_data": {"label": "Class", "properties": [], "methods": []},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "uml",
        "name": "Actor",
        "icon": "\U0001F9D1",
        "category": "uml",
        "default_data": {"label": "Actor"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "uml",
        "name": "Lifeline",
        "icon": "\u23D0",
        "category": "uml",
        "default_data": {"label": "Lifeline"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "uml",
        "name": "Use Case",
        "icon": "\u2B2E",
        "category": "uml",
        "default_data": {"label": "Use Case"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 20,
        },
    },
    # Network shapes
    {
        "diagram_type": "network",
        "name": "Server",
        "icon": "\U0001F5A5",
        "category": "network",
        "default_data": {"label": "Server", "deviceType": "server"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "network",
        "name": "Database",
        "icon": "\U0001F5C4",
        "category": "network",
        "default_data": {"label": "Database", "deviceType": "database"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "network",
        "name": "Cloud",
        "icon": "\u2601",
        "category": "network",
        "default_data": {"label": "Cloud", "deviceType": "cloud"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 20,
        },
    },
    {
        "diagram_type": "network",
        "name": "Router",
        "icon": "\U0001F4E1",
        "category": "network",
        "default_data": {"label": "Router", "deviceType": "router"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "network",
        "name": "Firewall",
        "icon": "\U0001F6E1",
        "category": "network",
        "default_data": {"label": "Firewall", "deviceType": "firewall"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    # Generic shapes
    {
        "diagram_type": "generic",
        "name": "Rectangle",
        "icon": "\u25AD",
        "category": "generic",
        "default_data": {"label": "Rectangle"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
    {
        "diagram_type": "generic",
        "name": "Circle",
        "icon": "\u25CB",
        "category": "generic",
        "default_data": {"label": "Circle"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 9999,
        },
    },
    {
        "diagram_type": "generic",
        "name": "Diamond",
        "icon": "\u25C7",
        "category": "generic",
        "default_data": {"label": "Diamond"},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 0,
        },
    },
    {
        "diagram_type": "generic",
        "name": "Text",
        "icon": "T",
        "category": "generic",
        "default_data": {"label": "Text"},
        "default_style": {
            "backgroundColor": "transparent",
            "borderColor": "transparent",
            "borderWidth": 0,
            "borderRadius": 0,
        },
    },
    {
        "diagram_type": "generic",
        "name": "Image",
        "icon": "\U0001F5BC",
        "category": "generic",
        "default_data": {"label": "Image", "imageUrl": "", "altText": ""},
        "default_style": {
            "backgroundColor": "#ffffff",
            "borderColor": "#000000",
            "borderWidth": 1,
            "borderRadius": 4,
        },
    },
]


async def _shape_exists(
    session: AsyncSession, name: str, diagram_type: str
) -> bool:
    """Check if a shape with the given name and diagram_type already exists."""
    stmt = select(ShapeLibrary.id).where(
        ShapeLibrary.name == name,
        ShapeLibrary.diagram_type == diagram_type,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None


async def seed_shapes(session: AsyncSession) -> list[ShapeLibrary]:
    """Seed shape library entries. Idempotent -- skips existing shapes.

    Returns the list of newly created ShapeLibrary objects.
    """
    created: list[ShapeLibrary] = []

    for defn in SHAPE_DEFINITIONS:
        if await _shape_exists(session, defn["name"], defn["diagram_type"]):
            continue

        shape = ShapeLibrary(
            diagram_type=defn["diagram_type"],
            name=defn["name"],
            icon=defn["icon"],
            category=defn["category"],
            default_data=defn["default_data"],
            default_style=defn["default_style"],
        )
        session.add(shape)
        await session.flush()
        created.append(shape)

    return created
