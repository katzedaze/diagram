"use client";

import { useCanvasStore } from "@/stores/canvas-store";
import { Separator } from "@/components/ui/separator";
import { ToolButton } from "./ToolButton";
import type { ToolMode } from "@/types/canvas";

interface ToolDef {
  mode: ToolMode;
  icon: string;
  label: string;
}

const tools: ToolDef[] = [
  { mode: "select", icon: "\u2196", label: "Select" },
  { mode: "pan", icon: "\u270B", label: "Pan" },
  { mode: "addProcess", icon: "\u25AD", label: "Shape" },
  { mode: "addText", icon: "T", label: "Text" },
];

export function EditorToolbar() {
  const activeTool = useCanvasStore((s) => s.activeTool);
  const setActiveTool = useCanvasStore((s) => s.setActiveTool);

  return (
    <div className="flex items-center gap-1 border-b bg-background px-2 py-1">
      {tools.map((tool) => (
        <ToolButton
          key={tool.mode}
          icon={tool.icon}
          label={tool.label}
          active={activeTool === tool.mode}
          onClick={() => setActiveTool(tool.mode)}
        />
      ))}

      <Separator orientation="vertical" className="mx-1 h-6" />

      <ToolButton
        icon="\u21B6"
        label="Undo"
        active={false}
        onClick={() => {
          /* undo - to be implemented */
        }}
      />
      <ToolButton
        icon="\u21B7"
        label="Redo"
        active={false}
        onClick={() => {
          /* redo - to be implemented */
        }}
      />

      <Separator orientation="vertical" className="mx-1 h-6" />

      <ToolButton
        icon="\uD83D\uDDD1"
        label="Delete Selected"
        active={false}
        onClick={() => useCanvasStore.getState().deleteSelected()}
      />
    </div>
  );
}
