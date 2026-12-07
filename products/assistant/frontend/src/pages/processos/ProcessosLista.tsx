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
import { processoKeys, useEu, useLista } from "@/processos/hooks";
import type { ListaParams } from "@/processos/types";
import { LIMITE_SERVIDOR } from "@/processos/components/ListaCasos";
import { Painel } from "@/processos/components/Painel";
import { AliquotaDoMes } from "@/processos/components/FinanceiroCard";
import { ListaCasos } from "@/processos/components/ListaCasos";
import { Estados, ListSkeleton, Meta, PAGE, cx, useAoAbrir } from "@/processos/components/ui";

function FinanceiroGeral() {
  const q = useLista({ filtro: "abertos", q: "", limite: 100 });
  return (
    <div className="space-y-8">
      <Estados q={q} skeletonRows={2} vazio={null}>
        {(d) => {
          const f = d.meta.financeiro;
          const dados: [string, string][] = f ? [
            ["Comissão dos negócios em andamento", brl(f.comissao_total_centavos)],
            ["Imposto da nota fiscal", brl(f.imposto_nf_centavos)],
            ["Líquido previsto", brl(f.liquido_centavos)],
          ] : [];
          return (
            <section aria-labelledby="fin-geral-h" className="space-y-4">
              <h2 id="fin-geral-h" className="sr-only">Negócios em andamento</h2>
              {f ? (
                <>
                  <dl className="grid grid-cols-1 gap-3.5 sm:grid-cols-3">
                    {dados.map(([k, v]) => (
                      <div key={k} className="pv-sombra rounded-2xl border border-border p-5"><dd className="whitespace-nowrap text-[clamp(22px,2.6vw,30px)] font-bold leading-tight tabular-nums">{v}</dd><dt className="text-base text-muted-foreground">{k}</dt></div>
                    ))}
                  </dl>
                  <Meta>Soma de {f.processos_com_financeiro} {f.processos_com_financeiro === 1 ? "negócio com valores lançados" : "negócios com valores lançados"}. Os valores de cada negócio ficam na aba Financeiro dele.</Meta>
                </>
              ) : <Meta>Ainda não há valores lançados.</Meta>}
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
