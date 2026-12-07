/**
 * The header that stays on every tab of a case: a way back to the list, the property with one muted line (buyer, value) and the status
 * pill, then the bar of the six stages. The one main step lives on the tab that talks about it (the Resumo card, the answers under
 * the negotiation, the open stage); every OTHER step the server allows is in "Mais ações" next to the pill, so nothing is out of reach.
 * The buttons come from the server's `passos_possiveis`; this component only decides where they sit.
 */
import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { MoreHorizontal } from "lucide-react";

import type { Catalogo, Passo } from "../../types";
import { PassoBotao } from "../Passos";
import { STATUS, StatusPill, gradienteDaEtapa } from "../../status";
import { cx } from "../ui";
import type { Caso } from "./modelo";

export interface PassoCtx {
  id: string;
  catalogo?: Catalogo;
  onFeito: (mensagem: string) => void;
}
export const propsDoPasso = (caso: Caso, ctx: PassoCtx) => ({
  processoId: ctx.id, catalogo: ctx.catalogo, composicaoInicial: caso.composicaoInicial, valorTabela: caso.valorTabela, onFeito: ctx.onFeito,
  // What accepting says in words: this property, at the value of the last round on the table, and whether other proposals fall.
  contexto: { imovel: caso.titulo, valor: caso.rodadas.length ? caso.rodadas.reduce((a, b) => (b.n > a.n ? b : a)).valor : null, outras: caso.concorrentes },
});

/** The quiet menu. Its rows stay mounted while it is closed, so a row's drawer survives the menu closing. */
function MaisAcoes({ passos, caso, ctx }: { passos: Passo[]; caso: Caso; ctx: PassoCtx }) {
  const [aberto, setAberto] = useState(false);
  const raiz = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAberto(false); };
    document.addEventListener("mousedown", fora);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fora); document.removeEventListener("keydown", esc); };
  }, [aberto]);
  if (!passos.length) return null;
  return (
    <div ref={raiz} className="relative">
      <button type="button" aria-expanded={aberto} aria-haspopup="true" aria-controls="mais-acoes" onClick={() => setAberto((x) => !x)}
        className="inline-flex min-h-[46px] items-center gap-2 rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
        <MoreHorizontal className="h-4 w-4" aria-hidden="true" />Mais ações
      </button>
      <div id="mais-acoes" hidden={!aberto} onClick={() => setAberto(false)}
        className="pv-sombra absolute right-0 z-30 mt-2 w-72 max-w-[calc(100vw-2rem)] space-y-0.5 rounded-xl border border-border bg-popover p-1.5 text-popover-foreground">
        {passos.map((p, i) => (
          <div key={p.comando + (p.trilha ?? "")} className={cx(p.tipo === "perigo" && i > 0 && passos[i - 1]?.tipo !== "perigo" && "mt-1 border-t border-border pt-1")}>
            <PassoBotao passo={p} prefixo={`m-${p.comando}`} item {...propsDoPasso(caso, ctx)} />
          </div>
        ))}
      </div>
    </div>
  );
}

const PALAVRA = { concluida: "feita", em_andamento: "agora", nao_iniciada: "depois" } as const;

/** The six stages as a bar: done = full, now = half and bold, next = empty; each stage in its step of the red-to-green ramp. Each links to its Etapas view. */
function Trilha({ caso }: { caso: Caso }) {
  const padrao = ["documentos", "contrato", "sinal", caso.pagamento === "À vista" ? "escritura" : "financiamento", "registro", "encerramento"];
  const etapas = caso.etapas.length ? caso.etapas : padrao.map((t) => ({ trilha: t, rotulo: STATUS[t]!.rotulo, estado: "nao_iniciada" as const }));
  const concluida = caso.statusCodigo === "concluida";
  return (
    <nav aria-label="Etapas do processo" className="pv-barra">
      {etapas.map((e, k) => {
        const largura = concluida || e.estado === "concluida" ? 100 : e.estado === "em_andamento" ? 50 : 0;
        const comLink = caso.etapas.length > 0;
        const conteudo = (
          <>
            <i />
            <span>{STATUS[e.trilha]?.rotulo ?? e.rotulo}</span>
            <span className="sr-only"> ({PALAVRA[e.estado]})</span>
          </>
        );
        return (
          <div key={e.trilha} className={e.estado === "em_andamento" ? "agora" : undefined} style={{ "--c": gradienteDaEtapa(k, concluida), "--w": `${largura}%` } as CSSProperties}>
            {comLink
              ? <Link to={`/processos/${caso.id}/etapas?etapa=${e.trilha}`} aria-current={e.estado === "em_andamento" ? "step" : undefined} className="block text-inherit no-underline focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">{conteudo}</Link>
              : conteudo}
          </div>
        );
      })}
    </nav>
  );
}

/** What just happened: a dark note at the bottom, gone after a few seconds. */
function Aviso({ texto, aoSumir }: { texto: string; aoSumir: () => void }) {
  useEffect(() => { const t = setTimeout(aoSumir, 6000); return () => clearTimeout(t); }, [texto, aoSumir]);
  return (
    <p role="status" data-testid="aviso" className="proc-fade fixed bottom-6 left-1/2 z-20 w-max max-w-[calc(100vw-2rem)] -translate-x-1/2 rounded-xl bg-[#14233f] px-5 py-[13px] font-semibold text-white shadow-[0_8px_30px_rgb(0_0_0/0.3)]">{texto}</p>
  );
}

export function Cabecalho({ caso, principal, menu, ctx, aviso, aoSumirAviso }: {
  caso: Caso;
  principal: Passo | null;
  menu: Passo[];
  ctx: PassoCtx;
  aviso: string | null;
  aoSumirAviso: () => void;
}) {
  const volta = (() => { try { return window.sessionStorage.getItem("processos.aba") || "para-fazer"; } catch { return "para-fazer"; } })();
  const sub = [caso.comprador, caso.valor != null ? new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(caso.valor / 100) : null].filter(Boolean).join(", ");
  return (
    <header data-testid="cabecalho">
      <Link to={`/processos/${volta}`} className="mb-1.5 inline-block py-2 font-semibold text-[hsl(var(--pv-link))] no-underline focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">← Voltar para a lista</Link>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <h1 className="text-[26px] font-bold leading-[1.1] [overflow-wrap:anywhere] [text-wrap:balance] sm:text-[30px]">{caso.titulo}</h1>
          <p className="mt-1.5 text-base text-muted-foreground [overflow-wrap:anywhere]">{sub}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <span key={caso.statusCodigo} className={cx(caso.statusCodigo === "concluida" ? "proc-celebra rounded-full" : "proc-pop")}><StatusPill codigo={caso.statusCodigo} rotulo={caso.situacao} /></span>
          <MaisAcoes passos={principal ? [principal, ...menu] : menu} caso={caso} ctx={ctx} />
        </div>
      </div>
      {aviso ? <Aviso texto={aviso} aoSumir={aoSumirAviso} /> : null}
      <Trilha caso={caso} />
    </header>
  );
}
