'use client';

import { BaseNode } from '@/components/nodes/base/BaseNode';
import type { ImageNodeData } from '@/types/nodes';

interface ImageNodeProps {
  id: string;
  data: ImageNodeData;
  selected: boolean;
}

export function ImageNode({ id, data, selected }: ImageNodeProps) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="p-1">
      <div data-node-type="image" className="flex flex-col items-center">
        {data.imageUrl ? (
          <img
            src={data.imageUrl}
            alt={data.altText ?? data.label}
            className="max-w-full h-auto"
          />
        ) : (
          <div className="flex items-center justify-center w-full h-24 bg-gray-100 text-gray-400 text-sm">
            No image
          </div>
        )}
        {data.label && (
          <span className="mt-1 text-center text-sm">{data.label}</span>
        )}
      </div>
    </BaseNode>
  );
}
