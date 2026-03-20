"""Seed system templates.

Creates 8 preset templates (2 per diagram type) owned by a system user.
Idempotent: skips creation if templates with matching titles already exist.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram, DiagramEdge, DiagramNode
from app.models.user import User

SYSTEM_USER_EMAIL = "system@diagram.local"
SYSTEM_USER_NAME = "System"

# Each template definition: (title, description, diagram_type, nodes, edges)
# Nodes: list of (type, x, y, w, h, data)
# Edges: list of (source_index, target_index, type, data)  -- indices into nodes list

TEMPLATE_DEFINITIONS: list[dict] = [
    # -----------------------------------------------------------------------
    # Flowchart templates
    # -----------------------------------------------------------------------
    {
        "title": "Basic Flowchart",
        "description": "A simple Start -> Process -> Decision -> End flowchart",
        "diagram_type": "flowchart",
        "nodes": [
            {"type": "ellipse", "x": 300, "y": 50, "w": 120, "h": 50,
             "data": {"label": "Start"}},
            {"type": "rectangle", "x": 300, "y": 160, "w": 150, "h": 60,
             "data": {"label": "Process"}},
            {"type": "diamond", "x": 300, "y": 290, "w": 140, "h": 80,
             "data": {"label": "Decision"}},
            {"type": "rectangle", "x": 500, "y": 290, "w": 150, "h": 60,
             "data": {"label": "Alternative"}},
            {"type": "ellipse", "x": 300, "y": 440, "w": 120, "h": 50,
             "data": {"label": "End"}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "smoothstep", "data": {}},
            {"src": 1, "tgt": 2, "type": "smoothstep", "data": {}},
            {"src": 2, "tgt": 4, "type": "smoothstep",
             "data": {"label": "Yes"}},
            {"src": 2, "tgt": 3, "type": "smoothstep",
             "data": {"label": "No"}},
            {"src": 3, "tgt": 1, "type": "smoothstep", "data": {}},
        ],
    },
    {
        "title": "Approval Workflow",
        "description": "Request -> Review -> Approve/Reject workflow",
        "diagram_type": "flowchart",
        "nodes": [
            {"type": "ellipse", "x": 300, "y": 50, "w": 140, "h": 50,
             "data": {"label": "Submit Request"}},
            {"type": "rectangle", "x": 300, "y": 160, "w": 150, "h": 60,
             "data": {"label": "Manager Review"}},
            {"type": "diamond", "x": 300, "y": 290, "w": 140, "h": 80,
             "data": {"label": "Approved?"}},
            {"type": "rectangle", "x": 120, "y": 420, "w": 150, "h": 60,
             "data": {"label": "Approved"}},
            {"type": "rectangle", "x": 480, "y": 420, "w": 150, "h": 60,
             "data": {"label": "Rejected"}},
            {"type": "ellipse", "x": 300, "y": 540, "w": 140, "h": 50,
             "data": {"label": "Notify Requester"}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "smoothstep", "data": {}},
            {"src": 1, "tgt": 2, "type": "smoothstep", "data": {}},
            {"src": 2, "tgt": 3, "type": "smoothstep",
             "data": {"label": "Yes"}},
            {"src": 2, "tgt": 4, "type": "smoothstep",
             "data": {"label": "No"}},
            {"src": 3, "tgt": 5, "type": "smoothstep", "data": {}},
            {"src": 4, "tgt": 5, "type": "smoothstep", "data": {}},
        ],
    },
    # -----------------------------------------------------------------------
    # ERD templates
    # -----------------------------------------------------------------------
    {
        "title": "Simple ER Diagram",
        "description": "Users and Orders entity relationship",
        "diagram_type": "erd",
        "nodes": [
            {"type": "rectangle", "x": 100, "y": 100, "w": 200, "h": 120,
             "data": {"label": "Users", "fields": [
                 "id: UUID (PK)", "name: VARCHAR", "email: VARCHAR",
                 "created_at: TIMESTAMP"]}},
            {"type": "rectangle", "x": 450, "y": 100, "w": 200, "h": 120,
             "data": {"label": "Orders", "fields": [
                 "id: UUID (PK)", "user_id: UUID (FK)", "total: DECIMAL",
                 "status: VARCHAR"]}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "straight",
             "data": {"label": "1:N"}},
        ],
    },
    {
        "title": "Database Schema",
        "description": "Products, Categories, Orders, and OrderItems",
        "diagram_type": "erd",
        "nodes": [
            {"type": "rectangle", "x": 100, "y": 50, "w": 200, "h": 100,
             "data": {"label": "Categories", "fields": [
                 "id: UUID (PK)", "name: VARCHAR", "description: TEXT"]}},
            {"type": "rectangle", "x": 400, "y": 50, "w": 200, "h": 120,
             "data": {"label": "Products", "fields": [
                 "id: UUID (PK)", "category_id: UUID (FK)",
                 "name: VARCHAR", "price: DECIMAL"]}},
            {"type": "rectangle", "x": 100, "y": 280, "w": 200, "h": 120,
             "data": {"label": "Orders", "fields": [
                 "id: UUID (PK)", "customer_name: VARCHAR",
                 "total: DECIMAL", "created_at: TIMESTAMP"]}},
            {"type": "rectangle", "x": 400, "y": 280, "w": 200, "h": 120,
             "data": {"label": "OrderItems", "fields": [
                 "id: UUID (PK)", "order_id: UUID (FK)",
                 "product_id: UUID (FK)", "quantity: INT"]}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "straight",
             "data": {"label": "1:N"}},
            {"src": 2, "tgt": 3, "type": "straight",
             "data": {"label": "1:N"}},
            {"src": 1, "tgt": 3, "type": "straight",
             "data": {"label": "1:N"}},
        ],
    },
    # -----------------------------------------------------------------------
    # UML templates
    # -----------------------------------------------------------------------
    {
        "title": "Class Diagram",
        "description": "Animal -> Dog/Cat inheritance hierarchy",
        "diagram_type": "uml",
        "nodes": [
            {"type": "rectangle", "x": 250, "y": 50, "w": 200, "h": 100,
             "data": {"label": "Animal", "stereotype": "abstract",
                      "attributes": ["- name: String", "- age: Int"],
                      "methods": ["+ speak(): String", "+ move(): void"]}},
            {"type": "rectangle", "x": 80, "y": 250, "w": 200, "h": 100,
             "data": {"label": "Dog",
                      "attributes": ["- breed: String"],
                      "methods": ["+ speak(): String", "+ fetch(): void"]}},
            {"type": "rectangle", "x": 420, "y": 250, "w": 200, "h": 100,
             "data": {"label": "Cat",
                      "attributes": ["- indoor: Boolean"],
                      "methods": ["+ speak(): String", "+ purr(): void"]}},
        ],
        "edges": [
            {"src": 1, "tgt": 0, "type": "straight",
             "data": {"label": "extends"}},
            {"src": 2, "tgt": 0, "type": "straight",
             "data": {"label": "extends"}},
        ],
    },
    {
        "title": "Use Case Diagram",
        "description": "User interactions: Login, Register, Dashboard",
        "diagram_type": "uml",
        "nodes": [
            {"type": "ellipse", "x": 100, "y": 200, "w": 80, "h": 80,
             "data": {"label": "User", "stereotype": "actor"}},
            {"type": "ellipse", "x": 350, "y": 80, "w": 160, "h": 60,
             "data": {"label": "Login"}},
            {"type": "ellipse", "x": 350, "y": 200, "w": 160, "h": 60,
             "data": {"label": "Register"}},
            {"type": "ellipse", "x": 350, "y": 320, "w": 160, "h": 60,
             "data": {"label": "View Dashboard"}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "straight", "data": {}},
            {"src": 0, "tgt": 2, "type": "straight", "data": {}},
            {"src": 0, "tgt": 3, "type": "straight", "data": {}},
        ],
    },
    # -----------------------------------------------------------------------
    # Network templates
    # -----------------------------------------------------------------------
    {
        "title": "Network Topology",
        "description": "Router connected to Server, Database, and Cloud",
        "diagram_type": "network",
        "nodes": [
            {"type": "rectangle", "x": 300, "y": 50, "w": 140, "h": 60,
             "data": {"label": "Internet", "icon": "cloud"}},
            {"type": "rectangle", "x": 300, "y": 180, "w": 140, "h": 60,
             "data": {"label": "Router", "icon": "router"}},
            {"type": "rectangle", "x": 100, "y": 320, "w": 140, "h": 60,
             "data": {"label": "Web Server", "icon": "server"}},
            {"type": "rectangle", "x": 300, "y": 320, "w": 140, "h": 60,
             "data": {"label": "App Server", "icon": "server"}},
            {"type": "rectangle", "x": 500, "y": 320, "w": 140, "h": 60,
             "data": {"label": "Database", "icon": "database"}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "straight", "data": {}},
            {"src": 1, "tgt": 2, "type": "straight", "data": {}},
            {"src": 1, "tgt": 3, "type": "straight", "data": {}},
            {"src": 1, "tgt": 4, "type": "straight", "data": {}},
            {"src": 3, "tgt": 4, "type": "straight", "data": {}},
        ],
    },
    {
        "title": "Server Infrastructure",
        "description": "Firewall -> Load Balancer -> Servers -> Database",
        "diagram_type": "network",
        "nodes": [
            {"type": "rectangle", "x": 300, "y": 30, "w": 160, "h": 60,
             "data": {"label": "Firewall", "icon": "firewall"}},
            {"type": "rectangle", "x": 300, "y": 150, "w": 160, "h": 60,
             "data": {"label": "Load Balancer", "icon": "loadbalancer"}},
            {"type": "rectangle", "x": 120, "y": 280, "w": 150, "h": 60,
             "data": {"label": "Server 1", "icon": "server"}},
            {"type": "rectangle", "x": 340, "y": 280, "w": 150, "h": 60,
             "data": {"label": "Server 2", "icon": "server"}},
            {"type": "rectangle", "x": 560, "y": 280, "w": 150, "h": 60,
             "data": {"label": "Server 3", "icon": "server"}},
            {"type": "rectangle", "x": 300, "y": 410, "w": 160, "h": 60,
             "data": {"label": "Database Cluster", "icon": "database"}},
        ],
        "edges": [
            {"src": 0, "tgt": 1, "type": "straight", "data": {}},
            {"src": 1, "tgt": 2, "type": "straight", "data": {}},
            {"src": 1, "tgt": 3, "type": "straight", "data": {}},
            {"src": 1, "tgt": 4, "type": "straight", "data": {}},
            {"src": 2, "tgt": 5, "type": "straight", "data": {}},
            {"src": 3, "tgt": 5, "type": "straight", "data": {}},
            {"src": 4, "tgt": 5, "type": "straight", "data": {}},
        ],
    },
]


async def _get_or_create_system_user(session: AsyncSession) -> User:
    """Return the system user, creating it if it doesn't exist."""
    stmt = select(User).where(User.email == SYSTEM_USER_EMAIL)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if user is not None:
        return user

    user = User(
        email=SYSTEM_USER_EMAIL,
        name=SYSTEM_USER_NAME,
        provider="system",
        password_hash=None,
    )
    session.add(user)
    await session.flush()
    return user


async def _template_exists(
    session: AsyncSession, title: str, user_id: uuid.UUID
) -> bool:
    """Check if a template with the given title already exists for the user."""
    stmt = select(Diagram.id).where(
        Diagram.title == title,
        Diagram.user_id == user_id,
        Diagram.is_template.is_(True),
        Diagram.is_deleted.is_(False),
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None


async def seed_templates(session: AsyncSession) -> list[Diagram]:
    """Seed system templates. Idempotent -- skips existing templates.

    Returns the list of newly created template Diagram objects.
    """
    system_user = await _get_or_create_system_user(session)
    created: list[Diagram] = []

    for defn in TEMPLATE_DEFINITIONS:
        if await _template_exists(session, defn["title"], system_user.id):
            continue

        diagram = Diagram(
            user_id=system_user.id,
            title=defn["title"],
            description=defn["description"],
            diagram_type=defn["diagram_type"],
            is_template=True,
        )
        session.add(diagram)
        await session.flush()

        # Create nodes and keep an index -> id mapping for edges
        node_ids: list[uuid.UUID] = []
        for node_def in defn["nodes"]:
            node = DiagramNode(
                diagram_id=diagram.id,
                type=node_def["type"],
                position_x=node_def["x"],
                position_y=node_def["y"],
                width=node_def["w"],
                height=node_def["h"],
                data=node_def.get("data", {}),
            )
            session.add(node)
            await session.flush()
            node_ids.append(node.id)

        for edge_def in defn["edges"]:
            edge = DiagramEdge(
                diagram_id=diagram.id,
                source_node_id=node_ids[edge_def["src"]],
                target_node_id=node_ids[edge_def["tgt"]],
                type=edge_def.get("type", "bezier"),
                data=edge_def.get("data", {}),
            )
            session.add(edge)

        await session.flush()
        await session.refresh(diagram)
        created.append(diagram)

    return created
