'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface IONodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function IONode({ id, data, selected }: IONodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-4 py-2">
      <div
        data-node-type="io"
        className="flex items-center justify-center"
        style={{ transform: 'skewX(-15deg)' }}
      >
        <span style={{ transform: 'skewX(15deg)' }}>{data.label}</span>
      </div>
    </BaseNode>
  );
}
