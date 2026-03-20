import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import Diagram, DiagramEdge, DiagramNode
from app.repositories.diagram import DiagramRepository
from app.services.export import ExportService

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def diagram_with_canvas(db_session: AsyncSession, test_user_id: uuid.UUID):
    """Create a diagram with nodes and edges for export tests."""
    repo = DiagramRepository(db_session)
    diagram = await repo.create(
        user_id=test_user_id,
        title="Test Flowchart",
        diagram_type="flowchart",
        description="A test diagram",
    )
    n1 = DiagramNode(
        diagram_id=diagram.id,
        type="process",
        position_x=100,
        position_y=100,
        data={"label": "Start Process"},
    )
    n2 = DiagramNode(
        diagram_id=diagram.id,
        type="decision",
        position_x=100,
        position_y=200,
        data={"label": "Is Valid"},
    )
    n3 = DiagramNode(
        diagram_id=diagram.id,
        type="process",
        position_x=100,
        position_y=300,
        data={"label": "End Process"},
    )
    db_session.add_all([n1, n2, n3])
    await db_session.flush()

    e1 = DiagramEdge(
        diagram_id=diagram.id,
        source_node_id=n1.id,
        target_node_id=n2.id,
        type="bezier",
        data={"label": "next"},
    )
    e2 = DiagramEdge(
        diagram_id=diagram.id,
        source_node_id=n2.id,
        target_node_id=n3.id,
        type="bezier",
        data={"label": "yes"},
    )
    db_session.add_all([e1, e2])
    await db_session.flush()
    return diagram


@pytest_asyncio.fixture
async def erd_diagram(db_session: AsyncSession, test_user_id: uuid.UUID):
    """Create an ERD diagram for export tests."""
    repo = DiagramRepository(db_session)
    diagram = await repo.create(
        user_id=test_user_id,
        title="Test ERD",
        diagram_type="erd",
    )
    n1 = DiagramNode(
        diagram_id=diagram.id,
        type="entity",
        data={
            "label": "Users",
            "fields": [
                {"name": "id", "type": "uuid", "pk": True},
                {"name": "name", "type": "string"},
            ],
        },
    )
    n2 = DiagramNode(
        diagram_id=diagram.id,
        type="entity",
        data={
            "label": "Orders",
            "fields": [
                {"name": "id", "type": "uuid", "pk": True},
                {"name": "user_id", "type": "uuid"},
            ],
        },
    )
    db_session.add_all([n1, n2])
    await db_session.flush()

    e1 = DiagramEdge(
        diagram_id=diagram.id,
        source_node_id=n1.id,
        target_node_id=n2.id,
        type="relation",
        data={"label": "has", "cardinality": "||--o{"},
    )
    db_session.add(e1)
    await db_session.flush()
    return diagram


@pytest_asyncio.fixture
async def uml_diagram(db_session: AsyncSession, test_user_id: uuid.UUID):
    """Create a UML class diagram for export tests."""
    repo = DiagramRepository(db_session)
    diagram = await repo.create(
        user_id=test_user_id,
        title="Test UML",
        diagram_type="uml",
    )
    n1 = DiagramNode(
        diagram_id=diagram.id,
        type="class",
        data={
            "label": "User",
            "attributes": ["name", "email"],
            "methods": ["save", "delete"],
        },
    )
    n2 = DiagramNode(
        diagram_id=diagram.id,
        type="class",
        data={
            "label": "Order",
            "attributes": ["total"],
            "methods": ["submit"],
        },
    )
    db_session.add_all([n1, n2])
    await db_session.flush()

    e1 = DiagramEdge(
        diagram_id=diagram.id,
        source_node_id=n1.id,
        target_node_id=n2.id,
        type="association",
        data={"relationship": "-->"},
    )
    db_session.add(e1)
    await db_session.flush()
    return diagram


@pytest_asyncio.fixture
async def network_diagram(db_session: AsyncSession, test_user_id: uuid.UUID):
    """Create a network diagram for export tests."""
    repo = DiagramRepository(db_session)
    diagram = await repo.create(
        user_id=test_user_id,
        title="Test Network",
        diagram_type="network",
    )
    n1 = DiagramNode(
        diagram_id=diagram.id,
        type="node",
        data={"label": "Web Server"},
    )
    n2 = DiagramNode(
        diagram_id=diagram.id,
        type="database",
        data={"label": "PostgreSQL"},
    )
    db_session.add_all([n1, n2])
    await db_session.flush()

    e1 = DiagramEdge(
        diagram_id=diagram.id,
        source_node_id=n1.id,
        target_node_id=n2.id,
        type="connection",
        data={},
    )
    db_session.add(e1)
    await db_session.flush()
    return diagram


class TestExportJSON:
    async def test_export_json_returns_diagram_data(
        self, db_session, diagram_with_canvas
    ):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)

        assert data["title"] == "Test Flowchart"
        assert data["description"] == "A test diagram"
        assert data["diagram_type"] == "flowchart"
        assert len(data["nodes"]) == 3
        assert len(data["edges"]) == 2

    async def test_export_json_not_found(self, db_session):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        with pytest.raises(ValueError, match="Diagram not found"):
            await service.export_json(uuid.uuid4())


class TestExportMermaidFlowchart:
    async def test_flowchart_contains_graph_td(self, db_session, diagram_with_canvas):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        mermaid = service.export_mermaid(data)

        assert mermaid.startswith("graph TD")

    async def test_flowchart_contains_nodes(self, db_session, diagram_with_canvas):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        mermaid = service.export_mermaid(data)

        assert "Start Process" in mermaid
        assert "Is Valid" in mermaid
        assert "End Process" in mermaid

    async def test_flowchart_decision_node_uses_braces(
        self, db_session, diagram_with_canvas
    ):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        mermaid = service.export_mermaid(data)

        # Decision node should use { } syntax
        assert '{"Is Valid"}' in mermaid

    async def test_flowchart_contains_edges(self, db_session, diagram_with_canvas):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        mermaid = service.export_mermaid(data)

        assert "-->" in mermaid
        assert "|next|" in mermaid

    async def test_generic_type_defaults_to_flowchart(self, db_session):
        service = ExportService(DiagramRepository(db_session))
        data = {
            "diagram_type": "generic",
            "nodes": [{"id": "1", "type": "process", "data": {"label": "A"}}],
            "edges": [],
        }
        mermaid = service.export_mermaid(data)
        assert mermaid.startswith("graph TD")


class TestExportMermaidERD:
    async def test_erd_contains_erDiagram(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        mermaid = service.export_mermaid(data)

        assert mermaid.startswith("erDiagram")

    async def test_erd_contains_entities(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        mermaid = service.export_mermaid(data)

        assert "USERS" in mermaid
        assert "ORDERS" in mermaid

    async def test_erd_contains_fields(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        mermaid = service.export_mermaid(data)

        assert "uuid id PK" in mermaid
        assert "string name" in mermaid

    async def test_erd_contains_relationships(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        mermaid = service.export_mermaid(data)

        assert "||--o{" in mermaid
        assert ": has" in mermaid


class TestExportMermaidClassDiagram:
    async def test_class_diagram_header(self, db_session, uml_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(uml_diagram.id)
        mermaid = service.export_mermaid(data)

        assert mermaid.startswith("classDiagram")

    async def test_class_diagram_contains_classes(self, db_session, uml_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(uml_diagram.id)
        mermaid = service.export_mermaid(data)

        assert "class User" in mermaid
        assert "class Order" in mermaid

    async def test_class_diagram_contains_members(self, db_session, uml_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(uml_diagram.id)
        mermaid = service.export_mermaid(data)

        assert "+name" in mermaid
        assert "+email" in mermaid
        assert "+save()" in mermaid


class TestExportPlantUMLActivity:
    async def test_activity_wraps_in_startuml(self, db_session, diagram_with_canvas):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        puml = service.export_plantuml(data)

        assert puml.startswith("@startuml")
        assert puml.endswith("@enduml")

    async def test_activity_contains_labels(self, db_session, diagram_with_canvas):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(diagram_with_canvas.id)
        puml = service.export_plantuml(data)

        assert "Start Process" in puml
        assert "End Process" in puml


class TestExportPlantUMLERD:
    async def test_erd_contains_entities(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        puml = service.export_plantuml(data)

        assert "@startuml" in puml
        assert "entity Users" in puml
        assert "entity Orders" in puml

    async def test_erd_contains_fields(self, db_session, erd_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(erd_diagram.id)
        puml = service.export_plantuml(data)

        assert "<<PK>>" in puml


class TestExportPlantUMLClass:
    async def test_class_contains_classes(self, db_session, uml_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(uml_diagram.id)
        puml = service.export_plantuml(data)

        assert "class User" in puml
        assert "class Order" in puml
        assert "+save()" in puml


class TestExportPlantUMLDeployment:
    async def test_deployment_contains_nodes(self, db_session, network_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(network_diagram.id)
        puml = service.export_plantuml(data)

        assert "node" in puml.lower() or "database" in puml.lower()
        assert "Web Server" in puml
        assert "PostgreSQL" in puml

    async def test_deployment_database_keyword(self, db_session, network_diagram):
        repo = DiagramRepository(db_session)
        service = ExportService(repo)
        data = await service.export_json(network_diagram.id)
        puml = service.export_plantuml(data)

        assert 'database "PostgreSQL"' in puml
