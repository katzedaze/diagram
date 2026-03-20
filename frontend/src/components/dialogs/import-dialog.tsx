"use client";

import { useState, useRef } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";

interface Props {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
}

const ACCEPTED = ".json,.mmd,.mermaid,.puml,.plantuml,.csv";
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10 MB

export function ImportDialog({ open, onOpenChange }: Props) {
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  const handleImport = async () => {
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    if (file.size > MAX_FILE_SIZE) {
      setError("File too large (max 10MB)");
      return;
    }

    setImporting(true);
    setError(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const baseUrl =
        process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const resp = await fetch(`${baseUrl}/api/diagrams/import`, {
        method: "POST",
        credentials: "include",
        body: formData,
      });
      if (!resp.ok) {
        const err = await resp.json();
        throw new Error(
          typeof err.detail === "string" ? err.detail : "Import failed",
        );
      }
      const diagram = await resp.json();
      onOpenChange(false);
      router.push(`/editor/${diagram.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setImporting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Import Diagram</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Supported formats: JSON, Mermaid (.mmd), PlantUML (.puml), CSV
          </p>
          <input
            ref={fileRef}
            type="file"
            accept={ACCEPTED}
            className="block w-full text-sm"
          />
          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>
        <Button
          onClick={handleImport}
          disabled={importing}
          className="w-full mt-4"
        >
          {importing ? "Importing..." : "Import"}
        </Button>
      </DialogContent>
    </Dialog>
  );
}
