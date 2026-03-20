"use client";

import { TopBar } from "./TopBar";
import { EditorToolbar } from "@/components/toolbar/EditorToolbar";
import { ShapeLibrary } from "@/components/panels/ShapeLibrary";
import { DiagramCanvas } from "@/components/canvas/DiagramCanvas";
import { PropertyPanel } from "@/components/panels/PropertyPanel";

export function EditorLayout() {
  return (
    <div className="h-screen flex flex-col">
      <TopBar />
      <EditorToolbar />
      <div className="flex flex-1 overflow-hidden">
        <ShapeLibrary />
        <DiagramCanvas />
        <PropertyPanel />
      </div>
    </div>
  );
}
