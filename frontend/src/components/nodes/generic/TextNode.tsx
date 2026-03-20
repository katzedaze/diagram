'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { BaseNodeData } from '@/types/nodes';

interface TextNodeProps {
  id: string;
  data: BaseNodeData;
  selected: boolean;
}

export function TextNode({ id, data, selected }: TextNodeProps) {
  const textData = {
    ...data,
    style: {
      ...data.style,
      backgroundColor: 'transparent',
      borderColor: 'transparent',
      borderWidth: 0,
    },
  };

  return (
    <BaseNode id={id} data={textData} selected={selected}>
      <div data-node-type="text">{data.label}</div>
    </BaseNode>
  );
}
