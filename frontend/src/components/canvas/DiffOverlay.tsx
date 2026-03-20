"use client";

import { useCanvasStore } from "@/stores/canvas-store";

interface LegendItem {
  color: string;
  label: string;
  count: number;
}

export function DiffOverlay() {
  const diffMode = useCanvasStore((s) => s.diffMode);
  const diffEntries = useCanvasStore((s) => s.diffEntries);
  const setDiffMode = useCanvasStore((s) => s.setDiffMode);

  if (!diffMode || diffEntries.length === 0) return null;

  const counts = { added: 0, removed: 0, changed: 0 };
  for (const entry of diffEntries) {
    counts[entry.change_type] += 1;
  }

  const items: LegendItem[] = [
    { color: "#22c55e", label: "Added", count: counts.added },
    { color: "#ef4444", label: "Removed", count: counts.removed },
    { color: "#eab308", label: "Changed", count: counts.changed },
  ];

  return (
    <div className="absolute top-4 right-4 z-50 bg-background border rounded-lg p-3 shadow-md">
      <div className="flex items-center justify-between mb-2">
        <h4 className="text-xs font-semibold">Diff View</h4>
        <button
          onClick={() => setDiffMode(false)}
          className="text-xs text-muted-foreground hover:text-foreground ml-4"
        >
          Close
        </button>
      </div>
      <ul className="space-y-1">
        {items
          .filter((item) => item.count > 0)
          .map((item) => (
            <li key={item.label} className="flex items-center gap-2 text-xs">
              <span
                className="inline-block w-3 h-3 rounded-sm"
                style={{ backgroundColor: item.color }}
              />
              <span>
                {item.label}: {item.count}
              </span>
            </li>
          ))}
      </ul>
    </div>
  );
}
