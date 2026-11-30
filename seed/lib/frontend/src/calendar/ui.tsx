/**
 * Calendar organ -- small building blocks: the anchored floating panel (quick-create + detail popovers), the
 * snackbar view, the modal shell (Radix dialog: focus in / trap / return), the shortcuts dialog and icon buttons.
 * Every colour is a seed token; light + dark come from the token layer.
 */
import { GripHorizontal, X } from 'lucide-react';
import * as React from 'react';

import {
  Dialog as DialogRoot,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '../design-system/ui/radix-dialog';
import { cn } from '../utils';
import { SHORTCUT_DOCS } from './shortcuts';
import { TOAST_TRANSITION_MS, type ToastState, type UndoController } from './undo';

export interface AnchorRect {
  left: number;
  top: number;
  right: number;
  bottom: number;
  width: number;
  height: number;
}

export function rectOf(el: Element | null | undefined): AnchorRect | null {
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height };
}

/** Beside the anchor (right; left when it would overflow), clamped to the viewport. */
export function placeBeside(anchor: AnchorRect | null, w: number, h: number, vw: number, vh: number, gap = 12): { left: number; top: number } {
  if (!anchor) return { left: Math.max(8, (vw - w) / 2), top: Math.max(8, (vh - h) / 2) };
  let left = anchor.right + gap;
  if (left + w > vw - 8) left = anchor.left - gap - w;
  if (left < 8) left = Math.max(8, Math.min(vw - w - 8, anchor.left));
  const top = Math.min(Math.max(8, anchor.top), Math.max(8, vh - h - 8));
  return { left, top };
}

export interface FloatingPanelProps {
  anchor: AnchorRect | null;
  width: number;
  estimatedHeight?: number;
  label: string;
  onClose: () => void;
  /** Show the ≡ handle that lets the user reposition the panel. */
  draggable?: boolean;
  className?: string;
  children: React.ReactNode;
  testId?: string;
  /** Elements inside which a press does NOT count as "outside" (the draft block). */
  ignoreOutside?: (target: Node) => boolean;
  /** Header icon row, left of the close button (Editar · Excluir · Opções). */
  actions?: React.ReactNode;
}

/** A non-modal dialog anchored beside an item: Esc / click outside close it; focus moves in on open and back on close. */
export function FloatingPanel({ anchor, width, estimatedHeight = 420, label, onClose, draggable, className, children, testId, ignoreOutside, actions }: FloatingPanelProps) {
  const ref = React.useRef<HTMLDivElement>(null);
  const vw = typeof window === 'undefined' ? 1280 : window.innerWidth;
  const vh = typeof window === 'undefined' ? 800 : window.innerHeight;
  const [pos, setPos] = React.useState(() => placeBeside(anchor, width, estimatedHeight, vw, vh));
  const returnFocus = React.useRef<Element | null>(typeof document === 'undefined' ? null : document.activeElement);
  const close = React.useRef(onClose);
  close.current = onClose;

  React.useEffect(() => {
    const node = ref.current;
    const first = node?.querySelector<HTMLElement>('[data-autofocus]') ?? node?.querySelector<HTMLElement>('button, input, [tabindex="0"]');
    first?.focus();
    const back = returnFocus.current;
    return () => {
      if (back instanceof HTMLElement) back.focus();
    };
  }, []);

  React.useEffect(() => {
    const onDown = (e: PointerEvent) => {
      const t = e.target as Node;
      if (ref.current?.contains(t)) return;
      if (ignoreOutside?.(t)) return;
      // A press inside another dialog (e.g. a modal opened from this panel) is not "outside".
      if ((t as Element).closest?.('[role="dialog"], [role="listbox"], [data-radix-popper-content-wrapper]')) return;
      close.current();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        close.current();
      }
    };
    document.addEventListener('pointerdown', onDown, true);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onDown, true);
      document.removeEventListener('keydown', onKey);
    };
  }, [ignoreOutside]);

  const startMove = (e: React.PointerEvent) => {
    e.preventDefault();
    const sx = e.clientX - pos.left;
    const sy = e.clientY - pos.top;
    const move = (ev: PointerEvent) => setPos({ left: ev.clientX - sx, top: ev.clientY - sy });
    const up = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  };

  return (
    <div
      ref={ref}
      role="dialog"
      aria-label={label}
      data-testid={testId}
      className={cn(
        'fixed z-50 flex max-h-[calc(100vh-16px)] flex-col overflow-hidden rounded-[28px] border border-border bg-popover text-popover-foreground shadow-2xl',
        className,
      )}
      style={{ left: pos.left, top: pos.top, width }}
    >
      <div className="flex items-center justify-between px-3 pt-2">
        {draggable ? (
          <button type="button" aria-label="Mover" onPointerDown={startMove} className="cursor-move rounded-full p-1.5 text-muted-foreground hover:bg-accent">
            <GripHorizontal className="h-4 w-4" />
          </button>
        ) : (
          <span />
        )}
        <div className="flex items-center gap-0.5">
          {actions}
          <IconButton label="Fechar" onClick={onClose}>
            <X className="h-4 w-4" />
          </IconButton>
        </div>
      </div>
      {children}
    </div>
  );
}

export function IconButton({ label, onClick, children, className, pressed, disabled, testId }: { label: string; onClick?: (e: React.MouseEvent) => void; children: React.ReactNode; className?: string; pressed?: boolean; disabled?: boolean; testId?: string }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      aria-pressed={pressed}
      disabled={disabled}
      data-testid={testId}
      onClick={onClick}
      className={cn(
        'inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground',
        'focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-40',
        className,
      )}
    >
      {children}
    </button>
  );
}

/** Pill tabs (Evento | Tarefa; Detalhes | Encontrar um horário). */
export function PillTabs<T extends string>({ value, options, onChange, label }: { value: T; options: { value: T; label: string }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="tab"
          aria-selected={value === o.value}
          onClick={() => onChange(o.value)}
          className={cn(
            'rounded-full px-4 py-1.5 text-sm font-medium transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring',
            value === o.value ? 'bg-primary/15 text-foreground' : 'text-muted-foreground hover:bg-accent',
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

// ---- snackbar ------------------------------------------------------------------------------------

export function useToast(controller: UndoController): ToastState | null {
  const [state, setState] = React.useState<ToastState | null>(controller.current());
  React.useEffect(() => controller.subscribe(setState), [controller]);
  return state;
}

/** Dark snackbar: bottom-centre of the canvas, or bottom-right inside the Tarefas panel. */
export function Snackbar({ controller, place }: { controller: UndoController; place: ToastState['place'] }) {
  const t = useToast(controller);
  const show = t && t.place === place;
  return (
    <div
      aria-live="polite"
      role="status"
      className={cn('pointer-events-none absolute bottom-6 z-40 flex', place === 'canvas' ? 'inset-x-0 justify-center' : 'right-4')}
    >
      {show && (
        <div
          data-testid="agenda-toast"
          className={cn(
            'pointer-events-auto flex min-h-11 min-w-[268px] items-center gap-3 rounded-md bg-foreground px-4 py-2 text-sm text-background shadow-lg transition-all ease-out',
            t.phase === 'shown' ? 'translate-y-0 opacity-100' : 'translate-y-2 opacity-0',
          )}
          style={{ transitionDuration: `${TOAST_TRANSITION_MS}ms` }}
        >
          <span className="flex-1">{t.message}</span>
          {t.canUndo && (
            <button type="button" onClick={() => void controller.undo()} className="rounded px-1 font-semibold text-primary-light hover:underline focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-background">
              Desfazer
            </button>
          )}
          <button type="button" aria-label="Fechar aviso" onClick={() => controller.dismiss()} className="rounded-full p-1 hover:bg-background/15">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
    </div>
  );
}

// ---- modal shell ---------------------------------------------------------------------------------

export function Modal({ open, onOpenChange, title, description, children, footer, className, testId }: { open: boolean; onOpenChange: (o: boolean) => void; title: string; description?: string; children?: React.ReactNode; footer?: React.ReactNode; className?: string; testId?: string }) {
  return (
    <DialogRoot open={open} onOpenChange={onOpenChange}>
      <DialogContent className={cn('rounded-3xl bg-card text-card-foreground', className)} data-testid={testId} onEscapeKeyDown={(e) => e.stopPropagation()}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          {description ? <DialogDescription>{description}</DialogDescription> : null}
        </DialogHeader>
        {children}
        {footer ? <DialogFooter className="gap-2">{footer}</DialogFooter> : null}
      </DialogContent>
    </DialogRoot>
  );
}

export function TextButton({ children, onClick, primary, disabled, testId, type = 'button' }: { children: React.ReactNode; onClick?: () => void; primary?: boolean; disabled?: boolean; testId?: string; type?: 'button' | 'submit' }) {
  return (
    <button
      type={type}
      disabled={disabled}
      data-testid={testId}
      onClick={onClick}
      className={cn(
        'inline-flex h-10 items-center justify-center rounded-full px-5 text-sm font-medium transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50',
        primary ? 'bg-primary text-primary-foreground hover:bg-primary/90' : 'text-primary hover:bg-primary/10',
      )}
    >
      {children}
    </button>
  );
}

export function ShortcutsDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const [q, setQ] = React.useState('');
  const groups = ['Navegação', 'Visualizações', 'Ações', 'Aplicativo'] as const;
  const s = q.trim().toLowerCase();
  const rows = SHORTCUT_DOCS.filter((d) => !s || d.label.toLowerCase().includes(s) || d.keys.toLowerCase().includes(s));
  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Atalhos do teclado" className="max-w-2xl" testId="agenda-shortcuts">
      <input
        aria-label="Pesquisar atalhos"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Pesquisar atalhos"
        className="h-10 w-full rounded-full border border-input bg-background px-4 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      />
      <div className="max-h-[60vh] space-y-4 overflow-y-auto">
        {groups.map((g) => {
          const list = rows.filter((r) => r.group === g);
          if (!list.length) return null;
          return (
            <section key={g}>
              <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">{g}</h3>
              <dl className="divide-y divide-border">
                {list.map((r) => (
                  <div key={r.keys} className="flex justify-between py-1.5 text-sm">
                    <dt>{r.label}</dt>
                    <dd>
                      <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-xs">{r.keys}</kbd>
                    </dd>
                  </div>
                ))}
              </dl>
            </section>
          );
        })}
      </div>
    </Modal>
  );
}
