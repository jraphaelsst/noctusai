/**
 * The money of a payment composition in plain rows (Sinal, Entrada, FGTS, Valor do financiamento / Saldo na escritura): the same
 * words on the "Conferir" step, on the sale page and in the "same conditions" summary of a counter-proposal. Pure: it reads the wire
 * composition, so a proposal that was just typed and one the server returned read identically. Old compositions carry no `usa_fgts`.
 */
import { brl, fData } from "./format";
import type { Catalogo, Composicao } from "./types";

export interface LinhaValor {
  rotulo: string;
  valor: string;
  /** When it is paid, in words (only when there is an amount). */
  quando?: string;
}

/** "FGTS: Sim" without an amount is "Sim, valor a definir"; an old composition (no key) with no amount is "Não". */
export const usaFgts = (c: Pick<Composicao, "fgts_centavos" | "usa_fgts">): boolean => !!c.usa_fgts || (c.fgts_centavos ?? 0) > 0;

function quandoDe(opcoes: { valor: string; rotulo: string; apos?: string }[] | undefined, chave: string, data?: string | null, dias?: number | null, apos?: string | null): string | undefined {
  if (chave === "data") return data ? fData(data) : undefined;
  if (chave === "dias_corridos") {
    const fase = opcoes?.find((o) => o.valor === apos)?.apos;
    return dias && fase ? `${dias} ${dias === 1 ? "dia corrido" : "dias corridos"} ${fase}` : undefined;
  }
  return opcoes?.find((o) => o.valor === chave)?.rotulo;
}

export function linhasDoPagamento(c: Composicao, catalogo?: Catalogo): LinhaValor[] {
  const financiado = c.saldo.via === "financiamento_bancario";
  const sinal = c.sinal.valor_centavos;
  const [primeira, ...outras] = c.entradas;
  const linhas: LinhaValor[] = [
    sinal > 0
      ? { rotulo: "Sinal", valor: brl(sinal), quando: quandoDe(catalogo?.sinal_vencimentos, c.sinal.vencimento, c.sinal.data) }
      : { rotulo: "Sinal", valor: "Sem sinal" },
    primeira
      ? { rotulo: "Entrada", valor: brl(primeira.valor_centavos), quando: quandoDe(catalogo?.marcos_da_entrada, primeira.marco, primeira.data, primeira.dias, primeira.apos) }
      : { rotulo: "Entrada", valor: "Sem entrada" },
  ];
  if (outras.length) {
    linhas.push({ rotulo: "Outras parcelas", valor: `${outras.length} · ${brl(outras.reduce((a, e) => a + e.valor_centavos, 0))}` });
  }
  linhas.push({ rotulo: "FGTS", valor: c.fgts_centavos > 0 ? brl(c.fgts_centavos) : usaFgts(c) ? "Sim, valor a definir" : "Não" });
  linhas.push({ rotulo: financiado ? "Valor do financiamento" : "Saldo na escritura", valor: brl(c.saldo.valor_centavos) });
  return linhas;
}
