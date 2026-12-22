/**
 * Mônica's calendar: pure functions. The server's events become grid items in the CLINIC's zone (never the browser's),
 * and each write's effect is drawn on the cached range as soon as the server accepts it.
 */
import { clientsAddDays as addDays, zonedIso, zonedParts } from "@noctusai/lib";
import type { GridItem } from "@noctusai/lib/calendar";

import type { Alcance, EventoDaAgenda, Repeticao } from "./portalAdmin";

export const parseHora = (hora: string): number => Number(hora.slice(0, 2)) * 60 + Number(hora.slice(3, 5));
export const horaDe = (min: number): string => `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`;

const ETIQUETA: Record<EventoDaAgenda["kind"], string> = { sessao: "Sessão", previsto: "Sessão prevista", livre: "Horário livre" };
export const etiquetaDe = (e: EventoDaAgenda): string => {
  const base = e.kind === "sessao" && e.status_label ? e.status_label : ETIQUETA[e.kind];
  return e.open_request_id ? `${base} · pediu para remarcar` : base;
};

const TOKENS: Record<string, string> = { muted: "muted-foreground" };
/** A status colour token as CSS (unknown or missing -> neutral). */
export const corDoToken = (token: string | null | undefined): string => {
  const known = ["primary", "success", "warning", "destructive", "info", "muted"].includes(token ?? "") ? (token as string) : "muted";
  return `hsl(var(--${TOKENS[known] ?? known}))`;
};

/** A free hour's line: the success hue darkened to keep 3:1 against the surface, in light and dark. */
export const COR_LIVRE = "color-mix(in srgb, hsl(var(--success)) 55%, hsl(var(--foreground)))";

/** `null` for an event whose instant cannot be read. */
export function itemDaAgenda(e: EventoDaAgenda, tz: string, corDoStatus: (status: string | null) => string): GridItem | null {
  const p = zonedParts(e.starts_at, tz);
  if (!p) return null;
  const start = parseHora(p.time);
  return {
    key: e.key,
    kind: "evento",
    id: e.key,
    titulo: e.kind === "livre" ? "Livre" : e.client_name || "Paciente",
    day: p.date,
    allDay: false,
    start,
    end: Math.min(24 * 60, start + Math.max(15, e.duration_min)),
    spanDays: 1,
    cor: e.kind === "sessao" ? corDoStatus(e.status) : e.kind === "previsto" ? corDoToken("primary") : COR_LIVRE,
    concluida: false,
    hasGuests: false,
    estilo: e.kind === "sessao" ? "marcado" : e.kind,
    etiqueta: etiquetaDe(e),
    travado: true,
  };
}

const ordem = (a: EventoDaAgenda, b: EventoDaAgenda) => Date.parse(a.starts_at) - Date.parse(b.starts_at);
const diaDe = (e: EventoDaAgenda, tz: string) => zonedParts(e.starts_at, tz)?.date ?? "";

/** Is this event touched by a change to `slotId` counted from `date`? */
function alcanca(e: EventoDaAgenda, slotId: string, scope: Alcance, date: string, tz: string): boolean {
  if (e.slot_id !== slotId || e.kind !== "livre") return false;
  const dia = diaDe(e, tz);
  return scope === "todas" || (scope === "esta" ? dia === date : dia >= date);
}

export interface NovoHorario {
  recurrence: Repeticao;
  date: string;
  start_time: string;
  duration_min: number;
  ends_on?: string | null;
}

/** The new hour on every day of `[from, to]` it falls on. */
export function comHorario(
  old: EventoDaAgenda[] | undefined,
  [from, to]: [string, string],
  h: NovoHorario,
  base: Pick<EventoDaAgenda, "kind"> & Partial<EventoDaAgenda>,
  tz: string,
): EventoDaAgenda[] | undefined {
  if (!Array.isArray(old)) return old;
  const novos: EventoDaAgenda[] = [];
  const passo = h.recurrence === "semanal" ? 7 : Infinity;
  for (let d = h.date; d <= to && (!h.ends_on || d <= h.ends_on); d = addDays(d, passo)) {
    const starts_at = zonedIso(d, h.start_time, tz);
    if (d >= from && starts_at) {
      novos.push({
        client_id: null, client_name: null, session_id: null, schedule_id: null, slot_id: null, status: null, status_label: null,
        open_request_id: null, ...base, key: `${base.kind}:${base.slot_id ?? base.schedule_id ?? base.session_id ?? "novo"}:${d}`,
        starts_at, duration_min: h.duration_min, recurring: h.recurrence === "semanal",
      });
    }
    if (passo === Infinity) break;
  }
  const chaves = new Set(novos.map((e) => e.key));
  return [...old.filter((e) => !chaves.has(e.key)), ...novos].sort(ordem);
}

export function semHorario(old: EventoDaAgenda[] | undefined, slotId: string, scope: Alcance, date: string, tz: string) {
  return Array.isArray(old) ? old.filter((e) => !alcanca(e, slotId, scope, date, tz)) : old;
}

export function comHorarioMudado(
  old: EventoDaAgenda[] | undefined,
  slotId: string,
  m: { start_time: string; duration_min: number; date: string; scope: Alcance },
  recorrente: boolean,
  tz: string,
) {
  if (!Array.isArray(old)) return old;
  return old
    .map((e) => {
      if (!alcanca(e, slotId, recorrente ? m.scope : "todas", m.date, tz)) return e;
      const dia = recorrente ? diaDe(e, tz) : m.date;
      return { ...e, starts_at: zonedIso(dia, m.start_time, tz) ?? e.starts_at, duration_min: m.duration_min };
    })
    .sort(ordem);
}

/** A patient put into a free hour: that date only, or that date and every following week. */
export function comPaciente(
  old: EventoDaAgenda[] | undefined,
  slotId: string,
  f: { client_id: string; client_name: string; mode: Repeticao; date: string },
  r: { schedule_id: string | null; session_id: string | null },
  tz: string,
) {
  if (!Array.isArray(old)) return old;
  return old.map((e): EventoDaAgenda => {
    if (!alcanca(e, slotId, f.mode === "unica" ? "esta" : "esta_e_seguintes", f.date, tz)) return e;
    const cheia = !!r.session_id && diaDe(e, tz) === f.date;
    return {
      ...e, kind: cheia ? "sessao" : "previsto", client_id: f.client_id, client_name: f.client_name, slot_id: null,
      session_id: cheia ? r.session_id : null, schedule_id: r.schedule_id, recurring: f.mode === "semanal",
    };
  });
}
