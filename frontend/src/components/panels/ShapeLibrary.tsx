"use client";

import { useState } from "react";
import { Input } from "@/components/ui/input";
import { shapeDefinitions, shapeCategories } from "@/lib/shape-definitions";
import { ShapeLibraryItem } from "./ShapeLibraryItem";

export function ShapeLibrary() {
  const [search, setSearch] = useState("");

  const filtered = shapeDefinitions.filter((s) =>
    s.label.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="w-[200px] border-r bg-background flex flex-col h-full">
      <div className="p-2 border-b">
        <Input
          placeholder="Search shapes..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="h-8 text-xs"
        />
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-4">
        {shapeCategories.map((cat) => {
          const shapes = filtered.filter((s) => s.category === cat);
          if (shapes.length === 0) return null;
          return (
            <div key={cat}>
              <h3 className="text-xs font-bold uppercase text-muted-foreground mb-2">
                {cat}
              </h3>
              <div className="grid grid-cols-3 gap-1">
                {shapes.map((s) => (
                  <ShapeLibraryItem key={s.type} shape={s} />
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
