'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface StartEndNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function StartEndNode({ id, data, selected }: StartEndNodeProps) {
  const dataWithRoundedStyle = {
    ...data,
    style: { ...data.style, borderRadius: 9999 },
  };

  return (
    <BaseNode
      id={id}
      data={dataWithRoundedStyle}
      selected={selected}
      className="px-6 py-2"
    >
      <div data-node-type="startend" className="text-center">
        {data.label}
      </div>
    </BaseNode>
  );
}
