/** What a saved line does to a cached page of the table, with no read in between: it takes its new values in place, leaves a page whose period or filters it no longer matches, and a new one goes in by its date. */
import { TAMANHO_PAGINA } from "./api";
import type { LinhaLead, PaginaTabela, ParamsTabela } from "./types";

/** `null` = cannot be known here (a typed search is the server's): the settle refetch decides. */
export function pertence(p: ParamsTabela, periodo: { de: string; ate: string }, l: LinhaLead): boolean | null {
  if (l.data_entrada < periodo.de || l.data_entrada > periodo.ate) return false;
  if (p.canal && l.origem?.id !== p.canal) return false;
  if (p.atendente && l.atendente?.id !== p.atendente) return false;
  if (p.corretor && l.corretor?.id !== p.corretor) return false;
  if (p.transacao && l.transacao !== p.transacao) return false;
  if (p.temperatura && l.temperatura !== p.temperatura) return false;
  return p.imovel.trim() || p.q.trim() ? null : true;
}

export function aplicarNaPagina(old: PaginaTabela | undefined, p: ParamsTabela | undefined, l: LinhaLead): PaginaTabela | undefined {
  if (!old || !p || !Array.isArray(old.data)) return old;
  const cabe = pertence(p, old.periodo, l);
  if (old.data.some((x) => x.id === l.id)) {
    if (cabe === false) return { ...old, data: old.data.filter((x) => x.id !== l.id), total: Math.max(0, old.total - 1) };
    return { ...old, data: old.data.map((x) => (x.id === l.id ? { ...x, ...l } : x)) };
  }
  if (cabe !== true) return old;
  if (old.page !== 1) return { ...old, total: old.total + 1 };
  // newest first: before the first line that arrived on the same day or earlier
  const i = old.data.findIndex((x) => x.data_entrada <= l.data_entrada);
  const data = i < 0 ? [...old.data, l] : [...old.data.slice(0, i), l, ...old.data.slice(i)];
  return { ...old, data: data.slice(0, Math.max(old.page_size || TAMANHO_PAGINA, 1)), total: old.total + 1 };
}
