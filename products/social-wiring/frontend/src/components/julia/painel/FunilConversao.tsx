import { useMemo, useState, type ReactNode } from "react";
import { AlertCircle, Loader2 } from "lucide-react";

import {
  DESFECHOS_PROPOSTA, DIMENSOES_FUNIL, ETAPAS_LEAD, ETAPAS_PROPOSTA, SEM_INFORMACAO, porcento, useAssistantFunil, useAssistantPropostas,
  type CelulaFunil, type DesfechoProposta, type DimensaoFunil, type LinhaFunil, type LinhaFunilPropostas,
} from "@/hooks/useAssistantValor";
import { mensagemErroServidor } from "@/lib/erroServidor";

const CARD = "rounded-lg border bg-card p-4";
type Ordem = { etapa: string; sentido: 1 | -1 };
type Etapa = { chave: string; rotulo: string };

const celula = (l: LinhaFunil, etapa: string): CelulaFunil | undefined => l.etapas.find((c) => c.etapa === etapa);
const num = (n: number | null | undefined) => (n === null || n === undefined ? "—" : String(n));

/** Sorts by the step rate of one stage (rows without that rate -- nobody reached the stage -- always go last). */
export function ordenar<T extends LinhaFunil>(linhas: T[], ordem: Ordem | null): T[] {
  if (!ordem) return linhas;
  return [...linhas].sort((a, b) => {
    const x = celula(a, ordem.etapa)?.taxa ?? null;
    const y = celula(b, ordem.etapa)?.taxa ?? null;
    if (x === null && y === null) return 0;
    if (x === null) return 1;
    if (y === null) return -1;
    return (x - y) * ordem.sentido;
  });
}

function Tabela<T extends LinhaFunil>({ id, etapas, total, linhas, rotuloDimensao, mostrarLinhas, aoEscolher, extra }: {
  id: string; etapas: readonly Etapa[]; total: T; linhas: T[]; rotuloDimensao: string; mostrarLinhas: boolean;
  aoEscolher?: (l: T | null) => void; extra?: (l: T) => ReactNode;
}) {
  const [ordem, setOrdem] = useState<Ordem | null>(null);
  const ordenadas = useMemo(() => ordenar(linhas, ordem), [linhas, ordem]);
  const alternar = (etapa: string) =>
    setOrdem((o) => (o?.etapa === etapa ? (o.sentido === -1 ? { etapa, sentido: 1 } : null) : { etapa, sentido: -1 }));
  const linha = (l: T, total_: boolean) => (
    <tr key={total_ ? "__total" : l.chave ?? SEM_INFORMACAO} className={`border-b last:border-0 ${total_ ? "font-semibold" : ""}`}
      data-testid={total_ ? `${id}-total` : `${id}-linha`}>
      <td className="py-1 pr-3">
        {aoEscolher ? (
          <button type="button" className="text-left hover:underline" onClick={() => aoEscolher(total_ ? null : l)}>{l.rotulo}</button>
        ) : l.rotulo}
      </td>
      {etapas.map((e, i) => {
        const c = celula(l, e.chave);
        return (
          <td key={e.chave} className="px-2 py-1 text-right tabular-nums">
            {num(c?.n)}
            {i < etapas.length - 1 && <span className="ml-1 text-xs text-muted-foreground">({porcento(c?.taxa ?? null)})</span>}
          </td>
        );
      })}
      {extra && <td className="px-2 py-1 text-right text-xs text-muted-foreground">{extra(l)}</td>}
    </tr>
  );
  return (
    <div className={`${CARD} overflow-x-auto`}>
      <table className="w-full text-sm" data-testid={`${id}-tabela`}>
        <thead>
          <tr className="border-b text-left text-xs text-muted-foreground">
            <th className="py-1 pr-3 font-medium">{rotuloDimensao}</th>
            {etapas.map((e, i) => (
              <th key={e.chave} className="px-2 py-1 text-right font-medium"
                aria-sort={ordem?.etapa === e.chave ? (ordem.sentido === -1 ? "descending" : "ascending") : "none"}>
                {i < etapas.length - 1 ? (
                  <button type="button" onClick={() => alternar(e.chave)} className="hover:underline" data-testid={`ordenar-${id}-${e.chave}`}>
                    {e.rotulo}{ordem?.etapa === e.chave ? (ordem.sentido === -1 ? " ↓" : " ↑") : ""}
                  </button>
                ) : e.rotulo}
              </th>
            ))}
            {extra && <th className="px-2 py-1 text-right font-medium">Desfechos</th>}
          </tr>
        </thead>
        <tbody>
          {linha(total, true)}
          {mostrarLinhas && ordenadas.map((l) => linha(l, false))}
        </tbody>
      </table>
    </div>
  );
}

function desfechos(l: LinhaFunilPropostas) {
  return DESFECHOS_PROPOSTA.map((d) => `${d.rotulo}: ${num(l.desfechos[d.chave])}`).join(" · ");
}

function ListaPropostas({ dias, dimensao, linha, aoFechar }: {
  dias: number; dimensao: DimensaoFunil; linha: LinhaFunil | null; aoFechar: () => void;
}) {
  const [desfecho, setDesfecho] = useState<DesfechoProposta | null>(null);
  const chave = linha === null ? null : linha.chave ?? SEM_INFORMACAO;
  const q = useAssistantPropostas(dias, { dimensao: linha === null ? "nenhuma" : dimensao, chave, desfecho });
  const data = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString("pt-BR") : "—");
  return (
    <div className={CARD} data-testid="propostas-lista">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">Propostas{linha ? ` · ${linha.rotulo}` : ""}{q.data ? ` (${q.data.total})` : ""}</p>
        <div className="flex items-center gap-2">
          <select aria-label="Desfecho" value={desfecho ?? ""} className="h-8 rounded-md border bg-background px-2 text-sm"
            onChange={(e) => setDesfecho((e.target.value || null) as DesfechoProposta | null)}>
            <option value="">Todos os desfechos</option>
            {DESFECHOS_PROPOSTA.map((d) => <option key={d.chave} value={d.chave}>{d.rotulo}</option>)}
          </select>
          <button type="button" className="text-xs text-muted-foreground hover:underline" onClick={aoFechar}>Fechar</button>
        </div>
      </div>
      {q.showSkeleton && <div className="h-20 animate-pulse rounded bg-muted" data-testid="propostas-skeleton" />}
      {q.isError && !q.data && (
        <p role="alert" className="text-sm text-destructive" data-testid="propostas-erro">
          {mensagemErroServidor(q.error, "Não foi possível carregar as propostas.")}
        </p>
      )}
      {q.data && q.data.itens.length === 0 && <p className="text-sm text-muted-foreground" data-testid="propostas-vazio">Nenhuma proposta.</p>}
      {q.data && q.data.itens.length > 0 && (
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs text-muted-foreground">
              <th className="py-1 pr-2 font-medium">Imóvel</th><th className="px-2 py-1 font-medium">Criada</th>
              <th className="px-2 py-1 font-medium">Desfecho</th><th className="px-2 py-1 font-medium">Corretores</th>
              <th className="px-2 py-1 font-medium">Responsável</th>
            </tr>
          </thead>
          <tbody>
            {q.data.itens.map((p) => (
              <tr key={p.proposta_id} className="border-b last:border-0" data-testid="propostas-item">
                <td className="py-1 pr-2">{p.imovel_codigo ?? "—"}</td>
                <td className="px-2 py-1">{data(p.criada_em)}</td>
                <td className="px-2 py-1">{DESFECHOS_PROPOSTA.find((d) => d.chave === p.desfecho)?.rotulo ?? p.desfecho}</td>
                <td className="px-2 py-1">{p.corretores.map((c) => c.nome ?? "—").join(", ") || "—"}</td>
                <td className="px-2 py-1">{p.responsavel?.nome ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

/** Painel › "Funil de conversão". Two units, never mixed: the LEAD part (lead → qualificado → visita → proposta; furthest-stage rule, so a
 * step rate is "of those who reached this stage, how many reached the next" and never passes 100%) and the PROPOSTA part (each proposta is
 * its own entity: criada → aceita → negócio fechado). A split row at a stage is the owner of THAT stage. */
export function FunilConversao({ dias }: { dias: number }) {
  const [dimensao, setDimensao] = useState<DimensaoFunil>("origem");
  const [lista, setLista] = useState<{ linha: LinhaFunil | null } | null>(null);
  const q = useAssistantFunil(dias, dimensao);
  const proibido = (q.error as { status?: number } | null)?.status === 403;
  const f = q.data;
  const rotuloDimensao = DIMENSOES_FUNIL.find((d) => d.chave === dimensao)?.rotulo ?? "";
  const nLeads = f?.leads.total.etapas[0]?.n ?? 0;
  const nPropostas = f?.propostas.total.etapas[0]?.n ?? 0;
  const dividir = dimensao !== "nenhuma";

  return (
    <section aria-labelledby="painel-funil" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="painel-funil" className="text-lg font-semibold">Funil de conversão</h2>
          <p className="text-xs text-muted-foreground">
            Leads que entraram no período e até onde chegaram (em qualquer data). Entre parênteses: de quem chegou à etapa, quantos passaram para a próxima.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {q.isRefreshing && (
            <span className="flex items-center gap-1 text-xs text-muted-foreground" data-testid="funil-refreshing">
              <Loader2 className="h-3 w-3 animate-spin" /> Atualizando…
            </span>
          )}
          <select aria-label="Dividir por" value={dimensao} onChange={(e) => { setDimensao(e.target.value as DimensaoFunil); setLista(null); }}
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
      {f && nLeads === 0 && (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground" data-testid="funil-vazio">
          Nenhum lead entrou neste período.
        </p>
      )}
      {f && nLeads > 0 && (
        <>
          <h3 className="text-sm font-medium" data-testid="funil-unidade-lead">Etapas do lead <span className="text-xs text-muted-foreground">(unidade: lead)</span></h3>
          <Tabela id="funil-leads" etapas={ETAPAS_LEAD} total={f.leads.total} linhas={f.leads.linhas} rotuloDimensao={dividir ? rotuloDimensao : ""}
            mostrarLinhas={dividir} />
          <p className="rounded-md border border-dashed px-3 py-2 text-xs text-muted-foreground" data-testid="funil-fronteira">
            A partir daqui a unidade é a proposta: {f.propostas.leads_com_proposta} leads com proposta geraram {nPropostas} propostas.
          </p>
          <h3 className="text-sm font-medium" data-testid="funil-unidade-proposta">Propostas <span className="text-xs text-muted-foreground">(unidade: proposta)</span></h3>
          {f.propostas.fechamento_fonte === "indisponivel" && (
            <p className="text-xs text-muted-foreground" data-testid="funil-fechamento-indisponivel">
              Negócio fechado (contrato assinado e sinal pago) ainda não está disponível neste painel; aparece como “—”.
            </p>
          )}
          {nPropostas > 0 && (
            <Tabela id="funil-propostas" etapas={ETAPAS_PROPOSTA} total={f.propostas.total} linhas={f.propostas.linhas}
              rotuloDimensao={dividir ? rotuloDimensao : ""} mostrarLinhas={dividir}
              aoEscolher={(l) => setLista({ linha: l })} extra={desfechos} />
          )}
          {lista && <ListaPropostas dias={dias} dimensao={dimensao} linha={lista.linha} aoFechar={() => setLista(null)} />}
        </>
      )}
    </section>
  );
}
