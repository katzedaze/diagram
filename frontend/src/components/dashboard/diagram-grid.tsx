"use client";

import type { Diagram } from "@/types/diagram";
import { DiagramCard } from "./diagram-card";

interface Props {
  readonly diagrams: Diagram[];
  readonly onDelete: (id: string) => void;
  readonly onDuplicate: (id: string) => void;
}

export function DiagramGrid({ diagrams, onDelete, onDuplicate }: Props) {
  if (diagrams.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-muted-foreground">
        <p className="text-lg font-medium">No diagrams yet</p>
        <p className="text-sm mt-1">
          Create your first diagram to get started.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
      {diagrams.map((diagram) => (
        <DiagramCard
          key={diagram.id}
          diagram={diagram}
          onDelete={onDelete}
          onDuplicate={onDuplicate}
        />
      ))}
    </div>
  );
}
