/** Days of the org's calendar for the Leads questions ("Hoje", "Amanhã", the day after, any other day). */
import { hojeIso } from "../processos/format";

/** The date `n` days from today (YYYY-MM-DD). */
export function maisDias(n: number): string {
  const d = new Date(`${hojeIso()}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

const SEMANA = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"];
export const diaDaSemana = (iso: string): string => SEMANA[new Date(`${iso}T12:00:00Z`).getUTCDay()]!;
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export interface DataRapida { rotulo: string; valor: string }
/** How far back a date question goes: from today, from tomorrow, or a past day too (a late process back-filled; at most a year back). */
export type Minimo = "hoje" | "amanha" | "passado";

/** The quick answers of a date question: Hoje (only when today is allowed), Amanhã, the day after by its weekday name. "Outro dia" is the field itself. */
export function datasRapidas(minimo: Minimo): DataRapida[] {
  return [
    ...(minimo !== "amanha" ? [{ rotulo: "Hoje", valor: maisDias(0) }] : []),
    { rotulo: "Amanhã", valor: maisDias(1) },
    { rotulo: cap(diaDaSemana(maisDias(2))), valor: maisDias(2) },
  ];
}

/** The lowest day a question accepts. */
export const minimoDe = (minimo: Minimo): string => maisDias(minimo === "passado" ? -365 : minimo === "hoje" ? 0 : 1);

/** The sentence when a day is before `minimoDe(minimo)`. */
export const erroDoMinimo = (minimo: Minimo): string =>
  minimo === "passado" ? "O dia não pode ser de mais de um ano atrás." : minimo === "hoje" ? "O dia precisa ser hoje ou depois." : "O dia precisa ser amanhã ou depois.";

// ---- A moment that already happened (a visit, a lead's arrival), typed as a day + an hour of the org's calendar ---------------------

/** A day (YYYY-MM-DD) and an hour (HH:MM) of the org's calendar (America/Sao_Paulo). */
export interface Momento { dia: string; hora: string }

const TZ_SP = "America/Sao_Paulo";

/** Instant -> its day and hour in the org's calendar. */
export function momentoDe(instante: Date | string): Momento {
  const d = typeof instante === "string" ? new Date(instante) : instante;
  const p = new Intl.DateTimeFormat("en-CA", { timeZone: TZ_SP, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(d);
  const v = (t: string) => p.find((x) => x.type === t)?.value ?? "";
  return { dia: `${v("year")}-${v("month")}-${v("day")}`, hora: `${v("hour")}:${v("minute")}` };
}

/** The org calendar's offset from UTC at an instant, in minutes (Sao Paulo: -180 today; computed, never assumed). */
function offsetSP(t: number): number {
  const m = momentoDe(new Date(t));
  const [y, mo, d] = m.dia.split("-").map(Number);
  const [h, mi] = m.hora.split(":").map(Number);
  return Math.round((Date.UTC(y!, mo! - 1, d!, h!, mi!) - Math.floor(t / 60000) * 60000) / 60000);
}

/** A day + hour of the org's calendar -> the ISO instant WITH its offset ("2026-12-02T15:00:00-03:00"); null when incomplete or invalid. */
export function instanteDe({ dia, hora }: Momento): string | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dia) || !/^\d{2}:\d{2}$/.test(hora)) return null;
  const [y, mo, d] = dia.split("-").map(Number);
  const [h, mi] = hora.split(":").map(Number);
  if (h! > 23 || mi! > 59) return null;
  const parede = Date.UTC(y!, mo! - 1, d!, h!, mi!);
  const off = offsetSP(parede - offsetSP(parede) * 60000);
  const abs = Math.abs(off);
  return `${dia}T${hora}:00${off < 0 ? "-" : "+"}${String(Math.floor(abs / 60)).padStart(2, "0")}:${String(abs % 60).padStart(2, "0")}`;
}

/** Why a moment that already happened is refused on the screen, or null (the server applies the same rule; 2 minutes of clock skew count as now). */
export function erroDoMomento(m: Momento, agora: Date = new Date()): string | null {
  if (!m.dia) return "Escolha o dia.";
  if (!m.hora) return "Diga a hora.";
  const i = instanteDe(m);
  if (!i) return "Data ou hora inválida.";
  const t = new Date(i).getTime();
  if (t > agora.getTime() + 2 * 60000) return "Não pode ser no futuro. Confira o dia e a hora.";
  if (t < agora.getTime() - 365 * 86400000) return "Não pode ser de mais de um ano atrás.";
  return null;
}

/** "+5511900000000" -> "(11) 90000-0000"; anything else as it came. */
export function fTelefone(e164: string | null | undefined): string | null {
  if (!e164) return null;
  const d = e164.replace(/\D/g, "").replace(/^55(?=\d{10,11}$)/, "");
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return e164;
}
