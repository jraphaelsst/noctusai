/**
 * `<TimeGrid/>` -- the day / week / 4-day time grid (spec §2, §3.1-3.2, §6, §9.1).
 *
 * 48 px per hour; header + all-day row fixed while the hours scroll; now-line (2 px, today's column only, 12 px
 * dot); cards leave a 12 px right gutter; overlapping cards cascade. Pointer input goes through `dragReducer`
 * (click = 1 h draft, drag = 15-min snapped ghost, move = original at 50 % + ghost, bottom 8 px = resize).
 *
 * Keyboard (a11y): each day column is focusable (Enter = new draft at 09:00 / the current hour); each card is a
 * button (Enter = open; Alt+↑/↓ move 15 min, Alt+←/→ move a day, Alt+Shift+↓/↑ resize 15 min; Delete = delete).
 */
import { Check, Circle, CheckCircle2, Target } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import { DRAG_IDLE, dragReducer, type DragOutcome } from './drag';
import type { Draft } from './draft';
import { hostItemStyle, type GridItem } from './items';
import {
  ALL_DAY_LANE_PX,
  cardHeight,
  cardTop,
  cascadeStyle,
  DAY_MINUTES,
  formatHM,
  formatRange,
  gmtLabel,
  HOUR_PX,
  isCompact,
  layoutOverlaps,
  longDate,
  minutesAt,
  minutesOfDay,
  RESIZE_HANDLE_PX,
  sameDay,
  SNAP_MINUTES,
  weekdayShort,
  ymd,
  type MinuteRange,
} from './time';
import type { AnchorRect } from './ui';

export interface TimeGridProps {
  days: Date[];
  items: GridItem[];
  now: Date;
  draft: Draft | null;
  selectedKey: string | null;
  dimPast: boolean;
  onCreate: (day: string, range: MinuteRange, allDay: boolean, anchor: AnchorRect | null) => void;
  onOpen: (item: GridItem, anchor: AnchorRect | null) => void;
  onMove: (item: GridItem, day: string, range: MinuteRange) => void;
  onResize: (item: GridItem, range: MinuteRange) => void;
  onToggleTask: (item: GridItem) => void;
  onSelect: (key: string | null) => void;
  onDayHeader?: (day: Date) => void;
  /** Ref to the draft block (the quick-create popover ignores presses on it). */
  draftRef?: React.Ref<HTMLDivElement>;
  /** Leave out the all-day row (a host whose items always have an hour). */
  hideAllDay?: boolean;
  /** What Enter on an empty day does, for screen readers (default "Enter cria um evento."). */
  cellHint?: string;
}

export const paleOf = (cor: string, pct = 22) => `color-mix(in srgb, ${cor} ${pct}%, transparent)`;

/** Greedy lane assignment for all-day items over the visible days. */
export function allDayLanes(items: GridItem[], days: string[]): { item: GridItem; lane: number; col: number; span: number }[] {
  const out: { item: GridItem; lane: number; col: number; span: number }[] = [];
  const occupied: boolean[][] = [];
  const sorted = [...items].sort((a, b) => a.day.localeCompare(b.day) || b.spanDays - a.spanDays || a.key.localeCompare(b.key));
  for (const item of sorted) {
    let col = days.indexOf(item.day);
    let span = item.spanDays;
    if (col === -1) {
      // Started before the visible range: clip.
      const first = days[0];
      if (item.day > first) continue;
      const startMs = new Date(item.day + 'T00:00').getTime();
      const offset = Math.round((new Date(first + 'T00:00').getTime() - startMs) / 86400000);
      span -= offset;
      col = 0;
      if (span <= 0) continue;
    }
    span = Math.min(span, days.length - col);
    let lane = 0;
    for (;;) {
      occupied[lane] ??= [];
      let free = true;
      for (let c = col; c < col + span; c += 1) if (occupied[lane][c]) free = false;
      if (free) break;
      lane += 1;
    }
    for (let c = col; c < col + span; c += 1) occupied[lane][c] = true;
    out.push({ item, lane, col, span });
  }
  return out;
}

const itemLabel = (it: GridItem, day: Date) =>
  `${it.etiqueta ?? (it.kind === 'evento' ? 'Evento' : it.kind === 'tarefa' ? 'Tarefa' : 'Prazo')}: ${it.titulo}, ${longDate(day)}${it.allDay ? ', dia inteiro' : `, ${formatRange(it)}`}${it.concluida ? ', concluída' : ''}`;

export function TimeGrid(props: TimeGridProps) {
  const { days, items, now, draft, selectedKey, dimPast, onCreate, onOpen, onMove, onResize, onToggleTask, onSelect, onDayHeader, draftRef, hideAllDay = false, cellHint = 'Enter cria um evento.' } = props;
  const [drag, dispatch] = React.useReducer(dragReducer, DRAG_IDLE);
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const colRefs = React.useRef<(HTMLDivElement | null)[]>([]);
  const dayKeys = React.useMemo(() => days.map(ymd), [days]);
  const byKey = React.useMemo(() => new Map(items.map((i) => [i.key, i])), [items]);
  const timed = React.useMemo(() => items.filter((i) => !i.allDay), [items]);
  const allDay = React.useMemo(() => items.filter((i) => i.allDay), [items]);

  // Initial scroll: the current hour minus one when in working hours, else 07:00.
  React.useLayoutEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    const h = now.getHours();
    const target = h >= 6 && h <= 20 ? (h - 1) * HOUR_PX : 7 * HOUR_PX;
    el.scrollTop = target;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const pointAt = React.useCallback(
    (clientX: number, clientY: number) => {
      let dayIndex = 0;
      let best = Infinity;
      colRefs.current.forEach((c, i) => {
        if (!c) return;
        const r = c.getBoundingClientRect();
        const d = clientX < r.left ? r.left - clientX : clientX > r.right ? clientX - r.right : 0;
        if (d < best) {
          best = d;
          dayIndex = i;
        }
      });
      const col = colRefs.current[dayIndex];
      const top = col ? col.getBoundingClientRect().top : 0;
      return { dayIndex, min: minutesAt(clientY - top) };
    },
    [],
  );

  const anchorFor = (dayIndex: number, range: MinuteRange): AnchorRect | null => {
    const col = colRefs.current[dayIndex];
    if (!col) return null;
    const r = col.getBoundingClientRect();
    const top = r.top + cardTop(range.start);
    const height = cardHeight(range.end - range.start);
    return { left: r.left, right: r.right, top, bottom: top + height, width: r.width, height };
  };

  // Act on a finished gesture.
  React.useEffect(() => {
    if (drag.phase !== 'done') return;
    const o: DragOutcome = drag.outcome;
    dispatch({ type: 'reset' });
    if (o.type === 'click-create' || o.type === 'drag-create') onCreate(dayKeys[o.dayIndex], o.range, false, anchorFor(o.dayIndex, o.range));
    else if (o.type === 'open') {
      const it = byKey.get(o.id);
      if (it) {
        onSelect(it.key);
        onOpen(it, anchorFor(dayKeys.indexOf(it.day), it));
      }
    } else if (o.type === 'move') {
      const it = byKey.get(o.id);
      if (it) onMove(it, dayKeys[o.dayIndex], o.range);
    } else if (o.type === 'resize') {
      const it = byKey.get(o.id);
      if (it) onResize(it, o.range);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [drag]);

  // Window listeners while a press is live.
  const live = drag.phase !== 'idle' && drag.phase !== 'done';
  React.useEffect(() => {
    if (!live) return;
    const move = (e: PointerEvent) => {
      const p = pointAt(e.clientX, e.clientY);
      dispatch({ type: 'pointer', ...p, x: e.clientX, y: e.clientY });
    };
    const up = () => dispatch({ type: 'release' });
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') dispatch({ type: 'cancel' });
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
    // The browser took the finger's gesture over (a scroll): no `pointerup` will come.
    const cancel = () => dispatch({ type: 'cancel' });
    window.addEventListener('pointercancel', cancel);
    window.addEventListener('keydown', key);
    return () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
      window.removeEventListener('pointercancel', cancel);
      window.removeEventListener('keydown', key);
    };
  }, [live, pointAt]);

  const onColumnPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (target.closest('[data-no-drag]')) return;
    const p = pointAt(e.clientX, e.clientY);
    const card = target.closest<HTMLElement>('[data-item-key]');
    if (card) {
      const it = byKey.get(card.dataset.itemKey!);
      if (!it || it.travado) return; // a locked item is a plain button: its own click opens it
      e.preventDefault();
      const part = target.closest('[data-resize]') ? 'resize' : 'body';
      // Deadline chips are not draggable (they follow the task).
      if (it.kind === 'prazo') {
        dispatch({ type: 'press', target: { kind: 'item', id: it.key, part: 'body', range: it, dayIndex: dayKeys.indexOf(it.day) }, dayIndex: p.dayIndex, min: p.min, x: e.clientX, y: e.clientY });
        return;
      }
      dispatch({
        type: 'press',
        target: { kind: 'item', id: it.key, part: it.kind === 'tarefa' ? 'body' : part, range: { start: it.start, end: it.end }, dayIndex: dayKeys.indexOf(it.day) },
        dayIndex: p.dayIndex,
        min: p.min,
        x: e.clientX,
        y: e.clientY,
      });
      return;
    }
    e.preventDefault();
    onSelect(null);
    dispatch({ type: 'press', target: { kind: 'slot' }, dayIndex: p.dayIndex, min: p.min, x: e.clientX, y: e.clientY });
  };

  const onCardKey = (it: GridItem, e: React.KeyboardEvent) => {
    const di = dayKeys.indexOf(it.day);
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onSelect(it.key);
      onOpen(it, rectFromEvent(e));
      return;
    }
    if (!e.altKey || it.kind === 'prazo' || it.travado) return;
    const dur = it.end - it.start;
    if (e.shiftKey && it.kind === 'evento' && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      e.preventDefault();
      const end = Math.min(DAY_MINUTES, Math.max(it.start + SNAP_MINUTES, it.end + (e.key === 'ArrowDown' ? SNAP_MINUTES : -SNAP_MINUTES)));
      onResize(it, { start: it.start, end });
      return;
    }
    const shift = { ArrowUp: [0, -SNAP_MINUTES], ArrowDown: [0, SNAP_MINUTES], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key];
    if (!shift) return;
    e.preventDefault();
    const nd = Math.min(days.length - 1, Math.max(0, di + shift[0]));
    const start = Math.min(DAY_MINUTES - dur, Math.max(0, it.start + shift[1]));
    onMove(it, dayKeys[nd], { start, end: start + dur });
  };

  const onColumnKey = (dayIndex: number, e: React.KeyboardEvent) => {
    if (e.target !== e.currentTarget) return;
    if (e.key !== 'Enter' && e.key !== ' ') return;
    e.preventDefault();
    const h = sameDay(days[dayIndex], now) ? now.getHours() : 9;
    const range = { start: h * 60, end: Math.min(DAY_MINUTES, h * 60 + 60) };
    onCreate(dayKeys[dayIndex], range, false, anchorFor(dayIndex, range));
  };

  const lanes = allDayLanes(allDay, dayKeys);
  const draftAllDay = draft && draft.allDay && dayKeys.includes(draft.day);
  const laneCount = Math.max(1, lanes.reduce((m, l) => Math.max(m, l.lane + 1), 0) + (draftAllDay ? 1 : 0));
  const cols = `repeat(${days.length}, minmax(0, 1fr))`;
  const movingKey = drag.phase === 'moving' || drag.phase === 'resizing' ? drag.id : null;

  return (
    <div className="flex h-full min-h-0 flex-col" data-testid="agenda-timegrid">
      {/* Header */}
      <div className="flex border-b border-border">
        <div className="w-[57px] shrink-0" />
        <div className="grid flex-1" style={{ gridTemplateColumns: cols }}>
          {days.map((d) => {
            const today = sameDay(d, now);
            return (
              <div key={ymd(d)} className="flex flex-col items-center py-2">
                <span className={cn('text-[11px] font-medium uppercase tracking-wide', today ? 'text-primary' : 'text-muted-foreground')}>{weekdayShort(d)}</span>
                <button
                  type="button"
                  onClick={() => onDayHeader?.(d)}
                  aria-label={`${longDate(d)}${today ? ' (hoje)' : ''}`}
                  aria-current={today ? 'date' : undefined}
                  className={cn(
                    'mt-0.5 flex h-[46px] w-[46px] items-center justify-center rounded-full text-[25px] leading-none transition-colors',
                    today ? 'bg-primary text-primary-foreground' : 'text-foreground hover:bg-accent',
                  )}
                >
                  {d.getDate()}
                </button>
              </div>
            );
          })}
        </div>
      </div>
      {/* All-day row */}
      {!hideAllDay && <div className="relative z-10 flex border-b border-border shadow-[0_2px_3px_-2px_hsl(var(--foreground)/0.15)]">
        <div className="flex w-[57px] shrink-0 items-start justify-end pr-2 pt-1 text-[10px] text-muted-foreground">{gmtLabel(now)}</div>
        <div className="relative grid flex-1" style={{ gridTemplateColumns: cols, minHeight: laneCount * ALL_DAY_LANE_PX + 4 }}>
          {dayKeys.map((k, i) => (
            <button
              key={k}
              type="button"
              aria-label={`Criar item de dia inteiro em ${longDate(days[i])}`}
              className="border-l border-border first:border-l-0 hover:bg-accent/40 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
              onClick={(e) => onCreate(k, { start: 0, end: DAY_MINUTES }, true, rectFromEvent(e))}
            />
          ))}
          {lanes.map(({ item, lane, col, span }) => (
            <AllDayChip
              key={item.key}
              item={item}
              selected={selectedKey === item.key}
              style={{ left: `calc(${(col / days.length) * 100}% + 2px)`, width: `calc(${(span / days.length) * 100}% - 6px)`, top: 2 + lane * ALL_DAY_LANE_PX }}
              onOpen={(rect) => {
                onSelect(item.key);
                onOpen(item, rect);
              }}
              onToggle={() => onToggleTask(item)}
              label={itemLabel(item, days[Math.max(0, dayKeys.indexOf(item.day))] ?? days[0])}
            />
          ))}
          {draftAllDay && (
            <div
              ref={draftRef}
              className="pointer-events-none absolute h-[22px] rounded bg-primary px-2 text-xs leading-[22px] text-primary-foreground shadow-lg"
              style={{ left: `calc(${(dayKeys.indexOf(draft.day) / days.length) * 100}% + 2px)`, width: `calc(${100 / days.length}% - 6px)`, top: 2 + (laneCount - 1) * ALL_DAY_LANE_PX }}
              data-testid="agenda-draft"
            >
              {draft.titulo || '(Sem título)'}
            </div>
          )}
        </div>
      </div>}
      {/* Hours */}
      <div ref={scrollRef} className="relative min-h-0 flex-1 overflow-y-auto">
        <div className="flex">
          <div className="relative w-[57px] shrink-0" style={{ height: HOUR_PX * 24 }} aria-hidden>
            {Array.from({ length: 23 }, (_, i) => (
              <span key={i} className="absolute right-[9px] -translate-y-1/2 text-[10px] text-muted-foreground" style={{ top: (i + 1) * HOUR_PX }}>
                {formatHM((i + 1) * 60)}
              </span>
            ))}
          </div>
          <div
            role="grid"
            aria-label="Grade de horários"
            className="relative grid flex-1 select-none border-t border-border"
            style={{ gridTemplateColumns: cols }}
            onPointerDown={onColumnPointerDown}
          >
            {days.map((d, di) => {
              const key = dayKeys[di];
              const colItems = timed.filter((i) => i.day === key);
              const slots = new Map(layoutOverlaps(colItems.map((i) => ({ id: i.key, start: i.start, end: i.end }))).map((s) => [s.id, s]));
              const today = sameDay(d, now);
              return (
                <div
                  key={key}
                  ref={(el) => {
                    colRefs.current[di] = el;
                  }}
                  role="gridcell"
                  tabIndex={0}
                  aria-label={`${longDate(d)}. ${cellHint}`}
                  onKeyDown={(e) => onColumnKey(di, e)}
                  className="relative border-l border-border first:border-l-0 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
                  style={{
                    height: HOUR_PX * 24 + 1,
                    backgroundImage: 'linear-gradient(to bottom, hsl(var(--border)) 1px, transparent 1px)',
                    backgroundSize: `100% ${HOUR_PX}px`,
                  }}
                  data-day={key}
                >
                  {colItems.map((it) => {
                    const s = slots.get(it.key)!;
                    const past = dimPast && it.kind === 'evento' && new Date(`${it.day}T00:00`).getTime() + it.end * 60_000 < now.getTime();
                    return (
                      <TimedCard
                        key={it.key}
                        item={it}
                        depth={s.depth}
                        zIndex={s.zIndex}
                        faded={movingKey === it.key}
                        past={past}
                        selected={selectedKey === it.key}
                        label={itemLabel(it, d)}
                        onKeyDown={(e) => onCardKey(it, e)}
                        onToggle={() => onToggleTask(it)}
                        onClick={
                          it.travado
                            ? (e) => {
                                onSelect(it.key);
                                onOpen(it, rectFromEvent(e));
                              }
                            : undefined
                        }
                      />
                    );
                  })}
                  {today && <NowLine now={now} />}
                  {/* Live ghost */}
                  {drag.phase === 'creating' && drag.dayIndex === di && <Ghost range={drag.range} title="(Sem título)" />}
                  {(drag.phase === 'moving' || drag.phase === 'resizing') && drag.dayIndex === di && (
                    <Ghost range={drag.range} title={byKey.get(drag.id)?.titulo ?? ''} cor={byKey.get(drag.id)?.cor} task={byKey.get(drag.id)?.kind === 'tarefa'} />
                  )}
                  {/* Persisting draft (popover open) */}
                  {draft && !draft.allDay && draft.day === key && !draft.id && drag.phase !== 'creating' && (
                    <div ref={draftRef} data-testid="agenda-draft" className="pointer-events-none absolute inset-x-0 z-30">
                      <Ghost range={{ start: draft.start, end: draft.kind === 'tarefa' ? draft.start + 30 : draft.end }} title={draft.titulo || '(Sem título)'} task={draft.kind === 'tarefa'} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

function rectFromEvent(e: React.SyntheticEvent): AnchorRect | null {
  const el = e.currentTarget as Element;
  const r = el.getBoundingClientRect?.();
  return r ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height } : null;
}

function NowLine({ now }: { now: Date }) {
  const top = cardTop(minutesOfDay(now));
  return (
    <div aria-hidden className="pointer-events-none absolute inset-x-0 z-20" style={{ top }} data-testid="agenda-now-line">
      <div className="absolute -left-[6px] -top-[5px] h-3 w-3 rounded-full bg-destructive" />
      <div className="h-[2px] bg-destructive" style={{ marginTop: -1 }} />
    </div>
  );
}

function Ghost({ range, title, cor, task }: { range: MinuteRange; title: string; cor?: string; task?: boolean }) {
  const dur = range.end - range.start;
  return (
    <div
      data-testid="agenda-ghost"
      className="pointer-events-none absolute inset-x-0 z-30 overflow-hidden rounded-md px-2 py-0.5 text-xs text-white shadow-[0_6px_10px_hsl(var(--foreground)/0.14),0_1px_18px_hsl(var(--foreground)/0.12)]"
      style={{ top: cardTop(range.start), height: cardHeight(task ? 30 : dur), background: cor ?? 'hsl(var(--primary))' }}
    >
      {task || isCompact(dur) ? (
        <div className="flex items-center gap-1 truncate">
          {task && <Circle className="h-3 w-3 shrink-0" />}
          <span className="truncate font-medium">{title}</span>, <span>{formatHM(range.start)}</span>
        </div>
      ) : (
        <>
          <div className="truncate font-medium">{title}</div>
          <div>{formatRange(range)}</div>
        </>
      )}
    </div>
  );
}

function TimedCard({ item, depth, zIndex, faded, past, selected, label, onKeyDown, onToggle, onClick }: { item: GridItem; depth: number; onClick?: (e: React.MouseEvent) => void; zIndex: number; faded: boolean; past: boolean; selected: boolean; label: string; onKeyDown: (e: React.KeyboardEvent) => void; onToggle: () => void }) {
  const dur = item.end - item.start;
  const isTask = item.kind === 'tarefa';
  const height = cardHeight(isTask ? 30 : dur);
  const pos = cascadeStyle(depth);
  const done = isTask && item.concluida;
  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={label}
      aria-pressed={selected}
      data-item-key={item.key}
      data-testid={`agenda-item-${item.key}`}
      data-estilo={item.estilo}
      onKeyDown={onKeyDown}
      onClick={onClick}
      className={cn(
        'group absolute cursor-pointer overflow-hidden rounded-md px-2 py-0.5 text-xs outline outline-1 outline-card focus-visible:ring-2 focus-visible:ring-ring',
        done || item.estilo ? 'text-foreground' : 'text-white',
        faded && 'opacity-50',
        past && !faded && 'opacity-60',
        selected && 'ring-2 ring-ring',
      )}
      style={{ top: cardTop(item.start), height, left: pos.left, width: pos.width, zIndex, ...(item.estilo ? hostItemStyle(item) : { background: done ? paleOf(item.cor) : item.cor }) }}
    >
      {isTask ? (
        <div className="flex h-full items-center gap-1">
          <TaskCircle done={done} onToggle={onToggle} title={item.titulo} />
          <span className={cn('truncate font-medium', done && 'line-through')}>{item.titulo}</span>
          <span className="shrink-0">, {formatHM(item.start)}</span>
        </div>
      ) : isCompact(dur) ? (
        <div className="truncate">
          <span className="font-medium">{item.titulo}</span>, {formatHM(item.start)}
          {item.etiqueta && item.etiqueta !== item.titulo ? <> · <span>{item.etiqueta}</span></> : null}
        </div>
      ) : (
        <>
          <div className="font-medium leading-tight [overflow-wrap:anywhere]">{item.titulo}</div>
          {item.etiqueta && item.etiqueta !== item.titulo ? <div className="truncate">{item.etiqueta}</div> : null}
          <div className="opacity-90">{formatRange(item)}</div>
        </>
      )}
      {item.kind === 'evento' && !item.travado && <div data-resize className="absolute inset-x-0 bottom-0 cursor-ns-resize" style={{ height: RESIZE_HANDLE_PX }} aria-hidden />}
    </div>
  );
}

export function TaskCircle({ done, onToggle, title, light = true }: { done: boolean; onToggle: () => void; title: string; light?: boolean }) {
  return (
    <button
      type="button"
      data-no-drag
      aria-label={done ? `Marcar "${title}" como não concluída` : `Marcar "${title}" como concluída`}
      onPointerDown={(e) => e.stopPropagation()}
      onClick={(e) => {
        e.stopPropagation();
        onToggle();
      }}
      className={cn('group/circle relative inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring', light ? 'text-current' : 'text-muted-foreground')}
    >
      {done ? (
        <CheckCircle2 className="h-4 w-4" />
      ) : (
        <>
          <Circle className="h-4 w-4 group-hover/circle:hidden" />
          <Check className="hidden h-4 w-4 group-hover/circle:block" />
        </>
      )}
    </button>
  );
}

function AllDayChip({ item, style, selected, onOpen, onToggle, label }: { item: GridItem; style: React.CSSProperties; selected: boolean; onOpen: (r: AnchorRect | null) => void; onToggle: () => void; label: string }) {
  const pale = item.kind === 'prazo' || (item.kind === 'tarefa' && item.concluida);
  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={label}
      data-testid={`agenda-item-${item.key}`}
      onClick={(e) => onOpen(rectFromEvent(e))}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onOpen(rectFromEvent(e));
        }
      }}
      className={cn(
        'absolute flex h-[22px] cursor-pointer items-center gap-1 truncate rounded px-2 text-xs focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring',
        pale ? 'text-foreground' : 'text-white',
        selected && 'ring-2 ring-ring',
      )}
      style={{ ...style, background: pale ? paleOf(item.cor) : item.cor }}
    >
      {item.kind === 'tarefa' && <TaskCircle done={item.concluida} onToggle={onToggle} title={item.titulo} />}
      {item.kind === 'prazo' && <Target className="h-3.5 w-3.5 shrink-0" aria-hidden />}
      <span className={cn('truncate font-medium', item.concluida && 'line-through')}>{item.titulo}</span>
    </div>
  );
}
