import type { NodeStyle } from './canvas';

// --- Base ---

export interface BaseNodeData {
  [key: string]: unknown;
  label: string;
  style: NodeStyle;
}

// --- Process (Flowchart) ---

export interface ProcessNodeData extends BaseNodeData {
  type: 'process';
  description?: string;
}

// --- Decision (Flowchart) ---

export interface DecisionNodeData extends BaseNodeData {
  type: 'decision';
  condition?: string;
}

// --- Entity (ERD) ---

export interface EntityColumn {
  name: string;
  dataType: string;
  isPrimaryKey: boolean;
  isForeignKey: boolean;
  isNullable: boolean;
}

export interface EntityNodeData extends BaseNodeData {
  type: 'entity';
  columns: EntityColumn[];
}

// --- Class (UML) ---

export interface ClassNodeData extends BaseNodeData {
  type: 'class';
  properties: string[];
  methods: string[];
  stereotype?: string;
}

// --- Network ---

export interface NetworkNodeData extends BaseNodeData {
  type: 'network';
  deviceType: 'router' | 'switch' | 'server' | 'firewall' | 'cloud' | 'desktop' | 'other';
  ipAddress?: string;
}

// --- Image ---

export interface ImageNodeData extends BaseNodeData {
  type: 'image';
  imageUrl: string;
  altText?: string;
}

// --- Union ---

export type NodeData =
  | ProcessNodeData
  | DecisionNodeData
  | EntityNodeData
  | ClassNodeData
  | NetworkNodeData
  | ImageNodeData;
