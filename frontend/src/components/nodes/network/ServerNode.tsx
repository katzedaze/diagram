'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { NetworkNodeData } from '@/types/nodes';

interface ServerNodeProps {
  id: string;
  data: NetworkNodeData;
  selected: boolean;
}

export function ServerNode({ id, data, selected }: ServerNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="server" className="flex flex-col items-center">
        <svg width="40" height="48" viewBox="0 0 40 48" fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="4" y="2" width="32" height="12" rx="2" />
          <circle cx="30" cy="8" r="2" fill="currentColor" />
          <rect x="4" y="18" width="32" height="12" rx="2" />
          <circle cx="30" cy="24" r="2" fill="currentColor" />
          <rect x="4" y="34" width="32" height="12" rx="2" />
          <circle cx="30" cy="40" r="2" fill="currentColor" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
