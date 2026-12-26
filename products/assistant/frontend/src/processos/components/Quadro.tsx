/**
 * The same rows as the list, drawn as a board: the kit's `WorkBoard`. A card opens the case; staff (dono, admin) can also move it to another
 * stage (drag, or "Mover para…"), which moves ONLY the card: tasks and notices keep as they are. A corretor sees the board and cannot move. One column per stage in the funnel order, the server's order
 * inside each (nearest deadline on top). Receives the rows already filtered by the list, so the switch never asks the server for anything.
 *
 * The board is the seed's (`WorkBoard`, over `KanbanBoard`); the open NOC-REMEDIATE[pipeline-board-organ] lives there.
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { MotivoMoveDialog, MoveToMenu, WorkAlert, WorkBoard } from "@noctusai/lib/components";

import { mensagemDoErro } from "../errors";
import { useEu, useMoverEtapa, usePapel } from "../hooks";
import { ENCERRADOS, ETAPAS_VENDA, STATUS, codigoDoItem } from "../status";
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

const POSICAO = new Map<string, number>(ETAPAS_VENDA.map((e, i) => [e, i]));

/** The answer of the policy for one move: refused (with the sentence shown on screen), or allowed, with a reason asked when going back. */
export type Veredito = { allowed: false; why?: string } | { allowed: true; needsReason?: boolean };

/**
 * THE POLICY of the sales board: only a running sale moves, and only between the stages of a running sale (closing and cancelling have their
 * own buttons in the case: they ask for the invoice and the reason); going back asks for a reason. The server repeats every rule and has the
 * last word (a cash sale has no "Financiamento", a corretor cannot move at all).
 */
export function politicaDoQuadro(from: string, to: string): Veredito {
  const a = POSICAO.get(from), b = POSICAO.get(to);
  if (a === undefined) return { allowed: false };
  if (b === undefined) return { allowed: false, why: "Para concluir ou cancelar a venda use o botão próprio dentro da venda." };
  if (a === b) return { allowed: false };
  return { allowed: true, needsReason: b < a };
}

interface Pendente { card: ProcessoItem; para: string }

/**
 * The move of ONE card, shared by the board and the Planilha: ask -> the policy -> a reason when going back -> the write. `destinos` lists
 * where a card may go among `etapas` (nothing for a corretor: only dono/admin move). `dialogo` is the reason dialog (render it once);
 * `recusa` is the sentence of a refused move (the policy's or the server's).
 */
export function useMoverCartao() {
  const papel = usePapel();
  const mover = useMoverEtapa();
  const [pendente, setPendente] = useState<Pendente | null>(null);
  const [recusa, setRecusa] = useState<string | null>(null);
  const equipe = papel === "dono" || papel === "admin";
  const rotulo = (c: string) => STATUS[c]?.rotulo ?? c;

  const salvar = async (p: ProcessoItem, para: string, motivo?: string): Promise<boolean> => {
    try {
      await mover.mutateAsync({ id: p.processo_id, versao: p.visao === "completa" ? p.versao : undefined, etapa: para, motivo });
      setRecusa(null);
      return true;
    } catch (e) {
      setRecusa(mensagemDoErro(e));
      return false;
    }
  };
  /** Every entry point (a drop, the "Mover para…" menu, a row of the Planilha) goes through here: refused on screen, asked for a reason, or saved at once. */
  const pedir = (p: ProcessoItem, para: string) => {
    const v = politicaDoQuadro(codigoDoItem(p), para);
    // This tsconfig has strictNullChecks off, so `!v.allowed` does not narrow the union: read each branch through its own member.
    if (!v.allowed) { setRecusa((v as Extract<Veredito, { allowed: false }>).why ?? "Não foi possível mover o cartão."); return; }
    setRecusa(null);
    if ((v as Extract<Veredito, { allowed: true }>).needsReason) setPendente({ card: p, para });
    else void salvar(p, para);
  };
  const destinos = (p: ProcessoItem, etapas: readonly string[]) => (equipe ? etapas.filter((e) => politicaDoQuadro(codigoDoItem(p), e).allowed) : []);
  const dialogo = pendente ? (
    <MotivoMoveDialog
      open required requiredMessage="Escreva o motivo para continuar."
      title={`Voltar para ${rotulo(pendente.para)}`}
      description="Escreva por que o cartão está voltando. Fica registrado no histórico."
      placeholder="Motivo"
      confirmLabel="Mover" busy={mover.isPending}
      onCancel={() => setPendente(null)}
      onConfirm={async (motivo) => { if (await salvar(pendente.card, pendente.para, motivo)) setPendente(null); }}
    />
  ) : null;
  return { equipe, pedir, destinos, recusa, dialogo, rotulo };
}

export function Quadro({ colunas, minhas, quemCurto }: { colunas: ColunaQuadro[]; minhas: boolean; quemCurto: (id: string | null | undefined, nome: string) => string }) {
  const navigate = useNavigate();
  const { equipe, pedir, destinos: destinosEntre, recusa, dialogo, rotulo } = useMoverCartao();
  const etapas = colunas.map((c) => c.codigo);
  const destinos = (p: ProcessoItem) => destinosEntre(p, etapas);

  return (
    <>
      {recusa ? <WorkAlert className="mb-3" id="board-move-refusal">{recusa}</WorkAlert> : null}
      <WorkBoard<ProcessoItem>
        testId="quadro-processos"
        countTestId={(id) => `quadro-contagem-${id}`}
        columns={colunas.map((c) => ({ id: c.codigo, label: rotulo(c.codigo), color: STATUS[c.codigo]?.cor ?? "", count: c.contagem, cards: c.cards }))}
        getId={(p) => p.processo_id}
        getStage={(p) => codigoDoItem(p)}
        renderCard={(p) => <Cartao item={p} minhas={minhas} quemCurto={quemCurto} />}
        onOpen={(p) => navigate(`/processos/${p.processo_id}`)}
        onMove={equipe ? (p, _de, para) => pedir(p, para) : undefined}
        isCardDraggable={(p) => destinos(p).length > 0}
        cardFooter={(p) => <MoveToMenu cardLabel={p.imovel.titulo} options={destinos(p).map((e) => ({ id: e, label: rotulo(e) }))} onPick={(para) => pedir(p, para)} />}
      />
      {dialogo}
    </>
  );
}
