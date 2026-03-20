"use client";

import { useCallback } from "react";
import {
  ReactFlow,
  Background,
  BackgroundVariant,
  MiniMap,
  Controls,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCanvasStore } from "@/stores/canvas-store";
import { nodeTypes } from "@/components/nodes/node-registry";
import { edgeTypes } from "@/components/edges/edge-registry";
import { useKeyboardShortcuts } from "@/lib/keyboard-shortcuts";
import type { NodeData } from "@/types/nodes";

export function DiagramCanvas() {
  const { nodes, edges, onNodesChange, onEdgesChange, onConnect, addNode } =
    useCanvasStore();

  useKeyboardShortcuts();

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const type = e.dataTransfer.getData("application/diagram-node-type");
      if (!type) return;

      const reactFlowBounds = e.currentTarget.getBoundingClientRect();
      const position = {
        x: e.clientX - reactFlowBounds.left,
        y: e.clientY - reactFlowBounds.top,
      };

      addNode(type as NodeData["type"], position);
    },
    [addNode],
  );

  return (
    <div className="flex-1 h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        onDragOver={onDragOver}
        onDrop={onDrop}
        fitView
        snapToGrid
        snapGrid={[20, 20]}
        deleteKeyCode={["Backspace", "Delete"]}
        multiSelectionKeyCode="Shift"
      >
        <Background variant={BackgroundVariant.Dots} gap={20} size={1} />
        <MiniMap zoomable pannable className="!bg-background !border" />
        <Controls className="!bg-background !border !shadow-md" />
      </ReactFlow>
    </div>
  );
}
