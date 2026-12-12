/**
 * Display of a "when" marco (migration vencimento_marcos) — the label is the
 * server's (`termos_opcoes.marcos_prazo[].rotulo`), never re-typed here; this
 * only adds the dias corridos. `null` when the marco is a date or unset (the
 * caller shows the date as before).
 */
import type { MarcoPrazo, MarcoPrazoOpcao } from "@/types/negociacaoEstruturada";

export function exibirMarco(
  marco: MarcoPrazo | null | undefined,
  dias: number | null | undefined,
  opcoes: MarcoPrazoOpcao[] | undefined,
): string | null {
  if (!marco || marco === "data") return null;
  const rotulo = opcoes?.find((o) => o.chave === marco)?.rotulo ?? marco;
  if (!dias) return rotulo;
  return `${rotulo} + ${dias} ${dias === 1 ? "dia corrido" : "dias corridos"}`;
}
