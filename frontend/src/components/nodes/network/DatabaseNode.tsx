'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { NetworkNodeData } from '@/types/nodes';

interface DatabaseNodeProps {
  id: string;
  data: NetworkNodeData;
  selected: boolean;
}

export function DatabaseNode({ id, data, selected }: DatabaseNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="database" className="flex flex-col items-center">
        <svg width="40" height="48" viewBox="0 0 40 48" fill="none" stroke="currentColor" strokeWidth="2">
          <ellipse cx="20" cy="8" rx="16" ry="6" />
          <path d="M4 8v32c0 3.3 7.2 6 16 6s16-2.7 16-6V8" />
          <ellipse cx="20" cy="22" rx="16" ry="6" opacity="0.3" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
