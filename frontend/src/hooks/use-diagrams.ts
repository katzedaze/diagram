"use client";

import { useState, useEffect, useCallback } from "react";
import * as diagramApi from "@/lib/api/diagrams";
import type {
  PaginatedDiagrams,
  DiagramCreateInput,
} from "@/types/diagram";

interface UseDiagramsParams {
  page?: number;
  q?: string;
  type?: string;
}

export function useDiagrams(params: UseDiagramsParams = {}) {
  const [data, setData] = useState<PaginatedDiagrams | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const result = await diagramApi.listDiagrams(params);
      setData(result);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, [params.page, params.q, params.type]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { data, loading, error, refresh };
}

export function useCreateDiagram() {
  const [loading, setLoading] = useState(false);

  const create = useCallback(async (data: DiagramCreateInput) => {
    setLoading(true);
    try {
      return await diagramApi.createDiagram(data);
    } finally {
      setLoading(false);
    }
  }, []);

  return { create, loading };
}

export function useDeleteDiagram() {
  const [loading, setLoading] = useState(false);

  const remove = useCallback(async (id: string) => {
    setLoading(true);
    try {
      await diagramApi.deleteDiagram(id);
    } finally {
      setLoading(false);
    }
  }, []);

  return { remove, loading };
}
