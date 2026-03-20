import { describe, it, expect, beforeEach } from 'vitest';
import { useCanvasStore } from '@/stores/canvas-store';

describe('canvas-store', () => {
  beforeEach(() => {
    // Reset the store to initial state before each test
    useCanvasStore.setState({
      nodes: [],
      edges: [],
      selectedNodeIds: [],
      selectedEdgeIds: [],
      activeTool: 'select',
      isDirty: false,
      lastSavedAt: null,
    });
  });

  it('initializes with empty state', () => {
    const state = useCanvasStore.getState();
    expect(state.nodes).toEqual([]);
    expect(state.edges).toEqual([]);
    expect(state.selectedNodeIds).toEqual([]);
    expect(state.selectedEdgeIds).toEqual([]);
    expect(state.activeTool).toBe('select');
    expect(state.isDirty).toBe(false);
    expect(state.lastSavedAt).toBeNull();
  });

  it('addNode adds a node and sets isDirty', () => {
    const { addNode } = useCanvasStore.getState();
    addNode('process', { x: 100, y: 200 });

    const state = useCanvasStore.getState();
    expect(state.nodes).toHaveLength(1);
    expect(state.nodes[0].position).toEqual({ x: 100, y: 200 });
    expect(state.nodes[0].type).toBe('process');
    expect(state.nodes[0].data.label).toBe('Process');
    expect(state.isDirty).toBe(true);
  });

  it('addNode creates different node types', () => {
    const { addNode } = useCanvasStore.getState();
    addNode('decision', { x: 0, y: 0 });
    addNode('entity', { x: 50, y: 50 });

    const state = useCanvasStore.getState();
    expect(state.nodes).toHaveLength(2);
    expect(state.nodes[0].data.label).toBe('Decision');
    expect(state.nodes[1].data.label).toBe('Entity');
  });

  it('deleteSelected removes selected nodes', () => {
    const { addNode } = useCanvasStore.getState();
    addNode('process', { x: 0, y: 0 });
    addNode('process', { x: 100, y: 100 });

    // Simulate selecting the first node
    const nodes = useCanvasStore.getState().nodes;
    useCanvasStore.setState({
      nodes: nodes.map((n, i) => (i === 0 ? { ...n, selected: true } : n)),
      selectedNodeIds: [nodes[0].id],
    });

    useCanvasStore.getState().deleteSelected();

    const state = useCanvasStore.getState();
    expect(state.nodes).toHaveLength(1);
    expect(state.nodes[0].id).toBe(nodes[1].id);
    expect(state.selectedNodeIds).toEqual([]);
    expect(state.isDirty).toBe(true);
  });

  it('deleteSelected also removes connected edges', () => {
    const { addNode } = useCanvasStore.getState();
    addNode('process', { x: 0, y: 0 });
    addNode('process', { x: 200, y: 0 });

    const nodes = useCanvasStore.getState().nodes;
    useCanvasStore.setState({
      edges: [{ id: 'e1', source: nodes[0].id, target: nodes[1].id }],
      nodes: nodes.map((n, i) => (i === 0 ? { ...n, selected: true } : n)),
      selectedNodeIds: [nodes[0].id],
    });

    useCanvasStore.getState().deleteSelected();

    const state = useCanvasStore.getState();
    expect(state.nodes).toHaveLength(1);
    expect(state.edges).toHaveLength(0);
  });

  it('isDirty is set by mutations and cleared by markClean', () => {
    expect(useCanvasStore.getState().isDirty).toBe(false);

    useCanvasStore.getState().addNode('process', { x: 0, y: 0 });
    expect(useCanvasStore.getState().isDirty).toBe(true);

    useCanvasStore.getState().markClean();
    expect(useCanvasStore.getState().isDirty).toBe(false);
    expect(useCanvasStore.getState().lastSavedAt).toBeInstanceOf(Date);
  });

  it('updateNodeData updates a specific node', () => {
    useCanvasStore.getState().addNode('process', { x: 0, y: 0 });
    const nodeId = useCanvasStore.getState().nodes[0].id;

    useCanvasStore.getState().updateNodeData(nodeId, { label: 'Updated Label' });

    const state = useCanvasStore.getState();
    expect(state.nodes[0].data.label).toBe('Updated Label');
    expect(state.isDirty).toBe(true);
  });

  it('updateNodeData does not affect other nodes', () => {
    const { addNode } = useCanvasStore.getState();
    addNode('process', { x: 0, y: 0 });
    addNode('decision', { x: 100, y: 100 });

    const nodes = useCanvasStore.getState().nodes;
    useCanvasStore.getState().updateNodeData(nodes[0].id, { label: 'Changed' });

    const state = useCanvasStore.getState();
    expect(state.nodes[0].data.label).toBe('Changed');
    expect(state.nodes[1].data.label).toBe('Decision');
  });

  it('setActiveTool changes the active tool', () => {
    useCanvasStore.getState().setActiveTool('pan');
    expect(useCanvasStore.getState().activeTool).toBe('pan');

    useCanvasStore.getState().setActiveTool('addProcess');
    expect(useCanvasStore.getState().activeTool).toBe('addProcess');
  });
});
