import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ReactFlowProvider } from '@xyflow/react';
import { BaseNode } from '@/components/nodes/base/BaseNode';

const defaultStyle = {
  backgroundColor: '#ffffff',
  borderColor: '#000000',
  borderWidth: 1,
  borderRadius: 4,
  fontColor: '#000000',
  fontSize: 14,
  opacity: 1,
};

function renderBaseNode(props: Partial<Parameters<typeof BaseNode>[0]> = {}) {
  const defaultProps = {
    id: 'test-node',
    data: { label: 'Test Node', style: defaultStyle },
    selected: false,
    ...props,
  };

  return render(
    <ReactFlowProvider>
      <BaseNode {...defaultProps} />
    </ReactFlowProvider>,
  );
}

describe('BaseNode', () => {
  it('renders children content', () => {
    renderBaseNode({
      children: <span data-testid="child">Hello</span>,
    });

    expect(screen.getByTestId('child')).toBeDefined();
    expect(screen.getByTestId('child').textContent).toBe('Hello');
  });

  it('applies selected styling (ring-2 ring-blue-500)', () => {
    renderBaseNode({ selected: true });

    const wrapper = screen.getByTestId('base-node-test-node');
    expect(wrapper.className).toContain('ring-2');
    expect(wrapper.className).toContain('ring-blue-500');
  });

  it('does not apply selected styling when not selected', () => {
    renderBaseNode({ selected: false });

    const wrapper = screen.getByTestId('base-node-test-node');
    expect(wrapper.className).not.toContain('ring-2');
    expect(wrapper.className).not.toContain('ring-blue-500');
  });

  it('renders all four handles by default', () => {
    const { container } = renderBaseNode();

    // @xyflow/react Handle renders with class containing "react-flow__handle"
    const handles = container.querySelectorAll('.react-flow__handle');
    expect(handles.length).toBe(4);
  });

  it('renders only specified handles', () => {
    const { container } = renderBaseNode({
      handles: { top: true, bottom: true, right: false, left: false },
    });

    const handles = container.querySelectorAll('.react-flow__handle');
    expect(handles.length).toBe(2);
  });

  it('applies inline styles from NodeStyle', () => {
    renderBaseNode({
      data: {
        label: 'Styled',
        style: { ...defaultStyle, backgroundColor: '#ff0000', opacity: 0.5 },
      },
    });

    const wrapper = screen.getByTestId('base-node-test-node');
    expect(wrapper.style.backgroundColor).toBe('rgb(255, 0, 0)');
    expect(wrapper.style.opacity).toBe('0.5');
  });

  it('merges custom className', () => {
    renderBaseNode({ className: 'custom-class' });

    const wrapper = screen.getByTestId('base-node-test-node');
    expect(wrapper.className).toContain('custom-class');
  });
});
