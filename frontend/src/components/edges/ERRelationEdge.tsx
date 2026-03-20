"use client";

import {
  BaseEdge,
  EdgeLabelRenderer,
  getStraightPath,
  type EdgeProps,
} from "@xyflow/react";

interface ERRelationEdgeData {
  sourceCardinality?: string;
  targetCardinality?: string;
  label?: string;
  [key: string]: unknown;
}

export function ERRelationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  style,
  markerEnd,
  data,
}: EdgeProps) {
  const edgeData = data as ERRelationEdgeData | undefined;
  const sourceCardinality = edgeData?.sourceCardinality ?? "1";
  const targetCardinality = edgeData?.targetCardinality ?? "N";
  const label = edgeData?.label ?? "";

  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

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
      <BaseEdge id={id} path={edgePath} style={style} markerEnd={markerEnd} />
      <EdgeLabelRenderer>
        <div
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${sourceLabelX}px,${sourceLabelY}px)`,
            pointerEvents: "all",
          }}
          className="rounded bg-background px-1 text-xs font-bold"
        >
          {sourceCardinality}
        </div>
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
        <div
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${targetLabelX}px,${targetLabelY}px)`,
            pointerEvents: "all",
          }}
          className="rounded bg-background px-1 text-xs font-bold"
        >
          {targetCardinality}
        </div>
      </EdgeLabelRenderer>
    </>
  );
}
