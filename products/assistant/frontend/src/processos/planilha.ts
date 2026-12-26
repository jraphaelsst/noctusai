/**
 * The rules of the Planilha of processes (owner 2026-12-26): one process per row, ordered by how far it went -- the MOST ADVANCED stage
 * first, down to the earliest -- so a manager reads the whole office from the deals about to close to the proposals just in. Every ended
 * process (concluded or lost) comes after every running one. The other tabs keep the server's funnel order; ONLY the Planilha re-sorts.
 */
import { TZ } from "./format";
import { ENCERRADOS, codigoDoItem } from "./status";
import type { ProcessoItem } from "./types";
import { progressoDe } from "./components/MiniProgresso";

/**
 * How far a stage is (higher = more advanced). A sale runs documentos -> contrato -> sinal -> (financiamento | escritura) -> registro ->
 * encerramento: a financed sale has "Financiamento", a cash sale "Escritura", never both, so they share one level. Before the acceptance:
 * em negociação > em avaliação / devolvida > nova > expirada (an expired proposal waits to be renewed). Ended: concluída above the losses.
 */
const RANK: Record<string, number> = {
  expirada: 0, nova: 1, em_avaliacao: 2, devolvida: 2, em_negociacao: 3,
  documentos: 10, contrato: 11, sinal: 12, financiamento: 13, escritura: 13, registro: 14, encerramento: 15,
  concluida: 20, recusada: 5, desistida: 5, preterida: 5, cancelada: 5,
};

export const rankDaEtapa = (codigo: string): number => RANK[codigo] ?? 1;

/** Running first; inside, the most advanced stage, then the most stages done; a tie keeps the server's order (nearest deadline first). */
export function ordenarPorAvanco(itens: readonly ProcessoItem[]): ProcessoItem[] {
  const chave = itens.map((p, i) => {
    const codigo = codigoDoItem(p);
    return { p, i, fim: ENCERRADOS.has(codigo) ? 1 : 0, rank: rankDaEtapa(codigo), feitas: progressoDe(p)?.feitas ?? 0 };
  });
  chave.sort((a, b) => a.fim - b.fim || b.rank - a.rank || b.feitas - a.feitas || a.i - b.i);
  return chave.map((c) => c.p);
}

const diaNoFuso = (d: Date): string => new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);

/** Whole calendar days (in the org's time zone) from an instant to now; null when there is no instant. */
export function diasDesde(instante: string | null | undefined, agora: Date = new Date()): number | null {
  if (!instante) return null;
  const d = new Date(instante);
  if (Number.isNaN(d.getTime())) return null;
  const dia = (s: string) => Date.parse(`${s}T12:00:00Z`);
  return Math.max(0, Math.round((dia(diaNoFuso(agora)) - dia(diaNoFuso(d))) / 86_400_000));
}

/** "hoje" / "há 1 dia" / "há N dias". */
export const haDias = (n: number | null): string => (n == null ? "—" : n === 0 ? "hoje" : n === 1 ? "há 1 dia" : `há ${n} dias`);
