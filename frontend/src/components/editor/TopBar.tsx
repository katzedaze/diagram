"use client";

import { useCanvasStore } from "@/stores/canvas-store";

function formatTimeAgo(date: Date): string {
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  return `${minutes}m ago`;
}

export function TopBar() {
  const isDirty = useCanvasStore((s) => s.isDirty);
  const lastSavedAt = useCanvasStore((s) => s.lastSavedAt);

  const saveStatus = isDirty
    ? "Unsaved changes"
    : lastSavedAt
      ? `Saved ${formatTimeAgo(lastSavedAt)}`
      : "New diagram";

  return (
    <div className="h-12 border-b bg-background flex items-center px-4 gap-4">
      <span className="font-bold text-primary">DiagramTool</span>
      <div className="border-l h-6" />
      <div className="flex gap-2 text-sm">
        <button className="px-2 py-1 rounded hover:bg-accent">File</button>
        <button className="px-2 py-1 rounded hover:bg-accent">Edit</button>
        <button className="px-2 py-1 rounded hover:bg-accent">View</button>
        <button className="px-2 py-1 rounded hover:bg-accent">Insert</button>
      </div>
      <div className="flex-1" />
      <span className="text-xs text-muted-foreground">{saveStatus}</span>
      <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center text-xs">
        U
      </div>
    </div>
  );
}
