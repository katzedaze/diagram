"use client";

import { useCallback, useMemo } from "react";
import {
  ReactFlow,
  Background,
  BackgroundVariant,
  MiniMap,
  Controls,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCanvasStore } from "@/stores/canvas-store";
import { nodeTypes } from "@/components/nodes/node-registry";
import { edgeTypes } from "@/components/edges/edge-registry";
import { useKeyboardShortcuts } from "@/lib/keyboard-shortcuts";
import { getDiffNodeStyle } from "@/lib/diff-styles";
import { DiffOverlay } from "./DiffOverlay";
import type { NodeData } from "@/types/nodes";

export function DiagramCanvas() {
  const { nodes, edges, onNodesChange, onEdgesChange, onConnect, addNode } =
    useCanvasStore();
  const diffMode = useCanvasStore((s) => s.diffMode);
  const diffEntries = useCanvasStore((s) => s.diffEntries);

  useKeyboardShortcuts();

  const styledNodes = useMemo(() => {
    if (!diffMode || diffEntries.length === 0) return nodes;

    const diffMap = new Map(
      diffEntries
        .filter((e) => e.entity_type === "node")
        .map((e) => [e.id, e.change_type]),
    );

    return nodes.map((node): Node => {
      const changeType = diffMap.get(node.id);
      if (!changeType) return node;
      return { ...node, style: { ...node.style, ...getDiffNodeStyle(changeType) } };
    });
  }, [nodes, diffMode, diffEntries]);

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
    <div className="flex-1 h-full relative">
      <DiffOverlay />
      <ReactFlow
        nodes={styledNodes}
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
