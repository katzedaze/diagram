import { api } from "@/lib/api-client";

export interface Template {
  id: string;
  title: string;
  description: string | null;
  diagram_type: string;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface TemplateList {
  items: Template[];
  system_count: number;
  user_count: number;
}

export async function listTemplates(): Promise<TemplateList> {
  return api.get("/api/templates");
}

export async function saveAsTemplate(
  diagramId: string,
  title: string,
): Promise<Template> {
  return api.post("/api/templates", { diagram_id: diagramId, title });
}

export async function useTemplate(
  templateId: string,
  title: string,
): Promise<{ id: string }> {
  return api.post(`/api/templates/${templateId}/use`, { title });
}

export async function deleteTemplate(templateId: string): Promise<void> {
  return api.delete(`/api/templates/${templateId}`);
}
