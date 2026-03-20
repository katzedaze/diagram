from __future__ import annotations

import csv
import io
import json
import re
import uuid
from typing import Any

from app.repositories.diagram import DiagramRepository


class ImportService:
    def __init__(self, diagram_repo: DiagramRepository) -> None:
        self._repo = diagram_repo

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    async def import_file(
        self, user_id: uuid.UUID, filename: str, content: bytes
    ) -> Any:
        ext = filename.rsplit(".", 1)[-1].lower()
        text = content.decode("utf-8")

        if ext == "json":
            data = self.parse_json(text)
        elif ext in ("mmd", "mermaid"):
            data = self.parse_mermaid(text)
        elif ext in ("puml", "plantuml"):
            data = self.parse_plantuml(text)
        elif ext == "csv":
            data = self.parse_csv(text)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

        diagram = await self._repo.create(
            user_id=user_id,
            title=data["title"],
            description=data.get("description"),
            diagram_type=data["diagram_type"],
        )

        await self._repo.replace_canvas(
            diagram.id,
            nodes=data["nodes"],
            edges=data["edges"],
        )

        return diagram

    # ------------------------------------------------------------------
    # JSON parser
    # ------------------------------------------------------------------

    def parse_json(self, content: str) -> dict:
        data = json.loads(content)
        return {
            "title": data.get("title", "Imported Diagram"),
            "description": data.get("description"),
            "diagram_type": data.get("diagram_type", "generic"),
            "nodes": data.get("nodes", []),
            "edges": data.get("edges", []),
        }

    # ------------------------------------------------------------------
    # Mermaid parser
    # ------------------------------------------------------------------

    def parse_mermaid(self, content: str) -> dict:
        content = content.strip()

        if content.startswith("erDiagram"):
            return self._parse_mermaid_erd(content)
        if content.startswith("classDiagram"):
            return self._parse_mermaid_class(content)
        return self._parse_mermaid_flowchart(content)

    def _parse_mermaid_flowchart(self, content: str) -> dict:
        lines = content.split("\n")
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        id_to_uuid: dict[str, str] = {}

        for line in lines:
            line = line.strip()
            if not line or line.startswith("graph ") or line.startswith("%%"):
                continue

            # Try edge first: A["x"] --> B["y"], A -->|label| B
            edge_match = re.search(
                r"(\w+)(?:\[.*?\]|\{.*?\}|\(.*?\))?\s*-->\s*(?:\|([^|]*)\|\s*)?(\w+)",
                line,
            )
            if edge_match:
                src_id = edge_match.group(1)
                label = edge_match.group(2) or ""
                tgt_id = edge_match.group(3)

                # Also check if source or target have inline node defs
                self._extract_inline_node(line, src_id, nodes)
                self._extract_inline_node(line, tgt_id, nodes)

                # Ensure both nodes exist
                for nid in (src_id, tgt_id):
                    if nid not in nodes:
                        nodes[nid] = {"label": nid, "type": "process"}
                    if nid not in id_to_uuid:
                        id_to_uuid[nid] = str(uuid.uuid4())

                edge_data: dict[str, Any] = {}
                if label:
                    edge_data["label"] = label

                edges.append(
                    {
                        "id": str(uuid.uuid4()),
                        "source_node_id": id_to_uuid[src_id],
                        "target_node_id": id_to_uuid[tgt_id],
                        "type": "bezier",
                        "data": edge_data,
                        "style": {},
                    }
                )
                continue

            # Standalone node definition
            node_match = re.match(
                r"(\w+)\s*(\[\"([^\"]*)\"\]|\{\"([^\"]*)\"\}|\(\[\"([^\"]*)\"\]\)|\[/\"([^\"]*)\"/\])",
                line,
            )
            if node_match:
                nid = node_match.group(1)
                if node_match.group(3) is not None:
                    label = node_match.group(3)
                    ntype = "process"
                elif node_match.group(4) is not None:
                    label = node_match.group(4)
                    ntype = "decision"
                elif node_match.group(5) is not None:
                    label = node_match.group(5)
                    ntype = "startEnd"
                elif node_match.group(6) is not None:
                    label = node_match.group(6)
                    ntype = "io"
                else:
                    label = nid
                    ntype = "process"

                nodes[nid] = {"label": label, "type": ntype}
                if nid not in id_to_uuid:
                    id_to_uuid[nid] = str(uuid.uuid4())

        # Build output nodes with grid positions
        output_nodes = []
        for idx, (nid, info) in enumerate(nodes.items()):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[nid],
                    "type": info["type"],
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": info["label"]},
                    "style": {},
                }
            )

        return {
            "title": "Imported Mermaid Flowchart",
            "description": None,
            "diagram_type": "flowchart",
            "nodes": output_nodes,
            "edges": edges,
        }

    def _extract_inline_node(
        self, line: str, node_id: str, nodes: dict[str, dict]
    ) -> None:
        """Extract inline node definition from an edge line."""
        if node_id in nodes:
            return

        # Pattern: ID["label"], ID{"label"}, ID(["label"])
        patterns = [
            (rf'{re.escape(node_id)}\(\["([^"]*)"\]\)', "startEnd"),
            (rf'{re.escape(node_id)}\{{\"([^"]*)"\}}', "decision"),
            (rf'{re.escape(node_id)}\["([^"]*)"\]', "process"),
            (rf'{re.escape(node_id)}\[/"([^"]*)"/\]', "io"),
        ]
        for pattern, ntype in patterns:
            m = re.search(pattern, line)
            if m:
                nodes[node_id] = {"label": m.group(1), "type": ntype}
                return

    def _parse_mermaid_erd(self, content: str) -> dict:
        lines = content.split("\n")
        entities: dict[str, list[dict]] = {}
        current_entity: str | None = None
        id_to_uuid: dict[str, str] = {}
        edges: list[dict] = []

        for line in lines:
            line = line.strip()
            if not line or line == "erDiagram":
                continue

            # Entity start: ENTITY_NAME {
            entity_start = re.match(r"(\w+)\s*\{", line)
            if entity_start:
                current_entity = entity_start.group(1)
                entities[current_entity] = []
                id_to_uuid[current_entity] = str(uuid.uuid4())
                continue

            # Entity end
            if line == "}" and current_entity:
                current_entity = None
                continue

            # Field inside entity: type name [PK|FK]
            if current_entity:
                field_match = re.match(
                    r"(\w+)\s+(\w+)\s*(PK|FK)?", line
                )
                if field_match:
                    entities[current_entity].append(
                        {
                            "name": field_match.group(2),
                            "type": field_match.group(1),
                            "pk": field_match.group(3) == "PK",
                        }
                    )
                continue

            # Relationship: ENTITY1 ||--o{ ENTITY2 : label
            rel_match = re.match(
                r"(\w+)\s+(\|\|--o\{|\|\|--\|\||\}o--o\{|[|}{o\-]+)\s+(\w+)\s*:\s*(.*)",
                line,
            )
            if rel_match:
                src = rel_match.group(1)
                cardinality = rel_match.group(2)
                tgt = rel_match.group(3)
                label = rel_match.group(4).strip()
                for name in (src, tgt):
                    if name not in id_to_uuid:
                        id_to_uuid[name] = str(uuid.uuid4())
                    if name not in entities:
                        entities[name] = []
                edges.append(
                    {
                        "id": str(uuid.uuid4()),
                        "source_node_id": id_to_uuid[src],
                        "target_node_id": id_to_uuid[tgt],
                        "type": "relation",
                        "data": {"label": label, "cardinality": cardinality},
                        "style": {},
                    }
                )

        # Build nodes
        output_nodes = []
        for idx, (name, fields) in enumerate(entities.items()):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[name],
                    "type": "entity",
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": name, "fields": fields},
                    "style": {},
                }
            )

        return {
            "title": "Imported Mermaid ER Diagram",
            "description": None,
            "diagram_type": "erd",
            "nodes": output_nodes,
            "edges": edges,
        }

    def _parse_mermaid_class(self, content: str) -> dict:
        lines = content.split("\n")
        classes: dict[str, dict] = {}
        current_class: str | None = None
        id_to_uuid: dict[str, str] = {}
        edges: list[dict] = []

        for line in lines:
            line = line.strip()
            if not line or line == "classDiagram":
                continue

            # Class start: class ClassName {
            class_start = re.match(r"class\s+(\w+)\s*\{", line)
            if class_start:
                current_class = class_start.group(1)
                classes[current_class] = {"attributes": [], "methods": []}
                id_to_uuid[current_class] = str(uuid.uuid4())
                continue

            # Class end
            if line == "}" and current_class:
                current_class = None
                continue

            # Members inside class
            if current_class:
                member_line = line.lstrip("+- ")
                if member_line.endswith("()"):
                    classes[current_class]["methods"].append(
                        member_line[:-2]
                    )
                elif member_line:
                    classes[current_class]["attributes"].append(member_line)
                continue

            # Relationship: ClassName1 --> ClassName2
            rel_match = re.match(
                r"(\w+)\s+(--|-->|<--|\.\.>|--\*|--o|<\|--)\s+(\w+)", line
            )
            if rel_match:
                src = rel_match.group(1)
                rel = rel_match.group(2)
                tgt = rel_match.group(3)
                for name in (src, tgt):
                    if name not in id_to_uuid:
                        id_to_uuid[name] = str(uuid.uuid4())
                    if name not in classes:
                        classes[name] = {"attributes": [], "methods": []}
                edges.append(
                    {
                        "id": str(uuid.uuid4()),
                        "source_node_id": id_to_uuid[src],
                        "target_node_id": id_to_uuid[tgt],
                        "type": "association",
                        "data": {"relationship": rel},
                        "style": {},
                    }
                )

        output_nodes = []
        for idx, (name, info) in enumerate(classes.items()):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[name],
                    "type": "class",
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {
                        "label": name,
                        "attributes": info["attributes"],
                        "methods": info["methods"],
                    },
                    "style": {},
                }
            )

        return {
            "title": "Imported Mermaid Class Diagram",
            "description": None,
            "diagram_type": "uml",
            "nodes": output_nodes,
            "edges": edges,
        }

    # ------------------------------------------------------------------
    # PlantUML parser
    # ------------------------------------------------------------------

    def parse_plantuml(self, content: str) -> dict:
        content = content.strip()

        if re.search(r"^\s*entity\s+", content, re.MULTILINE):
            return self._parse_plantuml_erd(content)
        if re.search(r"^\s*class\s+", content, re.MULTILINE):
            return self._parse_plantuml_class(content)
        if re.search(
            r'^\s*(node|database|cloud)\s+"', content, re.MULTILINE
        ):
            return self._parse_plantuml_deployment(content)
        return self._parse_plantuml_activity(content)

    def _parse_plantuml_activity(self, content: str) -> dict:
        lines = content.split("\n")
        nodes: list[dict] = []
        edges: list[dict] = []
        id_to_uuid: dict[str, str] = {}

        prev_node_id: str | None = None

        for line in lines:
            line = line.strip()
            if not line or line in ("@startuml", "@enduml"):
                continue

            # Activity node: :label;
            activity_match = re.match(r":([^;]+);", line)
            if activity_match:
                label = activity_match.group(1).strip()
                nid = f"node_{len(nodes)}"
                node_uuid = str(uuid.uuid4())
                id_to_uuid[nid] = node_uuid
                nodes.append({"id": nid, "label": label, "type": "process"})

                if prev_node_id is not None:
                    edges.append(
                        {
                            "id": str(uuid.uuid4()),
                            "source_node_id": id_to_uuid[prev_node_id],
                            "target_node_id": node_uuid,
                            "type": "bezier",
                            "data": {},
                            "style": {},
                        }
                    )
                prev_node_id = nid
                continue

            # Decision: if (condition?) then (yes)
            if_match = re.match(r"if\s*\(([^)]+)\)\s*then", line)
            if if_match:
                label = if_match.group(1).strip().rstrip("?")
                nid = f"node_{len(nodes)}"
                node_uuid = str(uuid.uuid4())
                id_to_uuid[nid] = node_uuid
                nodes.append({"id": nid, "label": label, "type": "decision"})

                if prev_node_id is not None:
                    edges.append(
                        {
                            "id": str(uuid.uuid4()),
                            "source_node_id": id_to_uuid[prev_node_id],
                            "target_node_id": node_uuid,
                            "type": "bezier",
                            "data": {},
                            "style": {},
                        }
                    )
                prev_node_id = nid
                continue

            # start / stop keywords
            if line == "start":
                nid = f"node_{len(nodes)}"
                node_uuid = str(uuid.uuid4())
                id_to_uuid[nid] = node_uuid
                nodes.append({"id": nid, "label": "Start", "type": "startEnd"})
                if prev_node_id is not None:
                    edges.append(
                        {
                            "id": str(uuid.uuid4()),
                            "source_node_id": id_to_uuid[prev_node_id],
                            "target_node_id": node_uuid,
                            "type": "bezier",
                            "data": {},
                            "style": {},
                        }
                    )
                prev_node_id = nid
                continue

            if line in ("stop", "end"):
                nid = f"node_{len(nodes)}"
                node_uuid = str(uuid.uuid4())
                id_to_uuid[nid] = node_uuid
                nodes.append({"id": nid, "label": "End", "type": "startEnd"})
                if prev_node_id is not None:
                    edges.append(
                        {
                            "id": str(uuid.uuid4()),
                            "source_node_id": id_to_uuid[prev_node_id],
                            "target_node_id": node_uuid,
                            "type": "bezier",
                            "data": {},
                            "style": {},
                        }
                    )
                prev_node_id = nid
                continue

        # Build output nodes with positions
        output_nodes = []
        for idx, node in enumerate(nodes):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[node["id"]],
                    "type": node["type"],
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": node["label"]},
                    "style": {},
                }
            )

        return {
            "title": "Imported PlantUML Diagram",
            "description": None,
            "diagram_type": "flowchart",
            "nodes": output_nodes,
            "edges": edges,
        }

    def _parse_plantuml_erd(self, content: str) -> dict:
        lines = content.split("\n")
        entities: dict[str, list[dict]] = {}
        current_entity: str | None = None
        id_to_uuid: dict[str, str] = {}
        edges: list[dict] = []

        for line in lines:
            line = line.strip()
            if not line or line in ("@startuml", "@enduml"):
                continue

            # Entity start: entity Name {
            entity_match = re.match(r"entity\s+(\w+)\s*\{", line)
            if entity_match:
                current_entity = entity_match.group(1)
                entities[current_entity] = []
                id_to_uuid[current_entity] = str(uuid.uuid4())
                continue

            if line == "}" and current_entity:
                current_entity = None
                continue

            if current_entity:
                # Field: *name : type <<PK>> or  name : type
                field_match = re.match(
                    r"[* ]?\s*(\w+)\s*:\s*(\w+)\s*(<<PK>>)?", line
                )
                if field_match:
                    entities[current_entity].append(
                        {
                            "name": field_match.group(1),
                            "type": field_match.group(2),
                            "pk": field_match.group(3) is not None,
                        }
                    )
                continue

            # Relationship: Entity1 --> Entity2 : label
            rel_match = re.match(
                r"(\w+)\s+(--|-->|<--|\.\.>)\s+(\w+)\s*(?::\s*(.*))?", line
            )
            if rel_match:
                src = rel_match.group(1)
                tgt = rel_match.group(3)
                label = (rel_match.group(4) or "").strip()
                for name in (src, tgt):
                    if name not in id_to_uuid:
                        id_to_uuid[name] = str(uuid.uuid4())
                    if name not in entities:
                        entities[name] = []
                edges.append(
                    {
                        "id": str(uuid.uuid4()),
                        "source_node_id": id_to_uuid[src],
                        "target_node_id": id_to_uuid[tgt],
                        "type": "relation",
                        "data": {"label": label},
                        "style": {},
                    }
                )

        output_nodes = []
        for idx, (name, fields) in enumerate(entities.items()):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[name],
                    "type": "entity",
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": name, "fields": fields},
                    "style": {},
                }
            )

        return {
            "title": "Imported PlantUML ER Diagram",
            "description": None,
            "diagram_type": "erd",
            "nodes": output_nodes,
            "edges": edges,
        }

    def _parse_plantuml_class(self, content: str) -> dict:
        lines = content.split("\n")
        classes: dict[str, dict] = {}
        current_class: str | None = None
        id_to_uuid: dict[str, str] = {}
        edges: list[dict] = []

        for line in lines:
            line = line.strip()
            if not line or line in ("@startuml", "@enduml"):
                continue

            # Class start: class ClassName {
            class_match = re.match(r"class\s+(\w+)\s*\{", line)
            if class_match:
                current_class = class_match.group(1)
                classes[current_class] = {"attributes": [], "methods": []}
                id_to_uuid[current_class] = str(uuid.uuid4())
                continue

            if line == "}" and current_class:
                current_class = None
                continue

            if current_class:
                member = line.lstrip("+- ")
                if member.endswith("()"):
                    classes[current_class]["methods"].append(member[:-2])
                elif member:
                    classes[current_class]["attributes"].append(member)
                continue

            # Relationship: Class1 --> Class2
            rel_match = re.match(
                r"(\w+)\s+(--|-->|<--|\.\.>|--\*|--o|<\|--)\s+(\w+)", line
            )
            if rel_match:
                src = rel_match.group(1)
                rel = rel_match.group(2)
                tgt = rel_match.group(3)
                for name in (src, tgt):
                    if name not in id_to_uuid:
                        id_to_uuid[name] = str(uuid.uuid4())
                    if name not in classes:
                        classes[name] = {"attributes": [], "methods": []}
                edges.append(
                    {
                        "id": str(uuid.uuid4()),
                        "source_node_id": id_to_uuid[src],
                        "target_node_id": id_to_uuid[tgt],
                        "type": "association",
                        "data": {"relationship": rel},
                        "style": {},
                    }
                )

        output_nodes = []
        for idx, (name, info) in enumerate(classes.items()):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": id_to_uuid[name],
                    "type": "class",
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {
                        "label": name,
                        "attributes": info["attributes"],
                        "methods": info["methods"],
                    },
                    "style": {},
                }
            )

        return {
            "title": "Imported PlantUML Class Diagram",
            "description": None,
            "diagram_type": "uml",
            "nodes": output_nodes,
            "edges": edges,
        }

    def _parse_plantuml_deployment(self, content: str) -> dict:
        lines = content.split("\n")
        nodes: list[dict] = []
        id_to_uuid: dict[str, str] = {}
        edges: list[dict] = []

        for line in lines:
            line = line.strip()
            if not line or line in ("@startuml", "@enduml"):
                continue

            # node/database/cloud "label" as alias
            deploy_match = re.match(
                r'(node|database|cloud)\s+"([^"]+)"\s+as\s+(\w+)', line
            )
            if deploy_match:
                ntype = deploy_match.group(1)
                label = deploy_match.group(2)
                alias = deploy_match.group(3)
                node_uuid = str(uuid.uuid4())
                id_to_uuid[alias] = node_uuid
                nodes.append(
                    {"id": alias, "uuid": node_uuid, "label": label, "type": ntype}
                )
                continue

            # Relationship: alias1 --> alias2
            rel_match = re.match(r"(\w+)\s+-->\s+(\w+)", line)
            if rel_match:
                src = rel_match.group(1)
                tgt = rel_match.group(2)
                if src in id_to_uuid and tgt in id_to_uuid:
                    edges.append(
                        {
                            "id": str(uuid.uuid4()),
                            "source_node_id": id_to_uuid[src],
                            "target_node_id": id_to_uuid[tgt],
                            "type": "connection",
                            "data": {},
                            "style": {},
                        }
                    )

        output_nodes = []
        for idx, node in enumerate(nodes):
            col = idx % 3
            row = idx // 3
            output_nodes.append(
                {
                    "id": node["uuid"],
                    "type": node["type"],
                    "position_x": col * 200,
                    "position_y": row * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": node["label"]},
                    "style": {},
                }
            )

        return {
            "title": "Imported PlantUML Deployment Diagram",
            "description": None,
            "diagram_type": "network",
            "nodes": output_nodes,
            "edges": edges,
        }

    # ------------------------------------------------------------------
    # CSV parser (for ER diagrams)
    # ------------------------------------------------------------------

    def parse_csv(self, content: str) -> dict:
        reader = csv.DictReader(io.StringIO(content))
        tables: dict[str, list[dict]] = {}

        for row in reader:
            table_name = row.get("table_name", "").strip()
            if not table_name:
                continue
            if table_name not in tables:
                tables[table_name] = []

            is_pk = row.get("is_pk", "false").strip().lower() == "true"
            is_fk = row.get("is_fk", "false").strip().lower() == "true"
            is_nullable = row.get("is_nullable", "true").strip().lower() == "true"

            tables[table_name].append(
                {
                    "name": row.get("column_name", "").strip(),
                    "type": row.get("data_type", "string").strip(),
                    "pk": is_pk,
                    "fk": is_fk,
                    "nullable": is_nullable,
                }
            )

        # Build nodes
        id_to_uuid: dict[str, str] = {}
        output_nodes = []
        for idx, (table_name, columns) in enumerate(tables.items()):
            node_uuid = str(uuid.uuid4())
            id_to_uuid[table_name] = node_uuid
            col = idx % 3
            row_pos = idx // 3
            output_nodes.append(
                {
                    "id": node_uuid,
                    "type": "entity",
                    "position_x": col * 200,
                    "position_y": row_pos * 150,
                    "width": 150,
                    "height": 40,
                    "data": {"label": table_name, "columns": columns},
                    "style": {},
                }
            )

        # Infer FK edges: columns with is_fk=True and name ending in _id
        edges: list[dict] = []
        for table_name, columns in tables.items():
            for column in columns:
                if column.get("fk") and column["name"].endswith("_id"):
                    # Guess target table from column name (e.g. user_id -> users)
                    ref_base = column["name"][:-3]  # remove _id
                    # Try plural form
                    ref_table = ref_base + "s"
                    if ref_table not in id_to_uuid:
                        ref_table = ref_base
                    if ref_table in id_to_uuid and table_name in id_to_uuid:
                        edges.append(
                            {
                                "id": str(uuid.uuid4()),
                                "source_node_id": id_to_uuid[table_name],
                                "target_node_id": id_to_uuid[ref_table],
                                "type": "relation",
                                "data": {
                                    "label": column["name"],
                                    "cardinality": "||--o{",
                                },
                                "style": {},
                            }
                        )

        return {
            "title": "Imported CSV ER Diagram",
            "description": None,
            "diagram_type": "erd",
            "nodes": output_nodes,
            "edges": edges,
        }
