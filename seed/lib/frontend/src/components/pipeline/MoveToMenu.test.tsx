/** `<MoveToMenu/>`: the keyboard alternative to the drag. */
/// <reference types="@testing-library/jest-dom" />
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';

import { MoveToMenu } from './MoveToMenu';

afterEach(cleanup);

describe('MoveToMenu', () => {
  it('renders nothing without destinations', () => {
    const { container } = render(<MoveToMenu cardLabel="Casa" options={[]} onPick={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('opens the list, picks a column and does not bubble the click to the card', () => {
    const onPick = vi.fn();
    const onCard = vi.fn();
    render(<div onClick={onCard}><MoveToMenu cardLabel="Casa" options={[{ id: 'b', label: 'B' }, { id: 'c', label: 'C' }]} onPick={onPick} /></div>);
    fireEvent.click(screen.getByRole('button', { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Mover para C' }));
    expect(onPick).toHaveBeenCalledWith('c');
    expect(onCard).not.toHaveBeenCalled();
    expect(screen.queryByRole('menu')).toBeNull();
  });

  it('Escape closes the list', () => {
    render(<MoveToMenu cardLabel="Casa" options={[{ id: 'b', label: 'B' }]} onPick={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: /Mover para…/ }));
    fireEvent.keyDown(screen.getByRole('menuitem'), { key: 'Escape' });
    expect(screen.queryByRole('menu')).toBeNull();
  });
});
