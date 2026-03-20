import { z } from "zod";

// --- Zod Schemas ---

export const diagramCreateSchema = z.object({
  title: z.string().min(1).max(255),
  description: z.string().optional(),
  diagram_type: z
    .enum(["flowchart", "erd", "uml", "network", "generic"])
    .default("generic"),
});

export type DiagramCreateInput = z.infer<typeof diagramCreateSchema>;

// --- API Response Types ---

export interface Diagram {
  id: string;
  user_id: string;
  title: string;
  description: string | null;
  diagram_type: string;
  thumbnail_url: string | null;
  is_template: boolean;
  template_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedDiagrams {
  items: Diagram[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}
