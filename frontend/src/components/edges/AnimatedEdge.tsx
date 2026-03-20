"use client";

import { BaseEdge, getBezierPath, type EdgeProps } from "@xyflow/react";

const animatedEdgeStyles = `
@keyframes dash {
  to {
    stroke-dashoffset: -10;
  }
}
`;

export function AnimatedEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  style,
  markerEnd,
}: EdgeProps) {
  const [edgePath] = getBezierPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
  });

  const animatedStyle = {
    ...style,
    strokeDasharray: "5 5",
    animation: "dash 1s linear infinite",
  };

  return (
    <>
      <style>{animatedEdgeStyles}</style>
      <BaseEdge id={id} path={edgePath} style={animatedStyle} markerEnd={markerEnd} />
    </>
  );
}
