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
/** The quick answers of a date question: Hoje (only when today is allowed), Amanhã, the day after by its weekday name. "Outro dia" is the field itself. */
export function datasRapidas(minimo: "hoje" | "amanha"): DataRapida[] {
  return [
    ...(minimo === "hoje" ? [{ rotulo: "Hoje", valor: maisDias(0) }] : []),
    { rotulo: "Amanhã", valor: maisDias(1) },
    { rotulo: cap(diaDaSemana(maisDias(2))), valor: maisDias(2) },
  ];
}

/** The lowest day a question accepts. */
export const minimoDe = (minimo: "hoje" | "amanha"): string => maisDias(minimo === "hoje" ? 0 : 1);

/** "+5511900000000" -> "(11) 90000-0000"; anything else as it came. */
export function fTelefone(e164: string | null | undefined): string | null {
  if (!e164) return null;
  const d = e164.replace(/\D/g, "").replace(/^55(?=\d{10,11}$)/, "");
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return e164;
}
