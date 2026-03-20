'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { NetworkNodeData } from '@/types/nodes';

interface FirewallNodeProps {
  id: string;
  data: NetworkNodeData;
  selected: boolean;
}

export function FirewallNode({ id, data, selected }: FirewallNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="firewall" className="flex flex-col items-center">
        <svg width="40" height="48" viewBox="0 0 40 48" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M20 2L4 10v14c0 12 16 20 16 20s16-8 16-20V10L20 2z" />
          <rect x="12" y="16" width="16" height="3" rx="1" />
          <rect x="12" y="22" width="16" height="3" rx="1" />
          <rect x="12" y="28" width="16" height="3" rx="1" />
        </svg>
        <span className="mt-1 text-center text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
