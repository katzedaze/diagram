"use client";

import {
  BaseEdge,
  EdgeLabelRenderer,
  getStraightPath,
  type EdgeProps,
} from "@xyflow/react";

type UMLLineStyle = "solid" | "dashed";
type UMLArrowType = "none" | "open" | "closed" | "diamond" | "filledDiamond";

interface UMLAssociationEdgeData {
  lineStyle?: UMLLineStyle;
  sourceArrow?: UMLArrowType;
  targetArrow?: UMLArrowType;
  label?: string;
  sourceLabel?: string;
  targetLabel?: string;
  [key: string]: unknown;
}

export function UMLAssociationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  style,
  markerEnd,
  data,
}: EdgeProps) {
  const edgeData = data as UMLAssociationEdgeData | undefined;
  const lineStyle = edgeData?.lineStyle ?? "solid";
  const label = edgeData?.label ?? "";
  const sourceLabel = edgeData?.sourceLabel ?? "";
  const targetLabel = edgeData?.targetLabel ?? "";

  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

  const mergedStyle = {
    ...style,
    strokeDasharray: lineStyle === "dashed" ? "6 3" : undefined,
  };

  const dx = targetX - sourceX;
  const dy = targetY - sourceY;
  const len = Math.sqrt(dx * dx + dy * dy) || 1;
  const offset = 20;

  const sourceLabelX = sourceX + (dx / len) * offset;
  const sourceLabelY = sourceY + (dy / len) * offset;
  const targetLabelX = targetX - (dx / len) * offset;
  const targetLabelY = targetY - (dy / len) * offset;

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={mergedStyle} markerEnd={markerEnd} />
      <EdgeLabelRenderer>
        {sourceLabel && (
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${sourceLabelX}px,${sourceLabelY}px)`,
              pointerEvents: "all",
            }}
            className="rounded bg-background px-1 text-xs"
          >
            {sourceLabel}
          </div>
        )}
        {label && (
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
              pointerEvents: "all",
            }}
            className="rounded bg-background px-1 text-xs italic"
          >
            {label}
          </div>
        )}
        {targetLabel && (
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${targetLabelX}px,${targetLabelY}px)`,
              pointerEvents: "all",
            }}
            className="rounded bg-background px-1 text-xs"
          >
            {targetLabel}
          </div>
        )}
      </EdgeLabelRenderer>
    </>
  );
}
