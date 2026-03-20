from __future__ import annotations

from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generate_diagram_pdf(diagram_data: dict) -> bytes:
    """Generate a PDF representation of a diagram.

    Renders the title, description, and all nodes as labeled rectangles.
    Edges are listed below the nodes section.
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 50
    y = height - margin

    # -- Title --
    title = diagram_data.get("title", "Diagram")
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, y, title)
    y -= 25

    # -- Description --
    description = diagram_data.get("description") or ""
    if description:
        c.setFont("Helvetica", 10)
        c.drawString(margin, y, description)
        y -= 20

    # -- Diagram type --
    diagram_type = diagram_data.get("diagram_type", "generic")
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(margin, y, f"Type: {diagram_type}")
    y -= 30

    # -- Nodes --
    nodes = diagram_data.get("nodes", [])
    if nodes:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(margin, y, "Nodes")
        y -= 20

        for node in nodes:
            if y < margin + 40:
                c.showPage()
                y = height - margin

            label = node.get("data", {}).get("label", "")
            node_type = node.get("type", "")

            # Draw a rectangle for the node
            rect_x = margin
            rect_width = 250
            rect_height = 25
            c.setStrokeColorRGB(0.3, 0.3, 0.3)
            c.setFillColorRGB(0.95, 0.95, 0.95)
            c.rect(rect_x, y - rect_height, rect_width, rect_height, fill=1)

            # Draw label
            c.setFillColorRGB(0, 0, 0)
            c.setFont("Helvetica", 10)
            c.drawString(rect_x + 5, y - rect_height + 8, f"[{node_type}] {label}")
            y -= rect_height + 10

    # -- Edges --
    edges = diagram_data.get("edges", [])
    if edges:
        if y < margin + 40:
            c.showPage()
            y = height - margin

        c.setFont("Helvetica-Bold", 12)
        c.drawString(margin, y, "Connections")
        y -= 20

        # Build a node id -> label lookup
        node_labels: dict[str, str] = {}
        for node in nodes:
            nid = node.get("id", "")
            label = node.get("data", {}).get("label", nid)
            node_labels[nid] = label

        c.setFont("Helvetica", 10)
        for edge in edges:
            if y < margin + 20:
                c.showPage()
                y = height - margin

            src_label = node_labels.get(edge.get("source_node_id", ""), "?")
            tgt_label = node_labels.get(edge.get("target_node_id", ""), "?")
            edge_label = edge.get("data", {}).get("label", "")
            arrow_text = f"{src_label}  ->  {tgt_label}"
            if edge_label:
                arrow_text += f"  [{edge_label}]"
            c.drawString(margin + 10, y, arrow_text)
            y -= 15

    c.save()
    return buffer.getvalue()
