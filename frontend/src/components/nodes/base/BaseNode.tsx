'use client';

import { type CSSProperties, type ReactNode } from 'react';
import { Handle, Position } from '@xyflow/react';
import { cn } from '@/lib/utils';
import type { NodeStyle } from '@/types/canvas';

export interface HandleConfig {
  top?: boolean;
  right?: boolean;
  bottom?: boolean;
  left?: boolean;
}

export interface BaseNodeProps {
  id: string;
  data: {
    label: string;
    style: NodeStyle;
  };
  selected: boolean;
  children?: ReactNode;
  className?: string;
  handles?: HandleConfig;
}

const DEFAULT_HANDLES: HandleConfig = {
  top: true,
  right: true,
  bottom: true,
  left: true,
};

export function BaseNode({
  id,
  data,
  selected,
  children,
  className,
  handles = DEFAULT_HANDLES,
}: BaseNodeProps) {
  const { style } = data;

  const wrapperStyle: CSSProperties = {
    backgroundColor: style.backgroundColor,
    borderColor: style.borderColor,
    borderWidth: style.borderWidth,
    borderStyle: 'solid',
    borderRadius: style.borderRadius,
    color: style.fontColor,
    fontSize: style.fontSize,
    opacity: style.opacity,
    width: style.width,
    height: style.height,
  };

  return (
    <div
      data-testid={`base-node-${id}`}
      className={cn(
        'relative min-w-[100px] min-h-[40px] p-3',
        selected && 'ring-2 ring-blue-500',
        className,
      )}
      style={wrapperStyle}
    >
      {handles?.top && (
        <Handle type="target" position={Position.Top} id={`${id}-top`} />
      )}
      {handles?.right && (
        <Handle type="source" position={Position.Right} id={`${id}-right`} />
      )}
      {handles?.bottom && (
        <Handle type="source" position={Position.Bottom} id={`${id}-bottom`} />
      )}
      {handles?.left && (
        <Handle type="target" position={Position.Left} id={`${id}-left`} />
      )}

      {children}
    </div>
  );
}
