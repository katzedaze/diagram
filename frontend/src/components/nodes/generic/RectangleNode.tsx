'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface RectangleNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function RectangleNode({ id, data, selected }: RectangleNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-4 py-2">
      <div data-node-type="rectangle" className="text-center">
        {data.label}
      </div>
    </BaseNode>
  );
}
