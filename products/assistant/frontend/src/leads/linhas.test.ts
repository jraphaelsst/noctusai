/**
 * EVERY command of the lead module, from the server's own answers (`cmd_*` goldens): applied to a cached "Todos" list the lead is in the
 * situation the answer says (so its board column is that one), once, and out of "Todos" when it ended; reopened it is in "Encerrados" no more.
 *
 * Fails when the module gets a command nobody classified: the table below must name exactly the commands the goldens carry
 * (the 15 of the server's `pre_venda/catalogo.py`).
 */
import { describe, expect, it } from "vitest";

import { aplicarNaListaLeads } from "./linhas";
import { dados, golden, nomes } from "./testing/goldens";
import type { AbaLead, CasoLead, ItemLead, ListaLeads, ParamsLista } from "./types";

/** What each command does to the cached lists. "move" = the answer carries the new situation; "fica" = the lead stays where it is. */
const COMANDOS: Record<string, "move" | "fica"> = {
  designar: "move", marcar_visita: "move", visita_resultado: "move", continuar_conversa: "move", marcar_sem_resposta: "move", cliente_respondeu: "move",
  tentar_depois: "move", encerrar: "move", reabrir: "move", registrar_proposta: "move", pedir_credito: "move", credito_ja_aprovado: "fica", aprovar_credito: "fica", recusar_credito: "move", conferir: "move", anotar: "fica", salvar_perfil: "fica", definir_passo: "fica", remarcar: "fica",
};
const SITUACOES: ItemLead["situacao"][] = ["novo", "com_corretor", "conversando", "sem_resposta", "visita_marcada", "visitou", "credito", "conferir", "proposta"];

const comandoDe = (g: string) => golden(g).request.path.split("/").pop()!;
const goldens = nomes("cmd_");

const params = (aba: AbaLead): ParamsLista => ({ aba, q: "", situacao: "", corretor: "", limite: 30 });

function listaCom(id: string, inicio: ItemLead["situacao"]): ListaLeads {
  const base = golden("lista_busca").response.body as ListaLeads;
  const modelo = base.itens[0] as ItemLead;
  const itens: ItemLead[] = [{ ...modelo, id: "00000000-0000-4000-8000-0000000000f1", situacao: "novo" }, { ...modelo, id, situacao: inicio }, { ...modelo, id: "00000000-0000-4000-8000-0000000000f2", situacao: "proposta" }];
  return { ...structuredClone(base), itens, cursor: null, contagens: { abas: { tarefas: 1, todos: 3, encerrados: 2 }, situacoes: { ...base.contagens.situacoes, [inicio]: (base.contagens.situacoes[inicio] ?? 0) + 1 } } };
}

describe("every command of the lead module is classified", () => {
  it("the table names exactly the commands the server answers with a golden", () => {
    expect([...new Set(goldens.map(comandoDe))].sort()).toEqual(Object.keys(COMANDOS).sort());
  });

  it.each(goldens)("%s: the lead is in the situation of the answer, once, and the counters follow", (nome) => {
    const c = dados(nome) as CasoLead;
    const cmd = comandoDe(nome);
    for (const inicio of SITUACOES) {
      const antes = listaCom(c.id, inicio);
      const depois = aplicarNaListaLeads(antes, params("todos"), c)!;
      const onde = depois.itens.filter((x) => x.id === c.id);
      if (c.situacao === "encerrado") {
        expect(onde, `${cmd} (de ${inicio}) encerrou: sai de Todos`).toHaveLength(0);
        expect(depois.contagens.abas.encerrados).toBe(antes.contagens.abas.encerrados + (inicio === "encerrado" ? 0 : 1));
        expect(depois.contagens.abas.todos).toBe(antes.contagens.abas.todos - 1);
      } else {
        expect(onde, `${cmd} (de ${inicio}): a linha aparece uma vez`).toHaveLength(1);
        expect(onde[0]!.situacao).toBe(c.situacao);
        const soma = (l: ListaLeads) => Object.values(l.contagens.situacoes).reduce((t, n) => t + n, 0);
        expect(soma(depois), "a soma das colunas nao muda quando o lead so troca de coluna").toBe(soma(antes));
      }
    }
  });

  it("a lead reopened from 'Encerrados' leaves that tab and one ended from 'Todos' enters it (a complete list)", () => {
    const reaberto = dados("cmd_reabrir") as CasoLead;
    const enc = { ...listaCom(reaberto.id, "encerrado"), itens: [{ ...(golden("lista_encerrados").response.body as ListaLeads).itens[0]!, id: reaberto.id }] };
    expect(aplicarNaListaLeads(enc, params("encerrados"), reaberto)!.itens).toHaveLength(0);
    const fechado = dados("cmd_encerrar") as CasoLead;
    const vazia: ListaLeads = { ...listaCom(fechado.id, "novo"), itens: [] };
    const comFechado = aplicarNaListaLeads(vazia, params("encerrados"), fechado)!;
    expect(comFechado.itens.map((x) => x.id)).toEqual([fechado.id]);
    // the header counts the card the board now draws
    expect(comFechado.contagens.situacoes.encerrado).toBe(vazia.contagens.situacoes.encerrado + 1);
    expect(comFechado.contagens.abas.encerrados).toBe(vazia.contagens.abas.encerrados + 1);
    expect(comFechado.contagens.abas.todos).toBe(vazia.contagens.abas.todos - 1);
    // and a reopened lead entering "Todos" is counted there, and no longer among the ended
    const vaziaTodos: ListaLeads = { ...listaCom(reaberto.id, "novo"), itens: [] };
    const comReaberto = aplicarNaListaLeads(vaziaTodos, params("todos"), reaberto)!;
    expect(comReaberto.itens.map((x) => x.id)).toEqual([reaberto.id]);
    expect(comReaberto.contagens.situacoes[reaberto.situacao]).toBe(vaziaTodos.contagens.situacoes[reaberto.situacao] + 1);
    expect(comReaberto.contagens.abas.todos).toBe(vaziaTodos.contagens.abas.todos + 1);
  });

  it("a reopened lead enters a PARTIAL 'Todos' page when it sorts before the page's last row, in its place; an older one is left to the refetch", () => {
    // The org has more open leads than one page: the read has a cursor. The page is a prefix of the order "newest first".
    const reaberto = dados("cmd_reabrir") as CasoLead;
    const modelo = golden("lista_busca").response.body as ListaLeads;
    const linha = (id: string, entrou_em: string): ItemLead => ({ ...(modelo.itens[0] as ItemLead), id, situacao: "novo", entrou_em });
    const nova = "2026-12-08T10:00:00+00:00", meio = "2026-12-08T09:00:00+00:00", velha = "2026-12-01T09:00:00+00:00";
    const pagina = (): ListaLeads => ({ ...structuredClone(modelo), cursor: "3", itens: [linha("a", "2026-12-08T11:00:00+00:00"), linha("b", meio), linha("c", "2026-12-07T09:00:00+00:00")] });
    const recente = { ...reaberto, reentrada_em: null, entrou_em: nova };
    expect(aplicarNaListaLeads(pagina(), params("todos"), recente)!.itens.map((x) => x.id)).toEqual(["a", reaberto.id, "b", "c"]);
    const antiga = { ...reaberto, reentrada_em: null, entrou_em: velha };
    expect(aplicarNaListaLeads(pagina(), params("todos"), antiga)!.itens.map((x) => x.id)).toEqual(["a", "b", "c"]);
  });
});
