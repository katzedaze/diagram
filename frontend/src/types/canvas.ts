import { z } from 'zod';

// --- Zod Schemas ---

export const NodeStyleSchema = z.object({
  backgroundColor: z.string().default('#ffffff'),
  borderColor: z.string().default('#000000'),
  borderWidth: z.number().default(1),
  borderRadius: z.number().default(4),
  fontColor: z.string().default('#000000'),
  fontSize: z.number().default(14),
  opacity: z.number().default(1),
  width: z.number().optional(),
  height: z.number().optional(),
});

export const EdgeStyleSchema = z.object({
  strokeColor: z.string().default('#000000'),
  strokeWidth: z.number().default(2),
  strokeDasharray: z.string().optional(),
  animated: z.boolean().default(false),
  labelFontSize: z.number().default(12),
  labelColor: z.string().default('#000000'),
});

// --- Inferred Types ---

export type NodeStyle = z.infer<typeof NodeStyleSchema>;
export type EdgeStyle = z.infer<typeof EdgeStyleSchema>;

// --- Enum Types ---

export type ToolMode =
  | 'select'
  | 'pan'
  | 'addProcess'
  | 'addDecision'
  | 'addEntity'
  | 'addClass'
  | 'addNetwork'
  | 'addImage'
  | 'addText';

export type DiagramType =
  | 'flowchart'
  | 'erd'
  | 'class'
  | 'network'
  | 'sequence'
  | 'freeform';
