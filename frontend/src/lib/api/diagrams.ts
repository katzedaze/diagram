import { api } from "@/lib/api-client";
import type {
  Diagram,
  PaginatedDiagrams,
  DiagramCreateInput,
} from "@/types/diagram";

interface ListParams {
  page?: number;
  limit?: number;
  q?: string;
  type?: string;
  sort?: string;
}

export async function listDiagrams(
  params: ListParams = {},
): Promise<PaginatedDiagrams> {
  const searchParams = new URLSearchParams();
  if (params.page) searchParams.set("page", String(params.page));
  if (params.limit) searchParams.set("limit", String(params.limit));
  if (params.q) searchParams.set("q", params.q);
  if (params.type) searchParams.set("type", params.type);
  if (params.sort) searchParams.set("sort", params.sort);
  const query = searchParams.toString();
  return api.get<PaginatedDiagrams>(
    `/api/diagrams${query ? `?${query}` : ""}`,
  );
}

export async function getDiagram(id: string): Promise<Diagram> {
  return api.get<Diagram>(`/api/diagrams/${id}`);
}

export async function createDiagram(
  data: DiagramCreateInput,
): Promise<Diagram> {
  return api.post<Diagram>("/api/diagrams", data);
}

export async function updateDiagram(
  id: string,
  data: Partial<DiagramCreateInput>,
): Promise<Diagram> {
  return api.put<Diagram>(`/api/diagrams/${id}`, data);
}

export async function deleteDiagram(id: string): Promise<void> {
  return api.delete(`/api/diagrams/${id}`);
}

export async function duplicateDiagram(id: string): Promise<Diagram> {
  return api.post<Diagram>(`/api/diagrams/${id}/duplicate`);
}

export async function saveCanvasFull(
  id: string,
  nodes: unknown[],
  edges: unknown[],
): Promise<void> {
  return api.put(`/api/diagrams/${id}/canvas`, { nodes, edges });
}

export async function saveCanvasPatch(
  id: string,
  payload: unknown,
): Promise<void> {
  return api.patch(`/api/diagrams/${id}/canvas`, payload);
}
