import { api } from "@/lib/api-client";

export interface VersionListItem {
  id: string;
  version_number: number;
  label: string | null;
  created_by: string;
  created_at: string;
  node_count: number;
  edge_count: number;
}

export interface DiffEntry {
  id: string;
  change_type: "added" | "removed" | "changed";
  entity_type: "node" | "edge";
  data: Record<string, unknown>;
  previous_data?: Record<string, unknown>;
}

export interface DiffResult {
  from_version: number;
  to_version: number;
  entries: DiffEntry[];
  summary: { added: number; removed: number; changed: number };
}

export async function listVersions(
  diagramId: string,
): Promise<VersionListItem[]> {
  return api.get(`/api/diagrams/${diagramId}/versions`);
}

export async function createSnapshot(
  diagramId: string,
  label?: string,
): Promise<VersionListItem> {
  return api.post(`/api/diagrams/${diagramId}/versions`, { label });
}

export async function getDiff(
  diagramId: string,
  v1: number,
  v2: number,
): Promise<DiffResult> {
  return api.get(`/api/diagrams/${diagramId}/versions/${v1}/diff/${v2}`);
}

export async function restoreVersion(
  diagramId: string,
  versionNumber: number,
): Promise<VersionListItem> {
  return api.post(
    `/api/diagrams/${diagramId}/versions/${versionNumber}/restore`,
  );
}
