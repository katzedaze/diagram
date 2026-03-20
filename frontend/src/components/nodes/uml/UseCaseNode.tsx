'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface UseCaseNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function UseCaseNode({ id, data, selected }: UseCaseNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected}>
      <div
        data-node-type="usecase"
        className="flex items-center justify-center px-6 py-3 text-center text-sm"
        style={{ borderRadius: '50%', border: '2px solid currentColor' }}
      >
        {data.label}
      </div>
    </BaseNode>
  );
}
