'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { ProcessNodeData } from '@/types/nodes';

interface ProcessNodeProps {
  id: string;
  data: ProcessNodeData;
  selected: boolean;
}

export function ProcessNode({ id, data, selected }: ProcessNodeProps) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="px-4 py-2"
    >
      <div data-node-type="process" className="text-center">
        {data.label}
      </div>
    </BaseNode>
  );
}
