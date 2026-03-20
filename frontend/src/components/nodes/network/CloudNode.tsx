'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { NetworkNodeData } from '@/types/nodes';

interface CloudNodeProps {
  id: string;
  data: NetworkNodeData;
  selected: boolean;
}

export function CloudNode({ id, data, selected }: CloudNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="cloud" className="flex flex-col items-center">
        <svg width="60" height="40" viewBox="0 0 60 40" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M15 32a10 10 0 0 1-2-19.9A12 12 0 0 1 35 6a12 12 0 0 1 11.5 8.5A8 8 0 0 1 48 32H15z" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
