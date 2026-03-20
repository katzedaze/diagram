"use client";

import { useEffect } from "react";
import { useCanvasStore } from "@/stores/canvas-store";

export function useKeyboardShortcuts() {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const { copySelected, paste, selectAll, undo, redo } =
        useCanvasStore.getState();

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
        }
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);
}
