/**
 * `<MoveToMenu/>` — the keyboard / single-pointer alternative to dragging a kanban card (WCAG 2.2, 2.5.7): a button on the card that opens
 * the list of columns the card may go to. Mount it in a board's `statusSlot` (inside the card, never in the drag overlay); choosing a column
 * calls `onPick`, which should run the SAME path as a drop (so a reason dialog / refusal behaves identically).
 *
 * The list is a bottom sheet portalled to `document.body` (fixed, over a backdrop): inside a narrow, horizontally scrolling column it would be
 * clipped by the board and shifted by every scroll of the page. The wrapper stops click and key events so using the menu never opens the card
 * nor starts a drag.
 */
import * as React from 'react';
import { createPortal } from 'react-dom';

export interface MoveToMenuProps {
  /** The card's short name — part of the accessible name of the button and of the list. */
  cardLabel: string;
  /** The columns the card may go to; empty = nothing rendered. */
  options: { id: string; label: string }[];
  onPick: (stageId: string) => void;
  /** Words, plain pt-BR by default. */
  menuLabel?: string;
  optionLabel?: (columnLabel: string) => string;
}

const FOCUS = 'focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55';

export function MoveToMenu({ cardLabel, options, onPick, menuLabel = 'Mover para…', optionLabel = (c) => `Mover para ${c}` }: MoveToMenuProps) {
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
        className={`min-h-11 rounded-[11px] border border-border bg-background px-3.5 text-base font-semibold ${FOCUS}`}>
        {menuLabel}<span className="sr-only"> {cardLabel}</span>
      </button>
      {open ? createPortal(
        <div className="fixed inset-0 z-50 flex items-end bg-black/30" onClick={(e) => { e.stopPropagation(); close(); }}
          onKeyDown={(e) => { e.stopPropagation(); if (e.key === 'Escape') { e.preventDefault(); close(); } }}>
          <ul role="menu" aria-label={`${cardLabel}: ${menuLabel}`} onClick={(e) => e.stopPropagation()}
            className="grid max-h-[70dvh] w-full gap-1 overflow-y-auto rounded-t-2xl bg-background p-3 shadow-xl">
            {options.map((o, i) => (
              <li key={o.id} role="none">
                <button ref={i === 0 ? first : undefined} type="button" role="menuitem"
                  onClick={() => { close(); onPick(o.id); }}
                  className={`min-h-11 w-full rounded-[11px] border border-border bg-background px-3.5 text-left text-base hover:bg-muted ${FOCUS}`}>
                  {optionLabel(o.label)}
                </button>
              </li>
            ))}
          </ul>
        </div>,
        document.body,
      ) : null}
    </div>
  );
}
