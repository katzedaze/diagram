from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

from app.models.diagram import DiagramVersion
from app.repositories.diagram import DiagramRepository
from app.repositories.version import VersionRepository
from app.schemas.version import DiffEntry, DiffResult


AUTO_SNAPSHOT_INTERVAL = timedelta(minutes=5)


class VersionService:
    def __init__(
        self,
        version_repo: VersionRepository,
        canvas_repo: DiagramRepository,
    ) -> None:
        self._version_repo = version_repo
        self._canvas_repo = canvas_repo

    async def should_auto_snapshot(self, diagram_id: uuid.UUID) -> bool:
        latest = await self._version_repo.get_latest_version(diagram_id)
        if latest is None:
            return True
        elapsed = datetime.now(tz=timezone.utc) - latest.created_at.replace(
            tzinfo=timezone.utc
        )
        return elapsed >= AUTO_SNAPSHOT_INTERVAL

    async def create_auto_snapshot(
        self,
        diagram_id: uuid.UUID,
        created_by: uuid.UUID,
    ) -> DiagramVersion | None:
        if not await self.should_auto_snapshot(diagram_id):
            return None
        return await self._create_snapshot(diagram_id, created_by, label=None)

    async def create_manual_snapshot(
        self,
        diagram_id: uuid.UUID,
        created_by: uuid.UUID,
        label: str | None = None,
    ) -> DiagramVersion:
        return await self._create_snapshot(diagram_id, created_by, label=label)

    def compute_diff(
        self,
        snapshot_a: dict,
        snapshot_b: dict,
        from_version: int,
        to_version: int,
    ) -> DiffResult:
        entries: list[DiffEntry] = []

        for entity_type in ("node", "edge"):
            key = "nodes" if entity_type == "node" else "edges"
            items_a = {item["id"]: item for item in snapshot_a.get(key, [])}
            items_b = {item["id"]: item for item in snapshot_b.get(key, [])}

            # Added in B
            for item_id, item_data in items_b.items():
                if item_id not in items_a:
                    entries.append(
                        DiffEntry(
                            id=uuid.UUID(item_id) if isinstance(item_id, str) else item_id,
                            change_type="added",
                            entity_type=entity_type,
                            data=item_data,
                        )
                    )

            # Removed from A
            for item_id, item_data in items_a.items():
                if item_id not in items_b:
                    entries.append(
                        DiffEntry(
                            id=uuid.UUID(item_id) if isinstance(item_id, str) else item_id,
                            change_type="removed",
                            entity_type=entity_type,
                            data=item_data,
                        )
                    )

            # Changed
            for item_id in items_a:
                if item_id in items_b and items_a[item_id] != items_b[item_id]:
                    entries.append(
                        DiffEntry(
                            id=uuid.UUID(item_id) if isinstance(item_id, str) else item_id,
                            change_type="changed",
                            entity_type=entity_type,
                            data=items_b[item_id],
                            previous_data=items_a[item_id],
                        )
                    )

        summary = {"added": 0, "removed": 0, "changed": 0}
        for entry in entries:
            summary[entry.change_type] += 1

        return DiffResult(
            from_version=from_version,
            to_version=to_version,
            entries=entries,
            summary=summary,
        )

    async def restore_version(
        self,
        diagram_id: uuid.UUID,
        version_number: int,
        restored_by: uuid.UUID,
    ) -> tuple[DiagramVersion, int]:
        """Restore canvas to a specific version and create a new version.

        Returns the new version and the restored version number.
        """
        target = await self._version_repo.get_by_version_number(
            diagram_id, version_number
        )
        if target is None:
            raise ValueError(f"Version {version_number} not found")
        if target.snapshot is None:
            raise ValueError(
                f"Version {version_number} snapshot has been pruned"
            )

        await self._canvas_repo.restore_snapshot(diagram_id, target.snapshot)

        new_version = await self._version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot=target.snapshot,
            created_by=restored_by,
            label=f"Restored from version {version_number}",
        )
        return new_version, version_number

    async def _create_snapshot(
        self,
        diagram_id: uuid.UUID,
        created_by: uuid.UUID,
        label: str | None = None,
    ) -> DiagramVersion:
        snapshot = await self._canvas_repo.get_current_snapshot(diagram_id)
        latest = await self._version_repo.get_latest_version(diagram_id)

        diff_data: dict | None = None
        if latest is not None and latest.snapshot is not None:
            diff_result = self.compute_diff(
                latest.snapshot,
                snapshot,
                from_version=latest.version_number,
                to_version=latest.version_number + 1,
            )
            diff_data = diff_result.model_dump(mode="json")

        version = await self._version_repo.create_snapshot(
            diagram_id=diagram_id,
            snapshot=snapshot,
            created_by=created_by,
            diff=diff_data,
            label=label,
        )

        await self._version_repo.prune_old_snapshots(diagram_id, keep_latest=100)

        return version
