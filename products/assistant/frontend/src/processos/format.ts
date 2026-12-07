/** pt-BR display helpers for the processos screens. A missing value is "—", never 0 (canon § 8). Org time zone: America/Sao_Paulo. */
import { formatCents } from "@noctusai/lib/organ-kit";
import { isoToBr } from "@noctusai/lib/inputs";

export const TZ = "America/Sao_Paulo";

/** Whole reais, no cents ("R$ 43.500"): the commission figures of the owner's overview. */
export const reais = (cents: number): string => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(cents / 100).replace(/\s/g, " ");
export const brl = (cents: number | null | undefined): string => formatCents(cents);

/** `YYYY-MM-DD` (or an instant) -> `dd/mm/aaaa`. */
export function fData(v: string | null | undefined): string {
  if (!v) return "—";
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return isoToBr(v);
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? "—" : new Intl.DateTimeFormat("pt-BR", { timeZone: TZ, day: "2-digit", month: "2-digit", year: "numeric" }).format(d);
}

/** Instant -> `dd/mm HH:mm` (several contract versions can exist on one day: always date AND time, D33). */
export function fDataHora(v: string | null | undefined): string {
  if (!v) return "—";
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return "—";
  const parts = new Intl.DateTimeFormat("pt-BR", { timeZone: TZ, day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(d);
  const p = (t: string) => parts.find((x) => x.type === t)?.value ?? "";
  return `${p("day")}/${p("month")} ${p("hour")}:${p("minute")}`;
}

export const plural = (n: number, um: string, varios: string): string => `${n} ${n === 1 ? um : varios}`;

export const hojeIso = (now: Date = new Date()): string =>
  new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);

export function fTamanho(bytes: number | null | undefined): string {
  if (bytes == null) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
}

export const vn = (n: number): string => `v${n}`;

export const PRAZO_LABEL: Record<string, string> = {
  sem_prazo: "sem prazo",
  no_prazo: "no prazo",
  vence_hoje: "vence hoje",
  atrasado: "atrasado",
};

export function fPrazo(prazo: string | null | undefined, situacao?: string): string {
  if (!prazo) return "sem prazo";
  return `${situacao === "atrasado" ? "atrasado desde" : situacao === "vence_hoje" ? "vence hoje," : "até"} ${fData(prazo)}`.replace(", ", " ");
}

/** The financing bank in words: the catalogue's label, or what was typed when the bank is "outro". `null` when the proposal is not financed or names none. */
export function nomeDoBanco(banco: string | null | undefined, texto: string | null | undefined, bancos: { valor: string; rotulo: string }[] | undefined): string | null {
  if (!banco) return null;
  if (banco === "outro") return texto?.trim() || "Outro banco";
  return bancos?.find((b) => b.valor === banco)?.rotulo ?? banco;
}
