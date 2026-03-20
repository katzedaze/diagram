'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface DiamondNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function DiamondNode({ id, data, selected }: DiamondNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-2 py-2">
      <div
        data-node-type="diamond"
        className="flex items-center justify-center"
        style={{ transform: 'rotate(45deg)' }}
      >
        <span style={{ transform: 'rotate(-45deg)' }}>{data.label}</span>
      </div>
    </BaseNode>
  );
}
