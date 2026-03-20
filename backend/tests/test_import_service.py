import json
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.diagram import DiagramRepository
from app.services.import_service import ImportService

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def import_service(db_session: AsyncSession):
    repo = DiagramRepository(db_session)
    return ImportService(repo)


# -----------------------------------------------------------------------
# JSON parser
# -----------------------------------------------------------------------


class TestParseJSON:
    def test_parse_valid_json(self, import_service: ImportService):
        content = json.dumps(
            {
                "title": "My Diagram",
                "description": "A test",
                "diagram_type": "flowchart",
                "nodes": [
                    {
                        "id": str(uuid.uuid4()),
                        "type": "process",
                        "position_x": 100,
                        "position_y": 200,
                        "width": 150,
                        "height": 40,
                        "data": {"label": "Start"},
                        "style": {},
                    }
                ],
                "edges": [],
            }
        )
        result = import_service.parse_json(content)

        assert result["title"] == "My Diagram"
        assert result["description"] == "A test"
        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) == 1
        assert result["nodes"][0]["data"]["label"] == "Start"

    def test_parse_json_defaults(self, import_service: ImportService):
        content = json.dumps({})
        result = import_service.parse_json(content)

        assert result["title"] == "Imported Diagram"
        assert result["diagram_type"] == "generic"
        assert result["nodes"] == []
        assert result["edges"] == []

    def test_parse_invalid_json_raises(self, import_service: ImportService):
        with pytest.raises(json.JSONDecodeError):
            import_service.parse_json("not json at all")


# -----------------------------------------------------------------------
# Mermaid flowchart parser
# -----------------------------------------------------------------------


class TestParseMermaidFlowchart:
    def test_parse_basic_flowchart(self, import_service: ImportService):
        content = """graph TD
    A["Start"] --> B["Process"]
    B --> C{"Decision"}
    C -->|Yes| D["End"]"""
        result = import_service.parse_mermaid(content)

        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) == 4
        assert len(result["edges"]) == 3

        labels = {n["data"]["label"] for n in result["nodes"]}
        assert labels == {"Start", "Process", "Decision", "End"}

    def test_node_types_are_mapped(self, import_service: ImportService):
        content = """graph TD
    A["Process Node"] --> B{"Decision Node"}
    B --> C(["Start End Node"])"""
        result = import_service.parse_mermaid(content)

        type_map = {n["data"]["label"]: n["type"] for n in result["nodes"]}
        assert type_map["Process Node"] == "process"
        assert type_map["Decision Node"] == "decision"
        assert type_map["Start End Node"] == "startEnd"

    def test_edge_labels_are_preserved(self, import_service: ImportService):
        content = """graph TD
    A["X"] -->|label1| B["Y"]"""
        result = import_service.parse_mermaid(content)

        assert len(result["edges"]) == 1
        assert result["edges"][0]["data"]["label"] == "label1"

    def test_auto_layout_positions(self, import_service: ImportService):
        content = """graph TD
    A["N1"] --> B["N2"]
    B --> C["N3"]
    C --> D["N4"]"""
        result = import_service.parse_mermaid(content)

        # First 3 nodes should be in row 0, 4th in row 1
        positions = [(n["position_x"], n["position_y"]) for n in result["nodes"]]
        assert positions[0] == (0, 0)
        assert positions[1] == (200, 0)
        assert positions[2] == (400, 0)
        assert positions[3] == (0, 150)

    def test_nodes_have_uuid_ids(self, import_service: ImportService):
        content = """graph TD
    A["Start"] --> B["End"]"""
        result = import_service.parse_mermaid(content)

        for node in result["nodes"]:
            uuid.UUID(node["id"])  # Should not raise

    def test_edges_reference_node_uuids(self, import_service: ImportService):
        content = """graph TD
    A["Start"] --> B["End"]"""
        result = import_service.parse_mermaid(content)

        node_ids = {n["id"] for n in result["nodes"]}
        for edge in result["edges"]:
            assert edge["source_node_id"] in node_ids
            assert edge["target_node_id"] in node_ids


# -----------------------------------------------------------------------
# Mermaid ER diagram parser
# -----------------------------------------------------------------------


class TestParseMermaidERD:
    def test_parse_erd_entities(self, import_service: ImportService):
        content = """erDiagram
    USERS {
        uuid id PK
        string name
    }
    ORDERS {
        uuid id PK
        uuid user_id FK
    }"""
        result = import_service.parse_mermaid(content)

        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2

        labels = {n["data"]["label"] for n in result["nodes"]}
        assert labels == {"USERS", "ORDERS"}

    def test_parse_erd_fields(self, import_service: ImportService):
        content = """erDiagram
    USERS {
        uuid id PK
        string name
    }"""
        result = import_service.parse_mermaid(content)

        fields = result["nodes"][0]["data"]["fields"]
        assert len(fields) == 2
        assert fields[0] == {"name": "id", "type": "uuid", "pk": True}
        assert fields[1] == {"name": "name", "type": "string", "pk": False}

    def test_parse_erd_relationships(self, import_service: ImportService):
        content = """erDiagram
    USERS {
        uuid id PK
    }
    ORDERS {
        uuid id PK
    }
    USERS ||--o{ ORDERS : has"""
        result = import_service.parse_mermaid(content)

        assert len(result["edges"]) == 1
        assert result["edges"][0]["data"]["label"] == "has"
        assert result["edges"][0]["data"]["cardinality"] == "||--o{"


# -----------------------------------------------------------------------
# Mermaid class diagram parser
# -----------------------------------------------------------------------


class TestParseMermaidClass:
    def test_parse_class_diagram(self, import_service: ImportService):
        content = """classDiagram
    class User {
        +name
        +email
        +save()
        +delete()
    }
    class Order {
        +total
        +submit()
    }"""
        result = import_service.parse_mermaid(content)

        assert result["diagram_type"] == "uml"
        assert len(result["nodes"]) == 2

        user_node = next(n for n in result["nodes"] if n["data"]["label"] == "User")
        assert user_node["data"]["attributes"] == ["name", "email"]
        assert user_node["data"]["methods"] == ["save", "delete"]

    def test_parse_class_relationships(self, import_service: ImportService):
        content = """classDiagram
    class A {
        +x
    }
    class B {
        +y
    }
    A --> B"""
        result = import_service.parse_mermaid(content)

        assert len(result["edges"]) == 1
        assert result["edges"][0]["data"]["relationship"] == "-->"


# -----------------------------------------------------------------------
# PlantUML activity parser
# -----------------------------------------------------------------------


class TestParsePlantUMLActivity:
    def test_parse_basic_activity(self, import_service: ImportService):
        content = """@startuml
:Process;
:Another;
@enduml"""
        result = import_service.parse_plantuml(content)

        assert result["diagram_type"] == "flowchart"
        assert len(result["nodes"]) == 2
        assert result["nodes"][0]["data"]["label"] == "Process"
        assert result["nodes"][1]["data"]["label"] == "Another"

    def test_activity_edges_are_sequential(self, import_service: ImportService):
        content = """@startuml
:Step1;
:Step2;
:Step3;
@enduml"""
        result = import_service.parse_plantuml(content)

        assert len(result["edges"]) == 2

    def test_parse_decision(self, import_service: ImportService):
        content = """@startuml
:Process;
if (Decision?) then (yes)
  :Action;
endif
@enduml"""
        result = import_service.parse_plantuml(content)

        types = [n["type"] for n in result["nodes"]]
        assert "decision" in types
        assert "process" in types

    def test_parse_start_stop(self, import_service: ImportService):
        content = """@startuml
start
:Work;
stop
@enduml"""
        result = import_service.parse_plantuml(content)

        types = [n["type"] for n in result["nodes"]]
        assert types.count("startEnd") == 2
        assert "process" in types


# -----------------------------------------------------------------------
# PlantUML ER parser
# -----------------------------------------------------------------------


class TestParsePlantUMLERD:
    def test_parse_erd(self, import_service: ImportService):
        content = """@startuml
entity Users {
  *id : uuid <<PK>>
   name : string
}
entity Orders {
  *id : uuid <<PK>>
   user_id : uuid
}
Users --> Orders : has
@enduml"""
        result = import_service.parse_plantuml(content)

        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2

        users_node = next(n for n in result["nodes"] if n["data"]["label"] == "Users")
        assert len(users_node["data"]["fields"]) == 2
        assert users_node["data"]["fields"][0]["pk"] is True

    def test_parse_erd_relationships(self, import_service: ImportService):
        content = """@startuml
entity A {
  *id : uuid <<PK>>
}
entity B {
  *id : uuid <<PK>>
}
A --> B : relates
@enduml"""
        result = import_service.parse_plantuml(content)

        assert len(result["edges"]) == 1
        assert result["edges"][0]["data"]["label"] == "relates"


# -----------------------------------------------------------------------
# PlantUML class parser
# -----------------------------------------------------------------------


class TestParsePlantUMLClass:
    def test_parse_class(self, import_service: ImportService):
        content = """@startuml
class User {
  +name
  +email
  +save()
}
@enduml"""
        result = import_service.parse_plantuml(content)

        assert result["diagram_type"] == "uml"
        assert len(result["nodes"]) == 1
        node = result["nodes"][0]
        assert node["data"]["label"] == "User"
        assert node["data"]["attributes"] == ["name", "email"]
        assert node["data"]["methods"] == ["save"]

    def test_parse_class_relationship(self, import_service: ImportService):
        content = """@startuml
class A {
  +x
}
class B {
  +y
}
A --> B
@enduml"""
        result = import_service.parse_plantuml(content)

        assert len(result["edges"]) == 1


# -----------------------------------------------------------------------
# PlantUML deployment parser
# -----------------------------------------------------------------------


class TestParsePlantUMLDeployment:
    def test_parse_deployment(self, import_service: ImportService):
        content = """@startuml
node "Web Server" as web
database "PostgreSQL" as db
web --> db
@enduml"""
        result = import_service.parse_plantuml(content)

        assert result["diagram_type"] == "network"
        assert len(result["nodes"]) == 2
        assert len(result["edges"]) == 1

        types = {n["data"]["label"]: n["type"] for n in result["nodes"]}
        assert types["Web Server"] == "node"
        assert types["PostgreSQL"] == "database"


# -----------------------------------------------------------------------
# CSV parser
# -----------------------------------------------------------------------


class TestParseCSV:
    def test_parse_csv_tables(self, import_service: ImportService):
        content = """table_name,column_name,data_type,is_pk,is_fk,is_nullable
users,id,uuid,true,false,false
users,name,varchar,false,false,false
orders,id,uuid,true,false,false
orders,user_id,uuid,false,true,false"""
        result = import_service.parse_csv(content)

        assert result["diagram_type"] == "erd"
        assert len(result["nodes"]) == 2

        labels = {n["data"]["label"] for n in result["nodes"]}
        assert labels == {"users", "orders"}

    def test_csv_columns_are_parsed(self, import_service: ImportService):
        content = """table_name,column_name,data_type,is_pk,is_fk,is_nullable
users,id,uuid,true,false,false
users,name,varchar,false,false,true"""
        result = import_service.parse_csv(content)

        columns = result["nodes"][0]["data"]["columns"]
        assert len(columns) == 2
        assert columns[0]["name"] == "id"
        assert columns[0]["pk"] is True
        assert columns[1]["nullable"] is True

    def test_csv_infers_fk_edges(self, import_service: ImportService):
        content = """table_name,column_name,data_type,is_pk,is_fk,is_nullable
users,id,uuid,true,false,false
orders,id,uuid,true,false,false
orders,user_id,uuid,false,true,false"""
        result = import_service.parse_csv(content)

        assert len(result["edges"]) == 1
        assert result["edges"][0]["data"]["label"] == "user_id"

    def test_csv_empty_content(self, import_service: ImportService):
        content = """table_name,column_name,data_type,is_pk,is_fk,is_nullable"""
        result = import_service.parse_csv(content)

        assert result["nodes"] == []
        assert result["edges"] == []


# -----------------------------------------------------------------------
# import_file integration
# -----------------------------------------------------------------------


class TestImportFile:
    async def test_import_json_file(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = json.dumps(
            {
                "title": "Imported",
                "diagram_type": "flowchart",
                "nodes": [
                    {
                        "id": str(uuid.uuid4()),
                        "type": "process",
                        "position_x": 0,
                        "position_y": 0,
                        "width": 150,
                        "height": 40,
                        "data": {"label": "Hello"},
                        "style": {},
                    }
                ],
                "edges": [],
            }
        )
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.json",
            content=content.encode("utf-8"),
        )

        assert diagram.title == "Imported"
        assert diagram.diagram_type == "flowchart"

    async def test_import_mermaid_file(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = b"""graph TD
    A["Start"] --> B["End"]"""
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.mmd",
            content=content,
        )

        assert diagram.title == "Imported Mermaid Flowchart"
        assert diagram.diagram_type == "flowchart"

    async def test_import_plantuml_file(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = b"""@startuml
:Process;
@enduml"""
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.puml",
            content=content,
        )

        assert diagram.title == "Imported PlantUML Diagram"
        assert diagram.diagram_type == "flowchart"

    async def test_import_csv_file(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = b"""table_name,column_name,data_type,is_pk,is_fk,is_nullable
users,id,uuid,true,false,false"""
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.csv",
            content=content,
        )

        assert diagram.title == "Imported CSV ER Diagram"
        assert diagram.diagram_type == "erd"

    async def test_import_unsupported_format(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        with pytest.raises(ValueError, match="Unsupported file format"):
            await import_service.import_file(
                user_id=test_user_id,
                filename="test.xyz",
                content=b"data",
            )

    async def test_import_mermaid_extension(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = b"""graph TD
    A["Start"] --> B["End"]"""
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.mermaid",
            content=content,
        )

        assert diagram.diagram_type == "flowchart"

    async def test_import_plantuml_extension(
        self, db_session: AsyncSession, test_user_id, import_service: ImportService
    ):
        content = b"""@startuml
:Process;
@enduml"""
        diagram = await import_service.import_file(
            user_id=test_user_id,
            filename="test.plantuml",
            content=content,
        )

        assert diagram.diagram_type == "flowchart"
