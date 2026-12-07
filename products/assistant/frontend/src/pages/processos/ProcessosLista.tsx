/**
 * `/processos` -- the module. ONE sidebar link opens it; the tabs are real URLs (`/processos/para-fazer`, `/propostas`, `/vendas`,
 * `/encerrados`, `/financeiro`). A compact header (title + "Nova proposta"), then the tab. The staff opens on "Para fazer".
 * The tabs a person may see come from the role in `GET /eu` (UX only: the server enforces the same). A corretor sees what the
 * server shows him: his running cases and the closed ones.
 */
import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { SectionTabsPage, type SectionTab } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { brl } from "@/processos/format";
import { getProcessosApi } from "@/processos/api";
import { processoKeys, useEu, useLista, useMetricas } from "@/processos/hooks";
import { StatusPill, codigoDoItem } from "@/processos/status";
import type { ListaParams, ProcessoItemCompleto } from "@/processos/types";
import { LIMITE_SERVIDOR } from "@/processos/components/ListaCasos";
import { Painel } from "@/processos/components/Painel";
import { AliquotaDoMes } from "@/processos/components/FinanceiroCard";
import { ListaCasos } from "@/processos/components/ListaCasos";
import { Estados, ListSkeleton, Meta, PAGE, cx, useAoAbrir } from "@/processos/components/ui";

/** Owner's "Financeiro": three totals (commission of the open deals, sold, open) and one row per open sale, then the month's rate. All
 *  from the server: `meta.financeiro` (open deals only), `/metricas` (sold / open values) and the list. A per-sale commission is only
 *  in each case's own Financeiro tab, so a row shows the value of the sale and its stage. */
function FinanceiroGeral() {
  const q = useLista({ filtro: "abertos", q: "", limite: 100 });
  const m = useMetricas("90d");
  const vendidas = m.data?.resumo.valor_vendido_centavos.valor ?? null;
  const abertas = m.data?.resumo.valor_em_vendas_centavos.valor ?? null;
  return (
    <div className="space-y-8">
      <Estados q={q} skeletonRows={2} vazio={null}>
        {(d) => {
          const f = d.meta.financeiro;
          const kp: [string, string][] = [
            [f ? brl(f.comissao_total_centavos) : "—", "em comissões (negócios em andamento)"],
            [vendidas != null ? brl(vendidas) : "—", "de vendas concluídas"],
            [abertas != null ? brl(abertas) : "—", "de vendas abertas"],
          ];
          const vendas = d.data.filter((c): c is ProcessoItemCompleto => c.visao === "completa" && c.valor_proposto_centavos != null);
          return (
            <section aria-labelledby="fin-geral-h" className="space-y-4">
              <h2 id="fin-geral-h" className="sr-only">Negócios em andamento</h2>
              <dl className="grid grid-cols-1 gap-3.5 sm:grid-cols-3" data-testid="fin-totais">
                {kp.map(([v, k]) => (
                  <div key={k} className="pv-sombra rounded-2xl border border-border p-5"><dd className="whitespace-nowrap text-[clamp(22px,2.6vw,30px)] font-bold leading-tight tabular-nums">{v}</dd><dt className="text-base text-muted-foreground">{k}</dt></div>
                ))}
              </dl>
              {f ? <Meta>Comissão somada de {f.processos_com_financeiro} {f.processos_com_financeiro === 1 ? "negócio com valores lançados" : "negócios com valores lançados"}; imposto da nota {brl(f.imposto_nf_centavos)}, líquido previsto {brl(f.liquido_centavos)}. Os valores de cada negócio ficam na aba Financeiro dele.</Meta> : <Meta>Ainda não há valores lançados nos negócios em andamento.</Meta>}
              {vendas.length ? (
                <ul className="pv-sombra divide-y divide-border rounded-2xl border border-border" data-testid="fin-vendas">
                  {vendas.map((c) => (
                    <li key={c.processo_id} className="flex flex-wrap items-center justify-between gap-3 p-4">
                      <Link to={`/processos/${c.processo_id}`} className="min-w-0 hover:underline"><b className="block truncate font-semibold">{c.imovel.titulo}</b><span className="text-sm text-muted-foreground tabular-nums">{brl(c.valor_proposto_centavos!)}</span></Link>
                      <StatusPill codigo={codigoDoItem(c)} rotulo={c.status?.rotulo} />
                    </li>
                  ))}
                </ul>
              ) : null}
            </section>
          );
        }}
      </Estados>
      <section aria-labelledby="aliq-h" className="max-w-xl"><AliquotaDoMes /></section>
    </div>
  );
}

/** What each tab reads, so hovering or focusing a tab can warm it before the click (the tab then opens from the cache). */
const LEITURA: Record<string, ListaParams> = {
  "para-fazer": { filtro: "comigo", q: "", limite: 30 },
  todos: { filtro: "todos", q: "", limite: 30 },
  propostas: { filtro: "abertos", q: "", limite: LIMITE_SERVIDOR },
  vendas: { filtro: "abertos", q: "", limite: LIMITE_SERVIDOR },
  "em-andamento": { filtro: "abertos", q: "", limite: 30 },
  encerrados: { filtro: "encerrados", q: "", limite: 30 },
};

export default function ProcessosLista() {
  const qc = useQueryClient();
  const aquecer = (alvo: EventTarget | null) => {
    const chave = (alvo as HTMLElement | null)?.closest?.("[data-testid^='section-tab-']")?.getAttribute("data-testid")?.replace("section-tab-", "");
    if (!chave) return;
    if (chave === "painel") { void qc.prefetchQuery({ queryKey: processoKeys.metricas("90d"), queryFn: () => getProcessosApi().metricas("90d"), staleTime: 60_000 }); return; }
    const p = LEITURA[chave];
    if (p) void qc.prefetchQuery({ queryKey: processoKeys.list(p), queryFn: () => getProcessosApi().lista(p), staleTime: 15_000 });
  };
  useAoAbrir("Processos");
  // The case page's "Voltar para a lista" returns to the tab the person came from (the tab is the last path segment).
  const { pathname } = useLocation();
  useEffect(() => {
    const aba = pathname.replace(/\/+$/, "").split("/")[2];
    if (!aba) return;
    try { window.sessionStorage.setItem("processos.aba", aba); } catch { /* storage may be blocked; the link falls back to the first tab */ }
  }, [pathname]);
  useBreadcrumbTrail([{ label: "Processos" }]);
  const eu = useEu();
  const papel = eu.data?.papel;
  const staff = !!papel && papel !== "corretor";
  // The count on "Para fazer" is the same read the tab itself uses (one cache entry), so it costs nothing extra.
  const minhas = useLista({ filtro: "comigo", q: "", limite: 30 }, staff);
  const aFazer = minhas.data?.meta.contadores.comigo ?? 0;

  if (eu.showSkeleton) return <div className={PAGE}><ListSkeleton rows={4} /></div>;
  if (!eu.data) return <div className={PAGE}><Estados q={eu} vazio={null}>{() => null}</Estados></div>;

  const abas: SectionTab[] = [
    { key: "para-fazer", label: "Minhas tarefas", visible: staff, badge: aFazer > 0 ? <span className="-ml-1 rounded-full bg-primary px-2 text-sm font-normal text-primary-foreground">{aFazer}<span className="sr-only"> para fazer</span></span> : undefined,
      render: () => <ListaCasos filtro="comigo" minhas /> },
    { key: "todos", label: "Todos", visible: staff, render: () => <ListaCasos filtro="todos" aba="todos" /> },
    { key: "painel", label: "Painel", visible: staff, render: () => <Painel /> },
    { key: "propostas", label: "Propostas", visible: staff, render: () => <ListaCasos filtro="abertos" fase="proposta" aba="propostas" /> },
    { key: "vendas", label: "Vendas", visible: staff, render: () => <ListaCasos filtro="abertos" fase="em_andamento" aba="vendas" /> },
    { key: "em-andamento", label: "Em andamento", visible: !staff, render: () => <ListaCasos filtro="abertos" comPessoa={false} aba="outras" /> },
    { key: "encerrados", label: "Encerrados", render: () => <ListaCasos filtro="encerrados" comPessoa={staff} aba="encerrados" /> },
    { key: "financeiro", label: "Financeiro", visible: papel === "dono", render: () => <FinanceiroGeral /> },
  ];

  return (
    <div className={cx("pv", PAGE)} onPointerOver={(e) => aquecer(e.target)} onFocus={(e) => aquecer(e.target)}>
      <SectionTabsPage
        basePath="/processos"
        title="Processos"
        variant="underline"
        className="space-y-5 [&>[role=tabpanel]]:pt-1"
        header={
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-[26px] font-bold leading-[1.1] [text-wrap:balance] sm:text-[30px]">Processos de venda</h1>
            <Link to="/processos/novo" className="inline-flex min-h-[46px] items-center justify-center rounded-[11px] border border-primary bg-primary px-[18px] font-semibold text-primary-foreground transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55 max-sm:w-full">
              Nova proposta
            </Link>
          </div>
        }
        sections={abas}
      />
    </div>
  );
}
