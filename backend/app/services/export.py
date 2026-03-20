from __future__ import annotations

import re
import uuid

from app.repositories.diagram import DiagramRepository


class ExportService:
    def __init__(self, diagram_repo: DiagramRepository) -> None:
        self._repo = diagram_repo

    # ------------------------------------------------------------------
    # JSON export
    # ------------------------------------------------------------------

    async def export_json(self, diagram_id: uuid.UUID) -> dict:
        """Export diagram data as JSON (nodes, edges, metadata)."""
        diagram = await self._repo.get_by_id(diagram_id, include_canvas=True)
        if not diagram:
            raise ValueError("Diagram not found")
        snapshot = await self._repo.get_current_snapshot(diagram_id)
        return {
            "title": diagram.title,
            "description": diagram.description,
            "diagram_type": diagram.diagram_type,
            "nodes": snapshot["nodes"],
            "edges": snapshot["edges"],
        }

    # ------------------------------------------------------------------
    # Mermaid export
    # ------------------------------------------------------------------

    def export_mermaid(self, diagram_data: dict) -> str:
        """Convert diagram data to Mermaid syntax."""
        diagram_type = diagram_data.get("diagram_type", "generic")
        nodes = diagram_data.get("nodes", [])
        edges = diagram_data.get("edges", [])

        if diagram_type == "flowchart":
            return self._to_mermaid_flowchart(nodes, edges)
        elif diagram_type == "erd":
            return self._to_mermaid_erd(nodes, edges)
        elif diagram_type == "uml":
            return self._to_mermaid_class_diagram(nodes, edges)
        else:
            return self._to_mermaid_flowchart(nodes, edges)

    # ------------------------------------------------------------------
    # PlantUML export
    # ------------------------------------------------------------------

    def export_plantuml(self, diagram_data: dict) -> str:
        """Convert diagram data to PlantUML syntax."""
        diagram_type = diagram_data.get("diagram_type", "generic")
        nodes = diagram_data.get("nodes", [])
        edges = diagram_data.get("edges", [])

        if diagram_type == "flowchart":
            return self._to_plantuml_activity(nodes, edges)
        elif diagram_type == "erd":
            return self._to_plantuml_erd(nodes, edges)
        elif diagram_type == "uml":
            return self._to_plantuml_class(nodes, edges)
        elif diagram_type == "network":
            return self._to_plantuml_deployment(nodes, edges)
        else:
            return self._to_plantuml_activity(nodes, edges)

    # ------------------------------------------------------------------
    # Mermaid generators
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_id(node_id: str) -> str:
        """Create a safe Mermaid node id from a UUID or arbitrary string."""
        return "n" + re.sub(r"[^a-zA-Z0-9]", "", node_id)[:12]

    def _to_mermaid_flowchart(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["graph TD"]
        id_map: dict[str, str] = {}

        for node in nodes:
            nid = self._safe_id(node["id"])
            id_map[node["id"]] = nid
            label = node.get("data", {}).get("label", "")
            node_type = node.get("type", "process")

            if node_type == "decision":
                lines.append(f'    {nid}{{"{label}"}}')
            elif node_type in ("startEnd", "start", "end"):
                lines.append(f'    {nid}(["{label}"])')
            elif node_type == "io":
                lines.append(f'    {nid}[/"{label}"/]')
            else:
                lines.append(f'    {nid}["{label}"]')

        for edge in edges:
            src = id_map.get(edge["source_node_id"], edge["source_node_id"])
            tgt = id_map.get(edge["target_node_id"], edge["target_node_id"])
            edge_label = edge.get("data", {}).get("label", "")
            if edge_label:
                lines.append(f"    {src} -->|{edge_label}| {tgt}")
            else:
                lines.append(f"    {src} --> {tgt}")

        return "\n".join(lines)

    def _to_mermaid_erd(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["erDiagram"]
        id_map: dict[str, str] = {}

        for node in nodes:
            label = node.get("data", {}).get("label", "Entity")
            entity_name = re.sub(r"[^a-zA-Z0-9_]", "_", label).upper()
            id_map[node["id"]] = entity_name
            fields = node.get("data", {}).get("fields", [])
            lines.append(f"    {entity_name} {{")
            for field in fields:
                field_type = field.get("type", "string")
                field_name = field.get("name", "field")
                pk = " PK" if field.get("pk") else ""
                lines.append(f"        {field_type} {field_name}{pk}")
            lines.append("    }")

        for edge in edges:
            src = id_map.get(edge["source_node_id"], "UNKNOWN")
            tgt = id_map.get(edge["target_node_id"], "UNKNOWN")
            rel_label = edge.get("data", {}).get("label", "relates")
            cardinality = edge.get("data", {}).get("cardinality", "||--o{")
            lines.append(f"    {src} {cardinality} {tgt} : {rel_label}")

        return "\n".join(lines)

    def _to_mermaid_class_diagram(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["classDiagram"]
        id_map: dict[str, str] = {}

        for node in nodes:
            label = node.get("data", {}).get("label", "Class")
            class_name = re.sub(r"[^a-zA-Z0-9_]", "", label)
            id_map[node["id"]] = class_name
            lines.append(f"    class {class_name} {{")
            for attr in node.get("data", {}).get("attributes", []):
                lines.append(f"        +{attr}")
            for method in node.get("data", {}).get("methods", []):
                lines.append(f"        +{method}()")
            lines.append("    }")

        for edge in edges:
            src = id_map.get(edge["source_node_id"], "Unknown")
            tgt = id_map.get(edge["target_node_id"], "Unknown")
            rel_type = edge.get("data", {}).get("relationship", "-->")
            lines.append(f"    {src} {rel_type} {tgt}")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # PlantUML generators
    # ------------------------------------------------------------------

    def _to_plantuml_activity(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]

        # Build adjacency for ordering
        id_to_node: dict[str, dict] = {n["id"]: n for n in nodes}
        edge_map: dict[str, list[dict]] = {}
        for edge in edges:
            src = edge["source_node_id"]
            edge_map.setdefault(src, []).append(edge)

        visited: set[str] = set()

        def _emit(node_id: str) -> None:
            if node_id in visited:
                return
            visited.add(node_id)
            node = id_to_node.get(node_id)
            if node is None:
                return
            label = node.get("data", {}).get("label", "")
            node_type = node.get("type", "process")

            if node_type in ("start",):
                lines.append("start")
            elif node_type in ("end",):
                lines.append("stop")
            elif node_type == "decision":
                lines.append(f"if ({label}?) then (yes)")
                outgoing = edge_map.get(node_id, [])
                if len(outgoing) >= 1:
                    _emit(outgoing[0]["target_node_id"])
                if len(outgoing) >= 2:
                    lines.append("else (no)")
                    _emit(outgoing[1]["target_node_id"])
                lines.append("endif")
                return
            else:
                lines.append(f":{label};")

            for out_edge in edge_map.get(node_id, []):
                _emit(out_edge["target_node_id"])

        # Find start nodes (no incoming edges)
        has_incoming = {e["target_node_id"] for e in edges}
        start_nodes = [n["id"] for n in nodes if n["id"] not in has_incoming]
        if not start_nodes and nodes:
            start_nodes = [nodes[0]["id"]]

        for start_id in start_nodes:
            _emit(start_id)

        lines.append("@enduml")
        return "\n".join(lines)

    def _to_plantuml_erd(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        id_map: dict[str, str] = {}

        for node in nodes:
            label = node.get("data", {}).get("label", "Entity")
            entity_name = re.sub(r"[^a-zA-Z0-9_]", "_", label)
            id_map[node["id"]] = entity_name
            lines.append(f"entity {entity_name} {{")
            for field in node.get("data", {}).get("fields", []):
                field_name = field.get("name", "field")
                field_type = field.get("type", "String")
                pk = " <<PK>>" if field.get("pk") else ""
                prefix = "*" if field.get("pk") else " "
                lines.append(f"  {prefix}{field_name} : {field_type}{pk}")
            lines.append("}")

        for edge in edges:
            src = id_map.get(edge["source_node_id"], "Unknown")
            tgt = id_map.get(edge["target_node_id"], "Unknown")
            label = edge.get("data", {}).get("label", "")
            lines.append(f'{src} --> {tgt} : {label}')

        lines.append("@enduml")
        return "\n".join(lines)

    def _to_plantuml_class(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        id_map: dict[str, str] = {}

        for node in nodes:
            label = node.get("data", {}).get("label", "Class")
            class_name = re.sub(r"[^a-zA-Z0-9_]", "", label)
            id_map[node["id"]] = class_name
            lines.append(f"class {class_name} {{")
            for attr in node.get("data", {}).get("attributes", []):
                lines.append(f"  +{attr}")
            for method in node.get("data", {}).get("methods", []):
                lines.append(f"  +{method}()")
            lines.append("}")

        for edge in edges:
            src = id_map.get(edge["source_node_id"], "Unknown")
            tgt = id_map.get(edge["target_node_id"], "Unknown")
            rel = edge.get("data", {}).get("relationship", "-->")
            lines.append(f"{src} {rel} {tgt}")

        lines.append("@enduml")
        return "\n".join(lines)

    def _to_plantuml_deployment(self, nodes: list[dict], edges: list[dict]) -> str:
        lines = ["@startuml"]
        id_map: dict[str, str] = {}

        for node in nodes:
            label = node.get("data", {}).get("label", "Node")
            safe = re.sub(r"[^a-zA-Z0-9_]", "", label).lower()
            id_map[node["id"]] = safe
            node_type = node.get("type", "node")

            if node_type == "database":
                lines.append(f'database "{label}" as {safe}')
            elif node_type == "cloud":
                lines.append(f'cloud "{label}" as {safe}')
            else:
                lines.append(f'node "{label}" as {safe}')

        for edge in edges:
            src = id_map.get(edge["source_node_id"], "unknown")
            tgt = id_map.get(edge["target_node_id"], "unknown")
            lines.append(f"{src} --> {tgt}")

        lines.append("@enduml")
        return "\n".join(lines)
