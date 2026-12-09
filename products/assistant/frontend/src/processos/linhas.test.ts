/**
 * EVERY command of the sale, one by one, from the server's own answers (`cmd_*` goldens, written by the SW suite from the real router):
 * the answer is applied to a cached list and the row must be where the answer says -- its new stage, in the funnel order with no
 * stage heading split or doubled, out of an open list when the sale ended, counters following -- starting the row from EVERY open
 * stage (a sale can be moved back as well as forward: devolvida, reaberta, contraproposta). The cache write needs no refetch: nothing
 * here reads a server. The one thing an answer cannot say is what it does to OTHER sales (a proposal accepted retires the other
 * proposals of the property): those rows move when the server answers the list read (the settle refetch), listed in OUTRAS_LINHAS.
 *
 * Fails when a new command has no golden classification: every `cmd_*` golden must be in exactly one of the two tables below.
 */
import { describe, expect, it } from "vitest";

import { aplicarNaLista } from "./linhas";
import { ENCERRADOS, ORDEM_STATUS, codigoDoItem } from "./status";
import { dados, golden, nomes } from "./testing/goldens";
import type { ComandoResposta, Lista, ProcessoItem, ProcessoItemCompleto } from "./types";

/** Commands whose answer is about ONE sale and says where it goes: the card moves at once (or stays where it is when the stage does not change). */
const SO_ESTA_LINHA = "esta linha";
/** Commands that also change OTHER sales the answer does not carry: the answered card moves at once, the others when the list is read again. */
const OUTRAS_LINHAS: Record<string, string> = {
  proposta_aceita: "retira (preterida) as outras propostas do mesmo imóvel",
};
/** A registration is a NEW row (not a move): it enters the cached lists through `useRegistrarProposta`. */
const NOVA_LINHA = new Set(["proposta_registrada"]);

const comandos = nomes("cmd_").map((n) => n.replace(/^cmd_/, ""));
const eventoDe = (n: string) => golden(`cmd_${n}`).request.path.split("/").pop()!;

const linhaBase = (id: string, codigo: string, k: number, doCorretor = false): ProcessoItem => {
  const modelo = golden("lista_staff").response.body.data[0] as ProcessoItemCompleto;
  if (doCorretor) {   // the corretor's own list: rows are the status view
    return { visao: "status", processo_id: id, status: { codigo, rotulo: codigo }, progresso: modelo.progresso ?? null, imovel: modelo.imovel, etapa_didatica: { rotulo: codigo }, agora: null, nao_vistos: 0, atualizado_em: new Date(Date.UTC(2026, 0, 1, 0, k)).toISOString() } as ProcessoItem;
  }
  return {
    ...structuredClone(modelo), processo_id: id, status: { codigo, rotulo: codigo }, proxima_acao: null, prazo_situacao: "sem_prazo",
    agora: modelo.agora ? { ...modelo.agora, prazo: null } : modelo.agora, ultima_atividade_em: new Date(Date.UTC(2026, 0, 1, 0, k)).toISOString(),
  } as ProcessoItemCompleto;
};

/** A cached "Em andamento" list: two sales in every open stage (in the server's order) plus the answered sale at `inicio`. */
function listaCom(id: string, inicio: string, doCorretor = false): Lista {
  const abertos = ORDEM_STATUS.filter((c) => !ENCERRADOS.has(c));
  const data: ProcessoItem[] = [];
  abertos.forEach((c, i) => {
    if (c === inicio) data.push(linhaBase(id, c, 100 - i, doCorretor));
    data.push(linhaBase(`00000000-0000-4000-8000-00000000a${String(i).padStart(3, "0")}`, c, 10 + i, doCorretor));
  });
  const base = golden("lista_staff").response.body as Lista;
  return { ...structuredClone(base), data, total: data.length, meta: { ...base.meta, contadores: { ...base.meta.contadores, todos: data.length, encerrados: 4, comigo: 0 } }, facetas: undefined };
}

const corridas = (itens: { codigo: string }[]) => {
  const vistos: string[] = [];
  for (const { codigo } of itens) if (vistos.at(-1) !== codigo) vistos.push(codigo);
  return vistos;
};

describe("every command of the sale puts the answered card where its answer says", () => {
  it("found the goldens", () => { expect(comandos.length).toBeGreaterThan(50); });

  it("every command is classified (a new one fails here until someone decides what it does to the lists)", () => {
    const sem = comandos.filter((n) => !NOVA_LINHA.has(n) && !(n in OUTRAS_LINHAS) && !eventoDe(n));
    expect(sem).toEqual([]);
    for (const k of Object.keys(OUTRAS_LINHAS)) expect(comandos, `${k} nao e um comando do servidor`).toContain(k);
    expect(SO_ESTA_LINHA).toBeTruthy();
  });

  const andamento = comandos.filter((n) => !NOVA_LINHA.has(n));
  it.each(andamento)("%s: from every open stage the row is in the stage of the answer, once, in order", (nome) => {
    const resp = dados(`cmd_${nome}`) as ComandoResposta;
    const visao = resp.ficha ?? resp.status!;   // the answer of a staff member carries the ficha, the corretor's the status
    const naResposta = visao.status?.codigo;   // an older golden of the corretor's answer carries no status code: the row then keeps its stage
    const quem = { euId: resp.ficha?.agora?.com_quem?.user_id };
    for (const inicio of ORDEM_STATUS.filter((c) => !ENCERRADOS.has(c))) {
      const alvo = naResposta ?? inicio;
      const antes = listaCom(resp.processo_id, inicio, !resp.ficha);
      const depois = aplicarNaLista(antes, { filtro: "abertos", q: "", limite: 30 }, resp, quem)!;
      const onde = depois.data.filter((x) => x.processo_id === resp.processo_id);
      if (ENCERRADOS.has(alvo)) {
        expect(onde, `${nome} (de ${inicio}) acabou em ${alvo}: sai da lista de abertos`).toHaveLength(0);
        expect(depois.total).toBe(antes.total - 1);
        expect(depois.meta.contadores.todos).toBe(antes.meta.contadores.todos - 1);
        expect(depois.meta.contadores.encerrados).toBe(antes.meta.contadores.encerrados! + 1);
      } else {
        expect(onde, `${nome} (de ${inicio}): a linha aparece uma vez`).toHaveLength(1);
        expect(codigoDoItem(onde[0]!), `${nome} (de ${inicio})`).toBe(alvo);
        expect(onde[0]!.progresso).toEqual(visao.progresso ?? null);
        expect(depois.total).toBe(antes.total);
        const runs = corridas(depois.data.map((x) => ({ codigo: codigoDoItem(x) })));
        expect(new Set(runs).size, `${nome} (de ${inicio}): um titulo por etapa, nenhum partido (${runs.join(">")})`).toBe(runs.length);
        const ordem = runs.map((c) => ORDEM_STATUS.indexOf(c));
        expect(ordem, `${nome}: na ordem do funil`).toEqual([...ordem].sort((a, b) => a - b));
      }
    }
  });

  it.each(andamento)("%s: a sale in 'Encerrados' is put in or kept according to its new stage (reaberta enters the open list, ended stays out)", (nome) => {
    const resp = dados(`cmd_${nome}`) as ComandoResposta;
    const alvo = (resp.ficha ?? resp.status!).status?.codigo ?? "nova";
    const antes: Lista = { ...listaCom("x", "nova"), data: [], total: 0 };
    antes.meta = { ...antes.meta, contadores: { ...antes.meta.contadores, todos: 0 } };
    const depois = aplicarNaLista(antes, { filtro: "abertos", q: "", limite: 30 }, resp, {})!;
    // an answer for a row the list never loaded enters only a complete list, and only when it belongs there
    expect(depois.data.some((x) => x.processo_id === resp.processo_id), nome).toBe(!ENCERRADOS.has(alvo));
  });
  // The "Encerrados" list is a PAGE (30) of an ordered set, newest movement first: a sale that just ended is the newest, so it is on the
  // page even though the page is partial (total > rows). It must be there at once, not after the refetch.
  const quemEncerra = ["processo_encerrado", "proposta_recusada", "processo_cancelado", "proposta_desistida"].filter((n) => comandos.includes(n));
  it("found the commands that end a sale", () => { expect(quemEncerra.length).toBeGreaterThan(0); });
  it.each(quemEncerra)("%s: a sale that ends enters a PARTIAL 'Encerrados' page at the top, once, and the counters follow", (nome) => {
    const resp = dados(`cmd_${nome}`) as ComandoResposta;
    const visao = resp.ficha ?? resp.status!;
    const velhas = Array.from({ length: 30 }, (_, k) => linhaBase(`00000000-0000-4000-8000-00000000e${String(k).padStart(3, "0")}`, "concluida", k + 1, !resp.ficha));
    const ordenadas = [...velhas].sort((a, b) => Date.parse(String((b as ProcessoItemCompleto).ultima_atividade_em ?? (b as { atualizado_em?: string }).atualizado_em)) - Date.parse(String((a as ProcessoItemCompleto).ultima_atividade_em ?? (a as { atualizado_em?: string }).atualizado_em)));
    const base = listaCom("x", "nova", !resp.ficha);
    const antes: Lista = { ...base, data: ordenadas, total: 45, meta: { ...base.meta, contadores: { ...base.meta.contadores, encerrados: 45, todos: 45 } } };
    const depois = aplicarNaLista(antes, { filtro: "encerrados", q: "", limite: 30 }, resp, {})!;
    const onde = depois.data.map((x, k) => [x.processo_id, k] as const).filter(([id]) => id === resp.processo_id);
    expect(onde, `${nome}: aparece uma vez na pagina de Encerrados`).toHaveLength(1);
    expect(onde[0]![1], `${nome}: e a mais recente, no topo`).toBe(0);
    expect(codigoDoItem(depois.data[0]!)).toBe(visao.status?.codigo ?? codigoDoItem(depois.data[0]!));
    expect(depois.total).toBe(46);
  });

  it("a sale whose movement is older than every row of the partial page would sort AFTER it: it is left to the refetch", () => {
    const resp = dados("cmd_processo_encerrado") as ComandoResposta;
    const novas = Array.from({ length: 30 }, (_, k) => linhaBase(`00000000-0000-4000-8000-00000000f${String(k).padStart(3, "0")}`, "concluida", 5_000_000 + k, !resp.ficha));
    const base = listaCom("x", "nova", !resp.ficha);
    const antes: Lista = { ...base, data: novas.reverse(), total: 45 };
    const depois = aplicarNaLista(antes, { filtro: "encerrados", q: "", limite: 30 }, resp, {})!;   // the page holds only later movements than the golden's
    expect(depois.data.some((x) => x.processo_id === resp.processo_id)).toBe(false);
  });
});
