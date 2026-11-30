/**
 * Calendar organ -- the snackbar + undo controller (spec §8).
 *
 * One toast at a time (a new one replaces the current). Calendar toasts live ≈ 10 s, Tarefas-panel toasts ≈ 4 s;
 * enter / exit transitions are 100 ms. A toast may carry an `undo`: running it restores the previous server state
 * and shows the inverse message ("Tarefa não concluída"). `undoLast()` backs the `z` / Ctrl+Z shortcut while the
 * toast is alive. Framework-free: the React view subscribes.
 */

export const TOAST_LIFETIME_MS = { canvas: 10_000, panel: 4_000 } as const;
export const TOAST_TRANSITION_MS = 100;

export type ToastPlace = keyof typeof TOAST_LIFETIME_MS;

export interface ToastSpec {
  message: string;
  place?: ToastPlace;
  /** Present => the toast shows "Desfazer". Resolves once the inverse write is done. */
  undo?: () => Promise<unknown> | unknown;
  /** Message shown after a successful undo (defaults to none). */
  undoneMessage?: string;
}

export interface ToastState {
  id: number;
  message: string;
  place: ToastPlace;
  canUndo: boolean;
  /** `entering` -> `shown` -> `leaving` (100 ms each edge). */
  phase: 'entering' | 'shown' | 'leaving';
}

type Listener = (t: ToastState | null) => void;

export interface UndoController {
  show(spec: ToastSpec): number;
  dismiss(): void;
  /** Run the current toast's undo (the "Desfazer" button). */
  undo(): Promise<boolean>;
  /** `z` shortcut: same as `undo()` while an undoable toast is alive. */
  undoLast(): Promise<boolean>;
  current(): ToastState | null;
  subscribe(fn: Listener): () => void;
}

export function createUndoController(timers: Pick<typeof globalThis, 'setTimeout' | 'clearTimeout'> = globalThis): UndoController {
  let seq = 0;
  let state: ToastState | null = null;
  let spec: ToastSpec | null = null;
  let handles: ReturnType<typeof setTimeout>[] = [];
  const listeners = new Set<Listener>();
  const emit = () => listeners.forEach((l) => l(state));
  const clear = () => {
    handles.forEach((h) => timers.clearTimeout(h));
    handles = [];
  };

  function show(next: ToastSpec): number {
    clear();
    seq += 1;
    const id = seq;
    const place = next.place ?? 'canvas';
    spec = next;
    state = { id, message: next.message, place, canUndo: !!next.undo, phase: 'entering' };
    emit();
    handles.push(
      timers.setTimeout(() => {
        if (state?.id !== id) return;
        state = { ...state, phase: 'shown' };
        emit();
      }, TOAST_TRANSITION_MS),
    );
    handles.push(timers.setTimeout(() => leave(id), TOAST_LIFETIME_MS[place]));
    return id;
  }

  function leave(id: number) {
    if (!state || state.id !== id) return;
    state = { ...state, phase: 'leaving', canUndo: false };
    emit();
    handles.push(
      timers.setTimeout(() => {
        if (state?.id !== id) return;
        state = null;
        spec = null;
        emit();
      }, TOAST_TRANSITION_MS),
    );
  }

  async function undo(): Promise<boolean> {
    if (!state || !spec?.undo || !state.canUndo) return false;
    const { undo: run, undoneMessage } = spec;
    const place = state.place;
    clear();
    state = null;
    spec = null;
    emit();
    await run();
    if (undoneMessage) show({ message: undoneMessage, place });
    return true;
  }

  return {
    show,
    dismiss: () => state && leave(state.id),
    undo,
    undoLast: undo,
    current: () => state,
    subscribe(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };
}
