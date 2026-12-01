/**
 * Calendar organ -- pure grid geometry, snapping and date helpers (no React, no DOM).
 *
 * Geometry (spec §2.1/§2.3): one hour = 48 px; a timed card is `minutes / 60 × 48 − 2` px tall (2 px gap between
 * back-to-back items); cards leave a 12 px right gutter so the column stays clickable. Snapping (spec §3.2/§6):
 * drag-to-create, move and resize snap to 15 min; a plain click makes a 1 h draft at the 30-min slot.
 *
 * Dates are LOCAL `Date`s (the grid renders in the viewer's zone); the wire carries ISO instants with offset.
 */

export const HOUR_PX = 48;
export const MINUTE_PX = HOUR_PX / 60;
export const DAY_MINUTES = 24 * 60;
export const SNAP_MINUTES = 15;
export const CLICK_SLOT_MINUTES = 30;
export const CLICK_DRAFT_MINUTES = 60;
export const TASK_BLOCK_MINUTES = 30;
export const CARD_GAP_PX = 2;
export const CARD_GUTTER_PX = 12;
export const RESIZE_HANDLE_PX = 8;
export const ALL_DAY_LANE_PX = 24;
/** A press that moves less than this is a click, not a drag (spec §13.1). */
export const DRAG_THRESHOLD_PX = 4;

const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));

/** Minutes since midnight for a y offset inside a day column (clamped to the day). */
export function minutesAt(y: number): number {
  return clamp(y / MINUTE_PX, 0, DAY_MINUTES);
}

export function snapDown(min: number, step = SNAP_MINUTES): number {
  return Math.floor(min / step) * step;
}

export function snapNearest(min: number, step = SNAP_MINUTES): number {
  return Math.round(min / step) * step;
}

export interface MinuteRange {
  start: number;
  end: number;
}

/** A click (no drag) on an empty slot: 1 h draft from the 30-min slot under the pointer (07:15 -> 07:00-08:00). */
export function clickDraftRange(min: number): MinuteRange {
  const start = clamp(snapDown(min, CLICK_SLOT_MINUTES), 0, DAY_MINUTES - CLICK_SLOT_MINUTES);
  return { start, end: Math.min(DAY_MINUTES, start + CLICK_DRAFT_MINUTES) };
}

/**
 * Drag-to-create: each end covers the whole 15-min cell it is in (press 05:00, pointer 06:40 -> 05:00-06:45).
 * Dragging upward extends the start backwards; the minimum is one cell (15 min).
 */
export function dragCreateRange(pressMin: number, pointerMin: number): MinuteRange {
  const a = snapDown(clamp(pressMin, 0, DAY_MINUTES - 1));
  const b = snapDown(clamp(pointerMin, 0, DAY_MINUTES - 1));
  return { start: Math.min(a, b), end: Math.max(a, b) + SNAP_MINUTES };
}

/** Move: keep the grab offset, snap the new start to 15 min, keep the duration, stay inside the day. */
export function moveRange(range: MinuteRange, grabOffsetMin: number, pointerMin: number): MinuteRange {
  const duration = range.end - range.start;
  const start = clamp(snapNearest(pointerMin - grabOffsetMin), 0, Math.max(0, DAY_MINUTES - duration));
  return { start, end: start + duration };
}

/** Bottom-edge resize: the end follows the pointer in 15-min steps, never shorter than 15 min. */
export function resizeRange(range: MinuteRange, pointerMin: number): MinuteRange {
  const end = clamp(snapNearest(pointerMin), range.start + SNAP_MINUTES, DAY_MINUTES);
  return { start: range.start, end };
}

export function cardTop(startMin: number): number {
  return startMin * MINUTE_PX;
}

/** 1 h = 46, 1 h 30 = 70, 4 h = 190. */
export function cardHeight(durationMin: number): number {
  return Math.max(0, durationMin * MINUTE_PX - CARD_GAP_PX);
}

/** Short items (<= 30 min) render title and time on one line. */
export function isCompact(durationMin: number): boolean {
  return durationMin <= 30;
}

// ---- overlap cascade (spec §2.4) -----------------------------------------------------------------

export interface LayoutInput {
  id: string;
  start: number;
  end: number;
}

export interface LayoutSlot {
  id: string;
  /** Cascade depth: 0 = left edge; each overlapping earlier card indents one step. */
  depth: number;
  zIndex: number;
}

/**
 * Deterministic cascade: sort by start, longer first; a card's depth = how many earlier cards overlap it. Later
 * cards draw on top (z ascending). Render with `left = depth × min(30%, 56px)`, `width = 100% − left − 12px`.
 */
export function layoutOverlaps(items: LayoutInput[]): LayoutSlot[] {
  const sorted = [...items].sort((a, b) => a.start - b.start || b.end - b.start - (a.end - a.start) || a.id.localeCompare(b.id));
  return sorted.map((it, i) => {
    let depth = 0;
    for (let j = 0; j < i; j += 1) {
      const o = sorted[j];
      if (o.start < it.end && it.start < o.end) depth += 1;
    }
    return { id: it.id, depth, zIndex: 5 + i };
  });
}

export function cascadeStyle(depth: number): { left: string; width: string } {
  if (depth === 0) return { left: '0px', width: `calc(100% - ${CARD_GUTTER_PX}px)` };
  const left = `calc(min(30%, 56px) * ${depth})`;
  return { left, width: `calc(100% - ${left} - ${CARD_GUTTER_PX}px)` };
}

// ---- time labels ---------------------------------------------------------------------------------

const pad = (n: number) => String(n).padStart(2, '0');

export function formatHM(min: number): string {
  const m = clamp(Math.round(min), 0, DAY_MINUTES) % DAY_MINUTES;
  return `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
}

export function parseHM(text: string): number | null {
  const m = /^\s*(\d{1,2})(?:[:h.]?(\d{2}))?\s*$/.exec(text);
  if (!m) return null;
  const h = Number(m[1]);
  const mm = Number(m[2] ?? '0');
  if (h > 23 || mm > 59) return null;
  return h * 60 + mm;
}

export function formatRange(r: MinuteRange): string {
  return `${formatHM(r.start)} – ${formatHM(r.end)}`;
}

/** "30 min", "45 min", "1 h", "1,5 h", "1 h 15 min", "2 h". */
export function durationLabel(min: number): string {
  if (min < 60) return `${min} min`;
  const h = min / 60;
  if (Number.isInteger(h)) return `${h} h`;
  if (min % 30 === 0) return `${String(h).replace('.', ',')} h`;
  return `${Math.floor(h)} h ${min % 60} min`;
}

export interface TimeOption {
  minutes: number;
  label: string;
}

/** The start-time list: every 15 min of the day. */
export function startTimeOptions(step = SNAP_MINUTES): TimeOption[] {
  const out: TimeOption[] = [];
  for (let m = 0; m < DAY_MINUTES; m += step) out.push({ minutes: m, label: formatHM(m) });
  return out;
}

/** The end-time list: 15-min steps after the start, each with its duration ("17:30 (1 h)"). */
export function endTimeOptions(startMin: number, step = SNAP_MINUTES): TimeOption[] {
  const out: TimeOption[] = [];
  for (let m = startMin + step; m <= DAY_MINUTES; m += step) {
    out.push({ minutes: m, label: `${formatHM(m)} (${durationLabel(m - startMin)})` });
  }
  return out;
}

// ---- dates ---------------------------------------------------------------------------------------

export function ymd(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function parseYmd(s: string): Date {
  const [y, m, d] = s.split('-').map(Number);
  return new Date(y, (m ?? 1) - 1, d ?? 1);
}

export function addDays(d: Date, n: number): Date {
  const out = new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  return out;
}

export function addMonths(d: Date, n: number): Date {
  const target = new Date(d.getFullYear(), d.getMonth() + n, 1);
  const last = new Date(target.getFullYear(), target.getMonth() + 1, 0).getDate();
  return new Date(target.getFullYear(), target.getMonth(), Math.min(d.getDate(), last));
}

export function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

/** Weeks start on Sunday (pt-BR calendar convention; weekday toggles read D S T Q Q S S). */
export function startOfWeek(d: Date): Date {
  return addDays(startOfDay(d), -d.getDay());
}

export function startOfMonth(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), 1);
}

export function sameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

/** ISO-8601 week number. */
export function isoWeek(d: Date): number {
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return Math.ceil(((t.getTime() - yearStart.getTime()) / 86400000 + 1) / 7);
}

/** The week number shown for a Sunday-start row (the ISO week of its Monday). */
export function weekNumberOf(rowStart: Date): number {
  return isoWeek(addDays(rowStart, 1));
}

/** Minutes since local midnight of an instant. */
export function minutesOfDay(d: Date): number {
  return d.getHours() * 60 + d.getMinutes();
}

/** A local date + minutes -> ISO instant with the local offset (what the API receives). */
export function toIso(day: Date, minutes: number): string {
  const d = new Date(day.getFullYear(), day.getMonth(), day.getDate(), 0, minutes);
  const off = -d.getTimezoneOffset();
  const sign = off >= 0 ? '+' : '-';
  const abs = Math.abs(off);
  return `${ymd(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}:00${sign}${pad(Math.floor(abs / 60))}:${pad(abs % 60)}`;
}

/** "GMT-3" for the viewer's current offset. */
export function gmtLabel(at: Date = new Date()): string {
  const off = -at.getTimezoneOffset();
  const h = Math.trunc(off / 60);
  const m = Math.abs(off % 60);
  return `GMT${h >= 0 ? '+' : '-'}${Math.abs(h)}${m ? `:${pad(m)}` : ''}`;
}

/** The days a view shows (week = Sun..Sat; 4 dias = anchor..anchor+3; dia = anchor). */
export function viewDays(view: 'dia' | 'semana' | '4dias', anchor: Date, showWeekends = true): Date[] {
  if (view === 'dia') return [startOfDay(anchor)];
  if (view === '4dias') return Array.from({ length: 4 }, (_, i) => addDays(startOfDay(anchor), i));
  const days = Array.from({ length: 7 }, (_, i) => addDays(startOfWeek(anchor), i));
  return showWeekends ? days : days.filter((d) => d.getDay() !== 0 && d.getDay() !== 6);
}

/** The 6-week grid of a month view (Sunday-start rows). */
export function monthGrid(anchor: Date): Date[][] {
  const first = startOfWeek(startOfMonth(anchor));
  return Array.from({ length: 6 }, (_, w) => Array.from({ length: 7 }, (_, i) => addDays(first, w * 7 + i)));
}

export type PeriodView = 'dia' | 'semana' | '4dias' | 'mes' | 'programacao' | 'ano';

/** Previous / next period for the top-bar chevrons and `k`/`j`. */
export function shiftPeriod(view: PeriodView, anchor: Date, dir: 1 | -1): Date {
  switch (view) {
    case 'dia':
      return addDays(anchor, dir);
    case '4dias':
      return addDays(anchor, 4 * dir);
    case 'semana':
    case 'programacao':
      return addDays(anchor, 7 * dir);
    case 'mes':
      return addMonths(anchor, dir);
    case 'ano':
      return new Date(anchor.getFullYear() + dir, anchor.getMonth(), 1);
  }
}

/** [from, to) of the instants a view needs (ymd strings; `to` is exclusive). */
export function viewRange(view: PeriodView, anchor: Date, showWeekends = true): { from: string; to: string } {
  if (view === 'mes') {
    const g = monthGrid(anchor);
    return { from: ymd(g[0][0]), to: ymd(addDays(g[5][6], 1)) };
  }
  if (view === 'ano') return { from: `${anchor.getFullYear()}-01-01`, to: `${anchor.getFullYear() + 1}-01-01` };
  if (view === 'programacao') return { from: ymd(startOfDay(anchor)), to: ymd(addDays(anchor, 30)) };
  const days = viewDays(view, anchor, showWeekends);
  return { from: ymd(days[0]), to: ymd(addDays(days[days.length - 1], 1)) };
}

// ---- pt-BR labels --------------------------------------------------------------------------------

const fmt = (opts: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat('pt-BR', opts);
const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export const WEEKDAY_INITIALS = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];
export const WEEKDAY_NAMES = ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado'];
export const MONTH_NAMES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

/** "dom.", "seg." ... (header overline). */
export function weekdayShort(d: Date): string {
  return fmt({ weekday: 'short' }).format(d).replace(/\.?$/, '.');
}

/** "Quinta-feira, 3 de dezembro". */
export function longDate(d: Date): string {
  return capital(`${WEEKDAY_NAMES[d.getDay()]}, ${d.getDate()} de ${MONTH_NAMES[d.getMonth()]}`);
}

/** "qui., 3 de dez." (task chips / day headers). */
export function shortDate(d: Date): string {
  return `${weekdayShort(d)}, ${d.getDate()} de ${fmt({ month: 'short' }).format(d).replace(/\.?$/, '.')}`;
}

/** Top-bar period title: "Novembro de 2026", "Nov. – dez. 2026", "2026". */
export function periodTitle(view: PeriodView, anchor: Date, showWeekends = true): string {
  if (view === 'ano') return String(anchor.getFullYear());
  if (view === 'mes') return capital(`${MONTH_NAMES[anchor.getMonth()]} de ${anchor.getFullYear()}`);
  if (view === 'dia') return capital(`${anchor.getDate()} de ${MONTH_NAMES[anchor.getMonth()]} de ${anchor.getFullYear()}`);
  const days = view === 'programacao' ? [anchor, addDays(anchor, 30)] : viewDays(view, anchor, showWeekends);
  const a = days[0];
  const b = days[days.length - 1];
  const mon = (d: Date) => fmt({ month: 'short' }).format(d).replace(/\.?$/, '.');
  if (a.getMonth() === b.getMonth()) return capital(`${MONTH_NAMES[a.getMonth()]} de ${a.getFullYear()}`);
  if (a.getFullYear() === b.getFullYear()) return `${capital(mon(a))} – ${mon(b)} ${b.getFullYear()}`;
  return `${capital(mon(a))} ${a.getFullYear()} – ${mon(b)} ${b.getFullYear()}`;
}
