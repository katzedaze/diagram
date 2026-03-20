'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { NetworkNodeData } from '@/types/nodes';

interface RouterNodeProps {
  id: string;
  data: NetworkNodeData;
  selected: boolean;
}

export function RouterNode({ id, data, selected }: RouterNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="router" className="flex flex-col items-center">
        <svg width="48" height="48" viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="24" cy="24" r="18" />
          <path d="M12 24h24M24 12v24" />
          <path d="M14 14l20 20M34 14L14 34" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
