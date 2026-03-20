import uuid
from datetime import datetime, timezone, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.diagram import DiagramVersion

pytestmark = pytest.mark.asyncio


class TestCanvasPut:
    async def test_replace_canvas_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Canvas Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert resp.status_code == 401

    async def test_replace_canvas_success(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Canvas Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.put(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": [
                    {"type": "default", "position_x": 10, "position_y": 20},
                    {"type": "default", "position_x": 100, "position_y": 200},
                ],
                "edges": [],
            },
        )
        assert resp.status_code == 200

    async def test_replace_canvas_not_found(self, auth_client):
        import uuid

        resp = await auth_client.put(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={"nodes": [], "edges": []},
        )
        assert resp.status_code == 404


class TestCanvasPatch:
    async def test_patch_canvas_requires_auth(self, client, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Patch Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={"nodes": {"added": [], "updated": [], "removed": []}, "edges": {"added": [], "updated": [], "removed": []}},
        )
        assert resp.status_code == 401

    async def test_patch_canvas_add_nodes(self, auth_client):
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Patch Test", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]
        resp = await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [
                        {"type": "default", "position_x": 50, "position_y": 60}
                    ],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 200

    async def test_patch_canvas_not_found(self, auth_client):
        import uuid

        resp = await auth_client.patch(
            f"/api/diagrams/{uuid.uuid4()}/canvas",
            json={"nodes": {"added": [], "updated": [], "removed": []}, "edges": {"added": [], "updated": [], "removed": []}},
        )
        assert resp.status_code == 404


class TestCanvasPatchAutoSnapshot:
    async def test_auto_snapshot_created_on_patch(self, auth_client, db_session: AsyncSession):
        """PATCH triggers auto-snapshot when no prior version exists (>5min gap)."""
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Auto Snap", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]

        # No versions exist yet, so auto-snapshot interval is met
        resp = await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [{"type": "default", "position_x": 10, "position_y": 20}],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )
        assert resp.status_code == 200

        # Verify a version was created for this diagram
        stmt = select(DiagramVersion).where(
            DiagramVersion.diagram_id == uuid.UUID(diagram_id)
        )
        result = await db_session.execute(stmt)
        versions = list(result.scalars().all())
        assert len(versions) >= 1
        assert versions[0].snapshot is not None

    async def test_auto_snapshot_skipped_when_recent(self, auth_client, db_session: AsyncSession):
        """PATCH does NOT create a second snapshot if last one is <5min old."""
        create_resp = await auth_client.post(
            "/api/diagrams", json={"title": "Skip Snap", "diagram_type": "generic"}
        )
        diagram_id = create_resp.json()["id"]

        # First PATCH: triggers auto-snapshot (no prior versions)
        await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [{"type": "default", "position_x": 1, "position_y": 2}],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )

        # Count versions after first PATCH
        stmt = select(DiagramVersion).where(
            DiagramVersion.diagram_id == uuid.UUID(diagram_id)
        )
        result = await db_session.execute(stmt)
        count_after_first = len(list(result.scalars().all()))

        # Second PATCH immediately: should NOT create another snapshot
        await auth_client.patch(
            f"/api/diagrams/{diagram_id}/canvas",
            json={
                "nodes": {
                    "added": [{"type": "default", "position_x": 99, "position_y": 99}],
                    "updated": [],
                    "removed": [],
                },
                "edges": {"added": [], "updated": [], "removed": []},
            },
        )

        result = await db_session.execute(stmt)
        count_after_second = len(list(result.scalars().all()))
        assert count_after_second == count_after_first
