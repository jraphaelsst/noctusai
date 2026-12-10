/**
 * One tab of the module as the approved working list: what to do (the task, else the situation) with the property under it, the
 * client, the stage pill, a thin four-step progress, the broker and the deadline (late in red). The ORDER is the server's and the screen
 * never re-sorts it. Search, the stage and the broker filter live in the URL (`?situacao=` / `?corretor=`), so a filtered list can be
 * shared and survives a reload; "Minhas tarefas" has none of them (what depends on the viewer, nothing else). "Lista | Kanban" draws
 * the SAME rows (same read, no extra request) as columns by situation.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { MoreHorizontal } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ViewSwitch, WORK_TOOLBAR_FIELD, WorkBoard, WorkCell, WorkList, WorkListHead, WorkRow, useStoredChoice } from "@noctusai/lib/components";

import { Meta, cx, useDebounced } from "@/processos/components/ui";
import { Av } from "@/processos/components/pv";
import { plural } from "@/processos/format";
import { useCorretores, useEuLead, useListaLeads, useRodarLead } from "../hooks";
import type { AbaLead, ItemLead, Situacao } from "../types";
import { BarraQuatro, ORDEM_SITUACOES, PilulaSituacao, PrazoLead, SITUACOES, infoDe } from "../status";
import { Aviso } from "./Aviso";
import { Estados } from "./Estados";
import { GavetaEncerrar } from "./Gavetas";

const PASSO = 30;
const LIMITE_SERVIDOR = 100;
const CAMPO = WORK_TOOLBAR_FIELD;
const VISOES = [["lista", "Lista"], ["kanban", "Kanban"]] as const;
const COLUNAS_ABERTAS: Situacao[] = ORDEM_SITUACOES.filter((s) => s !== "encerrado");

/** The property on a row: its reference first when it has one (same line, same size: the row does not grow), else just the name. */
const imovelDaLinha = (i: ItemLead["imovel"]): React.ReactNode => (i ? <>{i.referencia ? <><span className="tabular-nums">{i.referencia}</span> · </> : null}<span>{i.titulo}</span></> : "Sem imóvel");

/** What to do now: the task, else where the lead stands (an ended one says why: the reason the person chose). */
const oQueFazer = (i: ItemLead): string => i.tarefa ?? (i.encerramento?.motivo ? `${i.rotulo}: ${i.encerramento.motivo}` : i.rotulo);

function Linha({ item }: { item: ItemLead }) {
  const fim = item.situacao === "encerrado";
  return (
    <WorkRow to={`/leads/${item.id}`} compact ended={fim}>
      <WorkCell col={1}>
        <b className="ws-ellipsis">{oQueFazer(item)}</b>
        <small className="ws-ellipsis block">{imovelDaLinha(item.imovel)}</small>
      </WorkCell>
      <WorkCell col={2} className="ws-ellipsis">{item.cliente.nome}</WorkCell>
      <WorkCell col={4}><PilulaSituacao situacao={item.situacao} rotulo={item.rotulo} /></WorkCell>
      <WorkCell col={5}><BarraQuatro situacao={item.situacao} /></WorkCell>
      <WorkCell col={6} className="ws-person" title={item.corretor?.nome}>{item.corretor ? <><Av id={item.corretor.id} nome={item.corretor.nome} />{item.corretor.nome.split(/\s+/)[0]}</> : "—"}</WorkCell>
      <WorkCell col={7} className="ws-num text-[15px]"><PrazoLead voltaEm={item.volta_em} atrasadoDias={item.atrasado_dias} encerrado={fim} /></WorkCell>
    </WorkRow>
  );
}

function Cartao({ item }: { item: ItemLead }) {
  const fim = item.situacao === "encerrado";
  return (
    <div className={cx("grid gap-2 text-left", fim && "ws-ended")}>
      <div>
        <b className="block font-semibold leading-tight [overflow-wrap:anywhere]">{oQueFazer(item)}</b>
        <div className="text-[14px] leading-normal text-muted-foreground [overflow-wrap:anywhere]">{item.cliente.nome}</div>
        <div className="text-[14px] leading-normal text-muted-foreground [overflow-wrap:anywhere]">{imovelDaLinha(item.imovel)}</div>
      </div>
      <BarraQuatro situacao={item.situacao} />
      <div className="flex items-center justify-between gap-2">
        <span className="ws-person min-w-0" title={item.corretor?.nome}>{item.corretor ? <><Av id={item.corretor.id} nome={item.corretor.nome} /><span className="truncate">{item.corretor.nome.split(/\s+/)[0]}</span></> : "—"}</span>
        <span className="whitespace-nowrap text-[15px]"><PrazoLead voltaEm={item.volta_em} atrasadoDias={item.atrasado_dias} encerrado={fim} /></span>
      </div>
    </div>
  );
}

/**
 * The "⋯" of a board card: what the server says the viewer may do to THIS lead from the list (`acoes`), never a role decided here. Today only
 * "Encerrar", which opens the SAME close drawer as the lead page. A 46 px target (phone), closes on outside press / Escape.
 */
function MenuDoCartao({ item, aoEncerrar }: { item: ItemLead; aoEncerrar: (i: ItemLead) => void }) {
  const [aberto, setAberto] = useState(false);
  const raiz = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: Event) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAberto(false); };
    document.addEventListener("pointerdown", fora);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", fora); document.removeEventListener("keydown", esc); };
  }, [aberto]);
  if (!item.acoes.includes("encerrar")) return null;
  return (
    <div ref={raiz} className="relative">
      <button type="button" aria-label={`Opções de ${item.cliente.nome}`} aria-haspopup="true" aria-expanded={aberto} onClick={() => setAberto((x) => !x)} data-testid="menu-cartao"
        className="grid h-11 w-11 place-items-center rounded-lg text-muted-foreground hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55">
        <MoreHorizontal className="h-5 w-5" aria-hidden="true" />
      </button>
      {aberto ? (
        <div role="menu" className="ws-shadow absolute right-0 z-30 mt-1 w-44 rounded-xl border border-border bg-popover p-1.5 text-popover-foreground">
          <button type="button" role="menuitem" data-testid="menu-cartao-encerrar" onClick={() => { setAberto(false); aoEncerrar(item); }}
            className="flex min-h-[46px] w-full items-center rounded-lg px-3 text-left font-semibold hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55">
            Encerrar
          </button>
        </div>
      ) : null}
    </div>
  );
}

/** The close drawer of one lead opened from the list: the same `GavetaEncerrar` the lead page uses, with this lead's own command. */
function EncerrarDoCartao({ item, aoFechar, aoFeito }: { item: ItemLead; aoFechar: () => void; aoFeito: (t: string) => void }) {
  const rodar = useRodarLead(item.id);
  return <GavetaEncerrar rodar={rodar} aoFechar={() => { aoFechar(); rodar.limpar(); }} aoFeito={aoFeito} />;
}

function Quadro({ itens, so, contagens, aoEncerrar }: { itens: ItemLead[]; so: string | null; contagens: Record<string, number> | null; aoEncerrar: (i: ItemLead) => void }) {
  const navigate = useNavigate();
  // The number on a column is the SERVER's count of that stage when the board is the whole of 'Todos'/'Encerrados' (the page may hold only the
  // first leads); under a search, a broker filter or the tasks tab those counts are not the board's population, so the loaded cards are counted.
  // Every stage of the funnel, the empty ones too (owner, 2026-12-08: the board shows the whole agreed process). A filter on the stage leaves that one column.
  const colunas = so ? ORDEM_SITUACOES.filter((s) => s === so) : COLUNAS_ABERTAS;
  return (
    <WorkBoard<ItemLead>
      testId="quadro-leads"
      countTestId={(id) => `quadro-contagem-${id}`}
      columns={colunas.map((s) => { const cards = itens.filter((i) => i.situacao === s); return { id: s, label: SITUACOES[s].rotulo, color: SITUACOES[s].cor, count: String(contagens?.[s] ?? cards.length), cards }; })}
      getId={(i) => i.id}
      getStage={(i) => i.situacao}
      renderCard={(i) => <Cartao item={i} />}
      cardMenu={(i) => <MenuDoCartao item={i} aoEncerrar={aoEncerrar} />}
      onOpen={(i) => navigate(`/leads/${i.id}`)}
    />
  );
}

export function ListaLeads({ aba, minhas = false, ativo = true }: { aba: AbaLead; minhas?: boolean; ativo?: boolean }) {
  const [params, setParams] = useSearchParams();
  const eu = useEuLead();
  const [visao, setVisao] = useStoredChoice<"lista" | "kanban">("leads.visao", ["lista", "kanban"]);
  const situacao = minhas ? "" : params.get("situacao") ?? "";
  const corretor = minhas ? "" : params.get("corretor") ?? "";
  const [busca, setBusca] = useState("");
  const [limite, setLimite] = useState(PASSO);
  const [encerrando, setEncerrando] = useState<ItemLead | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const sumir = useCallback(() => setAviso(null), []);
  const q = useDebounced(busca);
  const lista = useListaLeads({ aba, q: minhas ? "" : q, situacao, corretor, limite });
  const corretores = useCorretores(!minhas);
  const mudar = (chave: "situacao" | "corretor", v: string) => setParams((p) => { const n = new URLSearchParams(p); if (v) n.set(chave, v); else n.delete(chave); return n; }, { replace: true });
  const limpar = () => { setBusca(""); setParams((p) => { const n = new URLSearchParams(p); n.delete("situacao"); n.delete("corretor"); return n; }, { replace: true }); };
  const filtrando = !!situacao || !!corretor || !!q;
  const opcoesSituacao = ORDEM_SITUACOES.filter((s) => (aba === "encerrados" ? s === "encerrado" : s !== "encerrado"));

  const d = lista.data;
  const info = !d ? "" : minhas ? plural(d.itens.length, "tarefa", "tarefas") : plural(d.itens.length, "lead", "leads");

  return (
    <div aria-busy={lista.isRefreshing || undefined}>
      {minhas ? (
        <p className="mb-2.5 text-lg" data-testid="minhas-frase">Só o que depende de você{eu.data?.nome ? `, ${eu.data.nome}` : ""}. Para ver todos os leads, abra <Link to="/leads/todos" className="ws-link font-semibold">Todos</Link>.</p>
      ) : (
        <div className="mb-3.5 flex flex-wrap items-center gap-2.5">
          <input type="search" aria-label="Procurar cliente, telefone ou imóvel" placeholder="Procurar cliente, telefone ou imóvel" autoComplete="off" value={busca}
            onChange={(e) => { setBusca(e.target.value); setLimite(PASSO); }} className={cx(CAMPO, "min-w-0 flex-[1_1_220px]")} />
          <select aria-label="Filtrar por etapa" value={situacao} onChange={(e) => mudar("situacao", e.target.value)} className={CAMPO}>
            <option value="">Todas as etapas</option>
            {opcoesSituacao.map((s) => <option key={s} value={s}>{infoDe(s).rotulo}{d?.contagens.situacoes[s] ? ` (${d.contagens.situacoes[s]})` : ""}</option>)}
          </select>
          <select aria-label="Filtrar por corretor" value={corretor} onChange={(e) => mudar("corretor", e.target.value)} className={cx(CAMPO, "max-w-[220px]")}>
            <option value="">Todos os corretores</option>
            {(corretores.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
          </select>
        </div>
      )}

      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="min-h-6 text-[15px] text-muted-foreground" data-testid="info-lista">
          {info}{" "}
          {!minhas && filtrando ? <button type="button" onClick={limpar} className="min-h-8 font-semibold text-[hsl(var(--ws-link))] underline">Limpar filtros</button> : null}
        </div>
        <ViewSwitch value={visao} onChange={setVisao} options={VISOES} />
      </div>

      <Estados
        q={lista}
        skeletonRows={6}
        isEmpty={(x) => x.itens.length === 0 && (visao === "lista" || !ativo)}
        vazio={
          <div className="px-4 py-12 text-center text-muted-foreground" data-testid="lista-vazia">
            {!ativo && aba !== "encerrados" ? "O módulo Leads ainda não está ligado. Quando for ligado, os atendimentos que chegarem aparecem aqui."
              : minhas ? "Nenhuma tarefa sua agora." : filtrando ? "Nenhum lead com esses filtros." : aba === "encerrados" ? "Nenhum lead encerrado." : "Nenhum lead por enquanto."}
          </div>
        }
      >
        {(x) => (
          <>
            {visao === "kanban" ? <Quadro itens={x.itens} contagens={aba !== "tarefas" && !q && !corretor ? x.contagens.situacoes : null} aoEncerrar={setEncerrando} so={situacao || (aba === "encerrados" ? "encerrado" : null)} /> : (
              <>
                <WorkListHead compact data-testid="cabecalho-lista">
                  <span>{minhas ? "O que fazer" : "Situação"}</span><span>Cliente</span><span>Etapa</span><span>Progresso</span><span>Corretor</span><span className="ws-num">Prazo</span>
                </WorkListHead>
                <WorkList data-testid="lista-leads">{x.itens.map((i) => <Linha key={i.id} item={i} />)}</WorkList>
              </>
            )}
            {x.cursor && limite < LIMITE_SERVIDOR ? (
              <button type="button" onClick={() => setLimite((l) => Math.min(l + PASSO, LIMITE_SERVIDOR))}
                className="mt-3 min-h-[46px] w-full rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
                Mostrar mais leads
              </button>
            ) : null}
            {x.cursor && limite >= LIMITE_SERVIDOR ? <Meta className="mt-3">O servidor entrega até {LIMITE_SERVIDOR} leads de uma vez. Use a busca para achar um que não apareceu.</Meta> : null}
          </>
        )}
      </Estados>
      {encerrando ? <EncerrarDoCartao key={encerrando.id} item={encerrando} aoFechar={() => setEncerrando(null)} aoFeito={setAviso} /> : null}
      {aviso ? <Aviso texto={aviso} aoSumir={sumir} /> : null}
    </div>
  );
}
