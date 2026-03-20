'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface CircleNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function CircleNode({ id, data, selected }: CircleNodeProps) {
  const circleData = {
    ...data,
    style: { ...data.style, borderRadius: 9999 },
  };

  return (
    <BaseNode id={id} data={circleData} selected={selected} className="flex items-center justify-center aspect-square">
      <div data-node-type="circle" className="text-center">
        {data.label}
      </div>
    </BaseNode>
  );
}
