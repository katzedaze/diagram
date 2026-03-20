"use client";

import { useState } from "react";
import { TopBar } from "./TopBar";
import { EditorToolbar } from "@/components/toolbar/EditorToolbar";
import { ShapeLibrary } from "@/components/panels/ShapeLibrary";
import { DiagramCanvas } from "@/components/canvas/DiagramCanvas";
import { PropertyPanel } from "@/components/panels/PropertyPanel";
import { VersionHistoryPanel } from "@/components/panels/VersionHistoryPanel";

export function EditorLayout() {
  const [rightPanel, setRightPanel] = useState<"properties" | "versions">(
    "properties",
  );

  return (
    <div className="h-screen flex flex-col">
      <TopBar
        rightPanel={rightPanel}
        onToggleRightPanel={() =>
          setRightPanel((p) =>
            p === "properties" ? "versions" : "properties",
          )
        }
      />
      <EditorToolbar />
      <div className="flex flex-1 overflow-hidden">
        <ShapeLibrary />
        <DiagramCanvas />
        {rightPanel === "properties" ? (
          <PropertyPanel />
        ) : (
          <VersionHistoryPanel />
        )}
      </div>
    </div>
  );
}
