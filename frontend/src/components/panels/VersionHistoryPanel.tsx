"use client";

import { useState, useCallback } from "react";
import { useCanvasStore } from "@/stores/canvas-store";
import {
  listVersions,
  restoreVersion,
  getDiff,
  type VersionListItem,
} from "@/lib/api/versions";

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function VersionHistoryPanel() {
  const diagramId = useCanvasStore((s) => s.diagramId);
  const setDiffMode = useCanvasStore((s) => s.setDiffMode);

  const [versions, setVersions] = useState<VersionListItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<Set<number>>(new Set());

  const refresh = useCallback(async () => {
    if (!diagramId) return;
    setLoading(true);
    try {
      const data = await listVersions(diagramId);
      setVersions(data);
    } catch (err) {
      console.error("Failed to load versions:", err);
    } finally {
      setLoading(false);
    }
  }, [diagramId]);

  const handleRestore = useCallback(
    async (versionNumber: number) => {
      if (!diagramId) return;
      try {
        await restoreVersion(diagramId, versionNumber);
        await refresh();
      } catch (err) {
        console.error("Restore failed:", err);
      }
    },
    [diagramId, refresh],
  );

  const handleCompare = useCallback(async () => {
    if (!diagramId || selected.size !== 2) return;
    const [v1, v2] = [...selected].sort((a, b) => a - b);
    try {
      const diff = await getDiff(diagramId, v1, v2);
      setDiffMode(true, diff.entries);
    } catch (err) {
      console.error("Diff failed:", err);
    }
  }, [diagramId, selected, setDiffMode]);

  const toggleSelect = (versionNumber: number) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(versionNumber)) {
        next.delete(versionNumber);
      } else if (next.size < 2) {
        next.add(versionNumber);
      }
      return next;
    });
  };

  return (
    <div className="w-[220px] border-l bg-background p-4 overflow-y-auto h-full">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold">Versions</h3>
        <button
          onClick={refresh}
          className="text-xs px-2 py-1 rounded hover:bg-accent border"
        >
          {loading ? "..." : "Refresh"}
        </button>
      </div>

      {selected.size === 2 && (
        <button
          onClick={handleCompare}
          className="w-full text-xs px-2 py-1 mb-2 rounded bg-primary text-primary-foreground hover:opacity-90"
        >
          Compare selected
        </button>
      )}

      {versions.length === 0 && !loading && (
        <p className="text-xs text-muted-foreground">No versions yet</p>
      )}

      <ul className="space-y-2">
        {versions.map((v) => (
          <li
            key={v.id}
            onClick={() => toggleSelect(v.version_number)}
            className={`text-xs p-2 rounded border cursor-pointer ${
              selected.has(v.version_number)
                ? "border-primary bg-primary/10"
                : "hover:bg-accent"
            }`}
          >
            <div className="flex justify-between items-center">
              <span className="font-medium">v{v.version_number}</span>
              <span className="text-muted-foreground">
                {formatDate(v.created_at)}
              </span>
            </div>
            {v.label && (
              <p className="text-muted-foreground mt-0.5 truncate">
                {v.label}
              </p>
            )}
            <div className="flex justify-between mt-1 text-muted-foreground">
              <span>
                {v.node_count}N / {v.edge_count}E
              </span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleRestore(v.version_number);
                }}
                className="text-primary hover:underline"
              >
                Restore
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
