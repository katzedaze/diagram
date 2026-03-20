"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { useCanvasStore } from "@/stores/canvas-store";
import { exportToPng, exportToSvg, exportToJpeg } from "@/lib/export-image";

interface Props {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
}

const formats = [
  { value: "png", label: "PNG Image" },
  { value: "svg", label: "SVG Vector" },
  { value: "jpeg", label: "JPEG Image" },
  { value: "pdf", label: "PDF Document" },
  { value: "json", label: "JSON Data" },
  { value: "mermaid", label: "Mermaid Code" },
  { value: "plantuml", label: "PlantUML Code" },
] as const;

type FormatValue = (typeof formats)[number]["value"];

const FILE_EXTENSIONS: Record<FormatValue, string> = {
  png: "png",
  svg: "svg",
  jpeg: "jpg",
  pdf: "pdf",
  json: "json",
  mermaid: "mmd",
  plantuml: "puml",
};

export function ExportDialog({ open, onOpenChange }: Props) {
  const [format, setFormat] = useState<FormatValue>("png");
  const [exporting, setExporting] = useState(false);
  const diagramId = useCanvasStore((s) => s.diagramId);

  const handleExport = async () => {
    if (!diagramId) return;
    setExporting(true);
    try {
      if (format === "png" || format === "svg" || format === "jpeg") {
        const el = document.querySelector(".react-flow") as HTMLElement | null;
        if (!el) return;
        if (format === "png") await exportToPng(el);
        else if (format === "svg") await exportToSvg(el);
        else await exportToJpeg(el);
      } else {
        const baseUrl =
          process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
        const resp = await fetch(
          `${baseUrl}/api/diagrams/${diagramId}/export?format=${format}`,
          { credentials: "include" },
        );
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `diagram.${FILE_EXTENSIONS[format]}`;
        a.click();
        URL.revokeObjectURL(url);
      }
      onOpenChange(false);
    } finally {
      setExporting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Export Diagram</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          {formats.map((f) => (
            <label key={f.value} className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                name="format"
                value={f.value}
                checked={format === f.value}
                onChange={() => setFormat(f.value)}
              />
              <span className="text-sm">{f.label}</span>
            </label>
          ))}
        </div>
        <Button
          onClick={handleExport}
          disabled={exporting}
          className="w-full mt-4"
        >
          {exporting ? "Exporting..." : "Export"}
        </Button>
      </DialogContent>
    </Dialog>
  );
}
