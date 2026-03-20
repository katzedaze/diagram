"use client";

import { useCallback } from "react";
import { useCanvasStore } from "@/stores/canvas-store";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";

export function PropertyPanel() {
  const nodes = useCanvasStore((s) => s.nodes);
  const updateNodeData = useCanvasStore((s) => s.updateNodeData);
  const selectedNode = nodes.find((n) => n.selected);

  const onUpdateData = useCallback(
    (field: string, value: unknown) => {
      if (!selectedNode) return;
      updateNodeData(selectedNode.id, { [field]: value });
    },
    [selectedNode, updateNodeData],
  );

  const onUpdateStyle = useCallback(
    (field: string, value: unknown) => {
      if (!selectedNode) return;
      const currentStyle = (selectedNode.data as Record<string, unknown>).style ?? {};
      updateNodeData(selectedNode.id, {
        style: { ...(currentStyle as Record<string, unknown>), [field]: value },
      });
    },
    [selectedNode, updateNodeData],
  );

  if (!selectedNode) {
    return (
      <div className="w-[220px] border-l bg-background p-4">
        <p className="text-sm text-muted-foreground">No selection</p>
      </div>
    );
  }

  const data = selectedNode.data as Record<string, unknown>;
  const style = (data.style as Record<string, unknown>) ?? {};

  return (
    <div className="w-[220px] border-l bg-background p-4 overflow-y-auto h-full">
      <h3 className="text-sm font-semibold mb-3">Properties</h3>

      <div className="space-y-3">
        <div>
          <Label className="text-xs">Type</Label>
          <Input
            value={String(data.type ?? selectedNode.type ?? "")}
            disabled
            className="h-8 text-xs mt-1"
          />
        </div>

        <div>
          <Label className="text-xs">Label</Label>
          <Input
            value={String(data.label ?? "")}
            onChange={(e) => onUpdateData("label", e.target.value)}
            className="h-8 text-xs mt-1"
          />
        </div>

        <Separator />

        <h4 className="text-xs font-semibold text-muted-foreground">Position</h4>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <Label className="text-xs">X</Label>
            <Input
              type="number"
              value={Math.round(selectedNode.position.x)}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (!Number.isNaN(val)) {
                  useCanvasStore.getState().onNodesChange([
                    {
                      id: selectedNode.id,
                      type: "position",
                      position: { x: val, y: selectedNode.position.y },
                    },
                  ]);
                }
              }}
              className="h-8 text-xs mt-1"
            />
          </div>
          <div>
            <Label className="text-xs">Y</Label>
            <Input
              type="number"
              value={Math.round(selectedNode.position.y)}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (!Number.isNaN(val)) {
                  useCanvasStore.getState().onNodesChange([
                    {
                      id: selectedNode.id,
                      type: "position",
                      position: { x: selectedNode.position.x, y: val },
                    },
                  ]);
                }
              }}
              className="h-8 text-xs mt-1"
            />
          </div>
        </div>

        <h4 className="text-xs font-semibold text-muted-foreground">Size</h4>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <Label className="text-xs">W</Label>
            <Input
              type="number"
              value={Number(style.width ?? 150)}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (!Number.isNaN(val) && val > 0) onUpdateStyle("width", val);
              }}
              className="h-8 text-xs mt-1"
            />
          </div>
          <div>
            <Label className="text-xs">H</Label>
            <Input
              type="number"
              value={Number(style.height ?? 60)}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (!Number.isNaN(val) && val > 0) onUpdateStyle("height", val);
              }}
              className="h-8 text-xs mt-1"
            />
          </div>
        </div>

        <Separator />

        <h4 className="text-xs font-semibold text-muted-foreground">Style</h4>
        <div>
          <Label className="text-xs">Fill Color</Label>
          <Input
            type="color"
            value={String(style.backgroundColor ?? "#ffffff")}
            onChange={(e) => onUpdateStyle("backgroundColor", e.target.value)}
            className="h-8 mt-1 p-1 cursor-pointer"
          />
        </div>
        <div>
          <Label className="text-xs">Border Color</Label>
          <Input
            type="color"
            value={String(style.borderColor ?? "#000000")}
            onChange={(e) => onUpdateStyle("borderColor", e.target.value)}
            className="h-8 mt-1 p-1 cursor-pointer"
          />
        </div>
        <div>
          <Label className="text-xs">Font Size</Label>
          <Input
            type="number"
            value={Number(style.fontSize ?? 14)}
            onChange={(e) => {
              const val = Number(e.target.value);
              if (!Number.isNaN(val) && val > 0) onUpdateStyle("fontSize", val);
            }}
            className="h-8 text-xs mt-1"
          />
        </div>
      </div>
    </div>
  );
}
