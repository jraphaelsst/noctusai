/**
 * `/processos` -- the module. ONE sidebar link opens it; the tabs are real URLs (`/processos/para-fazer`, `/propostas`, `/vendas`,
 * `/encerrados`, `/financeiro`). A compact header (title + "Nova proposta"), then the tab. The staff opens on "Para fazer".
 * The tabs a person may see come from the role in `GET /eu` (UX only: the server enforces the same). A corretor sees what the
 * server shows him: his running cases and the closed ones.
 */
import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQueries, useQueryClient } from "@tanstack/react-query";
import { SectionTabsPage, type SectionTab } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { reais } from "@/processos/format";
import { getProcessosApi } from "@/processos/api";
import { processoKeys, useEu, useLista } from "@/processos/hooks";
import { StatusPill, codigoDoItem } from "@/processos/status";
import type { Financeiro, ListaParams, ProcessoItem, ProcessoItemCompleto } from "@/processos/types";
import { LIMITE_SERVIDOR } from "@/processos/components/ListaCasos";
import { Painel } from "@/processos/components/Painel";
import { AliquotaDoMes } from "@/processos/components/FinanceiroCard";
import { ListaCasos } from "@/processos/components/ListaCasos";
import { Estados, ListSkeleton, Meta, PAGE, cx, useAoAbrir } from "@/processos/components/ui";

/** The commission of a sale once it was launched (`versao_financeiro > 0`); null = not launched yet (or not read yet). */
export const comissaoLancada = (f: Financeiro | undefined): number | null => (f && f.versao_financeiro > 0 ? f.comissao_total_centavos : null);

/** Owner's "Financeiro": the commission in three totals (all, concluded sales, open sales) and one row per sale with its own commission at
 *  the right ("A lançar" until launched). Everything is read from the server: the open and the ended lists, and each sale's own Financeiro
 *  (the list carries no per-sale commission, and no total for the ended ones: one read per sale, cached). Never a percentage of our own. */
function FinanceiroGeral() {
  const abertas = useLista({ filtro: "abertos", q: "", limite: 100 });
  const encerradas = useLista({ filtro: "encerrados", q: "", limite: 100 });
  const completas = (d: { data: ProcessoItem[] } | undefined) => (d?.data ?? []).filter((c): c is ProcessoItemCompleto => c.visao === "completa");
  const emAberto = completas(abertas.data).filter((c) => c.fase === "em_andamento");
  const concluidas = completas(encerradas.data).filter((c) => codigoDoItem(c) === "concluida");
  const vendas = [...emAberto, ...concluidas];
  const leituras = useQueries({
    queries: vendas.map((c) => ({ queryKey: processoKeys.financeiro(c.processo_id), queryFn: () => getProcessosApi().financeiro(c.processo_id), staleTime: 30_000 })),
  });
  const lendo = leituras.some((l) => l.isPending);
  const valor = (k: number) => comissaoLancada(leituras[k]?.data);
  const soma = (de: number, ate: number) => leituras.slice(de, ate).reduce((t, l) => t + (comissaoLancada(l.data) ?? 0), 0);
  const kp: [string, string][] = [
    [lendo ? "…" : reais(soma(0, vendas.length)), "em comissões"],
    [lendo ? "…" : reais(soma(emAberto.length, vendas.length)), "de vendas concluídas"],
    [lendo ? "…" : reais(soma(0, emAberto.length)), "de vendas abertas"],
  ];
  return (
    <div className="space-y-8">
      <Estados q={abertas} skeletonRows={2} vazio={null}>
        {() => (
          <section aria-labelledby="fin-geral-h" className="space-y-4">
            <h2 id="fin-geral-h" className="sr-only">Comissões</h2>
            <dl className="grid grid-cols-1 gap-3.5 sm:grid-cols-3" data-testid="fin-totais">
              {kp.map(([v, k]) => (
                <div key={k} className="pv-sombra rounded-2xl border border-border p-5"><dd className="whitespace-nowrap text-[clamp(22px,2.6vw,30px)] font-bold leading-tight tabular-nums">{v}</dd><dt className="text-base text-muted-foreground">{k}</dt></div>
              ))}
            </dl>
            <Meta>Só o que já foi lançado em cada venda entra na conta.</Meta>
            {vendas.length ? (
              <ul className="pv-sombra divide-y divide-border rounded-2xl border border-border" data-testid="fin-vendas">
                {vendas.map((c, k) => (
                  <li key={c.processo_id} className="flex items-center gap-3 p-4">
                    <Link to={`/processos/${c.processo_id}/financeiro`} className="min-w-0 flex-1 hover:underline"><b className="block font-semibold">{c.imovel.titulo}</b><span className="whitespace-nowrap text-sm text-muted-foreground tabular-nums">{reais(c.valor_proposto_centavos ?? 0)}</span></Link>
                    <div className="flex flex-none items-center gap-3">
                      <StatusPill codigo={codigoDoItem(c)} rotulo={c.status?.rotulo} />
                      <b className={cx("min-w-20 text-right tabular-nums", valor(k) == null && "font-normal text-muted-foreground")}>{valor(k) != null ? reais(valor(k)!) : lendo ? "…" : "A lançar"}</b>
                    </div>
                  </li>
                ))}
              </ul>
            ) : null}
          </section>
        )}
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
