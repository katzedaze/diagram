"use client";

import { AutoSaveIndicator } from "@/components/dashboard/auto-save-indicator";

export function TopBar() {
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
      <AutoSaveIndicator />
      <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center text-xs">
        U
      </div>
    </div>
  );
}
