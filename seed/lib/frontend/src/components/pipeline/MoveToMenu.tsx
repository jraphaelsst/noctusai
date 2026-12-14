/**
 * `<MoveToMenu/>` — the keyboard / single-pointer alternative to dragging a kanban card (WCAG 2.2, 2.5.7): a button on the card that opens
 * the list of columns the card may go to. Mount it in a board's `statusSlot` (inside the card, never in the drag overlay); choosing a column
 * calls `onPick`, which should run the SAME path as a drop (so a reason dialog / refusal behaves identically).
 *
 * The list is a dialog (the design system's, full-screen on a phone): inline in a narrow, horizontally scrolling column it was clipped by the board
 * and shifted by every scroll of the page. The wrapper stops click and key events so using the menu never opens the card nor starts a drag.
 */
import * as React from 'react';
import { Dialog as RadixDialog, DialogContent, DialogHeader, DialogTitle } from '../../design-system/ui/radix-dialog';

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
      <RadixDialog open={open} onOpenChange={(next) => { if (!next) close(); }}>
        <DialogContent aria-label={`${cardLabel}: ${menuLabel}`}
          className="!animate-none max-sm:!left-0 max-sm:!top-0 max-sm:!translate-x-0 max-sm:!translate-y-0 max-sm:h-[100dvh] max-sm:w-screen max-sm:max-w-none max-sm:content-start max-sm:overflow-y-auto max-sm:rounded-none max-sm:border-0">
          <DialogHeader><DialogTitle>{cardLabel}</DialogTitle></DialogHeader>
          <ul role="menu" aria-label={`${cardLabel}: ${menuLabel}`} className="grid gap-1">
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
        </DialogContent>
      </RadixDialog>
    </div>
  );
}
