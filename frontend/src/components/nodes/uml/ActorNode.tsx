'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface ActorNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function ActorNode({ id, data, selected }: ActorNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="actor" className="flex flex-col items-center">
        <svg width="40" height="60" viewBox="0 0 40 60" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="20" cy="10" r="8" />
          <line x1="20" y1="18" x2="20" y2="40" />
          <line x1="4" y1="28" x2="36" y2="28" />
          <line x1="20" y1="40" x2="8" y2="56" />
          <line x1="20" y1="40" x2="32" y2="56" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
