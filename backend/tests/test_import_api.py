import json

import pytest

pytestmark = pytest.mark.asyncio


class TestImportEndpoint:
    async def test_import_requires_auth(self, client):
        resp = await client.post(
            "/api/diagrams/import",
            files={"file": ("test.json", b"{}", "application/json")},
        )
        assert resp.status_code == 401

    async def test_import_json_file(self, auth_client):
        content = json.dumps(
            {
                "title": "API Import Test",
                "diagram_type": "flowchart",
                "nodes": [
                    {
                        "id": "11111111-1111-1111-1111-111111111111",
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
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("diagram.json", content.encode(), "application/json")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "API Import Test"
        assert data["diagram_type"] == "flowchart"
        assert "id" in data

    async def test_import_mermaid_file(self, auth_client):
        content = b"""graph TD
    A["Start"] --> B["End"]"""
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("flow.mmd", content, "text/plain")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagram_type"] == "flowchart"

    async def test_import_plantuml_file(self, auth_client):
        content = b"""@startuml
:Process;
:Another;
@enduml"""
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("diagram.puml", content, "text/plain")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagram_type"] == "flowchart"

    async def test_import_csv_file(self, auth_client):
        content = b"""table_name,column_name,data_type,is_pk,is_fk,is_nullable
users,id,uuid,true,false,false
users,name,varchar,false,false,true"""
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("tables.csv", content, "text/csv")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["diagram_type"] == "erd"

    async def test_import_unsupported_format_returns_400(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("test.xyz", b"data", "application/octet-stream")},
        )
        assert resp.status_code == 400
        assert "Unsupported file format" in resp.json()["detail"]

    async def test_import_invalid_json_returns_400(self, auth_client):
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("bad.json", b"not json", "application/json")},
        )
        assert resp.status_code == 400

    async def test_import_creates_diagram_owned_by_user(self, auth_client):
        content = json.dumps(
            {
                "title": "Owned Test",
                "diagram_type": "generic",
                "nodes": [],
                "edges": [],
            }
        )
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("test.json", content.encode(), "application/json")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["user_id"] == str(auth_client.test_user.id)

    async def test_import_mermaid_erd(self, auth_client):
        content = b"""erDiagram
    USERS {
        uuid id PK
        string name
    }"""
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("erd.mmd", content, "text/plain")},
        )
        assert resp.status_code == 201
        assert resp.json()["diagram_type"] == "erd"

    async def test_import_plantuml_class(self, auth_client):
        content = b"""@startuml
class User {
  +name
  +save()
}
@enduml"""
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("cls.puml", content, "text/plain")},
        )
        assert resp.status_code == 201
        assert resp.json()["diagram_type"] == "uml"

    async def test_import_diagram_appears_in_list(self, auth_client):
        content = json.dumps(
            {
                "title": "Listed Import",
                "diagram_type": "generic",
                "nodes": [],
                "edges": [],
            }
        )
        resp = await auth_client.post(
            "/api/diagrams/import",
            files={"file": ("test.json", content.encode(), "application/json")},
        )
        assert resp.status_code == 201

        list_resp = await auth_client.get("/api/diagrams")
        assert list_resp.status_code == 200
        titles = [d["title"] for d in list_resp.json()["items"]]
        assert "Listed Import" in titles
