/**
 * The work list of the standard: a spreadsheet-like list, grouped under a coloured stage pill, with what to do, who, and the
 * deadline. The caller keeps its own order (the screen never re-sorts); this file only draws. Seven slots, in this order:
 *   1 item (+ a muted second line) · 2 subject · 3 value (optional) · 4 stage pill · 5 progress · 6 who · 7 deadline.
 * Below 860 px a row becomes a card (phones only: cards are not the desktop look). "Lista | Kanban" is `ViewSwitch`; the board is
 * `WorkBoard`, which draws the SAME rows as columns by stage.
 */
import * as React from 'react';
import { useCallback, useSyncExternalStore } from 'react';
import { Link } from 'react-router-dom';

import { KanbanBoard } from '../kanban';
import { WORK_OUTLINE, cx } from './primitives';

/** The header line of the list (hidden on phones). `compact` = the list has no value column. */
export function WorkListHead({ children, compact, ...rest }: React.HTMLAttributes<HTMLDivElement> & { compact?: boolean }) {
  return <div className={cx('ws-head', compact && 'ws-compact')} {...rest}>{children}</div>;
}

export const WorkList = ({ children, ...rest }: React.HTMLAttributes<HTMLUListElement>) => <ul {...rest}>{children}</ul>;

/** One row: a link to the item. `ended` mutes it; `compact` = no value column (slot 3 is then not drawn). */
export function WorkRow({ to, ended, compact, children }: { to: string; ended?: boolean; compact?: boolean; children: React.ReactNode }) {
  return (
    <li>
      <Link to={to} className={cx('ws-row ws-fade', WORK_OUTLINE, compact && 'ws-compact', ended && 'ws-ended')}>{children}</Link>
    </li>
  );
}

/** One column (1..7) of a row; the phone card places the columns by number. */
export interface WorkCellProps extends React.HTMLAttributes<HTMLDivElement> { col: 1 | 2 | 3 | 4 | 5 | 6 | 7 }
export function WorkCell({ col, className, children, ...rest }: WorkCellProps) {
  return <div className={cx(`ws-c${col}`, className)} {...rest}>{children}</div>;
}

/** A stage heading between groups of rows (pill + count), or a plain divider ("Encerrados"). */
export function WorkGroupHeading({ children, divider, testId = 'work-group' }: { children: React.ReactNode; divider?: boolean; testId?: string }) {
  return (
    <li role="presentation" className={divider ? 'px-3.5 pb-2 pt-[22px] font-semibold text-muted-foreground' : 'flex items-center gap-2.5 px-3.5 pb-2 pt-6 font-semibold text-muted-foreground'} data-testid={testId}>
      {children}
    </li>
  );
}

/** "Lista | Kanban": two buttons, the pressed one is the way this person reads the lists. */
export function ViewSwitch<K extends string>({ value, onChange, options, label = 'Forma de ver' }: { value: K; onChange: (v: K) => void; options: readonly (readonly [K, string])[]; label?: string }) {
  return (
    <div role="group" aria-label={label} className="flex rounded-[11px] border border-border bg-muted p-[3px]">
      {options.map(([k, text]) => (
        <button key={k} type="button" aria-pressed={value === k} onClick={() => onChange(k)}
          className={cx('min-h-11 rounded-lg px-4 font-semibold', WORK_OUTLINE, value === k ? 'ws-shadow bg-background text-foreground' : 'text-muted-foreground')}>
          {text}
        </button>
      ))}
    </div>
  );
}

const listeners = new Map<string, Set<() => void>>();
/** Which way a person likes to read the lists, remembered on THIS device (default: the first option). One choice per `storageKey`. */
export function useStoredChoice<K extends string>(storageKey: string, allowed: readonly K[]): [K, (v: K) => void] {
  const read = (): K => {
    try { const v = window.localStorage.getItem(storageKey); return (allowed as readonly string[]).includes(v ?? '') ? (v as K) : allowed[0]!; } catch { return allowed[0]!; }
  };
  const subscribe = useCallback((cb: () => void) => {
    const set = listeners.get(storageKey) ?? new Set<() => void>();
    set.add(cb); listeners.set(storageKey, set);
    return () => { set.delete(cb); };
  }, [storageKey]);
  const value = useSyncExternalStore(subscribe, read, () => allowed[0]!);
  const change = useCallback((v: K) => {
    try { window.localStorage.setItem(storageKey, v); } catch { /* a browser without storage keeps the choice for this page only */ }
    listeners.get(storageKey)?.forEach((f) => f());
  }, [storageKey]);
  return [value, change];
}

export interface WorkBoardColumn<T> { id: string; label: string; color: string; count: string; cards: T[] }

/**
 * The same rows as the list, drawn as a board (the seed `KanbanBoard` organ; read-only unless the caller passes `onMove`). One column per stage,
 * the caller's order inside each; the column has a thick edge in the stage hue and its header is the stage name and a count. A card
 * opens the item; it moves between columns only when the caller passes `onMove` (drag; the organ's `MoveToMenu` is the keyboard alternative, mounted through `cardFooter`). Receives the rows already filtered, so the switch never asks the server for anything.
 *
 * NOC-REMEDIATE[pipeline-board-organ]: a board over list rows (read-only, or movable through `onMove`), not a funnel card board; the seed PipelineBoard/FunnelBoard has no list-backed mode yet, so this wraps KanbanBoard
 * directly — 2026-12-07.
 */
export function WorkBoard<T>({ columns, getId, getStage, renderCard, cardMenu, onOpen, onMove, isCardDraggable, cardFooter, emptyColumn = 'Nenhum', regionLabel = 'Kanban por etapa', countTestId = (id) => `work-board-count-${id}`, testId = 'work-board' }: {
  columns: WorkBoardColumn<T>[];
  getId: (card: T) => string;
  getStage: (card: T) => string;
  renderCard: (card: T) => React.ReactNode;
  /**
   * Declared extension (additive): a per-card menu slot, drawn at the card's top right. Return null for a card with no menu. The slot swallows
   * click / key / pointer events, so using it never opens the card, and the caller decides what it holds (the screen's own rules, never the kit's).
   */
  cardMenu?: (card: T) => React.ReactNode;
  onOpen: (card: T) => void;
  emptyColumn?: string;
  regionLabel?: string;
  countTestId?: (stageId: string) => string;
  testId?: string;
  /**
   * Optional, all pass-through to the organ (`KanbanBoard`): `onMove` makes the board draggable (without it the board is read-only);
   * `isCardDraggable` says which cards may be dragged (a role that cannot move gets none); `cardFooter` is the organ's `statusSlot`
   * (where the product mounts the pipeline organ's `MoveToMenu`). The rules and the write stay with the caller.
   */
  onMove?: (card: T, from: string, to: string) => void;
  isCardDraggable?: (card: T) => boolean;
  cardFooter?: (card: T) => React.ReactNode;
}) {
  const byId = new Map(columns.map((c) => [c.id, c]));
  return (
    <div data-testid={testId} tabIndex={0} role="region" aria-label={regionLabel} className="overflow-x-auto pb-3.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
      <KanbanBoard<T, string>
        columns={columns.map((c) => ({ stage: { id: c.id, label: c.label }, cards: c.cards }))}
        getCardId={getId}
        getCardStage={getStage}
        renderCard={(p) => {
          const menu = cardMenu?.(p);
          if (!menu) return renderCard(p);
          const stop = (e: React.SyntheticEvent) => e.stopPropagation();
          return (
            <div className="relative pr-9">
              {renderCard(p)}
              <div data-testid="work-card-menu" className="absolute -right-1 -top-1" onClick={stop} onKeyDown={stop} onPointerDown={stop} onTouchStart={stop}>{menu}</div>
            </div>
          );
        }}
        statusSlot={cardFooter ? (p) => cardFooter(p) : undefined}
        onMove={(id, from, to) => {
          const card = columns.flatMap((c) => c.cards).find((c) => getId(c) === id);
          if (card && onMove) onMove(card, from, to);
        }}
        draggable={!!onMove}
        isCardDraggable={isCardDraggable}
        onCardActivate={onOpen}
        renderColumnHeader={(stage) => (
          <>
            <div aria-hidden="true" className="-mx-3 -mt-3 mb-1 h-[13px] rounded-t-[14px] border-t-[5px]" style={{ borderTopColor: byId.get(stage.id)?.color }} />
            <h3 className="mx-0.5 mb-2.5 flex justify-between text-base font-semibold"><span>{byId.get(stage.id)?.label ?? stage.label}</span><span className="text-muted-foreground" data-testid={countTestId(stage.id)}>{byId.get(stage.id)?.count}</span></h3>
          </>
        )}
        columnEmptyState={() => <p className="px-1 py-3.5 text-[15px] text-muted-foreground">{emptyColumn}</p>}
        className="flex min-w-0 max-w-full items-start gap-3"
        columnClassName="w-64 shrink-0 rounded-[14px] bg-muted p-3"
        cardClassName="mb-[9px] rounded-xl border border-border bg-background p-[13px] ws-shadow transition-transform duration-150 hover:-translate-y-0.5 motion-reduce:transition-none"
      />
    </div>
  );
}
