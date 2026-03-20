import { create } from 'zustand';
import {
  type Node,
  type Edge,
  type OnNodesChange,
  type OnEdgesChange,
  type OnConnect,
  type XYPosition,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
} from '@xyflow/react';
import type { ToolMode } from '@/types/canvas';
import type { NodeData } from '@/types/nodes';
import { saveCanvasPatch } from '@/lib/api/diagrams';

// --- Helper ---

function createDefaultNodeData(type: NodeData['type']): NodeData {
  const baseStyle = {
    backgroundColor: '#ffffff',
    borderColor: '#000000',
    borderWidth: 1,
    borderRadius: 4,
    fontColor: '#000000',
    fontSize: 14,
    opacity: 1,
  };

  switch (type) {
    case 'process':
      return { type: 'process', label: 'Process', style: baseStyle };
    case 'decision':
      return { type: 'decision', label: 'Decision', style: baseStyle };
    case 'entity':
      return { type: 'entity', label: 'Entity', style: baseStyle, columns: [] };
    case 'class':
      return { type: 'class', label: 'Class', style: baseStyle, properties: [], methods: [] };
    case 'network':
      return { type: 'network', label: 'Device', style: baseStyle, deviceType: 'server' };
    case 'image':
      return { type: 'image', label: 'Image', style: baseStyle, imageUrl: '', altText: '' };
  }
}

// --- State Interface ---

export interface CanvasState {
  nodes: Node[];
  edges: Edge[];
  selectedNodeIds: string[];
  selectedEdgeIds: string[];
  activeTool: ToolMode;
  isDirty: boolean;
  lastSavedAt: Date | null;
  clipboard: Node[];
  diagramId: string | null;

  // React Flow handlers
  onNodesChange: OnNodesChange;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;

  // Operations
  addNode: (type: NodeData['type'], position: XYPosition) => void;
  updateNodeData: (id: string, data: Record<string, unknown>) => void;
  deleteSelected: () => void;

  // Clipboard & Selection
  copySelected: () => void;
  paste: () => void;
  selectAll: () => void;

  // Tool
  setActiveTool: (tool: ToolMode) => void;

  // Save
  markClean: () => void;
  setDiagramId: (id: string) => void;
  saveToServer: () => Promise<void>;
}

// --- Store ---

export const useCanvasStore = create<CanvasState>((set, get) => ({
  nodes: [],
  edges: [],
  selectedNodeIds: [],
  selectedEdgeIds: [],
  activeTool: 'select',
  isDirty: false,
  lastSavedAt: null,
  clipboard: [],
  diagramId: null,

  onNodesChange: (changes) => {
    set((state) => {
      const updatedNodes = applyNodeChanges(changes, state.nodes);
      const selectedNodeIds = updatedNodes
        .filter((n) => n.selected)
        .map((n) => n.id);
      return { nodes: updatedNodes, selectedNodeIds, isDirty: true };
    });
  },

  onEdgesChange: (changes) => {
    set((state) => {
      const updatedEdges = applyEdgeChanges(changes, state.edges);
      const selectedEdgeIds = updatedEdges
        .filter((e) => e.selected)
        .map((e) => e.id);
      return { edges: updatedEdges, selectedEdgeIds, isDirty: true };
    });
  },

  onConnect: (connection) => {
    set((state) => ({
      edges: addEdge(connection, state.edges),
      isDirty: true,
    }));
  },

  addNode: (type, position) => {
    const id = `node-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const data = createDefaultNodeData(type);
    const newNode: Node = {
      id,
      type,
      position,
      data,
    };
    set((state) => ({
      nodes: [...state.nodes, newNode],
      isDirty: true,
    }));
  },

  updateNodeData: (id, data) => {
    set((state) => ({
      nodes: state.nodes.map((node) =>
        node.id === id
          ? { ...node, data: { ...node.data, ...data } }
          : node
      ),
      isDirty: true,
    }));
  },

  deleteSelected: () => {
    const { selectedNodeIds, selectedEdgeIds } = get();
    set((state) => ({
      nodes: state.nodes.filter((n) => !selectedNodeIds.includes(n.id)),
      edges: state.edges.filter(
        (e) =>
          !selectedEdgeIds.includes(e.id) &&
          !selectedNodeIds.includes(e.source) &&
          !selectedNodeIds.includes(e.target)
      ),
      selectedNodeIds: [],
      selectedEdgeIds: [],
      isDirty: true,
    }));
  },

  copySelected: () => {
    const selected = get().nodes.filter((n) => n.selected);
    set({ clipboard: selected });
  },

  paste: () => {
    const { clipboard } = get();
    if (clipboard.length === 0) return;
    const offset = 50;
    const newNodes = clipboard.map((node) => ({
      ...node,
      id: `node-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      position: { x: node.position.x + offset, y: node.position.y + offset },
      selected: true,
    }));
    set((state) => ({
      nodes: [
        ...state.nodes.map((n) => ({ ...n, selected: false })),
        ...newNodes,
      ],
      isDirty: true,
    }));
  },

  selectAll: () => {
    set((state) => ({
      nodes: state.nodes.map((n) => ({ ...n, selected: true })),
    }));
  },

  setActiveTool: (tool) => {
    set({ activeTool: tool });
  },

  markClean: () => {
    set({ isDirty: false, lastSavedAt: new Date() });
  },

  setDiagramId: (id) => {
    set({ diagramId: id });
  },

  saveToServer: async () => {
    const { diagramId, nodes, edges, isDirty } = get();
    if (!diagramId || !isDirty) return;
    try {
      await saveCanvasPatch(diagramId, {
        nodes: { added: nodes, updated: [], removed: [] },
        edges: { added: edges, updated: [], removed: [] },
      });
      get().markClean();
    } catch (error) {
      console.error("Auto-save failed:", error);
    }
  },
}));
