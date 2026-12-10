/**
 * The same rows as the list, drawn as a board: the kit's read-only `WorkBoard` (a card opens the case and nothing else: advancing a
 * sale has mandatory steps, so it goes through the case's own buttons). One column per stage in the funnel order, the server's order
 * inside each (nearest deadline on top). Receives the rows already filtered by the list, so the switch never asks the server for anything.
 *
 * The board is the seed's (`WorkBoard`, over `KanbanBoard`); the open NOC-REMEDIATE[pipeline-board-organ] lives there.
 */
import { useNavigate } from "react-router-dom";
import { WorkBoard } from "@noctusai/lib/components";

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
    <div className={cx("grid gap-2 text-left", fim && "ws-ended")}>
      <div>
        <b className="block font-semibold leading-tight [overflow-wrap:anywhere]">{minhas && frase ? frase : item.imovel.titulo}</b>
        <div className="text-[14px] leading-normal text-muted-foreground [overflow-wrap:anywhere]">{minhas ? item.imovel.titulo : (completa?.comprador_nome ?? item.imovel.codigo ?? "")}</div>
      </div>
      {completa?.valor_proposto_centavos != null ? <div className="font-semibold tabular-nums">{reais(completa.valor_proposto_centavos)}</div> : null}
      <BarraSeis progresso={progressoDe(item)} concluida={codigo === "concluida"} />
      <div className="flex items-center justify-between gap-2">
        <span className="ws-person min-w-0" title={quem?.nome}>{quem ? <><Av id={quem.user_id} nome={quem.nome} /><span className="truncate">{minhas ? "Você" : quemCurto(quem.user_id, quem.nome)}</span></> : "—"}</span>
        <span className="whitespace-nowrap text-[15px]"><Prazo prazo={item.agora?.prazo} situacao={completa?.prazo_situacao} encerrado={fim} /></span>
      </div>
    </div>
  );
}

export function Quadro({ colunas, minhas, quemCurto }: { colunas: ColunaQuadro[]; minhas: boolean; quemCurto: (id: string | null | undefined, nome: string) => string }) {
  const navigate = useNavigate();
  return (
    <WorkBoard<ProcessoItem>
      testId="quadro-processos"
      countTestId={(id) => `quadro-contagem-${id}`}
      columns={colunas.map((c) => ({ id: c.codigo, label: STATUS[c.codigo]?.rotulo ?? c.codigo, color: STATUS[c.codigo]?.cor ?? "", count: c.contagem, cards: c.cards }))}
      getId={(p) => p.processo_id}
      getStage={(p) => codigoDoItem(p)}
      renderCard={(p) => <Cartao item={p} minhas={minhas} quemCurto={quemCurto} />}
      onOpen={(p) => navigate(`/processos/${p.processo_id}`)}
    />
  );
}
