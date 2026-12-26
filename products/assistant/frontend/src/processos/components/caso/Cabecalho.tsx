/**
 * The header that stays on every tab of a case: a way back to the list, the property with one muted line (buyer, value) and the status
 * pill, then the bar of the six stages. The one main step lives on the tab that talks about it (the Resumo card, the answers under
 * the negotiation, the open stage); every OTHER step the server allows is in "Mais ações" next to the pill, so nothing is out of reach.
 * The buttons come from the server's `passos_possiveis`; this component only decides where they sit.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { MoreHorizontal } from "lucide-react";
import { BackLink, DetailTitle, StageBar, WORK_SECONDARY_TRIGGER } from "@noctusai/lib/components";

import type { Catalogo, Passo } from "../../types";
import { PassoBotao } from "../Passos";
import { STATUS, StatusPill, gradienteDaEtapa } from "../../status";
import { cx } from "../ui";
import { ArquivarCaso } from "./ArquivarCaso";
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

/** Closes an open menu on a click outside `raiz` or on Escape (the case header's "Mais ações" and each row of the Planilha). */
export function useFecharFora(aberto: boolean, fechar: () => void, raiz: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) fechar(); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") fechar(); };
    document.addEventListener("mousedown", fora);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fora); document.removeEventListener("keydown", esc); };
  }, [aberto, fechar, raiz]);
}

/** The rows of a quiet menu of steps: every step the server allows (the dangerous ones after a line) and the owner's archiving. */
export function ItensDeAcoes({ passos, caso, ctx, voltarPara }: { passos: Passo[]; caso: Caso; ctx: PassoCtx; voltarPara: string }) {
  const arquivar = caso.staff && (caso.arquivado ? caso.podeDesarquivar : caso.podeArquivar);
  return (
    <>
      {passos.map((p, i) => (
        <div key={p.comando + (p.trilha ?? "")} className={cx(p.tipo === "perigo" && i > 0 && passos[i - 1]?.tipo !== "perigo" && "mt-1 border-t border-border pt-1")}>
          <PassoBotao passo={p} prefixo={`m-${p.comando}`} item {...propsDoPasso(caso, ctx)} />
        </div>
      ))}
      {arquivar ? (
        <div className={cx(passos.length > 0 && "mt-1 border-t border-border pt-1")}>
          <ArquivarCaso processoId={ctx.id} desarquivar={!!caso.arquivado} voltarPara={voltarPara} />
        </div>
      ) : null}
    </>
  );
}

/** The quiet menu. Its rows stay mounted while it is closed, so a row's drawer survives the menu closing. */
function MaisAcoes({ passos, caso, ctx, voltarPara }: { passos: Passo[]; caso: Caso; ctx: PassoCtx; voltarPara: string }) {
  const [aberto, setAberto] = useState(false);
  const raiz = useRef<HTMLDivElement>(null);
  const fechar = useCallback(() => setAberto(false), []);
  useFecharFora(aberto, fechar, raiz);
  // The owner's archiving is not a step of the sale: the server says whether it may (`pode`), also on an ended case.
  const arquivar = caso.staff && (caso.arquivado ? caso.podeDesarquivar : caso.podeArquivar);
  if (!passos.length && !arquivar) return null;
  return (
    <div ref={raiz} className="relative">
      <button type="button" aria-expanded={aberto} aria-haspopup="true" aria-controls="mais-acoes" onClick={() => setAberto((x) => !x)}
        className={WORK_SECONDARY_TRIGGER}>
        <MoreHorizontal className="h-4 w-4" aria-hidden="true" />Mais ações
      </button>
      <div id="mais-acoes" hidden={!aberto} onClick={() => setAberto(false)}
        className="ws-shadow absolute right-0 z-30 mt-2 w-72 max-w-[calc(100vw-2rem)] space-y-0.5 rounded-xl border border-border bg-popover p-1.5 text-popover-foreground">
        <ItensDeAcoes passos={passos} caso={caso} ctx={ctx} voltarPara={voltarPara} />
      </div>
    </div>
  );
}

const PALAVRA = { concluida: "feita", em_andamento: "agora", nao_iniciada: "depois" } as const;

/** The six stages as the kit's stage bar: done = full, now = half and bold, next = empty; each stage in its step of the red-to-green ramp. Each links to its Etapas view. */
function Trilha({ caso }: { caso: Caso }) {
  const padrao = ["documentos", "contrato", "sinal", caso.pagamento === "À vista" ? "escritura" : "financiamento", "registro", "encerramento"];
  const etapas = caso.etapas.length ? caso.etapas : padrao.map((t) => ({ trilha: t, rotulo: STATUS[t]!.rotulo, estado: "nao_iniciada" as const }));
  const concluida = caso.statusCodigo === "concluida";
  return (
    <StageBar label="Etapas do processo" stages={etapas.map((e, k) => ({
      key: e.trilha,
      label: STATUS[e.trilha]?.rotulo ?? e.rotulo,
      color: gradienteDaEtapa(k, concluida),
      fill: concluida || e.estado === "concluida" ? 100 : e.estado === "em_andamento" ? 50 : 0,
      current: e.estado === "em_andamento",
      srWord: PALAVRA[e.estado],
      to: caso.etapas.length > 0 ? `/processos/${caso.id}/etapas?etapa=${e.trilha}` : undefined,
    }))} />
  );
}

/** What just happened: a dark note at the bottom, gone after a few seconds. */
function Aviso({ texto, aoSumir }: { texto: string; aoSumir: () => void }) {
  useEffect(() => { const t = setTimeout(aoSumir, 6000); return () => clearTimeout(t); }, [texto, aoSumir]);
  return (
    <p role="status" data-testid="aviso" className="ws-fade fixed bottom-6 left-1/2 z-20 w-max max-w-[calc(100vw-2rem)] -translate-x-1/2 rounded-xl bg-[#14233f] px-5 py-[13px] font-semibold text-white shadow-[0_8px_30px_rgb(0_0_0/0.3)]">{texto}</p>
  );
}

/**
 * The property's ad (owner 2026-12-12): while a sale holds the property, it must be off the ads; when the deal falls it goes back. The server
 * says what is owed (`anuncio`) and offers its "Feito" step; this note only puts both together where the team sees them first.
 */
function AvisoDoAnuncio({ caso, passos, ctx }: { caso: Caso; passos: Passo[]; ctx: PassoCtx }) {
  const feito = caso.anuncio ? passos.find((p) => p.comando === caso.anuncio!.comando) : undefined;
  if (!caso.anuncio || !feito) return null;
  return (
    <div role="note" data-testid="aviso-anuncio" className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-amber-950">
      <p className="font-semibold">{caso.anuncio.texto}</p>
      <PassoBotao passo={{ ...feito, rotulo: "Feito" }} prefixo={`anuncio-${feito.comando}`} {...propsDoPasso(caso, ctx)} />
    </div>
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
      <BackLink to={`/processos/${volta}`}>← Voltar para a lista</BackLink>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <DetailTitle title={caso.titulo} subtitle={sub} />
        <div className="flex flex-wrap items-center gap-3">
          <span key={caso.statusCodigo} className={cx(caso.statusCodigo === "concluida" ? "ws-celebrate rounded-full" : "ws-pop")}><StatusPill codigo={caso.statusCodigo} rotulo={caso.situacao} /></span>
          <MaisAcoes passos={principal ? [principal, ...menu] : menu} caso={caso} ctx={ctx} voltarPara={`/processos/${volta}`} />
        </div>
      </div>
      <AvisoDoAnuncio caso={caso} passos={principal ? [principal, ...menu] : menu} ctx={ctx} />
      {aviso ? <Aviso texto={aviso} aoSumir={aoSumirAviso} /> : null}
      <Trilha caso={caso} />
    </header>
  );
}
