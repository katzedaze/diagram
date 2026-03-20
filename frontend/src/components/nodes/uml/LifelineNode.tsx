'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface LifelineNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function LifelineNode({ id, data, selected }: LifelineNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="flex flex-col items-center">
      <div data-node-type="lifeline" className="flex flex-col items-center">
        <div className="border border-gray-400 px-4 py-2 bg-white text-center text-sm font-medium">
          {data.label}
        </div>
        <div
          className="border-l-2 border-dashed border-gray-400"
          style={{ height: 80, width: 0 }}
        />
      </div>
    </BaseNode>
  );
}
