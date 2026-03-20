'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { ClassNodeData } from '@/types/nodes';

interface ClassNodeProps {
  id: string;
  data: ClassNodeData;
  selected: boolean;
}

export function ClassNode({ id, data, selected }: ClassNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="p-0 min-w-[160px]">
      <div data-node-type="class">
        <div className="px-3 py-2 text-center border-b border-gray-300 font-bold">
          {data.stereotype && (
            <div className="text-xs text-gray-500">&laquo;{data.stereotype}&raquo;</div>
          )}
          {data.label}
        </div>
        <div className="px-3 py-2 border-b border-gray-300 text-sm">
          {(data.properties ?? []).map((prop) => (
            <div key={prop}>{prop}</div>
          ))}
        </div>
        <div className="px-3 py-2 text-sm">
          {(data.methods ?? []).map((method) => (
            <div key={method}>{method}</div>
          ))}
        </div>
      </div>
    </BaseNode>
  );
}
