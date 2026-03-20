"use client";

import { useEffect, useRef } from "react";
import { useCanvasStore } from "@/stores/canvas-store";

export function useAutoSave(debounceMs = 300) {
  const isDirty = useCanvasStore((s) => s.isDirty);
  const saveToServer = useCanvasStore((s) => s.saveToServer);
  const timerRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => {
    if (!isDirty) return;

    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => {
      saveToServer();
    }, debounceMs);

    return () => clearTimeout(timerRef.current);
  }, [isDirty, saveToServer, debounceMs]);
}
