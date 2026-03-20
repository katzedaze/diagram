"use client";

import type { ShapeDefinition } from "@/lib/shape-definitions";

interface Props {
  shape: ShapeDefinition;
}

export function ShapeLibraryItem({ shape }: Props) {
  const onDragStart = (e: React.DragEvent) => {
    e.dataTransfer.setData("application/diagram-node-type", shape.type);
    e.dataTransfer.effectAllowed = "move";
  };

  return (
    <div
      draggable
      onDragStart={onDragStart}
      className="cursor-grab border rounded p-2 text-center text-xs hover:bg-accent"
    >
      <div className="text-lg">{shape.icon}</div>
      <div>{shape.label}</div>
    </div>
  );
}
