/**
 * The same rows as the list, drawn as a board (the seed `KanbanBoard` organ, read-only: `draggable={false}`). One column per stage in
 * the funnel order, the server's order inside each (nearest deadline on top); the column has a thick edge in the stage hue and its
 * header is the stage name and a count. A card opens the case and nothing else: advancing a sale has mandatory steps, so it goes
 * through the case's own buttons (no drag and drop, on purpose). Receives the rows already filtered by the list, so the switch never
 * asks the server for anything.
 *
 * NOC-REMEDIATE[pipeline-board-organ]: a read-only board over the process list rows (no drag, no stage moves; advancing is the case's own
 * mandatory steps), not a funnel card board; the seed FunnelBoard has no read-only list-backed mode yet — 2026-12-07.
 */
import { useNavigate } from "react-router-dom";
import { KanbanBoard } from "@noctusai/lib/components";

import { useEu } from "../hooks";
import { ENCERRADOS, STATUS, codigoDoItem } from "../status";
import type { ProcessoItem } from "../types";
import { progressoDe } from "./MiniProgresso";
import { Av, BarraSeis, Prazo } from "./pv";
import { cx } from "./ui";

export interface ColunaQuadro { codigo: string; cards: ProcessoItem[]; contagem: string }

const reais = (c: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(c / 100).replace(/\s/g, " ");

function Cartao({ item, minhas, quemCurto }: { item: ProcessoItem; minhas: boolean; quemCurto: (id: string | null | undefined, nome: string) => string }) {
  const completa = item.visao === "completa" ? item : null;
  const frase = item.agora?.frase ?? "";
  const codigo = codigoDoItem(item);
  const fim = ENCERRADOS.has(codigo);
  const eu = useEu();
  const quem = minhas && eu.data ? { user_id: eu.data.user_id, nome: eu.data.nome } : item.agora?.com_quem;
  return (
    <div className={cx("grid gap-2 text-left", fim && "pv-fim")}>
      <div>
        <b className="block font-semibold leading-tight [overflow-wrap:anywhere]">{minhas && frase ? frase : item.imovel.titulo}</b>
        <div className="text-[14px] leading-normal text-muted-foreground [overflow-wrap:anywhere]">{minhas ? item.imovel.titulo : (completa?.comprador_nome ?? item.imovel.codigo)}</div>
      </div>
      {completa?.valor_proposto_centavos != null ? <div className="font-semibold tabular-nums">{reais(completa.valor_proposto_centavos)}</div> : null}
      <BarraSeis progresso={progressoDe(item)} concluida={codigo === "concluida"} />
      <div className="flex items-center justify-between gap-2">
        <span className="pv-pw min-w-0" title={quem?.nome}>{quem ? <><Av id={quem.user_id} nome={quem.nome} /><span className="truncate">{minhas ? "Você" : quemCurto(quem.user_id, quem.nome)}</span></> : "—"}</span>
        <span className="whitespace-nowrap text-[15px]"><Prazo prazo={item.agora?.prazo} situacao={completa?.prazo_situacao} encerrado={fim} /></span>
      </div>
    </div>
  );
}

export function Quadro({ colunas, minhas, quemCurto }: { colunas: ColunaQuadro[]; minhas: boolean; quemCurto: (id: string | null | undefined, nome: string) => string }) {
  const navigate = useNavigate();
  const porCodigo = new Map(colunas.map((c) => [c.codigo, c]));
  return (
    <div data-testid="quadro-processos" tabIndex={0} role="region" aria-label="Kanban por etapa" className="overflow-x-auto pb-3.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
      <KanbanBoard<ProcessoItem, string>
        columns={colunas.map((c) => ({ stage: { id: c.codigo, label: STATUS[c.codigo]?.rotulo ?? c.codigo }, cards: c.cards }))}
        getCardId={(p) => p.processo_id}
        getCardStage={(p) => codigoDoItem(p)}
        renderCard={(p) => <Cartao item={p} minhas={minhas} quemCurto={quemCurto} />}
        onMove={() => { /* read-only board: advancing goes through the case's buttons */ }}
        draggable={false}
        onCardActivate={(p) => navigate(`/processos/${p.processo_id}`)}
        renderColumnHeader={(stage) => (
          <>
            <div aria-hidden="true" className="-mx-3 -mt-3 mb-1 h-[13px] rounded-t-[14px] border-t-[5px]" style={{ borderTopColor: STATUS[stage.id]?.cor }} />
            <h3 className="mx-0.5 mb-2.5 flex justify-between text-base font-semibold"><span>{STATUS[stage.id]?.rotulo ?? stage.label}</span><span className="text-muted-foreground" data-testid={`quadro-contagem-${stage.id}`}>{porCodigo.get(stage.id)?.contagem}</span></h3>
          </>
        )}
        columnEmptyState={() => <p className="px-1 py-3.5 text-[15px] text-muted-foreground">Nenhum</p>}
        className="flex min-w-0 max-w-full items-start gap-3"
        columnClassName="w-64 shrink-0 rounded-[14px] bg-muted p-3"
        cardClassName="mb-[9px] rounded-xl border border-border bg-background p-[13px] pv-sombra transition-transform duration-150 hover:-translate-y-0.5 motion-reduce:transition-none"
      />
    </div>
  );
}
