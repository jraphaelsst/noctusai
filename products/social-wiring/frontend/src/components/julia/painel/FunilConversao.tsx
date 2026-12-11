import { useMemo, useState } from "react";
import { AlertCircle, Loader2 } from "lucide-react";

import {
  DIMENSOES_FUNIL, ETAPAS_FUNIL, TAXAS_FUNIL, porcento, useAssistantFunil, type DimensaoFunil, type LinhaFunil, type TaxaFunil,
} from "@/hooks/useAssistantValor";
import { mensagemErroServidor } from "@/lib/erroServidor";

const CARD = "rounded-lg border bg-card p-4";
type Ordem = { por: TaxaFunil; sentido: 1 | -1 };

/** Sorts by a conversion rate (rows without that rate -- zero denominator -- always go last). */
export function ordenar(linhas: LinhaFunil[], ordem: Ordem | null): LinhaFunil[] {
  if (!ordem) return linhas;
  return [...linhas].sort((a, b) => {
    const x = a.taxas[ordem.por];
    const y = b.taxas[ordem.por];
    if (x === null && y === null) return 0;
    if (x === null) return 1;
    if (y === null) return -1;
    return (x - y) * ordem.sentido;
  });
}

/** Painel › "Funil de conversão": the leads of the period at each stage and the conversion rates, cut by a dimension. */
export function FunilConversao({ dias }: { dias: number }) {
  const [dimensao, setDimensao] = useState<DimensaoFunil>("origem");
  const [ordem, setOrdem] = useState<Ordem | null>(null);
  const q = useAssistantFunil(dias, dimensao);
  const proibido = (q.error as { status?: number } | null)?.status === 403;
  const linhas = useMemo(() => ordenar(q.data?.linhas ?? [], ordem), [q.data, ordem]);
  const alternar = (por: TaxaFunil) =>
    setOrdem((o) => (o?.por === por ? (o.sentido === -1 ? { por, sentido: 1 } : null) : { por, sentido: -1 }));
  const total = q.data?.total;

  return (
    <section aria-labelledby="painel-funil" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="painel-funil" className="text-lg font-semibold">Funil de conversão</h2>
          <p className="text-xs text-muted-foreground">Leads que entraram no período e até onde chegaram (em qualquer data).</p>
        </div>
        <div className="flex items-center gap-3">
          {q.isRefreshing && (
            <span className="flex items-center gap-1 text-xs text-muted-foreground" data-testid="funil-refreshing">
              <Loader2 className="h-3 w-3 animate-spin" /> Atualizando…
            </span>
          )}
          <select aria-label="Dividir por" value={dimensao} onChange={(e) => { setDimensao(e.target.value as DimensaoFunil); setOrdem(null); }}
            className="h-9 rounded-md border bg-background px-2 text-sm">
            {DIMENSOES_FUNIL.map((d) => <option key={d.chave} value={d.chave}>{d.rotulo}</option>)}
          </select>
        </div>
      </div>
      {q.showSkeleton && <div className="h-40 animate-pulse rounded-lg bg-muted" data-testid="funil-skeleton" />}
      {q.isError && !q.data && (proibido ? (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground" data-testid="funil-proibido">
          O funil é visível apenas para administradores da organização.
        </p>
      ) : (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-destructive/40 p-4 text-sm text-destructive" data-testid="funil-erro">
          <AlertCircle className="h-4 w-4" /> {mensagemErroServidor(q.error, "Não foi possível carregar o funil de conversão.")}
        </div>
      ))}
      {total && total.leads === 0 && (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground" data-testid="funil-vazio">
          Nenhum lead entrou neste período.
        </p>
      )}
      {total && total.leads > 0 && (
        <>
          <div className={CARD} data-testid="funil-total">
            <ol className="grid gap-3 sm:grid-cols-4 lg:grid-cols-7">
              {ETAPAS_FUNIL.map((e) => (
                <li key={e.chave} data-testid={`funil-etapa-${e.chave}`}>
                  <p className="text-xs text-muted-foreground">{e.rotulo}</p>
                  <p className="text-xl font-bold">{total[e.chave]}</p>
                </li>
              ))}
            </ol>
            <p className="mt-2 text-sm" data-testid="funil-lead-fechamento">
              Lead → fechamento: <strong>{porcento(total.taxas.lead_fechamento)}</strong>
              <span className="text-xs text-muted-foreground"> · {total.propostas_total} propostas criadas, {total.propostas_recusadas} leads com proposta recusada</span>
            </p>
          </div>
          {dimensao !== "nenhuma" && (
            <div className={`${CARD} overflow-x-auto`}>
              <table className="w-full text-sm" data-testid="funil-tabela">
                <thead>
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="py-1 pr-3 font-medium">{DIMENSOES_FUNIL.find((d) => d.chave === dimensao)?.rotulo}</th>
                    {ETAPAS_FUNIL.map((e) => <th key={e.chave} className="px-2 py-1 text-right font-medium">{e.rotulo}</th>)}
                    {TAXAS_FUNIL.map((t) => (
                      <th key={t.chave} className="px-2 py-1 text-right font-medium"
                        aria-sort={ordem?.por === t.chave ? (ordem.sentido === -1 ? "descending" : "ascending") : "none"}>
                        <button type="button" onClick={() => alternar(t.chave)} className="hover:underline" data-testid={`ordenar-${t.chave}`}>
                          {t.rotulo}{ordem?.por === t.chave ? (ordem.sentido === -1 ? " ↓" : " ↑") : ""}
                        </button>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {linhas.map((l) => (
                    <tr key={l.chave ?? "sem"} className="border-b last:border-0" data-testid="funil-linha">
                      <td className="py-1 pr-3">{l.rotulo}</td>
                      {ETAPAS_FUNIL.map((e) => <td key={e.chave} className="px-2 py-1 text-right tabular-nums">{l[e.chave]}</td>)}
                      {TAXAS_FUNIL.map((t) => <td key={t.chave} className="px-2 py-1 text-right tabular-nums">{porcento(l.taxas[t.chave])}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
