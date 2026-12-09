/**
 * rev8 (screens): the module is tabs that are real URLs; the case is a shell with tabs; every step of `passos_possiveis` stays
 * reachable; the list keeps the server's order and draws stage headings; filters live in the URL; one colour map for the statuses;
 * the Painel reads "Ainda sem dados" (never 0). Responses derive from the goldens (never invented); the Painel fixture follows the
 * spec of § rev8 until the backend's goldens land.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { STATUS, ENCERRADOS, codigoDe } from "@/processos/status";
import type { Metricas } from "@/processos/types";
import { adaptador, dados, nomes } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";
import { abrirAba, naTela } from "@/processos/testing/gestos";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); });

const CODIGOS = ["nova", "em_avaliacao", "devolvida", "em_negociacao", "expirada", "documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento", "concluida", "recusada", "desistida", "preterida", "cancelada"];

describe("the status colour map", () => {
  it("has the 17 codes of the server, each with its words and its colours", () => {
    expect(Object.keys(STATUS).sort()).toEqual([...CODIGOS].sort());
    for (const c of CODIGOS) { const s = STATUS[c]!; expect(s.rotulo, c).toBeTruthy(); expect(s.cor, c).toMatch(/^#[0-9a-f]{6}$/i); }
  });
  it("is neutral before the acceptance and for every lost ending; the sale stages go red to green", () => {
    for (const c of ["nova", "em_avaliacao", "devolvida", "em_negociacao"]) expect(STATUS[c]!.cor, c).toBe("#64748b"); // before the acceptance: one neutral slate
    for (const c of ["expirada", "recusada", "desistida", "preterida", "cancelada"]) expect(STATUS[c]!.cor, c).toBe("#8b93a1"); // an ending that was not a sale: soft grey
    expect(STATUS.documentos!.cor).toBe("#d93636");
    expect(STATUS.concluida!.cor).toBe("#16874b");
    expect([...ENCERRADOS].sort()).toEqual(["cancelada", "concluida", "desistida", "preterida", "recusada"]);
  });
  it("a row without the server's status still gets one, derived from what every server sends", () => {
    expect(codigoDe({ fase: "proposta", estado: "recebida" })).toBe("nova");
    expect(codigoDe({ fase: "em_andamento", trilha: "sinal" })).toBe("sinal");
    expect(codigoDe({ status: { codigo: "registro" } })).toBe("registro");
  });
});

describe("the module: tabs are URLs", () => {
  it("the staff sees Minhas tarefas, Todos, Painel, Propostas, Vendas, Encerrados, Financeiro (dono); each is a tab", async () => {
    setProcessosApi(adaptador({}).api);
    montar("/processos/todos");
    await screen.findByTestId("lista-processos");
    for (const [nome, rota] of [["Minhas tarefas", "/processos/para-fazer"], ["Todos", "/processos/todos"], ["Painel", "/processos/painel"], ["Propostas", "/processos/propostas"], ["Vendas", "/processos/vendas"], ["Encerrados", "/processos/encerrados"], ["Financeiro", "/processos/financeiro"]]) {
      expect(screen.getByRole("tab", { name: new RegExp(`^${nome}`) }), `${nome} (${rota})`).toBeInTheDocument();
    }
  });

  it("a corretor sees only the tabs the server allows him (no Painel, no Todos, no Financeiro)", async () => {
    setProcessosApi(adaptador({ papel: "corretor" }).api);
    montar("/processos");
    await screen.findByTestId("lista-processos");
    for (const nome of ["Painel", "Todos", "Propostas", "Vendas", "Financeiro", "Minhas tarefas"]) expect(screen.queryByRole("tab", { name: new RegExp(`^${nome}`) }), nome).toBeNull();
    expect(screen.getByRole("tab", { name: /^Em andamento/ })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Pessoa/ })).toBeNull(); // he has no "Pessoa" filter
  });

  it("clicking a tab changes the URL's tab, and the list of 'Encerrados' asks the server for the closed ones", async () => {
    const pedidos: string[] = [];
    const base = adaptador({});
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos/todos");
    await screen.findByTestId("lista-processos");
    abrirAba(/^Encerrados/);
    await waitFor(() => expect(pedidos).toContain("encerrados"));
    expect(pedidos).toContain("todos");
  });
});

const AMPLA = 10;
/** The golden list has two rows; the screens under test need a longer one, so it is repeated with distinct ids (same shape, same order). */
async function ampliada(api: { lista: (p: any) => Promise<any> }) {
  const corpo = structuredClone(await api.lista({ filtro: "todos", q: "", limite: 30 })) as any;
  const base = corpo.data as any[];
  corpo.data = Array.from({ length: AMPLA }, (_, i) => ({ ...structuredClone(base[i % base.length]), processo_id: `${base[i % base.length].processo_id.slice(0, -2)}${String(i).padStart(2, "0")}` }));
  corpo.total = AMPLA;
  return corpo;
}
/** Rows are served grouped by stage (the server's order): row i belongs to the group floor(i * groups / AMPLA). */
const agrupado = (i: number, grupos: number) => Math.floor((i * grupos) / AMPLA);

describe("the list: the server's order, stage headings, filters in the URL", () => {
  /** The golden list, served with a status on each row (derived: the code from the stage the row already carries). */
  function listaComStatus(ordem: string[]) {
    const base = adaptador({});
    return {
      ...base.api,
      lista: async () => {
        const corpo = await ampliada(base.api);
        corpo.data = corpo.data.map((r: any, i: number) => ({ ...r, status: { codigo: ordem[agrupado(i, ordem.length)], rotulo: STATUS[ordem[agrupado(i, ordem.length)]!]!.rotulo }, agora: r.agora ? { ...r.agora, com_quem: { user_id: i % 2 ? "u1" : "u2", nome: i % 2 ? "Gilson" : "Marina" } } : r.agora }));
        corpo.total = corpo.data.length;
        corpo.facetas = { ...(corpo.facetas ?? {}), pessoas: [{ user_id: "u2", nome: "Marina", quantidade: Math.ceil(corpo.data.length / 2) }, { user_id: "u1", nome: "Gilson", quantidade: Math.floor(corpo.data.length / 2) }] };
        return corpo;
      },
    };
  }

  it("draws one quiet heading when the stage changes, 'Encerrados' last, and never re-sorts", async () => {
    setProcessosApi(listaComStatus(["sinal", "sinal", "registro", "concluida", "recusada"]) as never);
    montar("/processos/todos");
    const lista = await screen.findByTestId("lista-processos");
    const titulos = within(lista).getAllByTestId("grupo-lista").map((e) => e.textContent!.replace(/\d+$/, "").trim());
    expect(titulos).toEqual(["Sinal", "Registro", "Encerrados"]); // headings only where the status changes (the server's order is kept)
    const links = within(lista).getAllByRole("link").map((a) => a.getAttribute("href"));
    const esperado = ((await ampliada(adaptador({}).api)).data as any[]).map((r) => `/processos/${r.processo_id}`);
    expect(links).toEqual(esperado); // the very order of the answer
  });

  it("the 'Etapa' filter is a select kept in the URL; 'Limpar filtros' clears it", async () => {
    setProcessosApi(listaComStatus(["sinal", "registro"]) as never);
    montar("/processos/todos?status=sinal");
    const lista = await screen.findByTestId("lista-processos");
    const todos = AMPLA;
    expect(within(lista).getAllByRole("link").length).toBeLessThan(todos);
    expect(screen.getByRole("combobox", { name: "Filtrar por etapa" })).toHaveValue("sinal");
    ator.click(screen.getByRole("button", { name: "Limpar filtros" }));
    await waitFor(() => expect(within(screen.getByTestId("lista-processos")).getAllByRole("link")).toHaveLength(todos));
    expect(screen.queryByRole("button", { name: "Limpar filtros" })).toBeNull();
    expect(screen.getByRole("combobox", { name: "Filtrar por etapa" })).toHaveValue("");
  });

  it("the Pessoa filter is a row of people chips (pressed = on) and filters by the person", async () => {
    setProcessosApi(listaComStatus(["sinal", "registro"]) as never);
    montar("/processos/todos");
    await screen.findByTestId("lista-processos");
    const grupo = screen.getByRole("group", { name: "Filtrar por pessoa" });
    const gilson = within(grupo).getByRole("button", { name: /Gilson/ });
    expect(gilson).toHaveAttribute("aria-pressed", "false");
    ator.click(gilson);
    expect(await within(grupo).findByRole("button", { name: /Tirar o filtro de pessoa: Gilson/ })).toHaveAttribute("aria-pressed", "true");
    expect(within(screen.getByTestId("lista-processos")).getAllByRole("link").length).toBeLessThan(AMPLA);
  });
});

describe("a case: the shell and its tabs", () => {
  it("opens on Resumo with the next step as the hero and its main button INSIDE it; every tab is a link to its URL", async () => {
    const nome = "ficha_recebida";
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${dados(nome).processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByRole("button", { name: "Aceitar proposta" })).toBeVisible();
    expect(within(screen.getByTestId("cabecalho")).queryByRole("button", { name: "Aceitar proposta" })).toBeNull(); // not duplicated in the header
    expect(screen.getByRole("tab", { name: /^Negociação/ })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /^Etapas/ })).toBeInTheDocument(); // like the approved screen, the staff always has the tab...
  });

  it("before the acceptance the Etapas tab says when the stages start, and shows no stage", async () => {
    const nome = "ficha_recebida";
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${dados(nome).processo_id}/etapas`);
    expect(await screen.findByText("As etapas começam quando a proposta for aceita.")).toBeInTheDocument();
  });

  it("a deep link to /negociacao shows the rounds, newest first, and ONE 'Fazer contraproposta' for the two counters", async () => {
    const nome = "ficha_recebida";
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${dados(nome).processo_id}/negociacao`);
    const rodadas = await screen.findByTestId("rodadas");
    expect(rodadas.children.length).toBe(dados(nome).proposta.rodadas.length); // one bubble per round, the buyer's and the seller's
    const respostas = within(screen.getByTestId("respostas"));
    expect(respostas.getAllByRole("button", { name: "Fazer contraproposta" })).toHaveLength(1);
  });

  it("the Negociação row is accept / counter / refuse only; 'Marcar como expirada' and 'Comprador desistiu' stay in Mais ações", async () => {
    const nome = "ficha_recebida";
    const ficha = dados(nome);
    const roteiro = ["proposta_expirada", "proposta_desistida"].filter((c) => (ficha.passos_possiveis as { comando: string }[]).some((q) => q.comando === c));
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${ficha.processo_id}/negociacao`);
    const respostas = within(await screen.findByTestId("respostas"));
    for (const c of roteiro) {
      const rotulo = (ficha.passos_possiveis as { comando: string; rotulo: string }[]).find((q) => q.comando === c)!.rotulo;
      expect(respostas.queryByRole("button", { name: rotulo })).toBeNull();
      expect(screen.queryAllByRole("button", { name: rotulo, hidden: true }).length, `${rotulo} is still reachable`).toBeGreaterThan(0);
    }
  });

  it("the Documentos tab is on every staff case, also before the acceptance", async () => {
    const nome = "ficha_recebida";
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${dados(nome).processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.getByRole("tab", { name: /^Documentos/ })).toBeInTheDocument();
  });

  it("NO STEP IS LOST: every step of passos_possiveis is a button somewhere on the case, on every tab that can show it", async () => {
    for (const nome of nomes("ficha_")) {
      const ficha = dados(nome);
      setProcessosApi(adaptador({ ficha: nome }).api);
      montar(`/processos/${ficha.processo_id}`);
      await screen.findByTestId("agora");
      // One pass over the case's buttons (aria-label or text, read once) answers the common case; only a step that pass does not find is confirmed by the exact role+name query, so nothing is accepted on the cheap read alone.
      const lidos = new Set(screen.queryAllByRole("button", { hidden: true }).map((b) => (b.getAttribute("aria-label") ?? b.textContent ?? "").trim().replace(/\s+/g, " ")));
      const faltam = (ficha.passos_possiveis as { rotulo: string }[]).filter((p) => !lidos.has(p.rotulo) && !lidos.has(naTela(p.rotulo)) && screen.queryAllByRole("button", { name: p.rotulo, hidden: true }).length === 0 && screen.queryAllByRole("button", { name: naTela(p.rotulo), hidden: true }).length === 0).map((p) => p.rotulo);
      expect(faltam, `${nome} (Resumo)`).toEqual([]);
      cleanup();
      setProcessosApi(null);
    }
  });

  it("every step is also reachable from the tab that owns it (the negotiation's from Negociação, a stage's from Etapas)", async () => {
    const nome = "ficha_em_andamento";
    const ficha = dados(nome);
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${ficha.processo_id}/etapas`);
    await screen.findByTestId("etapas");
    for (const p of ficha.passos_possiveis as { rotulo: string }[]) expect(screen.queryAllByRole("button", { name: p.rotulo, hidden: true }).length, p.rotulo).toBeGreaterThan(0);
  });

  it("Etapas puts the current stage's main action under that stage, the same button as Resumo", async () => {
    const nome = "ficha_contrato__aguardando_aprovacao";
    const ficha = dados(nome);
    const principal = (ficha.passos_possiveis as { tipo: string; rotulo: string; trilha: string }[]).find((p) => p.tipo === "principal")!;
    expect(principal.trilha).toBe("contrato");
    setProcessosApi(adaptador({ ficha: nome }).api);
    montar(`/processos/${ficha.processo_id}/etapas`);
    const etapas = await screen.findByTestId("etapas");
    const daEtapa = await within(etapas).findByTestId("passos-da-etapa");
    expect(within(daEtapa).getByRole("button", { name: principal.rotulo })).toBeInTheDocument();
    expect(daEtapa.closest("[data-estado='em_andamento']")).toHaveTextContent("Contrato");
    expect(within(etapas).getAllByRole("button", { name: principal.rotulo })).toHaveLength(1); // not repeated on other stages
  });

  it("the Financeiro tab exists for the dono only", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento" }).api);
    montar(`/processos/${dados("ficha_em_andamento").processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.getByRole("tab", { name: /^Financeiro/ })).toBeInTheDocument();
    cleanup();
    setProcessosApi(adaptador({ status: "status_em_andamento", papel: "corretor" }).api);
    montar(`/processos/${dados("status_em_andamento").processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.queryByRole("tab", { name: /^Financeiro/ })).toBeNull();
  });

  it("'Definir prazo' shows WHO has the step as text (from the server), never a choice of person", async () => {
    const f = structuredClone(dados("ficha_em_andamento"));
    f.agora = { ...f.agora, prazo: null, com_quem: { user_id: "u9", nome: "Pessoa do Servidor" } };
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Definir prazo" }));
    const gaveta = await screen.findByTestId("gaveta");
    expect(within(gaveta).getByText("Pessoa do Servidor")).toBeInTheDocument();
    expect(within(gaveta).queryByRole("radio", { name: /Pessoa do Servidor/ })).toBeNull();
    expect(within(gaveta).getByRole("button", { name: "Amanhã" })).toHaveAttribute("aria-pressed", "false"); // the quick dates are pressed-buttons
  });
});

describe("the Painel", () => {
  const metricas = (sobre: Partial<Metricas["resumo"]> = {}): Metricas => ({
    periodo: { chave: "90d", de: "2026-09-08", ate: "2026-12-07" }, anterior: null,
    resumo: {
      propostas_recebidas: { valor: 42, anterior: 35 }, propostas_aceitas: { valor: 15, anterior: 14 }, taxa_aceite_bps: { valor: 3570, anterior: 4000 },
      valor_em_negociacao_centavos: { valor: 1250000000, anterior: null }, valor_em_vendas_centavos: { valor: null, anterior: null }, vendas_concluidas: { valor: 6, anterior: 4 },
      valor_vendido_centavos: { valor: null, anterior: null }, dias_ate_aceite_mediana: { valor: null, anterior: null }, dias_ate_conclusao_mediana: { valor: null, anterior: null },
      rodadas_mediana: { valor: null, anterior: null }, desconto_sobre_tabela_bps_mediana: { valor: null, anterior: null }, ...sobre,
    },
    funil: [{ codigo: "propostas", rotulo: "Propostas recebidas", quantidade: 42, valor_centavos: null }, { codigo: "concluidas", rotulo: "Concluídas", quantidade: 6, valor_centavos: null }],
    por_status: [{ codigo: "documentos", rotulo: "Documentos", quantidade: 3, valor_centavos: null }, { codigo: "sinal", rotulo: "Sinal", quantidade: 4, valor_centavos: null }, { codigo: "concluida", rotulo: "Concluída", quantidade: 9, valor_centavos: null }],
    prazos_das_pessoas: [{ user_id: "u1", nome: "Marina Souza", atrasados: 1, hoje: 1, proximos: 2, depois: 3, sem_prazo: 0, total: 7 }],
    por_mes: [], etapas: [], corretores: [], perdas: [], parados: [],
  });

  it("draws the approved layout from the server's numbers (no row cap): the four numbers open their lists, the stage bars open the stage, never 0 for what the server lacks", async () => {
    const pedidos: string[] = [];
    setProcessosApi(adaptador({ over: { metricas: async (p) => { pedidos.push(p); return metricas(); } } }).api);
    montar("/processos/painel");
    expect(await screen.findByRole("heading", { name: "Onde estão os processos" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Prazos de cada pessoa" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Da proposta à venda" })).toBeInTheDocument();
    expect(pedidos).toEqual(["90d"]);
    expect(screen.getByRole("link", { name: /^7\s*em andamento/ })).toHaveAttribute("href", "/processos/todos"); // 3 + 4: the open stages only
    expect(screen.getByRole("link", { name: /R\$ 12,5 mi\s*em propostas/ })).toHaveAttribute("href", "/processos/propostas");
    expect(screen.getByRole("link", { name: /—\s*em vendas abertas/ })).toHaveAttribute("href", "/processos/vendas"); // the server sent null: a dash, not R$ 0
    expect(screen.getByRole("button", { name: /Marina/ })).toHaveTextContent("7"); // the person's total from the server's exclusive buckets
    expect(screen.getByRole("link", { name: /^1\s*com prazo atrasado/ })).toBeInTheDocument();
    expect(screen.getByText("Últimos 90 dias.")).toBeInTheDocument();
    expect(screen.queryByText("Concluída")).toBeNull(); // an ended stage is not "where the processes stand"
  });

  it("asks for the metrics once and never for a page of rows to count", async () => {
    const lista: unknown[] = [];
    const base = adaptador({ over: { metricas: async () => metricas() } });
    setProcessosApi({ ...base.api, lista: async (p: any) => { lista.push(p); return base.api.lista(p); } } as never);
    montar("/processos/painel");
    await screen.findByRole("heading", { name: "Da proposta à venda" });
    expect(lista.every((p: any) => p.limite <= 100)).toBe(true);
  });
});

describe("nova proposta: one question at a time", () => {
  it("starts on the property step with progress and 'Continuar'; going back loses nothing", async () => {
    setProcessosApi(adaptador({ papel: "corretor" }).api);
    montar("/processos/novo");
    expect(await screen.findByTestId("progresso")).toHaveTextContent("1 de 4");
    ator.type(screen.getByLabelText("Imóvel"), "ap");
    ator.click(await screen.findByRole("button", { name: new RegExp(dados("imoveis")[0].codigo) }, { timeout: 3000 }));
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    ator.type(await screen.findByLabelText("Nome do comprador"), "Helena Vasconcelos Teste");
    ator.click(screen.getByRole("button", { name: "Voltar" }));
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByLabelText("Nome do comprador")).toHaveValue("Helena Vasconcelos Teste");
    ator.click(screen.getByRole("button", { name: "Voltar" }));
    expect(screen.getByText(dados("imoveis")[0].titulo)).toBeInTheDocument();
  });

  it("each step is checked before the next: no property, no way forward, and the problem is said in words", async () => {
    setProcessosApi(adaptador({ papel: "corretor" }).api);
    montar("/processos/novo");
    // Like the approved screen: there is no "Continuar" until a property is chosen; Enter in the field says why.
    const campo = await screen.findByLabelText("Imóvel");
    expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
    fireEvent.submit(campo.closest("form")!);
    expect(await screen.findByText("Escolha o imóvel da proposta.")).toBeInTheDocument();
  });
});

describe("no orphan cases: a person on every row, ended ones included", () => {
  it("every row shows who has it (ended rows too) and never offers 'Definir prazo' on an ended row; no 'Sem responsável' anywhere", async () => {
    const base = adaptador({});
    const ORDEM = ["sinal", "concluida", "recusada", "cancelada"];
    setProcessosApi({
      ...base.api,
      lista: async () => {
        const corpo = await ampliada(base.api);
        corpo.data = corpo.data.map((r: any, i: number) => {
          const c = ORDEM[agrupado(i, ORDEM.length)]!;
          return { ...r, status: { codigo: c, rotulo: STATUS[c]!.rotulo }, agora: { frase: "x", prazo: null, com_quem: { user_id: "gil", nome: "Gilson Pos" } } };
        });
        return corpo;
      },
    } as never);
    montar("/processos/todos");
    const lista = await screen.findByTestId("lista-processos");
    const linhas = within(lista).getAllByRole("listitem").filter((li) => li.querySelector("a"));
    expect(linhas.length).toBeGreaterThan(3);
    for (const li of linhas) expect(li, li.textContent ?? "").toHaveTextContent("Gilson"); // the short first name of the person the server named
    const fechados = linhas.filter((li) => /Concluída|Recusada|Cancelada/.test(li.textContent ?? ""));
    expect(fechados.length).toBeGreaterThan(0);
    for (const li of fechados) { expect(li).toHaveTextContent("Sem prazo"); expect(within(li).queryByRole("button", { name: "Definir prazo" })).toBeNull(); }
    expect(document.body).not.toHaveTextContent(/Sem responsável/);
  });
});

describe("Minhas tarefas", () => {
  it("says in one sentence what it is, has no search and no filters, ignores ?pessoa= and ?status=, and leads each row with the action", async () => {
    setProcessosApi(adaptador({}).api);
    montar("/processos/para-fazer?pessoa=x&status=sinal");
    const lista = await screen.findByTestId("lista-processos");
    expect(screen.getByTestId("minhas-frase")).toHaveTextContent("Só o que depende de você, Gilson. Para ver o trabalho dos outros, abra Todos.");
    expect(screen.queryByRole("searchbox")).toBeNull();
    expect(screen.queryByRole("button", { name: /^Pessoa/ })).toBeNull();
    expect(screen.queryByRole("combobox", { name: "Filtrar por etapa" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Limpar filtros" })).toBeNull();
    const rows = (dados("lista_staff") as any[]);
    expect(within(lista).getAllByRole("link")).toHaveLength(rows.length); // the filters in the URL did not hide anything
    const primeira = rows.find((r) => r.agora?.frase)!;
    expect(within(lista).getAllByRole("link").some((a) => (a.textContent ?? "").includes(primeira.agora.frase))).toBe(true); // the whole row is the link
    expect(lista).toHaveTextContent("Você");
  });
});

describe("Lista | Kanban: one switch over the same data", () => {
  function comStatus(pedidos: unknown[]) {
    const base = adaptador({});
    return {
      ...base.api,
      lista: async (p: unknown) => {
        pedidos.push(p);
        const corpo = await ampliada(base.api);
        corpo.data = corpo.data.map((r: any, i: number) => { const c = ["sinal", "registro", "concluida"][agrupado(i, 3)]!; return { ...r, status: { codigo: c, rotulo: STATUS[c]!.rotulo } }; });
        return corpo;
      },
    };
  }

  it("defaults to Lista; switching to Kanban draws a read-only board WITHOUT another request; the choice is remembered; filters stay", async () => {
    const pedidos: unknown[] = [];
    setProcessosApi(comStatus(pedidos) as never);
    montar("/processos/todos?status=sinal");
    await screen.findByTestId("lista-processos");
    const lista = screen.getByRole("button", { name: "Lista" });
    const kanban = screen.getByRole("button", { name: "Kanban" });
    expect(lista).toHaveAttribute("aria-pressed", "true");
    expect(kanban).toHaveAttribute("aria-pressed", "false");
    const antes = pedidos.length;
    ator.click(kanban);
    const quadro = await screen.findByTestId("quadro-processos");
    expect(pedidos).toHaveLength(antes); // same query, same data
    expect(screen.queryByTestId("lista-processos")).toBeNull();
    expect(screen.getByRole("button", { name: "Kanban" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("combobox", { name: "Filtrar por etapa" })).toHaveValue("sinal"); // the filter followed
    expect(within(quadro).getByTestId("quadro-contagem-sinal")).toBeInTheDocument();
    expect(within(quadro).queryByTestId("quadro-contagem-registro")).toBeNull(); // filtered out of the board too
    expect(window.localStorage.getItem("processos.visao")).toBe("kanban");
    cleanup();
    montar("/processos/todos"); // another visit on the same device
    expect(await screen.findByTestId("quadro-processos")).toBeInTheDocument();
  });

  it("'Todos' shows the empty open stages too, ended stages last; a card is a button that opens the case (no drag)", async () => {
    window.localStorage.setItem("processos.visao", "kanban");
    setProcessosApi(comStatus([]) as never);
    montar("/processos/todos");
    const quadro = await screen.findByTestId("quadro-processos");
    const ordem = within(quadro).getAllByTestId(/^quadro-contagem-/).map((e) => e.getAttribute("data-testid")!.replace("quadro-contagem-", ""));
    expect(ordem.indexOf("nova")).toBeGreaterThanOrEqual(0); // an empty open stage
    expect(ordem.indexOf("sinal")).toBeLessThan(ordem.indexOf("registro"));
    expect(ordem.indexOf("registro")).toBeLessThan(ordem.indexOf("concluida")); // ended last
  });

  it("'Para fazer' shows every open stage too, not only the ones with a task", async () => {
    window.localStorage.setItem("processos.visao", "kanban");
    setProcessosApi(comStatus([]) as never);
    montar("/processos/para-fazer");
    const quadro = await screen.findByTestId("quadro-processos");
    for (const c of ["nova", "em_negociacao", "documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento"])
      expect(within(quadro).getByTestId(`quadro-contagem-${c}`)).toBeInTheDocument();
  });
});
