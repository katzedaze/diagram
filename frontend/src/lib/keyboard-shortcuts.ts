"use client";

import { useEffect } from "react";
import { toast } from "sonner";
import { useCanvasStore } from "@/stores/canvas-store";
import { createSnapshot } from "@/lib/api/versions";

export function useKeyboardShortcuts() {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const state = useCanvasStore.getState();
      const { copySelected, paste, selectAll, undo, redo } = state;

      if (e.ctrlKey || e.metaKey) {
        switch (e.key) {
          case "c":
            e.preventDefault();
            copySelected();
            break;
          case "v":
            e.preventDefault();
            paste();
            break;
          case "a":
            e.preventDefault();
            selectAll();
            break;
          case "z":
            e.preventDefault();
            if (e.shiftKey) {
              redo();
            } else {
              undo();
            }
            break;
          case "y":
            e.preventDefault();
            redo();
            break;
          case "s":
            e.preventDefault();
            handleManualSave(state.diagramId);
            break;
        }
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);
}

async function handleManualSave(diagramId: string | null): Promise<void> {
  if (!diagramId) {
    toast.error("No diagram to save");
    return;
  }
  try {
    await createSnapshot(diagramId, "Manual save");
    toast.success("Version saved");
  } catch (err) {
    console.error("Manual save failed:", err);
    toast.error("Failed to save version");
  }
}
