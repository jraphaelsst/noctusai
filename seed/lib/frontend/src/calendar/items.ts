/**
 * Calendar organ -- the task <-> event mapping and the task-list rules (spec §9, §15).
 *
 *  - A timed task renders on the grid as a 30-min block (22 px chip); an untimed one in the all-day row; its
 *    deadline as a separate pale all-day chip ("Data de conclusão: …").
 *  - An event appears as a (read-only) task row in the Tarefas full view when the user asks for it.
 *  - Completing a parent completes its whole subtree; deleting a parent deletes its subtree (our decision, one undo).
 */
import { addDays, minutesOfDay, parseHM, parseYmd, shortDate, startOfDay, TASK_BLOCK_MINUTES, ymd, formatHM, DAY_MINUTES } from './time';
import type { Agenda, Evento, Tarefa, TarefasOrdem } from './types';

export type GridItemKind = 'evento' | 'tarefa' | 'prazo';

export interface GridItem {
  /** Unique per rendered piece (`evento:<id>`, `tarefa:<id>`, `prazo:<id>`). */
  key: string;
  kind: GridItemKind;
  id: string;
  titulo: string;
  /** First day it shows on (`YYYY-MM-DD`). */
  day: string;
  allDay: boolean;
  /** Minutes since midnight (timed items). */
  start: number;
  end: number;
  /** All-day items spanning several days. */
  spanDays: number;
  cor: string;
  concluida: boolean;
  hasGuests: boolean;
  evento?: Evento;
  tarefa?: Tarefa;
  // ---- host items (a product drawing its OWN hours; omitted = the agenda's look and behaviour) ----
  /** How the item is drawn: tinted (`marcado`), outlined (`previsto`, not a fact yet) or dashed (`livre`, open). Default: solid colour. */
  estilo?: 'marcado' | 'previsto' | 'livre';
  /** What the item IS, in words: written on it and said first by screen readers, in place of "Evento". */
  etiqueta?: string;
  /** Opens on click, tap or Enter; never dragged nor resized. */
  travado?: boolean;
}

/** Colours of an item with an `estilo`: dark text on a light surface, a bar in its colour. */
export function hostItemStyle(item: Pick<GridItem, 'estilo' | 'cor'>): Record<string, string> {
  const border = `${item.estilo === 'livre' ? '1.5px dashed' : '1px solid'} ${item.cor}`;
  return {
    background: item.estilo === 'marcado' ? `color-mix(in srgb, ${item.cor} 18%, hsl(var(--card)))` : 'hsl(var(--card))',
    border,
    ...(item.estilo === 'livre' ? {} : { borderLeft: `4px solid ${item.cor}` }),
  };
}

const UNTITLED = '(Sem título)';

export function eventToGridItem(e: Evento, agendas: Agenda[]): GridItem {
  const cal = agendas.find((a) => a.id === e.agenda_id);
  const ini = new Date(e.inicio);
  const fim = new Date(e.fim);
  const base = {
    key: `evento:${e.id}`,
    kind: 'evento' as const,
    id: e.id,
    titulo: e.titulo || UNTITLED,
    day: ymd(ini),
    cor: e.cor ?? cal?.cor ?? 'hsl(var(--primary))',
    concluida: false,
    hasGuests: e.convidados.some((c) => !c.organizador),
    evento: e,
  };
  if (e.dia_inteiro) {
    // All-day end is exclusive midnight (or same day for a 1-day item written inclusive).
    const startDay = startOfDay(ini);
    const endDay = startOfDay(fim);
    const span = Math.max(1, Math.round((endDay.getTime() - startDay.getTime()) / 86400000));
    return { ...base, allDay: true, start: 0, end: DAY_MINUTES, spanDays: span };
  }
  const start = minutesOfDay(ini);
  const sameDay = ymd(fim) === ymd(ini);
  const end = sameDay ? Math.max(start + 15, minutesOfDay(fim)) : DAY_MINUTES;
  return { ...base, allDay: false, start, end, spanDays: 1 };
}

/** A task's grid pieces: the task itself (timed or all-day) and, when set, its deadline chip. */
export function taskToGridItems(t: Tarefa, tasksAgenda: Agenda | undefined): GridItem[] {
  const cor = tasksAgenda?.cor ?? 'hsl(var(--info))';
  const out: GridItem[] = [];
  const base = { id: t.id, titulo: t.titulo || UNTITLED, cor, concluida: t.concluida, hasGuests: false, tarefa: t, spanDays: 1 };
  if (t.data) {
    const hm = t.hora ? parseHM(t.hora) : null;
    if (hm != null) {
      out.push({ ...base, key: `tarefa:${t.id}`, kind: 'tarefa', day: t.data, allDay: false, start: hm, end: Math.min(DAY_MINUTES, hm + TASK_BLOCK_MINUTES) });
    } else {
      out.push({ ...base, key: `tarefa:${t.id}`, kind: 'tarefa', day: t.data, allDay: true, start: 0, end: DAY_MINUTES });
    }
  }
  if (t.prazo) {
    out.push({ ...base, key: `prazo:${t.id}`, kind: 'prazo', day: t.prazo, allDay: true, start: 0, end: DAY_MINUTES, titulo: `Data de conclusão: ${t.titulo || UNTITLED}` });
  }
  return out;
}

/** A task as it would sit on the calendar: start / end instants (30-min nominal block). */
export function taskAsEventTimes(t: Tarefa): { inicio: Date; fim: Date; diaInteiro: boolean } | null {
  if (!t.data) return null;
  const day = parseYmd(t.data);
  const hm = t.hora ? parseHM(t.hora) : null;
  if (hm == null) return { inicio: day, fim: addDays(day, 1), diaInteiro: true };
  return { inicio: new Date(day.getFullYear(), day.getMonth(), day.getDate(), 0, hm), fim: new Date(day.getFullYear(), day.getMonth(), day.getDate(), 0, hm + TASK_BLOCK_MINUTES), diaInteiro: false };
}

/** A read-only row the task views render for an event ("an event appears as a task"). */
export interface EventTaskRow {
  key: string;
  eventoId: string;
  titulo: string;
  data: string;
  hora: string | null;
  cor: string;
}

export function eventAsTaskRow(e: Evento, agendas: Agenda[]): EventTaskRow {
  const g = eventToGridItem(e, agendas);
  return { key: g.key, eventoId: e.id, titulo: g.titulo, data: g.day, hora: g.allDay ? null : formatHM(g.start), cor: g.cor };
}

/** Moving a task chip on the grid: its new date + time. */
export function taskScheduleAt(day: string, startMin: number | null): Pick<Tarefa, 'data' | 'hora'> {
  return { data: day, hora: startMin == null ? null : formatHM(startMin) };
}

// ---- subtree rules -------------------------------------------------------------------------------

/** The task and every descendant (parent first). */
export function subtree(tasks: Tarefa[], id: string): Tarefa[] {
  const root = tasks.find((t) => t.id === id);
  if (!root) return [];
  const out: Tarefa[] = [root];
  for (let i = 0; i < out.length; i += 1) {
    for (const t of tasks) if (t.parent_id === out[i].id) out.push(t);
  }
  return out;
}

export interface CompletionPatch {
  id: string;
  concluida: boolean;
  concluida_em: string | null;
}

/**
 * Completing cascades to every open descendant; re-opening re-opens only the task itself (its subtasks keep their
 * state — an Undo restores exact previous states from `previousStates`).
 */
export function completionPatches(tasks: Tarefa[], id: string, done: boolean, nowIso: string): CompletionPatch[] {
  const nodes = done ? subtree(tasks, id).filter((t, i) => i === 0 || !t.concluida) : subtree(tasks, id).slice(0, 1);
  return nodes.map((t) => ({ id: t.id, concluida: done, concluida_em: done ? nowIso : null }));
}

export function previousStates(tasks: Tarefa[], patches: CompletionPatch[]): CompletionPatch[] {
  return patches.map((p) => {
    const t = tasks.find((x) => x.id === p.id)!;
    return { id: t.id, concluida: t.concluida, concluida_em: t.concluida_em };
  });
}

export function applyCompletion(tasks: Tarefa[], patches: CompletionPatch[]): Tarefa[] {
  const by = new Map(patches.map((p) => [p.id, p]));
  return tasks.map((t) => (by.has(t.id) ? { ...t, ...by.get(t.id)! } : t));
}

export function completionToast(count: number, done: boolean): string {
  if (!done) return count > 1 ? `${count} tarefas não concluídas` : 'Tarefa não concluída';
  return count > 1 ? `${count} tarefas concluídas` : 'Tarefa concluída';
}

// ---- ordering / grouping -------------------------------------------------------------------------

const nullsLast = (a: string | null, b: string | null) => (a === b ? 0 : a == null ? 1 : b == null ? -1 : a.localeCompare(b));

export function sortTasks(tasks: Tarefa[], ordem: TarefasOrdem): Tarefa[] {
  const list = [...tasks];
  switch (ordem) {
    case 'minha':
      return list.sort((a, b) => a.posicao - b.posicao);
    case 'data':
      return list.sort((a, b) => nullsLast(a.data, b.data) || nullsLast(a.hora, b.hora) || a.posicao - b.posicao);
    case 'prazo':
      return list.sort((a, b) => nullsLast(a.prazo, b.prazo) || a.posicao - b.posicao);
    case 'estrela':
      return list.sort((a, b) => Number(b.estrela) - Number(a.estrela) || nullsLast(b.estrela_em, a.estrela_em) || a.posicao - b.posicao);
    case 'titulo':
      return list.sort((a, b) => a.titulo.localeCompare(b.titulo, 'pt-BR'));
  }
}

export const ORDEM_LABEL: Record<TarefasOrdem, string> = {
  minha: 'Minha ordem',
  data: 'Data',
  prazo: 'Prazo',
  estrela: 'Marcadas com estrela recentemente',
  titulo: 'Título',
};

export interface DayGroup<T> {
  key: string;
  label: string;
  items: T[];
}

/** "Sort by Data": group under day headers (Atrasadas, Hoje, Amanhã, "qui., 3 de dez.", Sem data). */
export function groupByDay<T extends { data: string | null }>(rows: T[], today: Date): DayGroup<T>[] {
  const t = ymd(today);
  const tomorrow = ymd(addDays(today, 1));
  const groups = new Map<string, DayGroup<T>>();
  const order: string[] = [];
  const push = (key: string, label: string, row: T) => {
    if (!groups.has(key)) {
      groups.set(key, { key, label, items: [] });
      order.push(key);
    }
    groups.get(key)!.items.push(row);
  };
  const sorted = [...rows].sort((a, b) => nullsLast(a.data, b.data));
  for (const r of sorted) {
    if (!r.data) push('sem-data', 'Sem data', r);
    else if (r.data < t) push('atrasadas', 'Atrasadas', r);
    else if (r.data === t) push(r.data, 'Hoje', r);
    else if (r.data === tomorrow) push(r.data, 'Amanhã', r);
    else push(r.data, shortDate(parseYmd(r.data)), r);
  }
  return order.map((k) => groups.get(k)!);
}

/** Task meta chip: "qui., 3 de dez., 07:00" (or only "07:00" under a day header). */
export function taskWhenLabel(t: Pick<Tarefa, 'data' | 'hora'>, underDayHeader = false): string | null {
  if (!t.data) return null;
  if (underDayHeader) return t.hora;
  const d = shortDate(parseYmd(t.data));
  return t.hora ? `${d}, ${t.hora}` : d;
}
