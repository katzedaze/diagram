'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { DecisionNodeData } from '@/types/nodes';

interface DecisionNodeProps {
  id: string;
  data: DecisionNodeData;
  selected: boolean;
}

export function DecisionNode({ id, data, selected }: DecisionNodeProps) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="px-2 py-2"
    >
      <div
        data-node-type="decision"
        className="flex items-center justify-center"
        style={{ transform: 'rotate(45deg)' }}
      >
        <span style={{ transform: 'rotate(-45deg)' }}>{data.label}</span>
      </div>
    </BaseNode>
  );
}
