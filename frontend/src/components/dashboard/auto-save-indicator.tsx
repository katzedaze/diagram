"use client";

import { useCanvasStore } from "@/stores/canvas-store";
import { useEffect, useState } from "react";

export function AutoSaveIndicator() {
  const isDirty = useCanvasStore((s) => s.isDirty);
  const lastSavedAt = useCanvasStore((s) => s.lastSavedAt);
  const [text, setText] = useState("");

  useEffect(() => {
    if (isDirty) {
      setText("Saving...");
      return;
    }
    if (!lastSavedAt) {
      setText("");
      return;
    }

    const update = () => {
      const secs = Math.floor(
        (Date.now() - lastSavedAt.getTime()) / 1000,
      );
      if (secs < 60) {
        setText(`Saved ${secs}s ago`);
      } else {
        setText(`Saved ${Math.floor(secs / 60)}m ago`);
      }
    };

    update();
    const interval = setInterval(update, 5000);
    return () => clearInterval(interval);
  }, [isDirty, lastSavedAt]);

  return <span className="text-xs text-muted-foreground">{text}</span>;
}
