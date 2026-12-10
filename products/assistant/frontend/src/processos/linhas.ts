/**
 * What a command answer does to the LISTS of "Processos de venda", with no read in between: the row takes the new stage, progress, who
 * has it and the deadline, goes where the server's order would put it (so the list never prints a split or doubled stage heading and the
 * board has the card in the new column), and leaves any list it no longer belongs to (an ended sale in "Em andamento", a case that is
 * someone else's turn in "Minhas tarefas"). The counts and the stage / person counters of the list move with it.
 *
 * The answer already carries everything for the caller's own view (ficha for staff, status for a corretor), so nothing here asks the
 * server; the settle refetch of the mutation only converges what a client cannot know (a row that was never loaded, the exact deadline
 * tie-breaks of the server's sort).
 */
import { STATUS, ENCERRADOS, ORDEM_STATUS, codigoDoItem } from "./status";
import type {
  ComandoResposta, Facetas, FiltroLista, Lista, ListaParams, PessoaRef, PrazoSituacao, ProcessoFicha, ProcessoItem, ProcessoItemCompleto, ProcessoItemStatus, ProcessoStatus, ProximaAcao,
} from "./types";

/** Who is looking, as far as the membership of "Minhas tarefas" needs. */
export interface QuemVe { euId?: string }

const URGENCIA: Record<PrazoSituacao, number> = { atrasado: 0, vence_hoje: 1, no_prazo: 2, sem_prazo: 3 };
const ehEncerrado = (codigo: string): boolean => ENCERRADOS.has(codigo);

type AcaoDaFicha = { texto: string; responsavel: PessoaRef; prazo: string | null; prazo_situacao?: PrazoSituacao };

/** The next actions a ficha carries: the tracks' and, while it is a proposal, the proposal's (same set the server reads for the row). */
function acoesDaFicha(f: ProcessoFicha): { trilha: string; acao: AcaoDaFicha }[] {
  const out: { trilha: string; acao: AcaoDaFicha }[] = [];
  for (const [trilha, t] of Object.entries(f.trilhas ?? {})) {
    if (t.proxima_acao) out.push({ trilha, acao: { ...t.proxima_acao, prazo_situacao: t.prazo_situacao } });
  }
  const prop = (f.proposta as { proxima_acao?: AcaoDaFicha | null } | undefined)?.proxima_acao;
  if (f.fase === "proposta" && prop) out.push({ trilha: "proposta", acao: prop });
  return out;
}

/** The row's `prazo_situacao` (the worst of the actions) and `proxima_acao` (the nearest deadline, else the first), as the server derives them. */
function prazoDaFicha(f: ProcessoFicha): { prazo_situacao: PrazoSituacao; proxima_acao: ProximaAcao | null } {
  const acoes = acoesDaFicha(f);
  let pior: PrazoSituacao = "sem_prazo";
  for (const { acao } of acoes) {
    const s = acao.prazo_situacao ?? "sem_prazo";
    if (URGENCIA[s] < URGENCIA[pior]) pior = s;
  }
  const urgente = [...acoes].sort((a, b) => (a.acao.prazo ?? "9999").localeCompare(b.acao.prazo ?? "9999"))[0];
  return { prazo_situacao: pior, proxima_acao: urgente ? { texto: urgente.acao.texto, responsavel: urgente.acao.responsavel, prazo: urgente.acao.prazo, trilha: urgente.trilha } : null };
}

const ultimoEm = (r: ComandoResposta): string | undefined => r.eventos.at(-1)?.em;

/** The staff row a ficha describes. `base` (the cached row) keeps what an answer does not carry (the owner-only commission, the flags). */
export function linhaDaFicha(f: ProcessoFicha, r: ComandoResposta, quem: QuemVe, base?: ProcessoItemCompleto): ProcessoItemCompleto {
  const { prazo_situacao, proxima_acao } = prazoDaFicha(f);
  const dono = f.agora?.com_quem;
  const novo = {
    visao: "completa" as const, processo_id: r.processo_id, versao: f.versao, fase: f.fase, modalidade: f.modalidade,
    status: f.status, progresso: f.progresso ?? null, regua: f.regua, valor_proposto_centavos: f.valor_proposto_centavos,
    imovel: { codigo: f.imovel.codigo, titulo: f.imovel.titulo }, comprador_nome: f.comprador.nome, corretor: f.corretor,
    etapa_principal: f.etapa_principal,
    com_quem: dono ? { ...dono, papel: base?.com_quem?.user_id === dono.user_id ? base.com_quem.papel : dono.user_id === quem.euId ? "dono" : "admin" } : null,
    proxima_acao, agora: f.agora, prazo_situacao, nao_vistos: f.nao_vistos, ultima_atividade_em: ultimoEm(r) ?? base?.ultima_atividade_em ?? new Date().toISOString(),
  } as ProcessoItemCompleto;
  return base ? ({ ...base, ...novo } as ProcessoItemCompleto) : novo;
}

/** The corretor's row a status describes. */
export function linhaDoStatus(s: ProcessoStatus, r: ComandoResposta, base?: ProcessoItemStatus): ProcessoItemStatus {
  const novo = {
    visao: "status" as const, processo_id: r.processo_id, status: s.status ?? base?.status, progresso: s.progresso ?? null, imovel: { codigo: s.imovel.codigo, titulo: s.imovel.titulo },
    etapa_didatica: { rotulo: s.etapa_didatica.rotulo }, agora: s.agora ?? null, nao_vistos: s.nao_vistos, atualizado_em: ultimoEm(r) ?? base?.atualizado_em ?? new Date().toISOString(),
  } as ProcessoItemStatus;
  return base ? ({ ...base, ...novo } as ProcessoItemStatus) : novo;
}

/** The row an answer gives (null when the answer carries neither view). */
export function linhaDaResposta(r: ComandoResposta, quem: QuemVe, base?: ProcessoItem): ProcessoItem | null {
  if (r.ficha) return linhaDaFicha(r.ficha, r, quem, base?.visao === "completa" ? base : undefined);
  if (r.status) return linhaDoStatus(r.status, r, base?.visao === "status" ? base : undefined);
  return null;
}

// ---- where a row belongs ------------------------------------------------------------------------------------------
/** Is this row part of the list `filtro` selects? ("Minhas tarefas" = running + my turn, or the contract approval I may give.) */
export function pertence(filtro: FiltroLista, row: ProcessoItem, r: ComandoResposta, quem: QuemVe): boolean {
  if (r.ficha?.arquivado) return false;          // an archived case is in no list, whatever the filter
  const fim = ehEncerrado(codigoDoItem(row));
  if (filtro === "todos") return true;
  if (filtro === "encerrados") return fim;
  if (fim) return false;
  if (filtro === "abertos") return true;
  // comigo
  if (row.visao !== "completa") return false;
  if (r.ficha?.trilhas?.contrato?.subetapa?.codigo === "aguardando_aprovacao") return !!r.ficha.pode?.aprovar_minuta;
  return !!quem.euId && row.agora?.com_quem?.user_id === quem.euId;
}

/** The server's order key (rev8): stage in funnel order, nearest deadline inside it, no deadline after, ended last; newest movement breaks ties. */
function chaveDeOrdem(row: ProcessoItem): [number, number, string, number] {
  const codigo = codigoDoItem(row);
  const mov = Date.parse(row.visao === "completa" ? row.ultima_atividade_em : row.atualizado_em) || 0;
  if (ehEncerrado(codigo)) return [99, 0, "", -mov];
  const rank = Math.max(0, ORDEM_STATUS.indexOf(codigo));
  const prazo = (row.visao === "completa" ? row.proxima_acao?.prazo : null) ?? row.agora?.prazo ?? null;
  return [rank, prazo ? 0 : 1, prazo ?? "", -mov];
}
function comparar(a: ProcessoItem, b: ProcessoItem): number {
  const x = chaveDeOrdem(a), y = chaveDeOrdem(b);
  return x[0] - y[0] || x[1] - y[1] || x[2].localeCompare(y[2]) || x[3] - y[3];
}

/** Put the row at the place the server's order gives it: after the rows that sort before it, never inside another stage's run. */
function colocar(rows: ProcessoItem[], row: ProcessoItem): ProcessoItem[] {
  const resto = rows.filter((x) => x.processo_id !== row.processo_id);
  const at = resto.findIndex((x) => comparar(row, x) < 0);
  return at === -1 ? [...resto, row] : [...resto.slice(0, at), row, ...resto.slice(at)];
}

// ---- counters -----------------------------------------------------------------------------------------------------
const doUsuario = (row: ProcessoItem | undefined): string | null => row?.agora?.com_quem?.user_id ?? null;

function moverFacetas(f: Facetas | undefined, antes: ProcessoItem | undefined, depois: ProcessoItem | undefined): Facetas | undefined {
  if (!f) return f;
  let out = f;
  const ca = antes ? codigoDoItem(antes) : null;
  const cd = depois ? codigoDoItem(depois) : null;
  if (f.status && ca !== cd) {
    const mapa = new Map(f.status.map((s) => [s.codigo, { ...s }]));
    if (ca && mapa.has(ca)) mapa.get(ca)!.quantidade = Math.max(0, mapa.get(ca)!.quantidade - 1);
    if (cd) {
      const e = mapa.get(cd) ?? { codigo: cd, rotulo: depois?.status?.rotulo ?? STATUS[cd]?.rotulo ?? cd, quantidade: 0 };
      e.quantidade += 1;
      mapa.set(cd, e);
    }
    const lista = [...mapa.values()].filter((s) => s.quantidade > 0).sort((a, b) => ORDEM_STATUS.indexOf(a.codigo) - ORDEM_STATUS.indexOf(b.codigo));
    out = { ...out, status: lista };
  }
  const ua = doUsuario(antes), ud = doUsuario(depois);
  if (f.pessoas && ua !== ud) {
    const mapa = new Map(f.pessoas.map((p) => [p.user_id, { ...p }]));
    if (ua && mapa.has(ua)) mapa.get(ua)!.quantidade = Math.max(0, mapa.get(ua)!.quantidade - 1);
    if (ud) {
      const nome = depois?.agora?.com_quem?.nome ?? "";
      const e = mapa.get(ud) ?? { user_id: ud, nome, quantidade: 0 };
      e.quantidade += 1;
      mapa.set(ud, e);
    }
    out = { ...out, pessoas: [...mapa.values()].filter((p) => p.quantidade > 0) };
  }
  return out;
}

/**
 * `commit` of every list a command answer touches. `params` is the list's own key (filter, search, page size).
 *  - the row is in the list: patched, moved to its place, or taken out when it no longer belongs;
 *  - the row is not in the list: put in only when it belongs, the read is unsearched and the list is complete (a reopened case in
 *    "Em andamento") or it is "Encerrados" and the row sorts before the page's last row (a sale that just ended); any other partial
 *    page or a search is left to the settle refetch, which has the server's truth.
 */
export function aplicarNaLista(old: Lista | undefined, params: ListaParams | undefined, r: ComandoResposta, quem: QuemVe): Lista | undefined {
  if (!old || !params || !Array.isArray(old.data)) return old;
  const existente = old.data.find((x) => x.processo_id === r.processo_id);
  const novaLinha = linhaDaResposta(r, quem, existente);
  if (!novaLinha) return old;
  const completo = old.total <= old.data.length;
  // A partial page is a PREFIX of an ordered set: a row that sorts before the page's last row is inside it for certain (a sale that just
  // ended has the newest movement, so it heads "Encerrados"); one that sorts after it is beyond the page and is left to the settle refetch.
  // Only "Encerrados" is trusted with this: its key is the movement alone, while an open list's key also carries a deadline.
  const naPagina = completo || (params.filtro === "encerrados" && old.data.length > 0 && comparar(novaLinha, old.data[old.data.length - 1]!) < 0);
  const entra = !existente && naPagina && !params.q.trim() && pertence(params.filtro, novaLinha, r, quem);
  const fica = !existente || pertence(params.filtro, novaLinha, r, quem);
  if (!existente && !entra) return old;

  const antesNaLista = existente ? true : false;
  const depoisNaLista = fica;
  let data: ProcessoItem[];
  if (!depoisNaLista) data = old.data.filter((x) => x.processo_id !== r.processo_id);
  else if (!existente || codigoDoItem(existente) !== codigoDoItem(novaLinha)) data = colocar(old.data, novaLinha);
  else data = old.data.map((x) => (x.processo_id === r.processo_id ? novaLinha : x));

  const dTotal = (depoisNaLista ? 1 : 0) - (antesNaLista ? 1 : 0);
  const fimAntes = existente ? ehEncerrado(codigoDoItem(existente)) : false;
  const fimDepois = ehEncerrado(codigoDoItem(novaLinha));
  const c = old.meta.contadores;
  // `todos` counts the selection of the list (open ones, closed ones or both, by its filter); `encerrados` counts every ended case.
  const noEscopo = (fim: boolean, naLista: boolean) => (naLista && (params.filtro === "todos" || (params.filtro === "encerrados" ? fim : !fim)) ? 1 : 0);
  const minha = (row: ProcessoItem | undefined) => (row && !ehEncerrado(codigoDoItem(row)) && !!quem.euId && doUsuario(row) === quem.euId ? 1 : 0);
  const contadores = {
    ...c,
    todos: Math.max(0, c.todos + noEscopo(fimDepois, depoisNaLista) - noEscopo(fimAntes, antesNaLista)),
    ...(c.encerrados !== undefined && existente ? { encerrados: Math.max(0, c.encerrados + (fimDepois ? 1 : 0) - (fimAntes ? 1 : 0)) } : {}),
    ...(c.comigo !== undefined && existente ? { comigo: Math.max(0, c.comigo + (pertence("comigo", novaLinha, r, quem) ? 1 : 0) - minha(existente)) } : {}),
  };
  return {
    ...old, data, total: Math.max(0, old.total + dTotal),
    meta: { ...old.meta, contadores },
    ...(old.facetas ? { facetas: moverFacetas(old.facetas, existente, depoisNaLista ? novaLinha : undefined) } : {}),
  };
}
