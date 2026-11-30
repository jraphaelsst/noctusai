import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { createUndoController, TOAST_LIFETIME_MS, TOAST_TRANSITION_MS } from './undo';

describe('undo snackbar', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('enters in 100 ms, lives ≈ 10 s on the canvas, leaves in 100 ms', () => {
    const c = createUndoController();
    c.show({ message: 'Evento salvo', undo: () => undefined });
    expect(c.current()).toMatchObject({ phase: 'entering', canUndo: true });
    vi.advanceTimersByTime(TOAST_TRANSITION_MS);
    expect(c.current()!.phase).toBe('shown');
    vi.advanceTimersByTime(TOAST_LIFETIME_MS.canvas - TOAST_TRANSITION_MS);
    expect(c.current()!.phase).toBe('leaving');
    vi.advanceTimersByTime(TOAST_TRANSITION_MS);
    expect(c.current()).toBeNull();
  });

  it('panel toasts live ≈ 4 s', () => {
    const c = createUndoController();
    c.show({ message: 'Tarefa concluída', place: 'panel' });
    vi.advanceTimersByTime(4_000);
    expect(c.current()!.phase).toBe('leaving');
  });

  it('Desfazer runs the inverse and shows the inverse message', async () => {
    const c = createUndoController();
    const undo = vi.fn();
    c.show({ message: 'Tarefa concluída', undo, undoneMessage: 'Tarefa não concluída' });
    expect(await c.undo()).toBe(true);
    expect(undo).toHaveBeenCalledOnce();
    expect(c.current()).toMatchObject({ message: 'Tarefa não concluída', canUndo: false });
    expect(await c.undoLast()).toBe(false);
  });

  it('a new toast replaces the current one; an expired toast cannot be undone', async () => {
    const c = createUndoController();
    const first = vi.fn();
    c.show({ message: 'A', undo: first });
    c.show({ message: 'B' });
    expect(c.current()!.message).toBe('B');
    expect(await c.undo()).toBe(false);
    c.show({ message: 'C', undo: first });
    vi.advanceTimersByTime(TOAST_LIFETIME_MS.canvas);
    expect(await c.undoLast()).toBe(false);
    expect(first).not.toHaveBeenCalled();
  });
});
