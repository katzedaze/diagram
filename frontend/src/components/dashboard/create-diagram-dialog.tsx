"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { DiagramCreateInput } from "@/types/diagram";

interface Props {
  readonly onCreate: (data: DiagramCreateInput) => Promise<void>;
  readonly loading: boolean;
}

const DIAGRAM_TYPES = [
  { value: "generic", label: "Generic" },
  { value: "flowchart", label: "Flowchart" },
  { value: "erd", label: "ERD" },
  { value: "uml", label: "UML" },
  { value: "network", label: "Network" },
] as const;

export function CreateDiagramDialog({ onCreate, loading }: Props) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [diagramType, setDiagramType] =
    useState<DiagramCreateInput["diagram_type"]>("generic");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await onCreate({ title: title.trim(), diagram_type: diagramType });
    setTitle("");
    setDiagramType("generic");
    setOpen(false);
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button />}>New Diagram</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create New Diagram</DialogTitle>
          <DialogDescription>
            Give your diagram a name and choose a type.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="grid gap-4">
          <div className="grid gap-2">
            <Label htmlFor="title">Title</Label>
            <Input
              id="title"
              placeholder="My Diagram"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              autoFocus
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="type">Type</Label>
            <select
              id="type"
              value={diagramType}
              onChange={(e) =>
                setDiagramType(
                  e.target.value as DiagramCreateInput["diagram_type"],
                )
              }
              className="h-8 w-full rounded-lg border border-input bg-transparent px-2.5 py-1 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              {DIAGRAM_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <DialogFooter>
            <Button type="submit" disabled={!title.trim() || loading}>
              {loading ? "Creating..." : "Create"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
