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

// --- Undo/Redo types ---

interface HistoryEntry {
  nodes: Node[];
  edges: Edge[];
}

const MAX_UNDO_STACK = 50;

// --- Diff mode types ---

export interface DiffEntry {
  id: string;
  change_type: 'added' | 'removed' | 'changed';
  entity_type: 'node' | 'edge';
  data: Record<string, unknown>;
  previous_data?: Record<string, unknown>;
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

  // Undo/Redo
  undoStack: HistoryEntry[];
  redoStack: HistoryEntry[];
  pushUndoState: () => void;
  undo: () => void;
  redo: () => void;

  // Diff mode
  diffMode: boolean;
  diffEntries: DiffEntry[];
  setDiffMode: (enabled: boolean, entries?: DiffEntry[]) => void;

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
  undoStack: [],
  redoStack: [],
  diffMode: false,
  diffEntries: [],

  pushUndoState: () => {
    const { nodes, edges, undoStack } = get();
    const entry: HistoryEntry = {
      nodes: nodes.map((n) => ({ ...n })),
      edges: edges.map((e) => ({ ...e })),
    };
    const trimmed = undoStack.length >= MAX_UNDO_STACK
      ? undoStack.slice(1)
      : undoStack;
    set({ undoStack: [...trimmed, entry], redoStack: [] });
  },

  undo: () => {
    const { undoStack, nodes, edges } = get();
    if (undoStack.length === 0) return;
    const previous = undoStack[undoStack.length - 1];
    const remaining = undoStack.slice(0, -1);
    const currentEntry: HistoryEntry = {
      nodes: nodes.map((n) => ({ ...n })),
      edges: edges.map((e) => ({ ...e })),
    };
    set((state) => ({
      undoStack: remaining,
      redoStack: [...state.redoStack, currentEntry],
      nodes: previous.nodes,
      edges: previous.edges,
      isDirty: true,
    }));
  },

  redo: () => {
    const { redoStack, nodes, edges } = get();
    if (redoStack.length === 0) return;
    const next = redoStack[redoStack.length - 1];
    const remaining = redoStack.slice(0, -1);
    const currentEntry: HistoryEntry = {
      nodes: nodes.map((n) => ({ ...n })),
      edges: edges.map((e) => ({ ...e })),
    };
    set((state) => ({
      redoStack: remaining,
      undoStack: [...state.undoStack, currentEntry],
      nodes: next.nodes,
      edges: next.edges,
      isDirty: true,
    }));
  },

  setDiffMode: (enabled, entries) => {
    set({ diffMode: enabled, diffEntries: entries ?? [] });
  },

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
    get().pushUndoState();
    set((state) => ({
      edges: addEdge(connection, state.edges),
      isDirty: true,
    }));
  },

  addNode: (type, position) => {
    get().pushUndoState();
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
    get().pushUndoState();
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
    get().pushUndoState();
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
