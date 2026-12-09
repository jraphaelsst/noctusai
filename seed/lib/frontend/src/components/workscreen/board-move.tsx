/**
 * Moving a card on a work-screen board: the part of `WorkBoard` that lets a person put a card in another column, by dragging it OR with a
 * "Mover para…" menu on the card (WCAG 2.2, 2.5.7: a drag always has a single-pointer / keyboard alternative that does the SAME move).
 *
 * The board owns the gesture, the reason dialog, the refusal message and the menu; the CONSUMER owns the rules and the write, through ONE named
 * seam, `BoardMovement`:
 *   - `policy(card, from, to)` says whether that move may happen and whether it needs a typed reason (going back, say). It is a pure function
 *     of the data on screen; the server re-checks it and has the last word.
 *   - `onMove(card, to, reason?)` saves it. Resolving = saved (the consumer's cache write has already moved the card and the counts); rejecting =
 *     refused, and the board shows the message of the error. The board never writes anything itself.
 * Sales ("Processos de venda") use it first; the leads board is next: both only write their own `policy`.
 */
import * as React from 'react';

import { WorkAlert } from './states';
import { WorkField, WORK_TEXTAREA, fieldProps } from './fields';
import { WorkButton, cx } from './primitives';
import { WorkDialog } from './drawer';

/** The answer of the policy for one (card, from, to). `why` is the sentence shown when a drop is refused on screen. */
export type MoveVerdict = { allowed: false; why?: string } | { allowed: true; needsReason?: boolean };

export interface BoardMovement<T> {
  /** THE SEAM: may this card go from this column to that one, and does it need a reason? */
  policy: (card: T, from: string, to: string) => MoveVerdict;
  /** Save the move. Resolve = saved; reject (an `Error` with a readable `message`) = refused, and the message is shown. */
  onMove: (card: T, to: string, reason?: string) => Promise<unknown> | void;
  /** Words of the board, in plain pt-BR by default. */
  copy?: Partial<BoardMoveCopy>;
}

export interface BoardMoveCopy {
  menu: string;                                  // the button on the card
  menuTitle: (cardLabel: string) => string;      // the accessible name of the list of destinations
  option: (columnLabel: string) => string;       // one destination
  reasonTitle: (columnLabel: string) => string;  // the dialog heading
  reasonLabel: string;
  reasonHint: string;
  reasonRequired: string;
  confirm: string;
  cancel: string;
  refused: string;                               // shown when a refusal brings no message of its own
}

export const DEFAULT_MOVE_COPY: BoardMoveCopy = {
  menu: 'Mover para…',
  menuTitle: (c) => `Mover ${c} para`,
  option: (c) => c,
  reasonTitle: (c) => `Voltar para ${c}`,
  reasonLabel: 'Motivo',
  reasonHint: 'Escreva por que o cartão está voltando. Fica registrado no histórico.',
  reasonRequired: 'Escreva o motivo para continuar.',
  confirm: 'Mover',
  cancel: 'Cancelar',
  refused: 'Não foi possível mover o cartão.',
};

interface Pending<T> { card: T; to: string; label: string }

/** The state of the move gesture of one board: the pending reason dialog, the last refusal, and the one `ask` every entry point goes through. */
export function useBoardMove<T>(movement: BoardMovement<T> | undefined, getStage: (c: T) => string, labelOf: (stage: string) => string) {
  const copy = { ...DEFAULT_MOVE_COPY, ...movement?.copy };
  const [pending, setPending] = React.useState<Pending<T> | null>(null);
  const [refusal, setRefusal] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);

  const save = async (card: T, to: string, reason?: string): Promise<boolean> => {
    if (!movement) return false;
    setBusy(true);
    try {
      await movement.onMove(card, to, reason);
      setRefusal(null);
      return true;
    } catch (e) {
      setRefusal(e instanceof Error && e.message ? e.message : copy.refused);
      return false;
    } finally {
      setBusy(false);
    }
  };

  /** A drop or a menu choice: refused on screen, asked for a reason, or saved at once. */
  const ask = (card: T, to: string): void => {
    if (!movement) return;
    const v = movement.policy(card, getStage(card), to);
    if (!v.allowed) { setRefusal(v.why ?? copy.refused); return; }
    setRefusal(null);
    if (v.needsReason) { setPending({ card, to, label: labelOf(to) }); return; }
    void save(card, to);
  };

  const targetsOf = (card: T, stages: readonly string[]): string[] => {
    if (!movement) return [];
    const from = getStage(card);
    return stages.filter((s) => s !== from && movement.policy(card, from, s).allowed);
  };

  const dialog = pending ? (
    <ReasonDialog copy={copy} label={pending.label} busy={busy} onCancel={() => setPending(null)}
      onConfirm={async (reason) => { if (await save(pending.card, pending.to, reason)) setPending(null); }} />
  ) : null;
  const alert = refusal ? <WorkAlert className="mb-3" id="board-move-refusal">{refusal}</WorkAlert> : null;
  return { ask, targetsOf, dialog, alert, copy };
}

function ReasonDialog({ copy, label, busy, onCancel, onConfirm }: {
  copy: BoardMoveCopy; label: string; busy: boolean; onCancel: () => void; onConfirm: (reason: string) => void | Promise<void>;
}) {
  const [text, setText] = React.useState('');
  const [error, setError] = React.useState<string | null>(null);
  const id = React.useId();
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const reason = text.trim();
    if (!reason) { setError(copy.reasonRequired); return; }
    void onConfirm(reason);
  };
  return (
    <WorkDialog open onClose={onCancel} title={copy.reasonTitle(label)}>
      <form onSubmit={submit} className="grid gap-4" aria-label={copy.reasonTitle(label)}>
        <WorkField id={id} label={copy.reasonLabel} hint={copy.reasonHint} error={error}>
          <textarea {...fieldProps(id, error, copy.reasonHint)} className={WORK_TEXTAREA} value={text} maxLength={2000} autoFocus
            onChange={(e) => { setText(e.target.value); if (error) setError(null); }} />
        </WorkField>
        <div className="flex flex-wrap gap-2.5">
          <WorkButton type="submit" variant="primary" busy={busy}>{copy.confirm}</WorkButton>
          <WorkButton type="button" variant="outline" onClick={onCancel}>{copy.cancel}</WorkButton>
        </div>
      </form>
    </WorkDialog>
  );
}

/** The keyboard / single-pointer alternative to the drag: a button on the card that opens the list of columns the card may go to. */
export function MoveToMenu({ copy, cardLabel, options, onPick }: {
  copy: BoardMoveCopy; cardLabel: string; options: { id: string; label: string }[]; onPick: (to: string) => void;
}) {
  const [open, setOpen] = React.useState(false);
  const first = React.useRef<HTMLButtonElement>(null);
  const trigger = React.useRef<HTMLButtonElement>(null);
  React.useEffect(() => { if (open) first.current?.focus(); }, [open]);
  if (!options.length) return null;
  const close = () => { setOpen(false); trigger.current?.focus(); };
  return (
    <div className="mt-2.5 border-t border-border pt-2.5" onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { e.stopPropagation(); if (e.key === 'Escape' && open) { e.preventDefault(); close(); } }}>
      <button ref={trigger} type="button" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen((o) => !o)}
        className="min-h-11 rounded-[11px] border border-border bg-background px-3.5 text-base font-semibold focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
        {copy.menu}<span className="sr-only"> {cardLabel}</span>
      </button>
      {open ? (
        <ul role="menu" aria-label={copy.menuTitle(cardLabel)} className="mt-1.5 grid gap-1">
          {options.map((o, i) => (
            <li key={o.id} role="none">
              <button ref={i === 0 ? first : undefined} type="button" role="menuitem"
                onClick={() => { setOpen(false); onPick(o.id); }}
                className={cx('min-h-11 w-full rounded-[11px] border border-border bg-background px-3.5 text-left text-base hover:bg-muted',
                  'focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55')}>
                {copy.option(o.label)}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
