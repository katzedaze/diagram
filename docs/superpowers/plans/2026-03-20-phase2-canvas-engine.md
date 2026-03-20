# Phase 2: Core Canvas Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the React Flow canvas with custom nodes (all diagram types), custom edges, Zustand state management, drag-and-drop from shape library, inline editing, and property panel.

**Architecture:** React Flow canvas wrapped in Zustand store for state management. Custom nodes for each diagram type. Left sidebar with shape library for D&D. Right panel for property editing.

**Tech Stack:** React Flow (@xyflow/react), Zustand, Next.js 16, shadcn/ui, TypeScript, Zod

**Spec:** `docs/superpowers/specs/2026-03-20-diagram-tool-design.md`
**Depends on:** Phase 1 (infrastructure + auth)

---

## File Structure

```text
frontend/src/
├── stores/
│   └── canvas-store.ts                          # Zustand canvas state (nodes, edges, operations)
├── types/
│   ├── canvas.ts                                # Canvas Zod schemas & TS types
│   └── nodes.ts                                 # Node data type definitions
├── components/
│   ├── nodes/
│   │   ├── base/
│   │   │   └── BaseNode.tsx                     # Common wrapper (resize, selection, handles)
│   │   ├── flowchart/
│   │   │   ├── ProcessNode.tsx                  # Rectangle process
│   │   │   ├── DecisionNode.tsx                 # Diamond decision
│   │   │   ├── StartEndNode.tsx                 # Rounded start/end
│   │   │   ├── IONode.tsx                       # Parallelogram I/O
│   │   │   └── SubprocessNode.tsx               # Double-bordered subprocess
│   │   ├── erd/
│   │   │   ├── EntityNode.tsx                   # Table with columns
│   │   │   └── RelationshipNode.tsx             # ER relationship diamond
│   │   ├── uml/
│   │   │   ├── ClassNode.tsx                    # Class with attributes + methods
│   │   │   ├── ActorNode.tsx                    # Stick figure actor
│   │   │   ├── LifelineNode.tsx                 # Sequence diagram lifeline
│   │   │   └── UseCaseNode.tsx                  # Ellipse use case
│   │   ├── network/
│   │   │   ├── ServerNode.tsx                   # Server icon
│   │   │   ├── DatabaseNode.tsx                 # DB cylinder
│   │   │   ├── CloudNode.tsx                    # Cloud shape
│   │   │   ├── RouterNode.tsx                   # Router icon
│   │   │   └── FirewallNode.tsx                 # Firewall icon
│   │   ├── generic/
│   │   │   ├── RectangleNode.tsx                # Generic rectangle
│   │   │   ├── CircleNode.tsx                   # Circle
│   │   │   ├── DiamondNode.tsx                  # Diamond
│   │   │   ├── TextNode.tsx                     # Text block
│   │   │   └── ImageNode.tsx                    # Image container
│   │   └── node-registry.ts                     # Maps type strings to components
│   ├── edges/
│   │   ├── StraightEdge.tsx                     # Straight line
│   │   ├── BezierEdge.tsx                       # Bezier curve
│   │   ├── StepEdge.tsx                         # Right-angle step
│   │   ├── ERRelationEdge.tsx                   # ER cardinality markers
│   │   ├── UMLAssociationEdge.tsx               # UML association variants
│   │   ├── AnimatedEdge.tsx                     # Animated flow edge
│   │   └── edge-registry.ts                     # Maps type strings to components
│   ├── canvas/
│   │   ├── DiagramCanvas.tsx                    # React Flow wrapper + event handlers
│   │   └── CanvasControls.tsx                   # Zoom controls + minimap toggle
│   ├── panels/
│   │   ├── ShapeLibrary.tsx                     # Left sidebar shape library
│   │   ├── ShapeLibraryItem.tsx                 # Single draggable shape item
│   │   └── PropertyPanel.tsx                    # Right panel property editor
│   ├── toolbar/
│   │   ├── EditorToolbar.tsx                    # Main toolbar (tools + styles)
│   │   └── ToolButton.tsx                       # Individual tool button
│   └── editor/
│       ├── EditorLayout.tsx                     # Full editor layout assembly
│       └── TopBar.tsx                           # Logo, menus, save status, avatar
├── lib/
│   └── shape-definitions.ts                     # Shape catalog (all categories)
└── tests/
    ├── stores/
    │   └── canvas-store.test.ts                 # Canvas store unit tests
    ├── components/
    │   ├── nodes/
    │   │   ├── BaseNode.test.tsx                # BaseNode tests
    │   │   ├── ProcessNode.test.tsx             # Flowchart node tests
    │   │   └── EntityNode.test.tsx              # ERD node tests
    │   ├── edges/
    │   │   └── StraightEdge.test.tsx            # Edge tests
    │   ├── canvas/
    │   │   └── DiagramCanvas.test.tsx           # Canvas integration tests
    │   ├── panels/
    │   │   ├── ShapeLibrary.test.tsx            # Shape library tests
    │   │   └── PropertyPanel.test.tsx           # Property panel tests
    │   └── toolbar/
    │       └── EditorToolbar.test.tsx           # Toolbar tests
    └── lib/
        └── shape-definitions.test.ts            # Shape definitions tests
```

---

### Task 1: Canvas Store (Zustand)

**Files:**
- Create: `frontend/src/types/canvas.ts`
- Create: `frontend/src/types/nodes.ts`
- Create: `frontend/src/stores/canvas-store.ts`
- Create: `frontend/tests/stores/canvas-store.test.ts`

- [ ] **Step 1: Write canvas store tests**

```typescript
// frontend/tests/stores/canvas-store.test.ts
import { describe, it, expect, beforeEach } from "vitest";
import { useCanvasStore } from "@/stores/canvas-store";

describe("canvasStore", () => {
  beforeEach(() => {
    useCanvasStore.setState({
      nodes: [],
      edges: [],
      selectedNodeIds: [],
      selectedEdgeIds: [],
      isDirty: false,
      lastSavedAt: null,
    });
  });

  it("should initialize with empty nodes and edges", () => {
    const state = useCanvasStore.getState();
    expect(state.nodes).toEqual([]);
    expect(state.edges).toEqual([]);
  });

  it("should add a node at a given position", () => {
    const { addNode } = useCanvasStore.getState();
    addNode("process", { x: 100, y: 200 });
    const { nodes } = useCanvasStore.getState();
    expect(nodes).toHaveLength(1);
    expect(nodes[0].type).toBe("process");
    expect(nodes[0].position).toEqual({ x: 100, y: 200 });
  });

  it("should delete selected nodes", () => {
    const { addNode } = useCanvasStore.getState();
    addNode("process", { x: 0, y: 0 });
    const { nodes } = useCanvasStore.getState();
    useCanvasStore.setState({
      nodes: nodes.map((n) => ({ ...n, selected: true })),
    });
    useCanvasStore.getState().deleteSelected();
    expect(useCanvasStore.getState().nodes).toHaveLength(0);
  });

  it("should mark isDirty after addNode", () => {
    useCanvasStore.getState().addNode("process", { x: 0, y: 0 });
    expect(useCanvasStore.getState().isDirty).toBe(true);
  });

  it("should update node data immutably", () => {
    useCanvasStore.getState().addNode("process", { x: 0, y: 0 });
    const nodeId = useCanvasStore.getState().nodes[0].id;
    useCanvasStore.getState().updateNodeData(nodeId, { label: "Updated" });
    const node = useCanvasStore.getState().nodes[0];
    expect(node.data.label).toBe("Updated");
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/stores/canvas-store.test.ts`
Expected: Failures (module not found)

- [ ] **Step 3: Create types/canvas.ts**

```typescript
// frontend/src/types/canvas.ts
import { z } from "zod";

export const NodeStyleSchema = z.object({
  backgroundColor: z.string().default("#ffffff"),
  borderColor: z.string().default("#000000"),
  borderWidth: z.number().default(1),
  borderStyle: z.enum(["solid", "dashed", "dotted"]).default("solid"),
  borderRadius: z.number().default(0),
  fontSize: z.number().default(14),
  fontFamily: z.string().default("Inter"),
  fontColor: z.string().default("#000000"),
  opacity: z.number().min(0).max(1).default(1),
});

export const EdgeStyleSchema = z.object({
  strokeColor: z.string().default("#000000"),
  strokeWidth: z.number().default(2),
  strokeDasharray: z.string().optional(),
  animated: z.boolean().default(false),
});

export type NodeStyle = z.infer<typeof NodeStyleSchema>;
export type EdgeStyle = z.infer<typeof EdgeStyleSchema>;

export type ToolMode = "select" | "pan" | "shape" | "text" | "line";

export type DiagramType =
  | "flowchart"
  | "erd"
  | "uml"
  | "network"
  | "generic";
```

- [ ] **Step 4: Create types/nodes.ts**

```typescript
// frontend/src/types/nodes.ts
import type { NodeStyle } from "./canvas";

export interface BaseNodeData {
  label: string;
  style: NodeStyle;
}

export interface ProcessNodeData extends BaseNodeData {
  description?: string;
}

export interface DecisionNodeData extends BaseNodeData {
  condition?: string;
}

export interface EntityNodeData extends BaseNodeData {
  columns: EntityColumn[];
}

export interface EntityColumn {
  name: string;
  type: string;
  isPrimaryKey: boolean;
  isForeignKey: boolean;
  isNullable: boolean;
}

export interface ClassNodeData extends BaseNodeData {
  attributes: string[];
  methods: string[];
  stereotype?: string;
}

export interface NetworkNodeData extends BaseNodeData {
  ip?: string;
  hostname?: string;
  icon: string;
}

export interface ImageNodeData extends BaseNodeData {
  src: string;
  alt: string;
}

export type NodeData =
  | BaseNodeData
  | ProcessNodeData
  | DecisionNodeData
  | EntityNodeData
  | ClassNodeData
  | NetworkNodeData
  | ImageNodeData;
```

- [ ] **Step 5: Create stores/canvas-store.ts**

```typescript
// frontend/src/stores/canvas-store.ts
import { create } from "zustand";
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
} from "@xyflow/react";
import type { ToolMode } from "@/types/canvas";

interface CanvasState {
  // React Flow state
  nodes: Node[];
  edges: Edge[];
  selectedNodeIds: string[];
  selectedEdgeIds: string[];

  // Tool state
  activeTool: ToolMode;

  // Auto-save state
  isDirty: boolean;
  lastSavedAt: Date | null;

  // React Flow handlers
  onNodesChange: OnNodesChange;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;

  // Node operations
  addNode: (type: string, position: XYPosition) => void;
  updateNodeData: (id: string, data: Partial<Record<string, unknown>>) => void;
  deleteSelected: () => void;

  // Tool operations
  setActiveTool: (tool: ToolMode) => void;

  // Save state
  markClean: () => void;
}

export const useCanvasStore = create<CanvasState>((set, get) => ({
  nodes: [],
  edges: [],
  selectedNodeIds: [],
  selectedEdgeIds: [],
  activeTool: "select",
  isDirty: false,
  lastSavedAt: null,

  onNodesChange: (changes) => {
    set((state) => ({
      nodes: applyNodeChanges(changes, state.nodes),
      isDirty: true,
    }));
  },

  onEdgesChange: (changes) => {
    set((state) => ({
      edges: applyEdgeChanges(changes, state.edges),
      isDirty: true,
    }));
  },

  onConnect: (connection) => {
    set((state) => ({
      edges: addEdge(connection, state.edges),
      isDirty: true,
    }));
  },

  addNode: (type, position) => {
    const id = crypto.randomUUID();
    const newNode: Node = {
      id,
      type,
      position,
      data: {
        label: type.charAt(0).toUpperCase() + type.slice(1),
        style: {
          backgroundColor: "#ffffff",
          borderColor: "#000000",
          borderWidth: 1,
          borderStyle: "solid",
          borderRadius: 0,
          fontSize: 14,
          fontFamily: "Inter",
          fontColor: "#000000",
          opacity: 1,
        },
      },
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
    set((state) => {
      const selectedNodeIds = state.nodes
        .filter((n) => n.selected)
        .map((n) => n.id);
      return {
        nodes: state.nodes.filter((n) => !n.selected),
        edges: state.edges.filter(
          (e) =>
            !e.selected &&
            !selectedNodeIds.includes(e.source) &&
            !selectedNodeIds.includes(e.target)
        ),
        isDirty: true,
      };
    });
  },

  setActiveTool: (tool) => set({ activeTool: tool }),

  markClean: () => set({ isDirty: false, lastSavedAt: new Date() }),
}));
```

- [ ] **Step 6: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/stores/canvas-store.test.ts`
Expected: All 5 tests pass

- [ ] **Step 7: Commit**

```bash
git add frontend/src/types/canvas.ts frontend/src/types/nodes.ts frontend/src/stores/canvas-store.ts frontend/tests/stores/canvas-store.test.ts
git commit -m "feat: add Zustand canvas store with node/edge state management"
```

---

### Task 2: BaseNode Component

**Files:**
- Create: `frontend/src/components/nodes/base/BaseNode.tsx`
- Create: `frontend/tests/components/nodes/BaseNode.test.tsx`

- [ ] **Step 1: Write BaseNode tests**

```tsx
// frontend/tests/components/nodes/BaseNode.test.tsx
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ReactFlowProvider } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";

const defaultProps = {
  id: "test-1",
  data: {
    label: "Test Node",
    style: {
      backgroundColor: "#ffffff",
      borderColor: "#000000",
      borderWidth: 1,
      borderStyle: "solid" as const,
      borderRadius: 4,
      fontSize: 14,
      fontFamily: "Inter",
      fontColor: "#000000",
      opacity: 1,
    },
  },
  selected: false,
};

function renderWithProvider(ui: React.ReactElement) {
  return render(<ReactFlowProvider>{ui}</ReactFlowProvider>);
}

describe("BaseNode", () => {
  it("should render children content", () => {
    renderWithProvider(
      <BaseNode {...defaultProps}>
        <span>Child Content</span>
      </BaseNode>
    );
    expect(screen.getByText("Child Content")).toBeDefined();
  });

  it("should apply selected styling", () => {
    const { container } = renderWithProvider(
      <BaseNode {...defaultProps} selected={true}>
        <span>Selected</span>
      </BaseNode>
    );
    const wrapper = container.firstChild as HTMLElement;
    expect(wrapper.className).toContain("ring-2");
  });

  it("should render connection handles", () => {
    const { container } = renderWithProvider(
      <BaseNode {...defaultProps}>
        <span>Handles</span>
      </BaseNode>
    );
    const handles = container.querySelectorAll(".react-flow__handle");
    expect(handles.length).toBeGreaterThanOrEqual(2);
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/components/nodes/BaseNode.test.tsx`
Expected: Failures (module not found)

- [ ] **Step 3: Create BaseNode.tsx**

```tsx
// frontend/src/components/nodes/base/BaseNode.tsx
"use client";

import { type ReactNode, useCallback, useState } from "react";
import { Handle, Position } from "@xyflow/react";
import { cn } from "@/lib/utils";
import type { NodeStyle } from "@/types/canvas";

interface BaseNodeProps {
  id: string;
  data: {
    label: string;
    style: NodeStyle;
  };
  selected: boolean;
  children: ReactNode;
  className?: string;
  handles?: {
    top?: boolean;
    right?: boolean;
    bottom?: boolean;
    left?: boolean;
  };
}

export function BaseNode({
  id,
  data,
  selected,
  children,
  className,
  handles = { top: true, right: true, bottom: true, left: true },
}: BaseNodeProps) {
  const { style } = data;

  const nodeStyle = {
    backgroundColor: style.backgroundColor,
    borderColor: selected ? "#3b82f6" : style.borderColor,
    borderWidth: style.borderWidth,
    borderStyle: style.borderStyle,
    borderRadius: style.borderRadius,
    fontSize: style.fontSize,
    fontFamily: style.fontFamily,
    color: style.fontColor,
    opacity: style.opacity,
  };

  return (
    <div
      className={cn(
        "relative min-w-[80px] min-h-[40px] transition-shadow",
        selected && "ring-2 ring-blue-500 ring-offset-1",
        className
      )}
      style={nodeStyle}
    >
      {handles.top && (
        <Handle
          type="target"
          position={Position.Top}
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
      {handles.right && (
        <Handle
          type="source"
          position={Position.Right}
          id="right"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}

      {children}

      {handles.bottom && (
        <Handle
          type="source"
          position={Position.Bottom}
          id="bottom"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
      {handles.left && (
        <Handle
          type="target"
          position={Position.Left}
          id="left"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
    </div>
  );
}
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/components/nodes/BaseNode.test.tsx`
Expected: All 3 tests pass

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/nodes/base/BaseNode.tsx frontend/tests/components/nodes/BaseNode.test.tsx
git commit -m "feat: add BaseNode wrapper with handles and selection state"
```

---

### Task 3: Flowchart Nodes

**Files:**
- Create: `frontend/src/components/nodes/flowchart/ProcessNode.tsx`
- Create: `frontend/src/components/nodes/flowchart/DecisionNode.tsx`
- Create: `frontend/src/components/nodes/flowchart/StartEndNode.tsx`
- Create: `frontend/src/components/nodes/flowchart/IONode.tsx`
- Create: `frontend/src/components/nodes/flowchart/SubprocessNode.tsx`
- Create: `frontend/tests/components/nodes/ProcessNode.test.tsx`

- [ ] **Step 1: Write ProcessNode test**

```tsx
// frontend/tests/components/nodes/ProcessNode.test.tsx
import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ReactFlowProvider } from "@xyflow/react";
import { ProcessNode } from "@/components/nodes/flowchart/ProcessNode";

const defaultData = {
  label: "Process Step",
  style: {
    backgroundColor: "#ffffff",
    borderColor: "#000000",
    borderWidth: 1,
    borderStyle: "solid" as const,
    borderRadius: 4,
    fontSize: 14,
    fontFamily: "Inter",
    fontColor: "#000000",
    opacity: 1,
  },
};

describe("ProcessNode", () => {
  it("should render with label", () => {
    render(
      <ReactFlowProvider>
        <ProcessNode id="p1" data={defaultData} selected={false} />
      </ReactFlowProvider>
    );
    expect(screen.getByText("Process Step")).toBeDefined();
  });

  it("should render as a rectangle shape", () => {
    const { container } = render(
      <ReactFlowProvider>
        <ProcessNode id="p1" data={defaultData} selected={false} />
      </ReactFlowProvider>
    );
    const node = container.querySelector("[data-node-type='process']");
    expect(node).toBeDefined();
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/components/nodes/ProcessNode.test.tsx`
Expected: Failures

- [ ] **Step 3: Create ProcessNode.tsx**

```tsx
// frontend/src/components/nodes/flowchart/ProcessNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { ProcessNodeData } from "@/types/nodes";

type Props = NodeProps & { data: ProcessNodeData };

export function ProcessNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="px-4 py-2"
    >
      <div data-node-type="process" className="text-center">
        <span>{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 4: Create DecisionNode.tsx**

```tsx
// frontend/src/components/nodes/flowchart/DecisionNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { DecisionNodeData } from "@/types/nodes";

type Props = NodeProps & { data: DecisionNodeData };

export function DecisionNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="w-[120px] h-[120px] !border-0 !bg-transparent"
    >
      <div data-node-type="decision" className="relative w-full h-full">
        <svg viewBox="0 0 120 120" className="absolute inset-0 w-full h-full">
          <polygon
            points="60,5 115,60 60,115 5,60"
            fill={data.style.backgroundColor}
            stroke={selected ? "#3b82f6" : data.style.borderColor}
            strokeWidth={data.style.borderWidth}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xs text-center px-4">{data.label}</span>
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 5: Create StartEndNode.tsx**

```tsx
// frontend/src/components/nodes/flowchart/StartEndNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function StartEndNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={{ ...data, style: { ...data.style, borderRadius: 9999 } }}
      selected={selected}
      className="px-6 py-3"
    >
      <div data-node-type="startend" className="text-center">
        <span>{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 6: Create IONode.tsx**

```tsx
// frontend/src/components/nodes/flowchart/IONode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function IONode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="!border-0 !bg-transparent"
    >
      <div data-node-type="io" className="relative w-[140px] h-[60px]">
        <svg viewBox="0 0 140 60" className="absolute inset-0 w-full h-full">
          <polygon
            points="20,0 140,0 120,60 0,60"
            fill={data.style.backgroundColor}
            stroke={selected ? "#3b82f6" : data.style.borderColor}
            strokeWidth={data.style.borderWidth}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm">{data.label}</span>
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 7: Create SubprocessNode.tsx**

```tsx
// frontend/src/components/nodes/flowchart/SubprocessNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function SubprocessNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="px-4 py-2"
    >
      <div
        data-node-type="subprocess"
        className="border-l-4 border-r-4 border-current px-3 py-1 text-center"
      >
        <span>{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 8: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/components/nodes/ProcessNode.test.tsx`
Expected: All 2 tests pass

- [ ] **Step 9: Commit**

```bash
git add frontend/src/components/nodes/flowchart/ frontend/tests/components/nodes/ProcessNode.test.tsx
git commit -m "feat: add flowchart nodes (process, decision, start/end, I/O, subprocess)"
```

---

### Task 4: ER Diagram Nodes

**Files:**
- Create: `frontend/src/components/nodes/erd/EntityNode.tsx`
- Create: `frontend/src/components/nodes/erd/RelationshipNode.tsx`
- Create: `frontend/tests/components/nodes/EntityNode.test.tsx`

- [ ] **Step 1: Write EntityNode test**

```tsx
// frontend/tests/components/nodes/EntityNode.test.tsx
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ReactFlowProvider } from "@xyflow/react";
import { EntityNode } from "@/components/nodes/erd/EntityNode";

const defaultData = {
  label: "users",
  columns: [
    { name: "id", type: "UUID", isPrimaryKey: true, isForeignKey: false, isNullable: false },
    { name: "email", type: "VARCHAR", isPrimaryKey: false, isForeignKey: false, isNullable: false },
    { name: "name", type: "VARCHAR", isPrimaryKey: false, isForeignKey: false, isNullable: true },
  ],
  style: {
    backgroundColor: "#ffffff",
    borderColor: "#000000",
    borderWidth: 1,
    borderStyle: "solid" as const,
    borderRadius: 4,
    fontSize: 14,
    fontFamily: "Inter",
    fontColor: "#000000",
    opacity: 1,
  },
};

describe("EntityNode", () => {
  it("should render table name as header", () => {
    render(
      <ReactFlowProvider>
        <EntityNode id="e1" data={defaultData} selected={false} />
      </ReactFlowProvider>
    );
    expect(screen.getByText("users")).toBeDefined();
  });

  it("should render all columns", () => {
    render(
      <ReactFlowProvider>
        <EntityNode id="e1" data={defaultData} selected={false} />
      </ReactFlowProvider>
    );
    expect(screen.getByText("id")).toBeDefined();
    expect(screen.getByText("email")).toBeDefined();
    expect(screen.getByText("name")).toBeDefined();
  });

  it("should show PK indicator", () => {
    const { container } = render(
      <ReactFlowProvider>
        <EntityNode id="e1" data={defaultData} selected={false} />
      </ReactFlowProvider>
    );
    const pkBadge = container.querySelector("[data-pk]");
    expect(pkBadge).toBeDefined();
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/components/nodes/EntityNode.test.tsx`
Expected: Failures

- [ ] **Step 3: Create EntityNode.tsx**

```tsx
// frontend/src/components/nodes/erd/EntityNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { EntityNodeData, EntityColumn } from "@/types/nodes";

type Props = NodeProps & { data: EntityNodeData };

function ColumnRow({ column }: { column: EntityColumn }) {
  return (
    <div className="flex items-center gap-2 px-3 py-1 text-xs border-b border-gray-100 last:border-b-0">
      {column.isPrimaryKey && (
        <span data-pk className="text-yellow-600 font-bold text-[10px]">
          PK
        </span>
      )}
      {column.isForeignKey && (
        <span className="text-blue-600 font-bold text-[10px]">FK</span>
      )}
      <span className="font-medium">{column.name}</span>
      <span className="text-gray-400 ml-auto">{column.type}</span>
      {column.isNullable && (
        <span className="text-gray-300 text-[10px]">NULL</span>
      )}
    </div>
  );
}

export function EntityNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="min-w-[180px] overflow-hidden"
    >
      <div data-node-type="entity">
        <div className="bg-blue-600 text-white px-3 py-2 font-semibold text-sm">
          {data.label}
        </div>
        <div className="bg-white">
          {data.columns.map((col, i) => (
            <ColumnRow key={`${col.name}-${i}`} column={col} />
          ))}
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 4: Create RelationshipNode.tsx**

```tsx
// frontend/src/components/nodes/erd/RelationshipNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function RelationshipNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="w-[100px] h-[100px] !border-0 !bg-transparent"
    >
      <div data-node-type="relationship" className="relative w-full h-full">
        <svg viewBox="0 0 100 100" className="absolute inset-0 w-full h-full">
          <polygon
            points="50,5 95,50 50,95 5,50"
            fill={data.style.backgroundColor}
            stroke={selected ? "#3b82f6" : data.style.borderColor}
            strokeWidth={data.style.borderWidth}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xs text-center">{data.label}</span>
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/components/nodes/EntityNode.test.tsx`
Expected: All 3 tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/nodes/erd/ frontend/tests/components/nodes/EntityNode.test.tsx
git commit -m "feat: add ER diagram nodes (entity with columns, relationship)"
```

---

### Task 5: UML Nodes

**Files:**
- Create: `frontend/src/components/nodes/uml/ClassNode.tsx`
- Create: `frontend/src/components/nodes/uml/ActorNode.tsx`
- Create: `frontend/src/components/nodes/uml/LifelineNode.tsx`
- Create: `frontend/src/components/nodes/uml/UseCaseNode.tsx`

- [ ] **Step 1: Create ClassNode.tsx**

```tsx
// frontend/src/components/nodes/uml/ClassNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { ClassNodeData } from "@/types/nodes";

type Props = NodeProps & { data: ClassNodeData };

export function ClassNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="min-w-[160px] overflow-hidden"
    >
      <div data-node-type="class">
        {data.stereotype && (
          <div className="text-center text-xs text-gray-500 pt-1">
            &laquo;{data.stereotype}&raquo;
          </div>
        )}
        <div className="text-center font-bold px-3 py-2 border-b text-sm">
          {data.label}
        </div>
        <div className="border-b px-3 py-1">
          {data.attributes.length === 0 && (
            <div className="text-xs text-gray-300 py-1">No attributes</div>
          )}
          {data.attributes.map((attr, i) => (
            <div key={i} className="text-xs py-0.5">
              {attr}
            </div>
          ))}
        </div>
        <div className="px-3 py-1">
          {data.methods.length === 0 && (
            <div className="text-xs text-gray-300 py-1">No methods</div>
          )}
          {data.methods.map((method, i) => (
            <div key={i} className="text-xs py-0.5">
              {method}
            </div>
          ))}
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 2: Create ActorNode.tsx**

```tsx
// frontend/src/components/nodes/uml/ActorNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function ActorNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="!border-0 !bg-transparent w-[60px]"
      handles={{ top: true, bottom: true, left: true, right: true }}
    >
      <div data-node-type="actor" className="flex flex-col items-center">
        <svg viewBox="0 0 40 60" width="40" height="60">
          {/* Head */}
          <circle cx="20" cy="10" r="8" fill="none" stroke="currentColor" strokeWidth="2" />
          {/* Body */}
          <line x1="20" y1="18" x2="20" y2="38" stroke="currentColor" strokeWidth="2" />
          {/* Arms */}
          <line x1="5" y1="26" x2="35" y2="26" stroke="currentColor" strokeWidth="2" />
          {/* Legs */}
          <line x1="20" y1="38" x2="8" y2="55" stroke="currentColor" strokeWidth="2" />
          <line x1="20" y1="38" x2="32" y2="55" stroke="currentColor" strokeWidth="2" />
        </svg>
        <span className="text-xs mt-1 text-center">{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 3: Create LifelineNode.tsx**

```tsx
// frontend/src/components/nodes/uml/LifelineNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function LifelineNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="min-w-[100px]"
      handles={{ top: false, bottom: false, left: true, right: true }}
    >
      <div data-node-type="lifeline" className="flex flex-col items-center">
        <div className="border rounded px-4 py-2 bg-white text-sm font-medium">
          {data.label}
        </div>
        <div className="w-px h-[120px] border-l-2 border-dashed border-gray-400" />
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 4: Create UseCaseNode.tsx**

```tsx
// frontend/src/components/nodes/uml/UseCaseNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function UseCaseNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="!border-0 !bg-transparent"
    >
      <div data-node-type="usecase" className="relative w-[160px] h-[80px]">
        <svg viewBox="0 0 160 80" className="absolute inset-0 w-full h-full">
          <ellipse
            cx="80"
            cy="40"
            rx="78"
            ry="38"
            fill={data.style.backgroundColor}
            stroke={selected ? "#3b82f6" : data.style.borderColor}
            strokeWidth={data.style.borderWidth}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm text-center px-4">{data.label}</span>
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/nodes/uml/
git commit -m "feat: add UML nodes (class, actor, lifeline, use case)"
```

---

### Task 6: Network Nodes

**Files:**
- Create: `frontend/src/components/nodes/network/ServerNode.tsx`
- Create: `frontend/src/components/nodes/network/DatabaseNode.tsx`
- Create: `frontend/src/components/nodes/network/CloudNode.tsx`
- Create: `frontend/src/components/nodes/network/RouterNode.tsx`
- Create: `frontend/src/components/nodes/network/FirewallNode.tsx`

- [ ] **Step 1: Create ServerNode.tsx**

```tsx
// frontend/src/components/nodes/network/ServerNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { Server } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { NetworkNodeData } from "@/types/nodes";

type Props = NodeProps & { data: NetworkNodeData };

export function ServerNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-3 py-2">
      <div data-node-type="server" className="flex flex-col items-center gap-1">
        <Server className="w-8 h-8" />
        <span className="text-xs font-medium">{data.label}</span>
        {data.ip && (
          <span className="text-[10px] text-gray-400">{data.ip}</span>
        )}
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 2: Create DatabaseNode.tsx**

```tsx
// frontend/src/components/nodes/network/DatabaseNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { Database } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { NetworkNodeData } from "@/types/nodes";

type Props = NodeProps & { data: NetworkNodeData };

export function DatabaseNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-3 py-2">
      <div data-node-type="database" className="flex flex-col items-center gap-1">
        <Database className="w-8 h-8" />
        <span className="text-xs font-medium">{data.label}</span>
        {data.hostname && (
          <span className="text-[10px] text-gray-400">{data.hostname}</span>
        )}
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 3: Create CloudNode.tsx**

```tsx
// frontend/src/components/nodes/network/CloudNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { Cloud } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { NetworkNodeData } from "@/types/nodes";

type Props = NodeProps & { data: NetworkNodeData };

export function CloudNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-3 py-2">
      <div data-node-type="cloud" className="flex flex-col items-center gap-1">
        <Cloud className="w-8 h-8" />
        <span className="text-xs font-medium">{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 4: Create RouterNode.tsx**

```tsx
// frontend/src/components/nodes/network/RouterNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { Network } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { NetworkNodeData } from "@/types/nodes";

type Props = NodeProps & { data: NetworkNodeData };

export function RouterNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-3 py-2">
      <div data-node-type="router" className="flex flex-col items-center gap-1">
        <Network className="w-8 h-8" />
        <span className="text-xs font-medium">{data.label}</span>
        {data.ip && (
          <span className="text-[10px] text-gray-400">{data.ip}</span>
        )}
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 5: Create FirewallNode.tsx**

```tsx
// frontend/src/components/nodes/network/FirewallNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { ShieldCheck } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { NetworkNodeData } from "@/types/nodes";

type Props = NodeProps & { data: NetworkNodeData };

export function FirewallNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-3 py-2">
      <div data-node-type="firewall" className="flex flex-col items-center gap-1">
        <ShieldCheck className="w-8 h-8 text-red-500" />
        <span className="text-xs font-medium">{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/nodes/network/
git commit -m "feat: add network diagram nodes (server, database, cloud, router, firewall)"
```

---

### Task 7: Generic Nodes

**Files:**
- Create: `frontend/src/components/nodes/generic/RectangleNode.tsx`
- Create: `frontend/src/components/nodes/generic/CircleNode.tsx`
- Create: `frontend/src/components/nodes/generic/DiamondNode.tsx`
- Create: `frontend/src/components/nodes/generic/TextNode.tsx`
- Create: `frontend/src/components/nodes/generic/ImageNode.tsx`
- Create: `frontend/src/components/nodes/node-registry.ts`

- [ ] **Step 1: Create RectangleNode.tsx**

```tsx
// frontend/src/components/nodes/generic/RectangleNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function RectangleNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="px-4 py-3">
      <div data-node-type="rectangle" className="text-center">
        <span>{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 2: Create CircleNode.tsx**

```tsx
// frontend/src/components/nodes/generic/CircleNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function CircleNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={{ ...data, style: { ...data.style, borderRadius: 9999 } }}
      selected={selected}
      className="w-[100px] h-[100px] flex items-center justify-center"
    >
      <div data-node-type="circle" className="text-center">
        <span className="text-sm">{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 3: Create DiamondNode.tsx**

```tsx
// frontend/src/components/nodes/generic/DiamondNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function DiamondNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="w-[100px] h-[100px] !border-0 !bg-transparent"
    >
      <div data-node-type="diamond" className="relative w-full h-full">
        <svg viewBox="0 0 100 100" className="absolute inset-0 w-full h-full">
          <polygon
            points="50,2 98,50 50,98 2,50"
            fill={data.style.backgroundColor}
            stroke={selected ? "#3b82f6" : data.style.borderColor}
            strokeWidth={data.style.borderWidth}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xs">{data.label}</span>
        </div>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 4: Create TextNode.tsx**

```tsx
// frontend/src/components/nodes/generic/TextNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { BaseNodeData } from "@/types/nodes";

type Props = NodeProps & { data: BaseNodeData };

export function TextNode({ id, data, selected }: Props) {
  return (
    <BaseNode
      id={id}
      data={data}
      selected={selected}
      className="!border-0 !bg-transparent px-2 py-1"
      handles={{ top: false, right: false, bottom: false, left: false }}
    >
      <div data-node-type="text" className="min-w-[60px]">
        <span>{data.label}</span>
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 5: Create ImageNode.tsx**

```tsx
// frontend/src/components/nodes/generic/ImageNode.tsx
"use client";

import { type NodeProps } from "@xyflow/react";
import { ImageIcon } from "lucide-react";
import { BaseNode } from "@/components/nodes/base/BaseNode";
import type { ImageNodeData } from "@/types/nodes";

type Props = NodeProps & { data: ImageNodeData };

export function ImageNode({ id, data, selected }: Props) {
  return (
    <BaseNode id={id} data={data} selected={selected} className="p-1">
      <div data-node-type="image" className="w-[160px] h-[120px]">
        {data.src ? (
          <img
            src={data.src}
            alt={data.alt || data.label}
            className="w-full h-full object-contain rounded"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center bg-gray-50 rounded text-gray-400">
            <ImageIcon className="w-8 h-8" />
            <span className="text-xs mt-1">Drop image</span>
          </div>
        )}
      </div>
    </BaseNode>
  );
}
```

- [ ] **Step 6: Create node-registry.ts**

```typescript
// frontend/src/components/nodes/node-registry.ts
import type { NodeTypes } from "@xyflow/react";

// Flowchart
import { ProcessNode } from "./flowchart/ProcessNode";
import { DecisionNode } from "./flowchart/DecisionNode";
import { StartEndNode } from "./flowchart/StartEndNode";
import { IONode } from "./flowchart/IONode";
import { SubprocessNode } from "./flowchart/SubprocessNode";

// ERD
import { EntityNode } from "./erd/EntityNode";
import { RelationshipNode } from "./erd/RelationshipNode";

// UML
import { ClassNode } from "./uml/ClassNode";
import { ActorNode } from "./uml/ActorNode";
import { LifelineNode } from "./uml/LifelineNode";
import { UseCaseNode } from "./uml/UseCaseNode";

// Network
import { ServerNode } from "./network/ServerNode";
import { DatabaseNode } from "./network/DatabaseNode";
import { CloudNode } from "./network/CloudNode";
import { RouterNode } from "./network/RouterNode";
import { FirewallNode } from "./network/FirewallNode";

// Generic
import { RectangleNode } from "./generic/RectangleNode";
import { CircleNode } from "./generic/CircleNode";
import { DiamondNode } from "./generic/DiamondNode";
import { TextNode } from "./generic/TextNode";
import { ImageNode } from "./generic/ImageNode";

export const nodeTypes: NodeTypes = {
  // Flowchart
  process: ProcessNode,
  decision: DecisionNode,
  startend: StartEndNode,
  io: IONode,
  subprocess: SubprocessNode,

  // ERD
  entity: EntityNode,
  relationship: RelationshipNode,

  // UML
  class: ClassNode,
  actor: ActorNode,
  lifeline: LifelineNode,
  usecase: UseCaseNode,

  // Network
  server: ServerNode,
  database: DatabaseNode,
  cloud: CloudNode,
  router: RouterNode,
  firewall: FirewallNode,

  // Generic
  rectangle: RectangleNode,
  circle: CircleNode,
  diamond: DiamondNode,
  text: TextNode,
  image: ImageNode,
};
```

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/nodes/generic/ frontend/src/components/nodes/node-registry.ts
git commit -m "feat: add generic nodes and node type registry"
```

---

### Task 8: Custom Edges

**Files:**
- Create: `frontend/src/components/edges/StraightEdge.tsx`
- Create: `frontend/src/components/edges/BezierEdge.tsx`
- Create: `frontend/src/components/edges/StepEdge.tsx`
- Create: `frontend/src/components/edges/ERRelationEdge.tsx`
- Create: `frontend/src/components/edges/UMLAssociationEdge.tsx`
- Create: `frontend/src/components/edges/AnimatedEdge.tsx`
- Create: `frontend/src/components/edges/edge-registry.ts`
- Create: `frontend/tests/components/edges/StraightEdge.test.tsx`

- [ ] **Step 1: Write StraightEdge test**

```tsx
// frontend/tests/components/edges/StraightEdge.test.tsx
import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { ReactFlowProvider } from "@xyflow/react";
import { CustomStraightEdge } from "@/components/edges/StraightEdge";

describe("CustomStraightEdge", () => {
  it("should render an SVG path", () => {
    const { container } = render(
      <ReactFlowProvider>
        <svg>
          <CustomStraightEdge
            id="e1"
            sourceX={0}
            sourceY={0}
            targetX={100}
            targetY={100}
            sourcePosition="bottom"
            targetPosition="top"
            data={{ label: "connects" }}
            style={{}}
            markerEnd=""
          />
        </svg>
      </ReactFlowProvider>
    );
    const path = container.querySelector("path");
    expect(path).not.toBeNull();
  });
});
```

- [ ] **Step 2: Create StraightEdge.tsx**

```tsx
// frontend/src/components/edges/StraightEdge.tsx
"use client";

import {
  type EdgeProps,
  getStraightPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

export function CustomStraightEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  data,
  style = {},
  markerEnd,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={style} markerEnd={markerEnd} />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white px-1 text-xs border rounded pointer-events-all"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {data.label as string}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 3: Create BezierEdge.tsx**

```tsx
// frontend/src/components/edges/BezierEdge.tsx
"use client";

import {
  type EdgeProps,
  getBezierPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

export function CustomBezierEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style = {},
  markerEnd,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={style} markerEnd={markerEnd} />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white px-1 text-xs border rounded pointer-events-all"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {data.label as string}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 4: Create StepEdge.tsx**

```tsx
// frontend/src/components/edges/StepEdge.tsx
"use client";

import {
  type EdgeProps,
  getSmoothStepPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

export function CustomStepEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style = {},
  markerEnd,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    borderRadius: 8,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={style} markerEnd={markerEnd} />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white px-1 text-xs border rounded pointer-events-all"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {data.label as string}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 5: Create ERRelationEdge.tsx**

```tsx
// frontend/src/components/edges/ERRelationEdge.tsx
"use client";

import {
  type EdgeProps,
  getStraightPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

type Cardinality = "1" | "N" | "0..1" | "0..N" | "1..N";

interface EREdgeData {
  label?: string;
  sourceCardinality?: Cardinality;
  targetCardinality?: Cardinality;
}

export function ERRelationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  data,
  style = {},
  markerEnd,
}: EdgeProps & { data?: EREdgeData }) {
  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

  const edgeData = data as EREdgeData | undefined;

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={style} markerEnd={markerEnd} />
      <EdgeLabelRenderer>
        {edgeData?.sourceCardinality && (
          <div
            className="absolute text-xs font-mono bg-white px-1 rounded"
            style={{
              transform: `translate(-50%, -100%) translate(${sourceX + (targetX - sourceX) * 0.15}px, ${sourceY + (targetY - sourceY) * 0.15 - 4}px)`,
            }}
          >
            {edgeData.sourceCardinality}
          </div>
        )}
        {edgeData?.label && (
          <div
            className="absolute bg-white px-1 text-xs border rounded"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {edgeData.label}
          </div>
        )}
        {edgeData?.targetCardinality && (
          <div
            className="absolute text-xs font-mono bg-white px-1 rounded"
            style={{
              transform: `translate(-50%, -100%) translate(${sourceX + (targetX - sourceX) * 0.85}px, ${sourceY + (targetY - sourceY) * 0.85 - 4}px)`,
            }}
          >
            {edgeData.targetCardinality}
          </div>
        )}
      </EdgeLabelRenderer>
    </>
  );
}
```

- [ ] **Step 6: Create UMLAssociationEdge.tsx**

```tsx
// frontend/src/components/edges/UMLAssociationEdge.tsx
"use client";

import {
  type EdgeProps,
  getStraightPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

type UMLLineStyle = "solid" | "dashed";
type UMLArrowType = "none" | "open" | "closed" | "diamond" | "filled-diamond";

interface UMLEdgeData {
  label?: string;
  lineStyle?: UMLLineStyle;
  sourceArrow?: UMLArrowType;
  targetArrow?: UMLArrowType;
}

export function UMLAssociationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  data,
  markerEnd,
}: EdgeProps & { data?: UMLEdgeData }) {
  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

  const edgeData = data as UMLEdgeData | undefined;
  const isDashed = edgeData?.lineStyle === "dashed";

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        style={{
          strokeDasharray: isDashed ? "6 3" : undefined,
        }}
        markerEnd={markerEnd}
      />
      {edgeData?.label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white px-1 text-xs border rounded"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {edgeData.label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 7: Create AnimatedEdge.tsx**

```tsx
// frontend/src/components/edges/AnimatedEdge.tsx
"use client";

import {
  type EdgeProps,
  getBezierPath,
  EdgeLabelRenderer,
  BaseEdge,
} from "@xyflow/react";

export function AnimatedEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style = {},
  markerEnd,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        style={{
          ...style,
          strokeDasharray: "5 5",
          animation: "edge-flow 1s linear infinite",
        }}
        markerEnd={markerEnd}
      />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white px-1 text-xs border rounded pointer-events-all"
            style={{
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            }}
          >
            {data.label as string}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 8: Create edge-registry.ts**

```typescript
// frontend/src/components/edges/edge-registry.ts
import type { EdgeTypes } from "@xyflow/react";
import { CustomStraightEdge } from "./StraightEdge";
import { CustomBezierEdge } from "./BezierEdge";
import { CustomStepEdge } from "./StepEdge";
import { ERRelationEdge } from "./ERRelationEdge";
import { UMLAssociationEdge } from "./UMLAssociationEdge";
import { AnimatedEdge } from "./AnimatedEdge";

export const edgeTypes: EdgeTypes = {
  straight: CustomStraightEdge,
  bezier: CustomBezierEdge,
  step: CustomStepEdge,
  erRelation: ERRelationEdge,
  umlAssociation: UMLAssociationEdge,
  animated: AnimatedEdge,
};
```

- [ ] **Step 9: Run tests**

Run: `cd frontend && bun test tests/components/edges/StraightEdge.test.tsx`
Expected: Test passes

- [ ] **Step 10: Commit**

```bash
git add frontend/src/components/edges/ frontend/tests/components/edges/
git commit -m "feat: add custom edges (straight, bezier, step, ER, UML, animated)"
```

---

### Task 9: Shape Library Sidebar

**Files:**
- Create: `frontend/src/lib/shape-definitions.ts`
- Create: `frontend/src/components/panels/ShapeLibrary.tsx`
- Create: `frontend/src/components/panels/ShapeLibraryItem.tsx`
- Create: `frontend/tests/lib/shape-definitions.test.ts`
- Create: `frontend/tests/components/panels/ShapeLibrary.test.tsx`

- [ ] **Step 1: Write shape-definitions test**

```typescript
// frontend/tests/lib/shape-definitions.test.ts
import { describe, it, expect } from "vitest";
import {
  shapeDefinitions,
  getShapesByCategory,
  searchShapes,
} from "@/lib/shape-definitions";

describe("shapeDefinitions", () => {
  it("should have at least 5 categories", () => {
    const categories = new Set(shapeDefinitions.map((s) => s.category));
    expect(categories.size).toBeGreaterThanOrEqual(5);
  });

  it("should return shapes filtered by category", () => {
    const flowchartShapes = getShapesByCategory("Flowchart");
    expect(flowchartShapes.length).toBeGreaterThan(0);
    expect(flowchartShapes.every((s) => s.category === "Flowchart")).toBe(true);
  });

  it("should search shapes by name", () => {
    const results = searchShapes("process");
    expect(results.length).toBeGreaterThan(0);
  });

  it("each shape should have type, label, category, and icon", () => {
    for (const shape of shapeDefinitions) {
      expect(shape.type).toBeTruthy();
      expect(shape.label).toBeTruthy();
      expect(shape.category).toBeTruthy();
      expect(shape.icon).toBeTruthy();
    }
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/lib/shape-definitions.test.ts`
Expected: Failures

- [ ] **Step 3: Create shape-definitions.ts**

```typescript
// frontend/src/lib/shape-definitions.ts
export interface ShapeDefinition {
  type: string;
  label: string;
  category: string;
  icon: string;
  defaultData: Record<string, unknown>;
}

export const shapeDefinitions: ShapeDefinition[] = [
  // Flowchart
  { type: "process", label: "Process", category: "Flowchart", icon: "square", defaultData: { label: "Process" } },
  { type: "decision", label: "Decision", category: "Flowchart", icon: "diamond", defaultData: { label: "Decision?" } },
  { type: "startend", label: "Start / End", category: "Flowchart", icon: "circle", defaultData: { label: "Start" } },
  { type: "io", label: "Input / Output", category: "Flowchart", icon: "parallelogram", defaultData: { label: "I/O" } },
  { type: "subprocess", label: "Subprocess", category: "Flowchart", icon: "square-dashed", defaultData: { label: "Subprocess" } },

  // ERD
  { type: "entity", label: "Entity", category: "ERD", icon: "table", defaultData: { label: "Table", columns: [{ name: "id", type: "UUID", isPrimaryKey: true, isForeignKey: false, isNullable: false }] } },
  { type: "relationship", label: "Relationship", category: "ERD", icon: "diamond", defaultData: { label: "relates" } },

  // UML
  { type: "class", label: "Class", category: "UML", icon: "box", defaultData: { label: "ClassName", attributes: [], methods: [] } },
  { type: "actor", label: "Actor", category: "UML", icon: "user", defaultData: { label: "Actor" } },
  { type: "lifeline", label: "Lifeline", category: "UML", icon: "arrow-down", defaultData: { label: "Object" } },
  { type: "usecase", label: "Use Case", category: "UML", icon: "ellipsis", defaultData: { label: "Use Case" } },

  // Network
  { type: "server", label: "Server", category: "Network", icon: "server", defaultData: { label: "Server", icon: "server" } },
  { type: "database", label: "Database", category: "Network", icon: "database", defaultData: { label: "Database", icon: "database" } },
  { type: "cloud", label: "Cloud", category: "Network", icon: "cloud", defaultData: { label: "Cloud", icon: "cloud" } },
  { type: "router", label: "Router", category: "Network", icon: "network", defaultData: { label: "Router", icon: "router" } },
  { type: "firewall", label: "Firewall", category: "Network", icon: "shield", defaultData: { label: "Firewall", icon: "firewall" } },

  // Generic
  { type: "rectangle", label: "Rectangle", category: "Generic", icon: "square", defaultData: { label: "Rectangle" } },
  { type: "circle", label: "Circle", category: "Generic", icon: "circle", defaultData: { label: "Circle" } },
  { type: "diamond", label: "Diamond", category: "Generic", icon: "diamond", defaultData: { label: "Diamond" } },
  { type: "text", label: "Text", category: "Generic", icon: "type", defaultData: { label: "Text" } },
  { type: "image", label: "Image", category: "Generic", icon: "image", defaultData: { label: "Image", src: "", alt: "" } },
];

export function getShapesByCategory(category: string): ShapeDefinition[] {
  return shapeDefinitions.filter((s) => s.category === category);
}

export function getCategories(): string[] {
  return [...new Set(shapeDefinitions.map((s) => s.category))];
}

export function searchShapes(query: string): ShapeDefinition[] {
  const lower = query.toLowerCase();
  return shapeDefinitions.filter(
    (s) =>
      s.label.toLowerCase().includes(lower) ||
      s.type.toLowerCase().includes(lower) ||
      s.category.toLowerCase().includes(lower)
  );
}
```

- [ ] **Step 4: Create ShapeLibraryItem.tsx**

```tsx
// frontend/src/components/panels/ShapeLibraryItem.tsx
"use client";

import { type DragEvent } from "react";
import type { ShapeDefinition } from "@/lib/shape-definitions";

interface ShapeLibraryItemProps {
  shape: ShapeDefinition;
}

export function ShapeLibraryItem({ shape }: ShapeLibraryItemProps) {
  function handleDragStart(event: DragEvent) {
    event.dataTransfer.setData(
      "application/diagram-shape",
      JSON.stringify({
        type: shape.type,
        defaultData: shape.defaultData,
      })
    );
    event.dataTransfer.effectAllowed = "move";
  }

  return (
    <div
      draggable
      onDragStart={handleDragStart}
      className="flex flex-col items-center gap-1 p-2 rounded border border-transparent hover:border-gray-200 hover:bg-gray-50 cursor-grab active:cursor-grabbing transition-colors"
      title={shape.label}
    >
      <div className="w-8 h-8 flex items-center justify-center text-gray-600">
        <span className="text-lg">{shape.icon.charAt(0).toUpperCase()}</span>
      </div>
      <span className="text-[10px] text-gray-500 text-center leading-tight">
        {shape.label}
      </span>
    </div>
  );
}
```

- [ ] **Step 5: Write ShapeLibrary test**

```tsx
// frontend/tests/components/panels/ShapeLibrary.test.tsx
import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ShapeLibrary } from "@/components/panels/ShapeLibrary";

describe("ShapeLibrary", () => {
  it("should render category headers", () => {
    render(<ShapeLibrary />);
    expect(screen.getByText("Flowchart")).toBeDefined();
    expect(screen.getByText("ERD")).toBeDefined();
    expect(screen.getByText("UML")).toBeDefined();
    expect(screen.getByText("Network")).toBeDefined();
    expect(screen.getByText("Generic")).toBeDefined();
  });

  it("should filter shapes when searching", () => {
    render(<ShapeLibrary />);
    const searchInput = screen.getByPlaceholderText("Search shapes...");
    fireEvent.change(searchInput, { target: { value: "server" } });
    expect(screen.getByText("Server")).toBeDefined();
    expect(screen.queryByText("Process")).toBeNull();
  });
});
```

- [ ] **Step 6: Create ShapeLibrary.tsx**

```tsx
// frontend/src/components/panels/ShapeLibrary.tsx
"use client";

import { useState, useMemo } from "react";
import { Input } from "@/components/ui/input";
import {
  getCategories,
  getShapesByCategory,
  searchShapes,
} from "@/lib/shape-definitions";
import { ShapeLibraryItem } from "./ShapeLibraryItem";

export function ShapeLibrary() {
  const [query, setQuery] = useState("");

  const categories = useMemo(() => getCategories(), []);

  const filteredByCategory = useMemo(() => {
    if (query.trim()) {
      const results = searchShapes(query);
      const grouped = new Map<string, typeof results>();
      for (const shape of results) {
        const list = grouped.get(shape.category) ?? [];
        list.push(shape);
        grouped.set(shape.category, list);
      }
      return grouped;
    }
    const grouped = new Map<string, ReturnType<typeof getShapesByCategory>>();
    for (const cat of categories) {
      grouped.set(cat, getShapesByCategory(cat));
    }
    return grouped;
  }, [query, categories]);

  return (
    <aside className="w-[200px] border-r bg-white flex flex-col h-full overflow-hidden">
      <div className="p-3 border-b">
        <Input
          placeholder="Search shapes..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="h-8 text-xs"
        />
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-3">
        {[...filteredByCategory.entries()].map(([category, shapes]) =>
          shapes.length > 0 ? (
            <div key={category}>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1 px-1">
                {category}
              </h3>
              <div className="grid grid-cols-3 gap-1">
                {shapes.map((shape) => (
                  <ShapeLibraryItem key={shape.type} shape={shape} />
                ))}
              </div>
            </div>
          ) : null
        )}
      </div>
    </aside>
  );
}
```

- [ ] **Step 7: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/lib/shape-definitions.test.ts tests/components/panels/ShapeLibrary.test.tsx`
Expected: All tests pass

- [ ] **Step 8: Commit**

```bash
git add frontend/src/lib/shape-definitions.ts frontend/src/components/panels/ShapeLibrary.tsx frontend/src/components/panels/ShapeLibraryItem.tsx frontend/tests/lib/shape-definitions.test.ts frontend/tests/components/panels/ShapeLibrary.test.tsx
git commit -m "feat: add shape library sidebar with categorized grid and search"
```

---

### Task 10: Property Panel

**Files:**
- Create: `frontend/src/components/panels/PropertyPanel.tsx`
- Create: `frontend/tests/components/panels/PropertyPanel.test.tsx`

- [ ] **Step 1: Write PropertyPanel test**

```tsx
// frontend/tests/components/panels/PropertyPanel.test.tsx
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ReactFlowProvider } from "@xyflow/react";
import { PropertyPanel } from "@/components/panels/PropertyPanel";
import { useCanvasStore } from "@/stores/canvas-store";

describe("PropertyPanel", () => {
  beforeEach(() => {
    useCanvasStore.setState({ nodes: [], edges: [] });
  });

  it("should show empty state when no node is selected", () => {
    render(
      <ReactFlowProvider>
        <PropertyPanel />
      </ReactFlowProvider>
    );
    expect(screen.getByText("No element selected")).toBeDefined();
  });

  it("should show properties when a node is selected", () => {
    useCanvasStore.setState({
      nodes: [
        {
          id: "n1",
          type: "process",
          position: { x: 10, y: 20 },
          selected: true,
          data: {
            label: "My Process",
            style: {
              backgroundColor: "#ffffff",
              borderColor: "#000000",
              borderWidth: 1,
              borderStyle: "solid",
              borderRadius: 4,
              fontSize: 14,
              fontFamily: "Inter",
              fontColor: "#000000",
              opacity: 1,
            },
          },
        },
      ],
    });
    render(
      <ReactFlowProvider>
        <PropertyPanel />
      </ReactFlowProvider>
    );
    expect(screen.getByDisplayValue("My Process")).toBeDefined();
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/components/panels/PropertyPanel.test.tsx`
Expected: Failures

- [ ] **Step 3: Create PropertyPanel.tsx**

```tsx
// frontend/src/components/panels/PropertyPanel.tsx
"use client";

import { useMemo } from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCanvasStore } from "@/stores/canvas-store";

export function PropertyPanel() {
  const nodes = useCanvasStore((s) => s.nodes);
  const updateNodeData = useCanvasStore((s) => s.updateNodeData);

  const selectedNode = useMemo(
    () => nodes.find((n) => n.selected) ?? null,
    [nodes]
  );

  if (!selectedNode) {
    return (
      <aside className="w-[220px] border-l bg-white p-4">
        <p className="text-sm text-gray-400 text-center mt-8">
          No element selected
        </p>
      </aside>
    );
  }

  const { data } = selectedNode;
  const style = data.style ?? {};

  function updateStyle(key: string, value: string | number) {
    updateNodeData(selectedNode!.id, {
      style: { ...style, [key]: value },
    });
  }

  return (
    <aside className="w-[220px] border-l bg-white overflow-y-auto h-full">
      <div className="p-4 space-y-4">
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
          Properties
        </h3>

        {/* Type (read-only) */}
        <div className="space-y-1">
          <Label className="text-xs">Type</Label>
          <Input
            value={selectedNode.type ?? "unknown"}
            disabled
            className="h-8 text-xs"
          />
        </div>

        {/* Label */}
        <div className="space-y-1">
          <Label className="text-xs">Label</Label>
          <Input
            value={data.label ?? ""}
            onChange={(e) =>
              updateNodeData(selectedNode.id, { label: e.target.value })
            }
            className="h-8 text-xs"
          />
        </div>

        {/* Position */}
        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1">
            <Label className="text-xs">X</Label>
            <Input
              type="number"
              value={Math.round(selectedNode.position.x)}
              readOnly
              className="h-8 text-xs"
            />
          </div>
          <div className="space-y-1">
            <Label className="text-xs">Y</Label>
            <Input
              type="number"
              value={Math.round(selectedNode.position.y)}
              readOnly
              className="h-8 text-xs"
            />
          </div>
        </div>

        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider pt-2">
          Style
        </h3>

        {/* Background Color */}
        <div className="space-y-1">
          <Label className="text-xs">Fill Color</Label>
          <div className="flex gap-2">
            <input
              type="color"
              value={style.backgroundColor ?? "#ffffff"}
              onChange={(e) => updateStyle("backgroundColor", e.target.value)}
              className="w-8 h-8 rounded border cursor-pointer"
            />
            <Input
              value={style.backgroundColor ?? "#ffffff"}
              onChange={(e) => updateStyle("backgroundColor", e.target.value)}
              className="h-8 text-xs flex-1"
            />
          </div>
        </div>

        {/* Border Color */}
        <div className="space-y-1">
          <Label className="text-xs">Border Color</Label>
          <div className="flex gap-2">
            <input
              type="color"
              value={style.borderColor ?? "#000000"}
              onChange={(e) => updateStyle("borderColor", e.target.value)}
              className="w-8 h-8 rounded border cursor-pointer"
            />
            <Input
              value={style.borderColor ?? "#000000"}
              onChange={(e) => updateStyle("borderColor", e.target.value)}
              className="h-8 text-xs flex-1"
            />
          </div>
        </div>

        {/* Border Width */}
        <div className="space-y-1">
          <Label className="text-xs">Border Width</Label>
          <Input
            type="number"
            min={0}
            max={10}
            value={style.borderWidth ?? 1}
            onChange={(e) => updateStyle("borderWidth", Number(e.target.value))}
            className="h-8 text-xs"
          />
        </div>

        {/* Font Size */}
        <div className="space-y-1">
          <Label className="text-xs">Font Size</Label>
          <Input
            type="number"
            min={8}
            max={72}
            value={style.fontSize ?? 14}
            onChange={(e) => updateStyle("fontSize", Number(e.target.value))}
            className="h-8 text-xs"
          />
        </div>

        {/* Font Color */}
        <div className="space-y-1">
          <Label className="text-xs">Font Color</Label>
          <div className="flex gap-2">
            <input
              type="color"
              value={style.fontColor ?? "#000000"}
              onChange={(e) => updateStyle("fontColor", e.target.value)}
              className="w-8 h-8 rounded border cursor-pointer"
            />
            <Input
              value={style.fontColor ?? "#000000"}
              onChange={(e) => updateStyle("fontColor", e.target.value)}
              className="h-8 text-xs flex-1"
            />
          </div>
        </div>
      </div>
    </aside>
  );
}
```

- [ ] **Step 4: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/components/panels/PropertyPanel.test.tsx`
Expected: All 2 tests pass

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/panels/PropertyPanel.tsx frontend/tests/components/panels/PropertyPanel.test.tsx
git commit -m "feat: add property panel for editing selected node properties"
```

---

### Task 11: Toolbar

**Files:**
- Create: `frontend/src/components/toolbar/ToolButton.tsx`
- Create: `frontend/src/components/toolbar/EditorToolbar.tsx`
- Create: `frontend/tests/components/toolbar/EditorToolbar.test.tsx`

- [ ] **Step 1: Write EditorToolbar test**

```tsx
// frontend/tests/components/toolbar/EditorToolbar.test.tsx
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { EditorToolbar } from "@/components/toolbar/EditorToolbar";
import { useCanvasStore } from "@/stores/canvas-store";

describe("EditorToolbar", () => {
  beforeEach(() => {
    useCanvasStore.setState({ activeTool: "select" });
  });

  it("should render tool buttons", () => {
    render(<EditorToolbar />);
    expect(screen.getByTitle("Select")).toBeDefined();
    expect(screen.getByTitle("Pan")).toBeDefined();
    expect(screen.getByTitle("Shape")).toBeDefined();
    expect(screen.getByTitle("Text")).toBeDefined();
    expect(screen.getByTitle("Line")).toBeDefined();
  });

  it("should highlight the active tool", () => {
    render(<EditorToolbar />);
    const selectButton = screen.getByTitle("Select");
    expect(selectButton.className).toContain("bg-blue");
  });

  it("should switch active tool on click", () => {
    render(<EditorToolbar />);
    fireEvent.click(screen.getByTitle("Pan"));
    expect(useCanvasStore.getState().activeTool).toBe("pan");
  });
});
```

- [ ] **Step 2: Run tests — expect FAIL (RED)**

Run: `cd frontend && bun test tests/components/toolbar/EditorToolbar.test.tsx`
Expected: Failures

- [ ] **Step 3: Create ToolButton.tsx**

```tsx
// frontend/src/components/toolbar/ToolButton.tsx
"use client";

import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface ToolButtonProps {
  title: string;
  active: boolean;
  onClick: () => void;
  children: ReactNode;
}

export function ToolButton({
  title,
  active,
  onClick,
  children,
}: ToolButtonProps) {
  return (
    <button
      title={title}
      onClick={onClick}
      className={cn(
        "w-8 h-8 flex items-center justify-center rounded transition-colors",
        active
          ? "bg-blue-100 text-blue-700"
          : "text-gray-600 hover:bg-gray-100"
      )}
    >
      {children}
    </button>
  );
}
```

- [ ] **Step 4: Create EditorToolbar.tsx**

```tsx
// frontend/src/components/toolbar/EditorToolbar.tsx
"use client";

import {
  MousePointer2,
  Hand,
  Square,
  Type,
  Minus,
} from "lucide-react";
import { ToolButton } from "./ToolButton";
import { useCanvasStore } from "@/stores/canvas-store";
import type { ToolMode } from "@/types/canvas";

const tools: { mode: ToolMode; title: string; icon: React.ReactNode }[] = [
  { mode: "select", title: "Select", icon: <MousePointer2 className="w-4 h-4" /> },
  { mode: "pan", title: "Pan", icon: <Hand className="w-4 h-4" /> },
  { mode: "shape", title: "Shape", icon: <Square className="w-4 h-4" /> },
  { mode: "text", title: "Text", icon: <Type className="w-4 h-4" /> },
  { mode: "line", title: "Line", icon: <Minus className="w-4 h-4" /> },
];

export function EditorToolbar() {
  const activeTool = useCanvasStore((s) => s.activeTool);
  const setActiveTool = useCanvasStore((s) => s.setActiveTool);

  return (
    <div className="flex items-center gap-1 px-2 py-1 border-b bg-white">
      {/* Tool Selection */}
      <div className="flex items-center gap-0.5 border-r pr-2 mr-2">
        {tools.map((tool) => (
          <ToolButton
            key={tool.mode}
            title={tool.title}
            active={activeTool === tool.mode}
            onClick={() => setActiveTool(tool.mode)}
          >
            {tool.icon}
          </ToolButton>
        ))}
      </div>

      {/* Style Controls placeholder */}
      <div className="flex items-center gap-2 text-xs text-gray-400">
        <span>Fill</span>
        <input
          type="color"
          defaultValue="#ffffff"
          className="w-6 h-6 rounded border cursor-pointer"
          title="Fill color"
        />
        <span>Border</span>
        <input
          type="color"
          defaultValue="#000000"
          className="w-6 h-6 rounded border cursor-pointer"
          title="Border color"
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Run tests — expect PASS (GREEN)**

Run: `cd frontend && bun test tests/components/toolbar/EditorToolbar.test.tsx`
Expected: All 3 tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/toolbar/ frontend/tests/components/toolbar/
git commit -m "feat: add editor toolbar with tool selection and style controls"
```

---

### Task 12: Editor Layout

**Files:**
- Create: `frontend/src/components/editor/TopBar.tsx`
- Create: `frontend/src/components/editor/EditorLayout.tsx`
- Create: `frontend/src/components/canvas/DiagramCanvas.tsx`
- Create: `frontend/src/components/canvas/CanvasControls.tsx`
- Create: `frontend/tests/components/canvas/DiagramCanvas.test.tsx`

- [ ] **Step 1: Write DiagramCanvas test**

```tsx
// frontend/tests/components/canvas/DiagramCanvas.test.tsx
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { DiagramCanvas } from "@/components/canvas/DiagramCanvas";
import { useCanvasStore } from "@/stores/canvas-store";

describe("DiagramCanvas", () => {
  beforeEach(() => {
    useCanvasStore.setState({ nodes: [], edges: [] });
  });

  it("should render the React Flow container", () => {
    const { container } = render(<DiagramCanvas />);
    const reactFlow = container.querySelector(".react-flow");
    expect(reactFlow).not.toBeNull();
  });
});
```

- [ ] **Step 2: Create TopBar.tsx**

```tsx
// frontend/src/components/editor/TopBar.tsx
"use client";

import { useCanvasStore } from "@/stores/canvas-store";

export function TopBar() {
  const isDirty = useCanvasStore((s) => s.isDirty);
  const lastSavedAt = useCanvasStore((s) => s.lastSavedAt);

  function formatSaveStatus(): string {
    if (isDirty) return "Unsaved changes";
    if (!lastSavedAt) return "Not saved yet";
    const seconds = Math.round(
      (Date.now() - lastSavedAt.getTime()) / 1000
    );
    if (seconds < 5) return "Saved just now";
    return `Saved ${seconds}s ago`;
  }

  return (
    <header className="h-12 border-b bg-white flex items-center justify-between px-4">
      <div className="flex items-center gap-4">
        <span className="font-semibold text-sm">Diagram Tool</span>
        <nav className="flex items-center gap-2 text-xs text-gray-500">
          <button className="hover:text-gray-800">File</button>
          <button className="hover:text-gray-800">Edit</button>
          <button className="hover:text-gray-800">View</button>
          <button className="hover:text-gray-800">Insert</button>
        </nav>
      </div>
      <div className="flex items-center gap-4">
        <span className="text-xs text-gray-400">{formatSaveStatus()}</span>
        <button className="text-xs px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700">
          Share
        </button>
        <div className="w-7 h-7 rounded-full bg-gray-300" title="User avatar" />
      </div>
    </header>
  );
}
```

- [ ] **Step 3: Create CanvasControls.tsx**

```tsx
// frontend/src/components/canvas/CanvasControls.tsx
"use client";

import { useState } from "react";
import { Controls, MiniMap } from "@xyflow/react";

export function CanvasControls() {
  const [showMinimap, setShowMinimap] = useState(true);

  return (
    <>
      <Controls className="!left-2 !bottom-2" />
      {showMinimap && (
        <MiniMap
          className="!right-2 !bottom-2"
          pannable
          zoomable
          nodeColor="#e2e8f0"
        />
      )}
    </>
  );
}
```

- [ ] **Step 4: Create DiagramCanvas.tsx**

```tsx
// frontend/src/components/canvas/DiagramCanvas.tsx
"use client";

import { useCallback, type DragEvent } from "react";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  BackgroundVariant,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCanvasStore } from "@/stores/canvas-store";
import { nodeTypes } from "@/components/nodes/node-registry";
import { edgeTypes } from "@/components/edges/edge-registry";
import { CanvasControls } from "./CanvasControls";

function Canvas() {
  const nodes = useCanvasStore((s) => s.nodes);
  const edges = useCanvasStore((s) => s.edges);
  const onNodesChange = useCanvasStore((s) => s.onNodesChange);
  const onEdgesChange = useCanvasStore((s) => s.onEdgesChange);
  const onConnect = useCanvasStore((s) => s.onConnect);
  const addNode = useCanvasStore((s) => s.addNode);
  const deleteSelected = useCanvasStore((s) => s.deleteSelected);

  const { screenToFlowPosition } = useReactFlow();

  const handleDragOver = useCallback((event: DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
  }, []);

  const handleDrop = useCallback(
    (event: DragEvent) => {
      event.preventDefault();
      const raw = event.dataTransfer.getData("application/diagram-shape");
      if (!raw) return;

      const { type, defaultData } = JSON.parse(raw);
      const position = screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });

      addNode(type, position);
    },
    [screenToFlowPosition, addNode]
  );

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent) => {
      if (event.key === "Delete" || event.key === "Backspace") {
        deleteSelected();
      }
    },
    [deleteSelected]
  );

  return (
    <div className="flex-1 h-full" onKeyDown={handleKeyDown} tabIndex={0}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        snapToGrid
        snapGrid={[16, 16]}
        fitView
        deleteKeyCode={null}
      >
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} />
        <CanvasControls />
      </ReactFlow>
    </div>
  );
}

export function DiagramCanvas() {
  return (
    <ReactFlowProvider>
      <Canvas />
    </ReactFlowProvider>
  );
}
```

- [ ] **Step 5: Create EditorLayout.tsx**

```tsx
// frontend/src/components/editor/EditorLayout.tsx
"use client";

import { TopBar } from "./TopBar";
import { EditorToolbar } from "@/components/toolbar/EditorToolbar";
import { ShapeLibrary } from "@/components/panels/ShapeLibrary";
import { DiagramCanvas } from "@/components/canvas/DiagramCanvas";
import { PropertyPanel } from "@/components/panels/PropertyPanel";

export function EditorLayout() {
  return (
    <div className="h-screen flex flex-col overflow-hidden">
      <TopBar />
      <EditorToolbar />
      <div className="flex flex-1 overflow-hidden">
        <ShapeLibrary />
        <DiagramCanvas />
        <PropertyPanel />
      </div>
    </div>
  );
}
```

- [ ] **Step 6: Run tests**

Run: `cd frontend && bun test tests/components/canvas/DiagramCanvas.test.tsx`
Expected: Test passes

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/editor/ frontend/src/components/canvas/ frontend/tests/components/canvas/
git commit -m "feat: add editor layout with canvas, top bar, and panel assembly"
```

---

### Task 13: Canvas Interactions

**Files:**
- Modify: `frontend/src/components/nodes/base/BaseNode.tsx`
- Modify: `frontend/src/components/canvas/DiagramCanvas.tsx`
- Modify: `frontend/src/stores/canvas-store.ts`

- [ ] **Step 1: Add inline editing to BaseNode**

Update `frontend/src/components/nodes/base/BaseNode.tsx` to support double-click inline editing:

```tsx
// frontend/src/components/nodes/base/BaseNode.tsx
"use client";

import { type ReactNode, useCallback, useState, useRef, useEffect } from "react";
import { Handle, Position } from "@xyflow/react";
import { cn } from "@/lib/utils";
import { useCanvasStore } from "@/stores/canvas-store";
import type { NodeStyle } from "@/types/canvas";

interface BaseNodeProps {
  id: string;
  data: {
    label: string;
    style: NodeStyle;
  };
  selected: boolean;
  children: ReactNode;
  className?: string;
  handles?: {
    top?: boolean;
    right?: boolean;
    bottom?: boolean;
    left?: boolean;
  };
}

export function BaseNode({
  id,
  data,
  selected,
  children,
  className,
  handles = { top: true, right: true, bottom: true, left: true },
}: BaseNodeProps) {
  const { style } = data;
  const [isEditing, setIsEditing] = useState(false);
  const [editValue, setEditValue] = useState(data.label);
  const inputRef = useRef<HTMLInputElement>(null);
  const updateNodeData = useCanvasStore((s) => s.updateNodeData);

  useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [isEditing]);

  const handleDoubleClick = useCallback(() => {
    setEditValue(data.label);
    setIsEditing(true);
  }, [data.label]);

  const commitEdit = useCallback(() => {
    setIsEditing(false);
    if (editValue.trim() !== data.label) {
      updateNodeData(id, { label: editValue.trim() });
    }
  }, [editValue, data.label, id, updateNodeData]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") commitEdit();
      if (e.key === "Escape") {
        setIsEditing(false);
        setEditValue(data.label);
      }
    },
    [commitEdit, data.label]
  );

  const nodeStyle = {
    backgroundColor: style.backgroundColor,
    borderColor: selected ? "#3b82f6" : style.borderColor,
    borderWidth: style.borderWidth,
    borderStyle: style.borderStyle,
    borderRadius: style.borderRadius,
    fontSize: style.fontSize,
    fontFamily: style.fontFamily,
    color: style.fontColor,
    opacity: style.opacity,
  };

  return (
    <div
      className={cn(
        "relative min-w-[80px] min-h-[40px] transition-shadow",
        selected && "ring-2 ring-blue-500 ring-offset-1",
        className
      )}
      style={nodeStyle}
      onDoubleClick={handleDoubleClick}
    >
      {handles.top && (
        <Handle
          type="target"
          position={Position.Top}
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
      {handles.right && (
        <Handle
          type="source"
          position={Position.Right}
          id="right"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}

      {isEditing ? (
        <div className="px-2 py-1">
          <input
            ref={inputRef}
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            onBlur={commitEdit}
            onKeyDown={handleKeyDown}
            className="w-full bg-transparent outline-none border-b border-blue-500 text-center"
          />
        </div>
      ) : (
        children
      )}

      {handles.bottom && (
        <Handle
          type="source"
          position={Position.Bottom}
          id="bottom"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
      {handles.left && (
        <Handle
          type="target"
          position={Position.Left}
          id="left"
          className="!w-2 !h-2 !bg-gray-400 hover:!bg-blue-500"
        />
      )}
    </div>
  );
}
```

- [ ] **Step 2: Add copy/paste support to canvas store**

Append to `frontend/src/stores/canvas-store.ts`:

Add these fields to the state interface:

```typescript
// Add to CanvasState interface:
clipboard: { nodes: Node[]; edges: Edge[] };
copySelected: () => void;
paste: () => void;
```

Add these implementations to the store:

```typescript
// Add to the create() body:
clipboard: { nodes: [], edges: [] },

copySelected: () => {
  const { nodes, edges } = get();
  const selectedNodes = nodes.filter((n) => n.selected);
  const selectedNodeIds = new Set(selectedNodes.map((n) => n.id));
  const selectedEdges = edges.filter(
    (e) =>
      selectedNodeIds.has(e.source) && selectedNodeIds.has(e.target)
  );
  set({ clipboard: { nodes: selectedNodes, edges: selectedEdges } });
},

paste: () => {
  const { clipboard } = get();
  if (clipboard.nodes.length === 0) return;

  const idMap = new Map<string, string>();
  const offset = 40;

  const newNodes = clipboard.nodes.map((node) => {
    const newId = crypto.randomUUID();
    idMap.set(node.id, newId);
    return {
      ...node,
      id: newId,
      position: {
        x: node.position.x + offset,
        y: node.position.y + offset,
      },
      selected: true,
    };
  });

  const newEdges = clipboard.edges.map((edge) => ({
    ...edge,
    id: crypto.randomUUID(),
    source: idMap.get(edge.source) ?? edge.source,
    target: idMap.get(edge.target) ?? edge.target,
    selected: false,
  }));

  set((state) => ({
    nodes: [
      ...state.nodes.map((n) => ({ ...n, selected: false })),
      ...newNodes,
    ],
    edges: [...state.edges, ...newEdges],
    isDirty: true,
  }));
},
```

- [ ] **Step 3: Add keyboard shortcuts to DiagramCanvas**

Update the `handleKeyDown` in `frontend/src/components/canvas/DiagramCanvas.tsx`:

```typescript
const copySelected = useCanvasStore((s) => s.copySelected);
const paste = useCanvasStore((s) => s.paste);

const handleKeyDown = useCallback(
  (event: React.KeyboardEvent) => {
    if (event.key === "Delete" || event.key === "Backspace") {
      deleteSelected();
    }
    if ((event.ctrlKey || event.metaKey) && event.key === "c") {
      copySelected();
    }
    if ((event.ctrlKey || event.metaKey) && event.key === "v") {
      paste();
    }
  },
  [deleteSelected, copySelected, paste]
);
```

- [ ] **Step 4: Add CSS animation for animated edges**

Create or update `frontend/src/app/globals.css` to include:

```css
@keyframes edge-flow {
  from {
    stroke-dashoffset: 10;
  }
  to {
    stroke-dashoffset: 0;
  }
}
```

- [ ] **Step 5: Run all tests**

Run: `cd frontend && bun test`
Expected: All tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/nodes/base/BaseNode.tsx frontend/src/stores/canvas-store.ts frontend/src/components/canvas/DiagramCanvas.tsx frontend/src/app/globals.css
git commit -m "feat: add canvas interactions (inline editing, copy/paste, grid snap, keyboard shortcuts)"
```
