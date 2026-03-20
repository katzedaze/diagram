'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { EntityNodeData, EntityColumn } from '@/types/nodes';

interface EntityNodeProps {
  id: string;
  data: EntityNodeData;
  selected: boolean;
}

function ColumnIcon({ column }: { column: EntityColumn }) {
  if (column.isPrimaryKey) {
    return <span className="mr-1 text-yellow-600" title="Primary Key">🔑</span>;
  }
  if (column.isForeignKey) {
    return <span className="mr-1 text-blue-600" title="Foreign Key">→</span>;
  }
  return <span className="mr-1 text-gray-400">·</span>;
}

export function EntityNode({ id, data, selected }: EntityNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="p-0 min-w-[160px]">
      <div data-node-type="entity">
        <div className="bg-blue-600 text-white px-3 py-2 font-bold text-center rounded-t">
          {data.label}
        </div>
        <div className="divide-y divide-gray-200">
          {(data.columns ?? []).map((col) => (
            <div key={col.name} className="flex items-center px-3 py-1 text-sm">
              <ColumnIcon column={col} />
              <span className="font-medium">{col.name}</span>
              <span className="ml-auto text-gray-500 text-xs">{col.dataType}</span>
            </div>
          ))}
        </div>
      </div>
    </BaseNode>
  );
}
