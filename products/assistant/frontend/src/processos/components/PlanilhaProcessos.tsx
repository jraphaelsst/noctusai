/**
 * "Planilha" (owner 2026-12-26): every process of the office, ONE per row, as a one-line summary AND its control -- the manager reads and
 * handles all of them from here. Columns: Etapa · Imóvel · Comprador · Corretor · Valor · Próximo passo · Com quem · Prazo · Última atividade ·
 * Ações. The order is the Planilha's own (see `planilha.ts`): the most advanced stage first, down to the proposals just in, the ended ones last.
 *
 * Each row carries its actions: "Abrir" (the ficha) and "Ações", whose menu lists "Mover para …" (dono/admin, a running sale only; the
 * board's policy and reason dialog, `useMoverCartao`) and EVERY step the server allows on that process right now (`passos_possiveis` of its
 * ficha: advance, close, cancel, reopen, renew ...; the owner's archiving), the same buttons the ficha shows. The ficha is read only when a
 * row's menu is opened (warmed on hover), never one read per row. Every write goes through the module's command hooks, which write the
 * answer into every cached list: the row changes stage (and place) at once. The server enforces every rule; the screen only mirrors `GET /eu`.
 */
import { useCallback, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { MoreHorizontal } from "lucide-react";
import { WORK_SECONDARY_TRIGGER, WORK_TOOLBAR_FIELD, WorkAlert, firstName } from "@noctusai/lib/components";

import { Aviso } from "@/leads/components/Aviso";
import { getProcessosApi } from "../api";
import { mensagemDoErro } from "../errors";
import { fData, fDataHora, plural, reais } from "../format";
import { processoKeys, useCatalogo, useFicha, useLista } from "../hooks";
import { diasDesde, haDias, ordenarPorAvanco } from "../planilha";
import { ENCERRADOS, ETAPAS_VENDA, STATUS, StatusPill, codigoDoItem, infoDe } from "../status";
import type { FiltroLista, ProcessoItem } from "../types";
import { ItensDeAcoes, useFecharFora } from "./caso/Cabecalho";
import { montarCaso } from "./caso/modelo";
import { LIMITE_SERVIDOR } from "./ListaCasos";
import { progressoDe } from "./MiniProgresso";
import { Av, Prazo } from "./pv";
import { useMoverCartao } from "./Quadro";
import { Estados, Meta, cx, useDebounced } from "./ui";

/** "Situação" of the Planilha, in the URL (`?situacao=`): the running ones by default. */
const SITUACOES: [string, string, FiltroLista][] = [["", "Em andamento", "abertos"], ["todos", "Todos", "todos"], ["encerrados", "Encerrados", "encerrados"]];

type Mover = ReturnType<typeof useMoverCartao>;

/** The stages a running sale may be moved to: its own tracks when the row carries them (a cash sale has no "Financiamento"), else all. */
const etapasDaVenda = (p: ProcessoItem): readonly string[] => {
  const proprias = progressoDe(p)?.etapas.map((e) => e.trilha).filter((t) => (ETAPAS_VENDA as readonly string[]).includes(t));
  return proprias?.length ? proprias : ETAPAS_VENDA;
};

const ITEM = "flex min-h-11 w-full items-center rounded-lg px-3 text-left hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-2px] focus-visible:outline-primary/55";

/** What the ficha allows on this process, read when the menu first opens. Its rows stay mounted, so a step's drawer survives the menu closing. */
function PassosDaLinha({ id, voltarPara, aoFeito }: { id: string; voltarPara: string; aoFeito: (m: string) => void }) {
  const ficha = useFicha(id);
  const catalogo = useCatalogo();
  if (ficha.isError && !ficha.data) {
    return (
      <div className="space-y-1 px-3 py-2" data-testid="acoes-erro">
        <p>{ficha.error ? mensagemDoErro(ficha.error) : "Não foi possível ler as ações deste processo."}</p>
        <button type="button" className="ws-link min-h-11 font-semibold" onClick={(e) => { e.stopPropagation(); void ficha.refetch(); }}>Tentar de novo</button>
      </div>
    );
  }
  if (!ficha.data) return <p className="px-3 py-2 text-muted-foreground" data-testid="acoes-lendo">Lendo o que dá para fazer…</p>;
  const caso = montarCaso(ficha.data, undefined, catalogo.data, fDataHora);
  const passos = ficha.data.passos_possiveis ?? [];
  if (!caso) return null;
  const arquivar = caso.arquivado ? caso.podeDesarquivar : caso.podeArquivar;
  if (!ficha.isError && !passos.length && !arquivar) return <p className="px-3 py-2 text-muted-foreground" data-testid="acoes-vazias">Nenhuma ação disponível agora. Abra o processo para ver os detalhes.</p>;
  return <ItensDeAcoes passos={passos} caso={caso} ctx={{ id, catalogo: catalogo.data, onFeito: aoFeito }} voltarPara={voltarPara} />;
}

function AcoesDaLinha({ item, mover, aoFeito }: { item: ProcessoItem; mover: Mover; aoFeito: (m: string) => void }) {
  const qc = useQueryClient();
  const [aberto, setAberto] = useState(false);
  const [lido, setLido] = useState(false);
  const [pos, setPos] = useState<{ top: number; right: number }>({ top: 0, right: 0 });
  const raiz = useRef<HTMLDivElement>(null);
  const botao = useRef<HTMLButtonElement>(null);
  const fechar = useCallback(() => setAberto(false), []);
  useFecharFora(aberto, fechar, raiz);
  const id = item.processo_id;
  const destinos = mover.destinos(item, etapasDaVenda(item));
  const aquecer = () => { void qc.prefetchQuery({ queryKey: processoKeys.ficha(id), queryFn: () => getProcessosApi().ficha(id), staleTime: 15_000 }); };
  const abrir = () => {
    // The menu is fixed to the screen (the table scrolls sideways, an absolute menu would be cut by it).
    const r = botao.current?.getBoundingClientRect();
    if (r) setPos({ top: r.bottom + 6, right: Math.max(8, window.innerWidth - r.right) });
    setLido(true);
    setAberto((x) => !x);
  };
  return (
    <div ref={raiz} className="flex items-center justify-end gap-2">
      <Link to={`/processos/${id}`} className={cx(WORK_SECONDARY_TRIGGER, "min-h-11 px-3.5")}>Abrir<span className="sr-only"> {item.imovel.titulo}</span></Link>
      <button ref={botao} type="button" aria-haspopup="true" aria-expanded={aberto} onClick={abrir} onPointerEnter={aquecer} onFocus={aquecer}
        className={cx(WORK_SECONDARY_TRIGGER, "min-h-11 px-3.5")}>
        <MoreHorizontal className="h-4 w-4" aria-hidden="true" />Ações<span className="sr-only"> de {item.imovel.titulo}</span>
      </button>
      {lido ? (
        <div role="group" aria-label={`Ações de ${item.imovel.titulo}`} hidden={!aberto} onClick={() => setAberto(false)} style={{ top: pos.top, right: pos.right }}
          className="ws-shadow fixed z-30 max-h-[70vh] w-72 max-w-[calc(100vw-1rem)] space-y-0.5 overflow-y-auto rounded-xl border border-border bg-popover p-1.5 text-left font-normal text-popover-foreground" data-testid="acoes-da-linha">
          {destinos.length ? (
            <div className="border-b border-border pb-1">
              {destinos.map((e) => <button key={e} type="button" className={ITEM} onClick={() => mover.pedir(item, e)}>Mover para {mover.rotulo(e)}</button>)}
            </div>
          ) : null}
          <PassosDaLinha id={id} voltarPara="/processos/planilha" aoFeito={aoFeito} />
        </div>
      ) : null}
    </div>
  );
}

const TH = "whitespace-nowrap px-3 py-2.5 text-left text-sm font-semibold text-muted-foreground";
const TD = "px-3 py-2.5 align-middle";

function Linha({ item, mover, aoFeito }: { item: ProcessoItem; mover: Mover; aoFeito: (m: string) => void }) {
  const completa = item.visao === "completa" ? item : null;
  const codigo = codigoDoItem(item);
  const fim = ENCERRADOS.has(codigo);
  const sub = completa?.etapa_principal?.subetapa?.rotulo;
  const quem = item.agora?.com_quem ?? completa?.com_quem ?? null;
  const ultima = completa?.ultima_atividade_em ?? (item.visao === "status" ? item.atualizado_em : null);
  const valor = completa?.valor_proposto_centavos;
  return (
    <tr className={cx("border-b border-border last:border-b-0 hover:bg-muted/50", fim && "text-muted-foreground")} data-testid="linha-planilha" data-processo={item.processo_id} data-status={codigo}>
      <td className={TD}><StatusPill codigo={codigo} rotulo={item.status?.rotulo} />{sub ? <small className="mt-1 block text-[13px] text-muted-foreground">{sub}</small> : null}</td>
      <td className={cx(TD, "min-w-44")}>
        <Link to={`/processos/${item.processo_id}`} className="font-semibold hover:underline">{item.imovel.codigo ?? "Sem código"}</Link>
        <small className="block max-w-56 truncate text-[13px] text-muted-foreground" title={item.imovel.titulo}>{item.imovel.titulo}</small>
      </td>
      <td className={cx(TD, "max-w-48 truncate")} title={completa?.comprador_nome}>{completa?.comprador_nome || "—"}</td>
      <td className={cx(TD, "whitespace-nowrap")} title={completa?.corretor?.nome}>{completa?.corretor?.nome ? firstName(completa.corretor.nome) : "—"}</td>
      <td className={cx(TD, "whitespace-nowrap text-right tabular-nums")}>{valor != null ? reais(valor) : "—"}</td>
      <td className={cx(TD, "min-w-56 max-w-80")}>{item.agora?.frase ? <span className="line-clamp-2">{item.agora.frase}</span> : "—"}</td>
      <td className={cx(TD, "whitespace-nowrap")} title={quem?.nome}>{quem ? <span className="inline-flex items-center gap-2"><Av id={quem.user_id} nome={quem.nome} />{firstName(quem.nome)}</span> : "—"}</td>
      <td className={cx(TD, "whitespace-nowrap text-[15px]")}><Prazo prazo={item.agora?.prazo} situacao={completa?.prazo_situacao} encerrado={fim} /></td>
      <td className={cx(TD, "whitespace-nowrap text-[15px]")} title={fData(ultima)}>{haDias(diasDesde(ultima))}</td>
      <td className={cx(TD, "text-right")}><AcoesDaLinha item={item} mover={mover} aoFeito={aoFeito} /></td>
    </tr>
  );
}

export function PlanilhaProcessos() {
  const [params, setParams] = useSearchParams();
  const situacao = SITUACOES.find(([k]) => k === (params.get("situacao") ?? "")) ?? SITUACOES[0]!;
  const statusEscolhido = params.get("status");
  const [busca, setBusca] = useState("");
  const q = useDebounced(busca);
  const lista = useLista({ filtro: situacao[2], q, limite: LIMITE_SERVIDOR });
  const mover = useMoverCartao();
  const [aviso, setAviso] = useState<string | null>(null);
  const sumir = useCallback(() => setAviso(null), []);
  const mudar = (chave: "situacao" | "status", v: string | null) => setParams((p) => { const n = new URLSearchParams(p); if (v) n.set(chave, v); else n.delete(chave); return n; }, { replace: true });

  const carregados = lista.data?.data ?? [];
  const facetas = lista.data?.facetas?.status;
  const opcoesStatus = facetas?.length ? facetas.map((f) => ({ codigo: f.codigo, rotulo: f.rotulo })) : Object.keys(STATUS).filter((c) => carregados.some((p) => codigoDoItem(p) === c)).map((c) => ({ codigo: c, rotulo: infoDe(c).rotulo }));
  const filtrar = (itens: ProcessoItem[]) => ordenarPorAvanco(itens.filter((p) => !statusEscolhido || codigoDoItem(p) === statusEscolhido));
  const visiveis = filtrar(carregados);
  const cortada = !!lista.data && lista.data.total > lista.data.data.length;

  return (
    <div aria-busy={lista.isRefreshing || undefined} data-testid="planilha-processos">
      <div className="mb-3.5 flex flex-wrap items-center gap-2.5">
        <input type="search" aria-label="Procurar imóvel ou comprador" placeholder="Procurar imóvel ou comprador" autoComplete="off" value={busca}
          onChange={(e) => setBusca(e.target.value)} className={cx(WORK_TOOLBAR_FIELD, "min-w-0 flex-[1_1_220px]")} />
        <select aria-label="Situação" value={situacao[0]} onChange={(e) => mudar("situacao", e.target.value || null)} className={WORK_TOOLBAR_FIELD}>
          {SITUACOES.map(([k, rotulo]) => <option key={k} value={k}>{rotulo}</option>)}
        </select>
        <select aria-label="Filtrar por etapa" value={statusEscolhido ?? ""} onChange={(e) => mudar("status", e.target.value || null)} className={WORK_TOOLBAR_FIELD}>
          <option value="">Todas as etapas</option>
          {opcoesStatus.map((o) => <option key={o.codigo} value={o.codigo}>{o.rotulo}</option>)}
        </select>
      </div>
      <div className="mb-2.5 min-h-6 text-[15px] text-muted-foreground" data-testid="info-planilha">
        {lista.data ? `${plural(visiveis.length, "processo", "processos")}, da etapa mais adiantada para a mais nova${cortada ? ` (os ${lista.data.data.length} mais recentes de ${lista.data.total})` : ""}` : ""}
        {statusEscolhido || q ? <> <button type="button" onClick={() => { setBusca(""); mudar("status", null); }} className="min-h-8 font-semibold text-[hsl(var(--ws-link))] underline">Limpar filtros</button></> : null}
      </div>
      {mover.recusa ? <WorkAlert className="mb-3">{mover.recusa}</WorkAlert> : null}
      <Estados q={lista} skeletonRows={6} isEmpty={(d) => filtrar(d.data).length === 0}
        vazio={<div className="px-4 py-12 text-center text-muted-foreground">Nenhum processo encontrado.</div>}>
        {(d) => (
          <div className="ws-shadow overflow-x-auto rounded-2xl border border-border">
            <table className="w-full min-w-[1180px] border-collapse" data-testid="tabela-processos">
              <thead className="border-b border-border bg-muted/40">
                <tr>
                  <th scope="col" className={TH}>Etapa</th><th scope="col" className={TH}>Imóvel</th><th scope="col" className={TH}>Comprador</th>
                  <th scope="col" className={TH}>Corretor</th><th scope="col" className={cx(TH, "text-right")}>Valor</th><th scope="col" className={TH}>Próximo passo</th>
                  <th scope="col" className={TH}>Com quem</th><th scope="col" className={TH}>Prazo</th><th scope="col" className={TH}>Última atividade</th>
                  <th scope="col" className={cx(TH, "text-right")}>Ações</th>
                </tr>
              </thead>
              <tbody>{filtrar(d.data).map((p) => <Linha key={p.processo_id} item={p} mover={mover} aoFeito={setAviso} />)}</tbody>
            </table>
          </div>
        )}
      </Estados>
      {cortada ? <Meta className="mt-3">O servidor entrega até {LIMITE_SERVIDOR} processos de uma vez. Use a busca para achar um que não apareceu.</Meta> : null}
      {mover.dialogo}
      {aviso ? <Aviso texto={aviso} aoSumir={sumir} /> : null}
    </div>
  );
}
