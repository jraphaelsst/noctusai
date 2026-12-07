/**
 * One tab of the module, drawn as the approved working list: Imóvel · Comprador · Valor · Etapa · Progresso · Com quem · Prazo.
 * The ORDER is the server's (stage in funnel order, nearest deadline inside it, no deadline after, ended last) and the screen
 * NEVER re-sorts: a stage heading (pill + count) is drawn where the stage changes, then one "Encerrados" divider with the ended rows
 * muted. "Etapa" (native select) and "Pessoa" (one chip per person) live in the URL (`?status=` / `?pessoa=`), so a filtered list
 * can be shared and survives a reload. "Minhas tarefas" is `filtro=comigo` (the server decides what depends on the viewer): one
 * sentence on top, no search, no filters, and `?pessoa=` / `?status=` are ignored.
 * "Lista | Kanban" draws the SAME rows (same query, same filters, no extra request) as columns by stage.
 * Propostas / Vendas split the open cases by phase on the screen (the server has no such filter): the read is raised to the
 * server's page cap and the count says so when more exist.
 */
import { Fragment, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { fData, plural } from "../format";
import { useEu, useLista } from "../hooks";
import { ENCERRADOS, STATUS, StatusPill, codigoDoItem, infoDe } from "../status";
import type { FiltroLista, ProcessoItem } from "../types";
import { useVisao, type Visao } from "../useVisao";
import { progressoDe } from "./MiniProgresso";
import { Quadro, type ColunaQuadro } from "./Quadro";
import { Av, BarraSeis, Prazo, nomesCurtos } from "./pv";
import { Estados, Meta, cx, useDebounced } from "./ui";

/** Rows asked per page when nothing is filtered. */
const PASSO = 30;
/** The server never answers more than this per page. */
export const LIMITE_SERVIDOR = 100;

export type Fase = "proposta" | "em_andamento" | null;

const reais = (c: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(c / 100).replace(/\s/g, " ");

/** The columns every board of a tab shows even when empty (the tab's own stages), besides any stage that has cases. */
const COLUNAS_DA_ABA = {
  todos: ["nova", "em_negociacao", "documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento", "concluida", "recusada", "desistida"],
  propostas: ["nova", "em_negociacao"],
  vendas: ["documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento"],
  encerrados: ["concluida", "recusada", "desistida"],
} as const;

function Linha({ item, comValor, minhas, quemCurto }: { item: ProcessoItem; comValor: boolean; minhas: boolean; quemCurto: (id: string | null | undefined, nome: string) => string }) {
  const completa = item.visao === "completa" ? item : null;
  const frase = item.agora?.frase ?? "";
  const codigo = codigoDoItem(item);
  const fim = ENCERRADOS.has(codigo);
  const n = item.nao_vistos;
  const eu = useEu();
  const quem = minhas && eu.data ? { user_id: eu.data.user_id, nome: eu.data.nome } : item.agora?.com_quem;
  const dono = minhas ? "Você" : quem ? quemCurto(quem.user_id, quem.nome) : null;
  return (
    <li>
      <Link to={`/processos/${item.processo_id}`} className={cx("pv-r proc-fade focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55", !comValor && "pv-sv", fim && "pv-fim")}>
        <div className="c1">
          <b className="pv-el">{minhas && frase ? frase : item.imovel.titulo}{n ? <span className="ml-2 text-sm font-semibold text-primary">{plural(n, "novidade", "novidades")}</span> : null}</b>
          <small className="pv-el block">{fim ? item.imovel.codigo : minhas ? item.imovel.titulo : frase}</small>
        </div>
        <div className="c2 pv-el">{completa?.comprador_nome ?? "—"}</div>
        {comValor ? <div className="c3 pv-num">{completa?.valor_proposto_centavos != null ? reais(completa.valor_proposto_centavos) : "—"}</div> : null}
        <div className="c4"><StatusPill codigo={codigo} rotulo={item.status?.rotulo} /></div>
        <div className="c5"><BarraSeis progresso={progressoDe(item)} concluida={codigo === "concluida"} /></div>
        <div className="c6 pv-pw" title={quem?.nome}>{dono ? <><Av id={quem?.user_id} nome={quem?.nome ?? "?"} />{dono}</> : "—"}</div>
        <div className="c7 pv-num text-[15px]"><Prazo prazo={item.agora?.prazo} situacao={completa?.prazo_situacao} encerrado={fim} /></div>
      </Link>
    </li>
  );
}

/** "Lista | Kanban": two buttons, the pressed one is the way this person reads the lists (remembered on the device). */
function Alternador({ visao, aoMudar }: { visao: Visao; aoMudar: (v: Visao) => void }) {
  return (
    <div role="group" aria-label="Forma de ver" className="flex rounded-[11px] border border-border bg-muted p-[3px]">
      {([["lista", "Lista"], ["kanban", "Kanban"]] as const).map(([k, rotulo]) => (
        <button key={k} type="button" aria-pressed={visao === k} onClick={() => aoMudar(k)}
          className={cx("min-h-11 rounded-lg px-4 font-semibold focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55", visao === k ? "pv-sombra bg-background text-foreground" : "text-muted-foreground")}>
          {rotulo}
        </button>
      ))}
    </div>
  );
}

const CAMPO = "min-h-[46px] rounded-[11px] border border-border bg-background px-3.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55";

export function ListaCasos({ filtro, fase = null, aba = "todos", habilitado = true, comPessoa = true, minhas = false }: {
  filtro: FiltroLista;
  /** Keep only this phase of the running cases (client side, see the file header). */
  fase?: Fase;
  /** Which tab this is, to know the columns its board always shows. */
  aba?: "todos" | "propostas" | "vendas" | "encerrados" | "outras";
  habilitado?: boolean;
  /** The corretor sees no "Pessoa" filter (he only sees his own cases). */
  comPessoa?: boolean;
  /** "Minhas tarefas": only what depends on the viewer; no search, no filters (the URL's `?pessoa=` / `?status=` are ignored). */
  minhas?: boolean;
}) {
  const [params, setParams] = useSearchParams();
  const eu = useEu();
  const [visao, setVisao] = useVisao();
  const pessoa = comPessoa && !minhas ? params.get("pessoa") : null;
  const statusEscolhido = minhas ? null : params.get("status");
  const [busca, setBusca] = useState("");
  const [limite, setLimite] = useState(PASSO);
  const q = useDebounced(busca);
  const filtrando = !!pessoa || !!statusEscolhido;
  const lerTudo = fase !== null || filtrando;
  const lista = useLista({ filtro, q, limite: lerTudo ? LIMITE_SERVIDOR : limite }, habilitado);
  const mudar = (chave: "pessoa" | "status", v: string | null) => setParams((p) => { const n = new URLSearchParams(p); if (v) n.set(chave, v); else n.delete(chave); return n; }, { replace: true });
  const limpar = () => { setBusca(""); setParams((p) => { const n = new URLSearchParams(p); n.delete("pessoa"); n.delete("status"); return n; }, { replace: true }); };

  const daFase = (p: ProcessoItem) => fase === null || p.visao !== "completa" || p.fase === fase;
  const carregados = lista.data?.data.filter(daFase) ?? [];
  const completo = !!lista.data && lista.data.total <= lista.data.data.length;
  const quemDe = (p: ProcessoItem) => p.agora?.com_quem?.user_id ?? null;

  // The options of the filters: the server's counts (`facetas`) when it sends them, else what was read.
  const facetas = lista.data?.facetas;
  const porCodigo = new Map<string, { rotulo?: string; n: number }>();
  for (const p of carregados) { const c = codigoDoItem(p); porCodigo.set(c, { rotulo: p.status?.rotulo, n: (porCodigo.get(c)?.n ?? 0) + 1 }); }
  const opcoesStatus = facetas?.status ? facetas.status.map((f) => ({ codigo: f.codigo, rotulo: f.rotulo, n: f.quantidade })) : Object.keys(STATUS).filter((c) => porCodigo.has(c)).map((c) => ({ codigo: c, rotulo: porCodigo.get(c)?.rotulo ?? infoDe(c).rotulo, n: porCodigo.get(c)!.n }));
  const porPessoa = new Map<string, string>();
  for (const p of carregados) { const u = quemDe(p); if (u) porPessoa.set(u, p.agora!.com_quem!.nome); }
  const opcoesPessoa = (facetas?.pessoas ? facetas.pessoas.map((f) => ({ id: f.user_id, nome: f.nome })) : [...porPessoa].map(([id, nome]) => ({ id, nome }))).filter((o) => !!o.nome);
  const quemCurto = nomesCurtos(opcoesPessoa);
  const contagemDe = (c: string) => opcoesStatus.find((o) => o.codigo === c)?.n ?? null;

  const filtradosPorEscolha = (itens: ProcessoItem[]) => itens.filter((p) => (!pessoa || quemDe(p) === pessoa) && (!statusEscolhido || codigoDoItem(p) === statusEscolhido));
  const visiveis = filtradosPorEscolha(carregados);

  /** The board's columns: the stages in funnel order, the server's order inside. A filter on the stage leaves that one column. */
  const colunasDoQuadro = (itens: ProcessoItem[]): ColunaQuadro[] => {
    const proprias: readonly string[] = minhas || aba === "outras" ? [] : COLUNAS_DA_ABA[aba];
    return Object.keys(STATUS).flatMap((codigo) => {
      const cards = itens.filter((p) => codigoDoItem(p) === codigo);
      if (statusEscolhido ? codigo !== statusEscolhido : !cards.length && !proprias.includes(codigo)) return [];
      return [{ codigo, cards, contagem: String(cards.length) }];
    });
  };

  const nomeDaPessoa = opcoesPessoa.find((o) => o.id === pessoa)?.nome;
  const rotuloQtd = minhas ? plural(visiveis.length, "tarefa", "tarefas") : plural(visiveis.length, "processo", "processos");
  const temAbertos = visiveis.some((p) => !ENCERRADOS.has(codigoDoItem(p)));
  const info = !lista.data ? "" : `${rotuloQtd}${temAbertos ? ", por etapa e depois por prazo" : ""}${!completo && lerTudo ? ` (os ${lista.data.data.length} mais recentes de ${lista.data.total})` : ""}`;

  return (
    <div aria-busy={lista.isRefreshing || undefined}>
      {minhas ? (
        <p className="mb-2.5 text-lg" data-testid="minhas-frase">Só o que depende de você{eu.data?.nome ? `, ${eu.data.nome}` : ""}. Para ver o trabalho dos outros, abra <Link to="/processos/todos" className="pv-link font-semibold">Todos</Link>.</p>
      ) : (
        <div className="mb-3.5 flex flex-wrap items-center gap-2.5">
          <input id="proc-busca" type="search" aria-label="Procurar imóvel ou comprador" placeholder="Procurar imóvel ou comprador" autoComplete="off" value={busca}
            onChange={(e) => { setBusca(e.target.value); setLimite(PASSO); }} className={cx(CAMPO, "min-w-0 flex-[1_1_220px]")} />
          <select aria-label="Filtrar por etapa" value={statusEscolhido ?? ""} onChange={(e) => mudar("status", e.target.value || null)} className={CAMPO}>
            <option value="">Todas as etapas</option>
            {opcoesStatus.map((o) => <option key={o.codigo} value={o.codigo}>{o.rotulo}</option>)}
          </select>
          {comPessoa && opcoesPessoa.length ? (
            <div role="group" aria-label="Filtrar por pessoa" className="flex flex-wrap gap-1.5 max-[600px]:w-full max-[600px]:flex-nowrap max-[600px]:overflow-x-auto max-[600px]:p-[3px]">
              {opcoesPessoa.map((o) => (
                <button key={o.id} type="button" aria-pressed={pessoa === o.id} aria-label={pessoa === o.id ? `Tirar o filtro de pessoa: ${o.nome}` : undefined} title={o.nome} onClick={() => mudar("pessoa", pessoa === o.id ? null : o.id)}
                  className={cx("flex min-h-[46px] flex-none items-center gap-[7px] rounded-full border py-0 pl-2 pr-[13px] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55",
                    pessoa === o.id ? "border-primary bg-primary/[0.13] font-semibold" : "border-border bg-background")}>
                  <Av id={o.id} nome={o.nome} />{quemCurto(o.id, o.nome)}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      )}

      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="min-h-6 text-[15px] text-muted-foreground" data-testid="info-lista">
          {info}{" "}
          {!minhas && (filtrando || q) ? <button type="button" onClick={limpar} className="min-h-8 font-semibold text-[hsl(var(--pv-link))] underline">Limpar filtros</button> : null}
          {pessoa && nomeDaPessoa ? <span className="sr-only">Filtrando por {nomeDaPessoa}</span> : null}
        </div>
        <Alternador visao={visao} aoMudar={setVisao} />
      </div>

      <Estados
        q={lista}
        skeletonRows={6}
        isEmpty={(d) => filtradosPorEscolha(d.data.filter(daFase)).length === 0}
        vazio={<div className="px-4 py-12 text-center text-muted-foreground">{minhas ? "Nenhuma tarefa sua agora." : "Nenhum processo encontrado."}</div>}
      >
        {(d) => {
          const itens = filtradosPorEscolha(d.data.filter(daFase));
          const comValor = itens.some((p) => p.visao === "completa" && p.valor_proposto_centavos != null);
          const cortada = lerTudo && d.total > d.data.length;
          const abertos = itens.filter((p) => !ENCERRADOS.has(codigoDoItem(p)));
          const fechados = itens.filter((p) => ENCERRADOS.has(codigoDoItem(p)));
          let anterior: string | null = null;
          return (
            <>
              {visao === "kanban" ? <Quadro minhas={minhas} colunas={colunasDoQuadro(itens)} quemCurto={quemCurto} /> : (
                <>
                  <div className={cx("pv-hd", !comValor && "pv-sv")} data-testid="cabecalho-lista">
                    <span>{minhas ? "O que fazer" : "Imóvel"}</span><span>Comprador</span>{comValor ? <span className="pv-num">Valor</span> : null}<span>Etapa</span><span>Progresso</span><span>Com quem</span><span className="pv-num">Prazo</span>
                  </div>
                  <ul data-testid="lista-processos">
                    {abertos.map((p) => {
                      const c = codigoDoItem(p);
                      const novo = c !== anterior;
                      anterior = c;
                      const n = completo || lerTudo ? abertos.filter((x) => codigoDoItem(x) === c).length : contagemDe(c);
                      return (
                        <Fragment key={p.processo_id}>
                          {novo ? (
                            <li role="presentation" className="flex items-center gap-2.5 px-3.5 pb-2 pt-6 font-semibold text-muted-foreground" data-testid="grupo-lista">
                              <StatusPill codigo={c} rotulo={p.status?.rotulo} grande />{n != null ? <span>{n}</span> : null}
                            </li>
                          ) : null}
                          <Linha item={p} comValor={comValor} minhas={minhas} quemCurto={quemCurto} />
                        </Fragment>
                      );
                    })}
                    {abertos.length && fechados.length ? <li role="presentation" className="px-3.5 pb-2 pt-[22px] font-semibold text-muted-foreground" data-testid="grupo-lista">Encerrados</li> : null}
                    {fechados.map((p) => <Linha key={p.processo_id} item={p} comValor={comValor} minhas={minhas} quemCurto={quemCurto} />)}
                  </ul>
                </>
              )}
              {cortada ? <Meta className="mt-3">O servidor entrega até {LIMITE_SERVIDOR} processos de uma vez. Use a busca para achar um que não apareceu.</Meta> : null}
              {!lerTudo && d.total > d.data.length ? (
                <button type="button" onClick={() => setLimite((l) => l + PASSO)}
                  className="mt-3 min-h-[46px] w-full rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
                  Mostrar mais processos
                </button>
              ) : null}
            </>
          );
        }}
      </Estados>
    </div>
  );
}
