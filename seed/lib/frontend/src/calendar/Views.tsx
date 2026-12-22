/**
 * Calendar organ -- the month, schedule ("Programação") and year views + the mini-month (spec §1, §10).
 */
import { ChevronLeft, ChevronRight } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import type { GridItem } from './items';
import { addDays, addMonths, formatHM, formatRange, longDate, MONTH_NAMES, monthGrid, parseYmd, sameDay, startOfMonth, WEEKDAY_INITIALS, weekdayShort, weekNumberOf, ymd } from './time';
import { paleOf, TaskCircle } from './TimeGrid';
import { IconButton, type AnchorRect } from './ui';

const rectOf = (e: React.SyntheticEvent): AnchorRect | null => {
  const r = (e.currentTarget as Element).getBoundingClientRect?.();
  return r ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height } : null;
};

/** Items touching a given day (all-day spans included). */
export function itemsOn(items: GridItem[], day: string): GridItem[] {
  return items
    .filter((i) => {
      if (i.day === day) return true;
      if (!i.allDay || i.spanDays <= 1) return false;
      const end = ymd(addDays(parseYmd(i.day), i.spanDays - 1));
      return i.day <= day && day <= end;
    })
    .sort((a, b) => Number(b.allDay) - Number(a.allDay) || a.start - b.start);
}

export interface ItemViewProps {
  items: GridItem[];
  now: Date;
  onOpen: (item: GridItem, anchor: AnchorRect | null) => void;
  onToggleTask: (item: GridItem) => void;
}

const MAX_PER_CELL = 3;

export function MonthView({ anchor, items, now, onOpen, onToggleTask, onCreateDay, onShowDay }: ItemViewProps & { anchor: Date; onCreateDay: (day: string, a: AnchorRect | null) => void; onShowDay: (d: Date) => void }) {
  const weeks = monthGrid(anchor);
  return (
    <div className="flex h-full min-h-0 flex-col" data-testid="agenda-month">
      <div className="grid grid-cols-[32px_repeat(7,minmax(0,1fr))] border-b border-border text-center text-[11px] font-medium uppercase text-muted-foreground">
        <span />
        {weeks[0].map((d) => (
          <span key={ymd(d)} className="py-1">
            {weekdayShort(d)}
          </span>
        ))}
      </div>
      <div className="grid min-h-0 flex-1 grid-rows-6">
        {weeks.map((w) => (
          <div key={ymd(w[0])} className="grid min-h-0 grid-cols-[32px_repeat(7,minmax(0,1fr))] border-b border-border last:border-b-0">
            <span className="bg-muted/50 pt-1 text-center text-[10px] text-muted-foreground" aria-label={`Semana ${weekNumberOf(w[0])}`}>
              {weekNumberOf(w[0])}
            </span>
            {w.map((d) => {
              const key = ymd(d);
              const list = itemsOn(items, key);
              const out = d.getMonth() !== anchor.getMonth();
              const today = sameDay(d, now);
              return (
                <div
                  key={key}
                  className={cn('min-h-0 overflow-hidden border-l border-border p-1', out && 'bg-muted/30')}
                  onClick={(e) => {
                    if (e.target === e.currentTarget) onCreateDay(key, rectOf(e));
                  }}
                >
                  <div className="flex justify-center">
                    <button
                      type="button"
                      onClick={() => onShowDay(d)}
                      aria-label={longDate(d)}
                      aria-current={today ? 'date' : undefined}
                      className={cn('flex h-6 w-6 items-center justify-center rounded-full text-xs', today ? 'bg-primary text-primary-foreground' : out ? 'text-muted-foreground' : 'text-foreground hover:bg-accent')}
                    >
                      {d.getDate()}
                    </button>
                  </div>
                  <ul className="mt-0.5 space-y-0.5">
                    {list.slice(0, MAX_PER_CELL).map((it) => (
                      <li key={it.key}>
                        <MonthItem item={it} onOpen={onOpen} onToggleTask={onToggleTask} />
                      </li>
                    ))}
                  </ul>
                  {list.length > MAX_PER_CELL && (
                    <button type="button" onClick={() => onShowDay(d)} className="mt-0.5 w-full rounded px-1 text-left text-[11px] font-medium text-muted-foreground hover:bg-accent">
                      Mais {list.length - MAX_PER_CELL}
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

function MonthItem({ item, onOpen, onToggleTask }: { item: GridItem; onOpen: ItemViewProps['onOpen']; onToggleTask: ItemViewProps['onToggleTask'] }) {
  const pale = item.kind === 'prazo' || item.concluida;
  if (item.allDay) {
    return (
      <button type="button" onClick={(e) => onOpen(item, rectOf(e))} className={cn('flex w-full items-center gap-1 truncate rounded px-1.5 text-left text-[11px] leading-5', pale ? 'text-foreground' : 'text-white')} style={{ background: pale ? paleOf(item.cor) : item.cor }}>
        {item.kind === 'tarefa' && <TaskCircle done={item.concluida} onToggle={() => onToggleTask(item)} title={item.titulo} />}
        <span className={cn('truncate', item.concluida && 'line-through')}>{item.titulo}</span>
      </button>
    );
  }
  return (
    <button type="button" aria-label={item.etiqueta ? `${item.etiqueta}: ${item.titulo}, ${formatRange(item)}` : undefined} onClick={(e) => onOpen(item, rectOf(e))} className="flex w-full items-center gap-1 truncate rounded px-1 text-left text-[11px] leading-5 hover:bg-accent">
      {item.kind === 'tarefa' ? <TaskCircle done={item.concluida} onToggle={() => onToggleTask(item)} title={item.titulo} light={false} /> : <span className="h-2 w-2 shrink-0 rounded-full" style={item.estilo && item.estilo !== 'marcado' ? { border: `1.5px ${item.estilo === 'livre' ? 'dashed' : 'solid'} ${item.cor}` } : { background: item.cor }} aria-hidden />}
      <span className="shrink-0 text-muted-foreground">{formatHM(item.start)}</span>
      <span className={cn('truncate', item.concluida && 'line-through')}>{item.titulo}</span>
    </button>
  );
}

export function ScheduleView({ from, days = 30, items, now, onOpen, onToggleTask, renderItem, emptyText }: ItemViewProps & {
  from: Date;
  days?: number;
  /** Draws one row (the host's own shape, e.g. for a phone); call `open` to open the item. */
  renderItem?: (item: GridItem, open: (e: React.SyntheticEvent) => void) => React.ReactNode;
  /** Replaces the "Nada agendado..." sentence. */
  emptyText?: React.ReactNode;
}) {
  const rows = Array.from({ length: days }, (_, i) => addDays(from, i))
    .map((d) => ({ d, list: itemsOn(items, ymd(d)) }))
    .filter((r) => r.list.length);
  const nowMs = now.getTime();
  // The now-line sits above the first item that has not ended yet today.
  let nowMarked = false;
  return (
    <div className="h-full overflow-y-auto p-2" data-testid="agenda-schedule">
      {rows.length === 0 && <p className="p-6 text-center text-sm text-muted-foreground">{emptyText ?? <>Nada agendado nos próximos {days} dias. Clique em “Criar” para adicionar um evento.</>}</p>}
      <ol className="divide-y divide-border">
        {rows.map(({ d, list }) => (
          <li key={ymd(d)} className="flex gap-4 py-2">
            <div className="w-24 shrink-0 text-right">
              <span className={cn('inline-flex h-9 w-9 items-center justify-center rounded-full text-xl', sameDay(d, now) && 'bg-primary text-primary-foreground')}>{d.getDate()}</span>
              <div className="text-[11px] uppercase text-muted-foreground">
                {MONTH_NAMES[d.getMonth()].slice(0, 3)}., {weekdayShort(d)}
              </div>
            </div>
            <ul className="flex-1 space-y-1">
              {list.map((it) => {
                const endMs = new Date(`${it.day}T00:00`).getTime() + it.end * 60_000;
                const mark = !nowMarked && sameDay(d, now) && endMs >= nowMs;
                if (mark) nowMarked = true;
                return (
                  <li key={it.key}>
                    {mark && (
                      <div aria-hidden className="relative my-1 h-[2px] bg-destructive" data-testid="agenda-now-line">
                        <span className="absolute -left-1.5 -top-[5px] h-3 w-3 rounded-full bg-destructive" />
                      </div>
                    )}
                    {renderItem ? renderItem(it, (e) => onOpen(it, rectOf(e))) : (
                    <button type="button" onClick={(e) => onOpen(it, rectOf(e))} className="flex w-full items-center gap-3 rounded-full px-3 py-1.5 text-left text-sm hover:bg-accent">
                      {it.kind === 'tarefa' ? <TaskCircle done={it.concluida} onToggle={() => onToggleTask(it)} title={it.titulo} light={false} /> : <span className="h-3 w-3 shrink-0 rounded-full" style={{ background: it.cor }} aria-hidden />}
                      <span className="w-36 shrink-0 text-muted-foreground">{it.allDay ? 'Dia inteiro' : formatRange(it)}</span>
                      <span className={cn('truncate', it.concluida && 'line-through')}>{it.titulo}</span>
                    </button>
                    )}
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function YearView({ year, now, onPickDay }: { year: number; now: Date; onPickDay: (d: Date) => void }) {
  return (
    <div className="grid h-full grid-cols-1 gap-6 overflow-y-auto p-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="agenda-year">
      {Array.from({ length: 12 }, (_, m) => (
        <MiniMonthGrid key={m} month={new Date(year, m, 1)} now={now} onPick={onPickDay} title />
      ))}
    </div>
  );
}

function MiniMonthGrid({ month, now, onPick, selected, highlight, title, marks }: { marks?: ReadonlySet<string>; month: Date; now: Date; onPick: (d: Date) => void; selected?: Date; highlight?: (d: Date) => boolean; title?: boolean }) {
  const weeks = monthGrid(month);
  return (
    <div>
      {title && <h3 className="mb-1 px-1 text-sm font-medium capitalize">{MONTH_NAMES[month.getMonth()]}</h3>}
      <table className="w-full table-fixed text-center text-[11px]" role="grid" aria-label={`${MONTH_NAMES[month.getMonth()]} de ${month.getFullYear()}`}>
        <thead>
          <tr className="text-muted-foreground">
            <th className="w-6 font-normal" aria-label="Semana" />
            {WEEKDAY_INITIALS.map((w, i) => (
              <th key={i} className="font-normal">
                {w}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {weeks.map((w) => (
            <tr key={ymd(w[0])}>
              <td className="bg-muted/50 text-[10px] text-muted-foreground">{weekNumberOf(w[0])}</td>
              {w.map((d) => {
                const today = sameDay(d, now);
                const sel = selected && sameDay(d, selected);
                return (
                  <td key={ymd(d)} className={cn(highlight?.(d) && 'bg-primary/10')}>
                    <button
                      type="button"
                      onClick={() => onPick(d)}
                      aria-label={marks?.has(ymd(d)) ? `${longDate(d)}, com horários` : longDate(d)}
                      aria-current={today ? 'date' : undefined}
                      className={cn(
                        'relative mx-auto flex h-6 w-6 items-center justify-center rounded-full focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring',
                        today ? 'bg-primary text-primary-foreground' : sel ? 'bg-primary/20' : d.getMonth() !== month.getMonth() ? 'text-muted-foreground' : 'hover:bg-accent',
                      )}
                    >
                      {d.getDate()}
                      {marks?.has(ymd(d)) && <span aria-hidden className="absolute -bottom-0.5 h-1 w-1 rounded-full bg-primary" />}
                    </button>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Left-rail mini-month: prev/next, today circled, the visible range tinted. */
export function MiniMonth({ anchor, now, range, onPick, marks, onMonthChange }: {
  anchor: Date;
  now: Date;
  range: { from: string; to: string };
  onPick: (d: Date) => void;
  /** Days (`YYYY-MM-DD`) that have something: a dot under the number, "com horários" in its name. */
  marks?: ReadonlySet<string>;
  /** The arrows changed the month shown (first day): a host that loads by month follows it. */
  onMonthChange?: (month: Date) => void;
}) {
  const [month, setMonth] = React.useState(() => startOfMonth(anchor));
  React.useEffect(() => setMonth(startOfMonth(anchor)), [anchor]);
  const go = (n: 1 | -1) => {
    const next = addMonths(month, n);
    setMonth(next);
    onMonthChange?.(next);
  };
  return (
    <div className="px-2" data-testid="agenda-minimonth">
      <div className="mb-1 flex items-center justify-between">
        <span className="inline-block pl-1 text-sm font-medium first-letter:uppercase">
          {MONTH_NAMES[month.getMonth()]} de {month.getFullYear()}
        </span>
        <div className="flex">
          <IconButton label="Mês anterior" onClick={() => go(-1)} className="h-7 w-7">
            <ChevronLeft className="h-4 w-4" />
          </IconButton>
          <IconButton label="Próximo mês" onClick={() => go(1)} className="h-7 w-7">
            <ChevronRight className="h-4 w-4" />
          </IconButton>
        </div>
      </div>
      <MiniMonthGrid month={month} now={now} onPick={onPick} selected={anchor} highlight={(d) => ymd(d) >= range.from && ymd(d) < range.to} marks={marks} />
    </div>
  );
}
