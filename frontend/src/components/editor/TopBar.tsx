"use client";

import { useState } from "react";
import { AutoSaveIndicator } from "@/components/dashboard/auto-save-indicator";
import { ExportDialog } from "@/components/dialogs/export-dialog";
import { ImportDialog } from "@/components/dialogs/import-dialog";

interface TopBarProps {
  rightPanel: "properties" | "versions";
  onToggleRightPanel: () => void;
}

export function TopBar({ rightPanel, onToggleRightPanel }: TopBarProps) {
  const [showExport, setShowExport] = useState(false);
  const [showImport, setShowImport] = useState(false);

  return (
    <>
      <div className="h-12 border-b bg-background flex items-center px-4 gap-4">
        <span className="font-bold text-primary">DiagramTool</span>
        <div className="border-l h-6" />
        <div className="flex gap-2 text-sm">
          <button className="px-2 py-1 rounded hover:bg-accent">File</button>
          <button className="px-2 py-1 rounded hover:bg-accent">Edit</button>
          <button className="px-2 py-1 rounded hover:bg-accent">View</button>
          <button className="px-2 py-1 rounded hover:bg-accent">Insert</button>
        </div>
        <div className="border-l h-6" />
        <div className="flex gap-2 text-sm">
          <button
            onClick={() => setShowExport(true)}
            className="px-2 py-1 rounded hover:bg-accent"
          >
            Export
          </button>
          <button
            onClick={() => setShowImport(true)}
            className="px-2 py-1 rounded hover:bg-accent"
          >
            Import
          </button>
        </div>
        <div className="flex-1" />
        <AutoSaveIndicator />
        <button
          onClick={onToggleRightPanel}
          className="text-xs px-2 py-1 rounded border hover:bg-accent"
          title="Toggle right panel"
        >
          {rightPanel === "properties" ? "Versions" : "Properties"}
        </button>
        <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center text-xs">
          U
        </div>
      </div>
      <ExportDialog open={showExport} onOpenChange={setShowExport} />
      <ImportDialog open={showImport} onOpenChange={setShowImport} />
    </>
  );
}
