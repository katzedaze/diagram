import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ReactFlowProvider } from '@xyflow/react';
import { ProcessNode } from '@/components/nodes/flowchart/ProcessNode';
import type { ProcessNodeData } from '@/types/nodes';

const defaultData: ProcessNodeData = {
  type: 'process',
  label: 'Test Process',
  style: {
    backgroundColor: '#ffffff',
    borderColor: '#000000',
    borderWidth: 1,
    borderRadius: 4,
    fontColor: '#000000',
    fontSize: 14,
    opacity: 1,
  },
};

function renderProcessNode(overrides: Partial<{ id: string; data: ProcessNodeData; selected: boolean }> = {}) {
  const props = {
    id: 'process-1',
    data: defaultData,
    selected: false,
    ...overrides,
  };

  return render(
    <ReactFlowProvider>
      <ProcessNode {...props} />
    </ReactFlowProvider>,
  );
}

describe('ProcessNode', () => {
  it('renders the label text', () => {
    renderProcessNode();
    expect(screen.getByText('Test Process')).toBeDefined();
  });

  it('has the correct data-node-type attribute', () => {
    const { container } = renderProcessNode();
    const nodeTypeEl = container.querySelector('[data-node-type="process"]');
    expect(nodeTypeEl).not.toBeNull();
  });

  it('wraps content in BaseNode with correct id', () => {
    renderProcessNode({ id: 'my-process' });
    expect(screen.getByTestId('base-node-my-process')).toBeDefined();
  });

  it('passes selected state to BaseNode', () => {
    renderProcessNode({ selected: true });
    const wrapper = screen.getByTestId('base-node-process-1');
    expect(wrapper.className).toContain('ring-2');
  });
});
