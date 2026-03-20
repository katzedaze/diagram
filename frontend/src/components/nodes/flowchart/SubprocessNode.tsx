'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface SubprocessNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function SubprocessNode({ id, data, selected }: SubprocessNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-4 py-2">
      <div
        data-node-type="subprocess"
        className="text-center"
        style={{
          boxShadow: 'inset 4px 0 0 0 currentColor, inset -4px 0 0 0 currentColor',
          padding: '4px 8px',
        }}
      >
        {data.label}
      </div>
    </BaseNode>
  );
}
