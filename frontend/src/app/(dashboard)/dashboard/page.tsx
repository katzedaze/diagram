"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { Input } from "@/components/ui/input";
import { useDiagrams, useCreateDiagram, useDeleteDiagram } from "@/hooks/use-diagrams";
import { DiagramGrid } from "@/components/dashboard/diagram-grid";
import { CreateDiagramDialog } from "@/components/dashboard/create-diagram-dialog";
import { TemplateGallery } from "@/components/dashboard/template-gallery";
import * as diagramApi from "@/lib/api/diagrams";
import type { DiagramCreateInput } from "@/types/diagram";

const DIAGRAM_TYPES = [
  { value: "", label: "All types" },
  { value: "generic", label: "Generic" },
  { value: "flowchart", label: "Flowchart" },
  { value: "erd", label: "ERD" },
  { value: "uml", label: "UML" },
  { value: "network", label: "Network" },
] as const;

export default function DashboardPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [page] = useState(1);

  const { data, loading, error, refresh } = useDiagrams({
    page,
    q: search || undefined,
    type: typeFilter || undefined,
  });

  const { create, loading: creating } = useCreateDiagram();
  const { remove } = useDeleteDiagram();

  const handleCreate = useCallback(
    async (input: DiagramCreateInput) => {
      const diagram = await create(input);
      if (diagram) {
        router.push(`/editor/${diagram.id}`);
      }
    },
    [create, router],
  );

  const handleDelete = useCallback(
    async (id: string) => {
      await remove(id);
      refresh();
    },
    [remove, refresh],
  );

  const handleDuplicate = useCallback(
    async (id: string) => {
      await diagramApi.duplicateDiagram(id);
      refresh();
    },
    [refresh],
  );

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
          <span className="font-bold text-primary text-lg">DiagramTool</span>
          <div className="flex-1" />
          <Input
            placeholder="Search diagrams..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="max-w-xs"
          />
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="h-8 rounded-lg border border-input bg-transparent px-2.5 py-1 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            {DIAGRAM_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
          <CreateDiagramDialog onCreate={handleCreate} loading={creating} />
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        <TemplateGallery />
        {error && (
          <p className="text-destructive text-sm mb-4">{error}</p>
        )}
        {loading && !data ? (
          <p className="text-muted-foreground text-sm">Loading...</p>
        ) : (
          <DiagramGrid
            diagrams={data?.items ?? []}
            onDelete={handleDelete}
            onDuplicate={handleDuplicate}
          />
        )}
      </main>
    </div>
  );
}
