/**
 * Calendar organ -- the draft both creation surfaces edit (quick-create popover + full editor), and its mapping
 * to / from the wire `Evento` / `Tarefa`. Switching the Evento | Tarefa tab keeps the title; the Tarefa tab defaults
 * to a 30-min block and its deadline chip to the day after the scheduled date (spec §3.3).
 */
import { addDays, formatHM, minutesOfDay, parseHM, parseYmd, TASK_BLOCK_MINUTES, toIso, ymd, DAY_MINUTES } from './time';
import type { Convidado, Evento, EventoInput, Notificacao, PermissoesConvidados, Recurrence, Tarefa, TarefaInput, Disponibilidade, Visibilidade } from './types';
import { NOTIFICACOES_PADRAO, PERMISSOES_PADRAO } from './types';

export type DraftKind = 'evento' | 'tarefa';

export interface Draft {
  kind: DraftKind;
  /** Set when editing an existing item. */
  id?: string;
  titulo: string;
  day: string;
  endDay: string;
  start: number;
  end: number;
  allDay: boolean;
  agenda_id: string;
  fuso_horario: string;
  fuso_horario_fim: string | null;
  recorrencia: Recurrence | null;
  convidados: Convidado[];
  permissoes: PermissoesConvidados;
  local: string;
  descricao: string;
  cor: string | null;
  disponibilidade: Disponibilidade;
  visibilidade: Visibilidade;
  notificacoes: Notificacao[];
  link_video: string | null;
  // tarefa
  prazo: string | null;
  lista_id: string;
  parent_id: string | null;
}

export interface DraftDefaults {
  agendaId: string;
  listaId: string;
  timeZone: string;
}

export function newDraft(day: string, start: number, end: number, allDay: boolean, d: DraftDefaults, kind: DraftKind = 'evento'): Draft {
  const base: Draft = {
    kind: 'evento',
    titulo: '',
    day,
    endDay: day,
    start,
    end,
    allDay,
    agenda_id: d.agendaId,
    fuso_horario: d.timeZone,
    fuso_horario_fim: null,
    recorrencia: null,
    convidados: [],
    permissoes: { ...PERMISSOES_PADRAO },
    local: '',
    descricao: '',
    cor: null,
    disponibilidade: 'ocupado',
    visibilidade: 'padrao',
    notificacoes: NOTIFICACOES_PADRAO.map((n) => ({ ...n })),
    link_video: null,
    prazo: null,
    lista_id: d.listaId,
    parent_id: null,
  };
  return kind === 'tarefa' ? switchKind(base, 'tarefa') : base;
}

/** Evento <-> Tarefa tab switch: title kept; tasks are 30 min, free + private; events go back to 1 h busy. */
export function switchKind(d: Draft, kind: DraftKind): Draft {
  if (d.kind === kind) return d;
  if (kind === 'tarefa') {
    return { ...d, kind, end: Math.min(DAY_MINUTES, d.start + TASK_BLOCK_MINUTES), endDay: d.day, disponibilidade: 'livre', visibilidade: 'particular' };
  }
  return { ...d, kind, end: Math.min(DAY_MINUTES, d.start + 60), disponibilidade: 'ocupado', visibilidade: 'padrao' };
}

/** "Adicionar prazo": defaults to the day after the scheduled date. */
export function defaultPrazo(d: Pick<Draft, 'day'>): string {
  return ymd(addDays(parseYmd(d.day), 1));
}

export function draftToEventoInput(d: Draft): EventoInput {
  const startDay = parseYmd(d.day);
  const endDay = parseYmd(d.endDay);
  return {
    agenda_id: d.agenda_id,
    titulo: d.titulo.trim(),
    inicio: d.allDay ? toIso(startDay, 0) : toIso(startDay, d.start),
    // All-day end is exclusive (next midnight).
    fim: d.allDay ? toIso(addDays(endDay, 1), 0) : toIso(endDay, d.end),
    dia_inteiro: d.allDay,
    fuso_horario: d.fuso_horario,
    fuso_horario_fim: d.fuso_horario_fim,
    recorrencia: d.recorrencia,
    convidados: d.convidados,
    permissoes: d.permissoes,
    local: d.local.trim() || null,
    descricao: d.descricao.trim() || null,
    cor: d.cor,
    disponibilidade: d.disponibilidade,
    visibilidade: d.visibilidade,
    notificacoes: d.notificacoes,
    link_video: d.link_video,
  };
}

export function draftFromEvento(e: Evento): Draft {
  const ini = new Date(e.inicio);
  const fim = new Date(e.fim);
  const lastDay = e.dia_inteiro ? addDays(fim, -1) : fim;
  return {
    kind: 'evento',
    id: e.id,
    titulo: e.titulo,
    day: ymd(ini),
    endDay: ymd(lastDay < ini ? ini : lastDay),
    start: e.dia_inteiro ? 9 * 60 : minutesOfDay(ini),
    end: e.dia_inteiro ? 10 * 60 : ymd(fim) === ymd(ini) ? minutesOfDay(fim) : DAY_MINUTES,
    allDay: e.dia_inteiro,
    agenda_id: e.agenda_id,
    fuso_horario: e.fuso_horario,
    fuso_horario_fim: e.fuso_horario_fim ?? null,
    recorrencia: e.recorrencia,
    convidados: e.convidados,
    permissoes: e.permissoes,
    local: e.local ?? '',
    descricao: e.descricao ?? '',
    cor: e.cor,
    disponibilidade: e.disponibilidade,
    visibilidade: e.visibilidade,
    notificacoes: e.notificacoes,
    link_video: e.link_video,
    prazo: null,
    lista_id: '',
    parent_id: null,
  };
}

export function draftToTarefaInput(d: Draft, posicao = 0): TarefaInput {
  return {
    lista_id: d.lista_id,
    parent_id: d.parent_id,
    titulo: d.titulo.trim(),
    detalhes: d.descricao.trim() || null,
    data: d.day || null,
    hora: d.allDay ? null : formatHM(d.start),
    prazo: d.prazo,
    estrela: false,
    posicao,
    recorrencia: d.recorrencia,
  };
}

export function draftFromTarefa(t: Tarefa, defaults: DraftDefaults, today: string): Draft {
  const start = t.hora ? (parseHM(t.hora) ?? 9 * 60) : 9 * 60;
  const d = newDraft(t.data ?? today, start, start + TASK_BLOCK_MINUTES, !t.hora, defaults, 'tarefa');
  return { ...d, id: t.id, titulo: t.titulo, descricao: t.detalhes ?? '', prazo: t.prazo, lista_id: t.lista_id, parent_id: t.parent_id, recorrencia: t.recorrencia };
}

/** Guests other than the organiser (the ones a write would notify). */
export function guestsToNotify(convidados: Convidado[]): Convidado[] {
  return convidados.filter((c) => !c.organizador);
}
