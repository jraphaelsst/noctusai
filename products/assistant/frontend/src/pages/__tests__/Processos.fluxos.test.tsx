/**
 * Behaviour of the screens (rev8 shell) against goldens: the main button inside the next-step card, confirmation before a risky step, the contract file in one
 * action, the phone-code refusal, refusals next to the button, Nova proposta. Responses come from `processos/__goldens__` only;
 * where a case needs a different arrangement, it is DERIVED from a golden (reordered / one field changed), never invented.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi, type ProcessosApi } from "@/processos/api";
import { adaptador, dados, golden, recusa } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";
import { abrirDetalhes, abrirPasso, conferirERegistrar, irAoPagamento, pagarFinanciado } from "@/processos/testing/gestos";
import { reais } from "@/processos/format";
import { toast } from "sonner";

const forma = (v: unknown): unknown =>
  Array.isArray(v) ? (v.length ? [forma(v[0])] : []) : v && typeof v === "object"
    ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, forma((v as Record<string, unknown>)[k])])) : v === null ? "null" : typeof v;

beforeEach(() => { vi.mocked(toast.error).mockClear(); });
afterEach(() => { cleanup(); setProcessosApi(null); });

/** A golden ficha with its steps put in another order (the server decides the order; this makes the case we need to see). */
function comPassosPrimeiro(nome: string, comandos: string[]) {
  const f = structuredClone(dados(nome));
  f.passos_possiveis.sort((a: any, b: any) => (comandos.includes(b.comando) ? 1 : 0) - (comandos.includes(a.comando) ? 1 : 0));
  f.passos_possiveis.forEach((p: any, i: number) => { if (p.tipo !== "perigo") p.tipo = i === 0 ? "principal" : "secundario"; }); // ONE principal, the first
  return f;
}
/** A golden ficha served as another one (the adapter answers `GET /{id}` with it). */
const servir = (f: any): Partial<ProcessosApi> => ({ ficha: async () => f });

describe("a case: the big button", () => {
  it("shows ONE main button INSIDE the next-step card; the other steps sit in 'Mais ações'; the case has tabs", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_recebida" }).api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByText("Proposta recebida, esperando a avaliação.")).toBeInTheDocument();
    expect(within(agora).getByRole("button", { name: "Aceitar proposta" })).toBeVisible(); // the server's `principal` step
    const menu = document.getElementById("mais-acoes")!;
    // The answers to the proposal sit beside the main button in the card (the approved screen); the dangerous one stays in the menu.
    expect(within(agora).getByRole("button", { name: "Começar a avaliar", hidden: true })).toBeInTheDocument();
    expect(within(menu).getByRole("button", { name: "Recusar a proposta", hidden: true })).toBeInTheDocument();
    expect(screen.getAllByRole("tab").some((l) => /^Negociação/.test(l.textContent ?? ""))).toBe(true);
  });

  it("accepting a proposal never goes out on one click: a drawer says what is accepted, 'Cancelar' sends nothing, 'Sim, aceitar' sends the golden body", async () => {
    const nome = "ficha_em_avaliacao";
    const ficha = dados(nome);
    const rodadas = ficha.proposta.rodadas as { rodada_n: number; composicao: { valor_proposto_centavos: number } }[];
    const ultimo = rodadas.reduce((a, b) => (b.rodada_n > a.rodada_n ? b : a)).composicao.valor_proposto_centavos;
    expect(ficha.passos_possiveis.find((p: any) => p.comando === "proposta_aceita").confirmar).toBeTruthy(); // the backend still ships its sentence
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${ficha.processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Aceitar proposta" }));
    const gaveta = await screen.findByTestId("gaveta");
    expect(within(gaveta).getByRole("heading", { name: "Aceitar a proposta?" })).toBeInTheDocument();
    expect((gaveta.textContent ?? "").replace(/\s/g, " ")).toContain(`${ficha.imovel.titulo} por ${reais(ultimo).replace(/\s/g, " ")}`);
    expect(within(gaveta).queryByText(/Tem certeza/)).toBeNull();
    expect(chamadas).toHaveLength(0);
    ator.click(within(gaveta).getByRole("button", { name: "Cancelar" }));
    await waitFor(() => expect(screen.queryByTestId("gaveta")).toBeNull());
    expect(chamadas).toHaveLength(0);
    ator.click(screen.getByRole("button", { name: "Aceitar proposta" }));
    ator.click(await screen.findByRole("button", { name: "Sim, aceitar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toEqual({ expected_version: dados(nome).versao });
  });

  it("a dangerous step without a `confirmar` sentence keeps the generic 'Tem certeza?' and sends the reason where the server said", async () => {
    const f = structuredClone(dados("ficha_recebida")); // the same golden with the additive field removed (an older server)
    for (const p of f.passos_possiveis) delete p.confirmar;
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida", over: servir(f) });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    const form = await abrirPasso("Recusar a proposta");
    expect(within(form).getByText(/Tem certeza/)).toBeInTheDocument();
    ator.click(screen.getByRole("button", { name: /Sim, recusar/ }));
    expect(await within(form).findByText("Preencha este campo.")).toBeInTheDocument(); // the reason is required: nothing sent
    expect(chamadas).toHaveLength(0);
    ator.type(within(form).getByLabelText("Motivo"), "Valor abaixo do combinado");
    ator.click(screen.getByRole("button", { name: /Sim, recusar/ }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ motivo: "Valor abaixo do combinado" });
  });

  it("a refusal stays next to the button, in words, with 'Atualizar' when the case changed; no toast", async () => {
    const g = golden("err_versao_desatualizada");
    const { api } = adaptador({ ficha: "ficha_recebida", over: { comando: async () => { throw recusa(g.response.status, g.response.body); } } });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Aceitar proposta" }));
    ator.click(await screen.findByRole("button", { name: "Sim, aceitar" }));
    const alerta = await screen.findByRole("alert");
    expect(alerta).toHaveTextContent(g.response.body.detail);
    expect(within(alerta).getByRole("button", { name: "Atualizar" })).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });

  it("when the main step is blocked for another reason, it says what is missing and the first open step takes the big button", async () => {
    const f = comPassosPrimeiro("ficha_contrato__aguardando_aprovacao", ["registro_protocolado"]);
    setProcessosApi(adaptador({ ficha: "ficha_contrato__aguardando_aprovacao", over: servir(f) }).api);
    montar(`/processos/${f.processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByText(/Ainda não dá para continuar/).closest("p")).toHaveTextContent("Falta assinar o contrato de compra e venda.");
    expect(within(agora).getAllByRole("button", { name: "Aprovar o contrato" })[0]).toBeVisible();
  });

  it("when the contract step is blocked only by its missing file, the big button is 'Enviar contrato': pick, send, register in one action", async () => {
    const f = comPassosPrimeiro("ficha_contrato__em_redacao", ["minuta_enviada_para_aprovacao"]);
    const { api, chamadas } = adaptador({ ficha: "ficha_contrato__em_redacao", over: { ...servir(f), minuta: async () => ({ ...dados("minuta"), versoes: [] }) } });
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const agora = await screen.findByTestId("agora");
    const botao = await within(agora).findByRole("button", { name: /Enviar contrato/ });
    expect(botao).toBeVisible();
    const arquivo = within(agora).getByLabelText(/Escolher o arquivo/);
    fireEvent.change(arquivo, { target: { files: [new File(["%PDF-1.4"], "contrato.pdf", { type: "application/pdf" })] } });
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "versao")).toHaveLength(1));
    expect(chamadas.find((c) => c.tipo === "upload")!.body).toMatchObject({ parte: "venda", tipo: "contrato", trilha: "contrato", nome: "contrato.pdf", mime: "application/pdf" });
    const versao = chamadas.find((c) => c.tipo === "versao")!;
    expect(Object.keys(versao.body).sort()).toEqual(["documento_id", "expected_version"]);
    expect(await screen.findAllByText(/Pronto: “contrato\.pdf” é a nova versão do contrato/)).not.toHaveLength(0);
  });

  it("approving the contract asks for no phone code: nothing is said about it before, and the click sends the approval", async () => {
    const nome = "ficha_contrato__aguardando_aprovacao";
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${dados(nome).processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).queryByText(/código de 6 números|aplicativo de segurança/)).toBeNull();
    ator.click(within(agora).getByRole("button", { name: "Aprovar o contrato" }));
    const form = within(agora).queryByRole("form", { name: "Aprovar o contrato" });
    if (form) fireEvent.submit(form);
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(screen.queryByRole("dialog", { name: /Confirme que é você/ })).toBeNull();
    expect(toast.error).not.toHaveBeenCalled();
  });

  it("the approval body carries the golden's `versao_n` default, not a typed number", async () => {
    const nome = "ficha_contrato__aguardando_aprovacao";
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${dados(nome).processo_id}`);
    const agora = await screen.findByTestId("agora");
    ator.click(within(agora).getByRole("button", { name: "Aprovar o contrato" }));
    const form = within(agora).queryByRole("form", { name: "Aprovar o contrato" });
    if (form) fireEvent.submit(form);
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const padrao = dados(nome).passos_possiveis.find((p: any) => p.comando === "minuta_aprovada").pede[0].padrao;
    expect(chamadas[0]!.body).toEqual({ expected_version: dados(nome).versao, trilha: "contrato", versao_n: padrao });
    expect(forma(chamadas[0]!.body)).toEqual(forma(golden("cmd_minuta_aprovada").request.body));
  });
});

describe("the list", () => {
  it("a corretor never asks the server for the staff filter 'comigo' (it answers 422 filtro_invalido): his tab is 'Em andamento' and he has no 'Minhas tarefas'", async () => {
    const pedidos: string[] = [];
    const base = adaptador({ papel: "corretor" });
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos");
    await screen.findByTestId("lista-processos");
    expect(screen.queryByRole("tab", { name: /Minhas tarefas/ })).toBeNull();
    expect(pedidos).not.toContain("comigo");
    expect(pedidos).toContain("abertos");
  });

  it("the staff starts on 'Minhas tarefas' (the server's `comigo`)", async () => {
    const pedidos: string[] = [];
    const base = adaptador({});
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos");
    await screen.findByTestId("lista-processos");
    expect(pedidos[0]).toBe("comigo");
    expect(screen.getByRole("tab", { name: /Minhas tarefas/ })).toHaveAttribute("aria-selected", "true");
  });
});

describe("a case: roles and sections", () => {
  it("the Financeiro section exists for the dono only; the role comes from GET /eu", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento" }).api);
    montar(`/processos/${dados("ficha_em_andamento").processo_id}`);
    expect(await screen.findByRole("tab", { name: /^Financeiro/ })).toBeInTheDocument();
    cleanup();
    setProcessosApi(adaptador({ status: "status_em_andamento", papel: "corretor" }).api);
    montar(`/processos/${dados("status_em_andamento").processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.queryByRole("tab", { name: /^Financeiro/ })).toBeNull();
  });

  it("a comment sends the golden's body: text, who may read, expected_version, no empty `trilha`", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_em_andamento" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_em_andamento").processo_id}/atividade`);
    const caixa = await screen.findByLabelText("Escreva um recado");
    ator.type(caixa, "O contrato está em preparo.");
    ator.click(screen.getByLabelText("A equipe e o corretor"));
    ator.click(screen.getByRole("button", { name: "Enviar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.evento).toBe("comentario_adicionado");
    expect(forma(chamadas[0]!.body)).toEqual(forma(golden("cmd_comentario_adicionado").request.body));
    expect(chamadas[0]!.body).toMatchObject({ texto: "O contrato está em preparo.", visibilidade: "status" });
  });
});

describe("nova proposta", () => {
  // The golden request carries valida_ate 2026-12-17 and the form refuses a
  // validity in the past, so the suite pins "today" before that day. Only Date
  // is faked: the async waits keep real timers.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-10T12:00:00-03:00"));
  });
  afterEach(() => { vi.useRealTimers(); });

  async function preencher() {
    await irAoPagamento();
    await pagarFinanciado("100000000");
    ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
    ator.type(await screen.findByLabelText("Entrada"), "15000000");
    ator.choose(screen.getByLabelText("Quando a entrada é paga"), "na_assinatura");
    fireEvent.click(screen.getByLabelText("Sim"));
    ator.type(await screen.findByLabelText("Valor do FGTS"), "5000000");
    abrirDetalhes();
    fireEvent.click(screen.getByRole("button", { name: /Adicionar validade/ }));
    ator.type(await screen.findByLabelText("A proposta vale até"), "17/12/2026");
    fireEvent.click(screen.getByRole("button", { name: /Adicionar observação/ }));
    ator.type(await screen.findByLabelText("Observações"), "Aceita mobília");
  }

  it("an empty step is refused in words, nothing is sent, and the first field gets the focus", async () => {
    const { api, chamadas } = adaptador({});
    setProcessosApi(api);
    montar("/processos/novo");
    // Like the approved screen: there is no "Continuar" until a property is chosen; Enter in the field says why.
    const campo = await screen.findByLabelText("Imóvel");
    expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
    fireEvent.submit(campo.closest("form")!);
    expect(await screen.findByText("Escolha o imóvel da proposta.")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByLabelText("Imóvel")).toHaveFocus());
    expect(chamadas).toHaveLength(0);
  });

  it("registers with the shape of the golden request (balance calculated, no valor_tabela_centavos), options from the catalogue", async () => {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await preencher();
    expect(screen.getByTestId("saldo")).toHaveTextContent(/750\.000,00/);
    await conferirERegistrar();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const esperado = golden("cmd_proposta_registrada").request.body as any;
    // This test mounts the form with no lead; `caso_id` rides only on the lead path (asserted in Processos.corretorDoLead.test.tsx).
    const { caso_id: _caso, ...semLead } = esperado;
    expect(forma(chamadas[0]!.body)).toEqual(forma(semLead));
    expect(chamadas[0]!.body).toMatchObject({ forma: esperado.forma, composicao: esperado.composicao, validade: esperado.validade, condicoes: esperado.condicoes });
    expect(JSON.stringify(chamadas[0]!.body)).not.toContain("valor_tabela_centavos");
  });

  it("a server 422 (golden) says what happened next to the button and raises no toast", async () => {
    const g = golden("err_campo_invalido");
    const { api } = adaptador({ papel: "corretor", over: { registrar: async () => { throw recusa(g.response.status, g.response.body); } } });
    setProcessosApi(api);
    montar("/processos/novo");
    await preencher();
    await conferirERegistrar();
    expect(await screen.findByRole("alert")).toHaveTextContent("Confira os campos marcados."); // the golden detail names a wire field: not shown
    expect(toast.error).not.toHaveBeenCalled();
  });
});

describe("the financing bank (agente financeiro)", () => {
  it("a financed proposal cannot advance without a bank, nor with 'Outro' and no name; the field is called 'Banco (agente financeiro)'", async () => {
    setProcessosApi(adaptador({ papel: "corretor" }).api);
    montar("/processos/novo");
    await irAoPagamento();
    ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
    fireEvent.click(screen.getByLabelText(/^Financiado/));
    expect(screen.getByRole("group", { name: "Qual banco? (agente financeiro)" })).toBeInTheDocument();
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Escolha o banco.")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("Outro"));
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Diga qual é o banco.")).toBeInTheDocument();
  });

  it("paying cash hides and drops the bank: nothing of it is sent", async () => {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await irAoPagamento();
    await pagarFinanciado("100000000", false);
    fireEvent.click(screen.getByLabelText(/^À vista/));
    expect(screen.queryByRole("group", { name: "Qual banco? (agente financeiro)" })).toBeNull();
    await conferirERegistrar();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const comp = (chamadas[0]!.body as any).composicao;
    expect(comp).not.toHaveProperty("banco");
    expect(comp.saldo.via).toBe("escritura");
  });

  it("a financed proposal sends the bank and shows it in Conferir", async () => {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await irAoPagamento();
    await pagarFinanciado("100000000", false);
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const conferir = await screen.findByTestId("conferir");
    expect(within(conferir).getByText("Banco (agente financeiro)")).toBeInTheDocument();
    expect(conferir).toHaveTextContent("Caixa");
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).composicao.banco).toBe("caixa");
  });

  it("the case's Resumo shows 'Agente financeiro', every round shows the bank, and a changed bank is visible between rounds", async () => {
    const f = structuredClone(dados("ficha_em_andamento"));
    f.proposta.rodadas.at(-1).composicao.banco = "itau";
    f.proposta.ultima = f.proposta.rodadas.at(-1);
    f.proposta.composicao_aceita = f.proposta.ultima.composicao;
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(agora).toHaveTextContent("Banco (agente financeiro)");
    expect(agora).toHaveTextContent("Itaú");
    cleanup();
    montar(`/processos/${f.processo_id}/negociacao`);
    const bancos = await screen.findAllByTestId("rodada-banco");
    expect(bancos.length).toBe(f.proposta.rodadas.length);
    expect(bancos.at(-1)).toHaveTextContent("Banco: Itaú (antes: Caixa)");
  });

  it("the corretor's view shows the agreed bank (valores), an old 'outro' without a name reads 'Outro banco', and the staff reads the accepted composition", async () => {
    const st = structuredClone(dados("status_em_andamento"));
    setProcessosApi(adaptador({ status: "status_em_andamento", papel: "corretor", over: { status: async () => st } }).api);
    montar(`/processos/${st.processo_id}`);
    expect(await screen.findByTestId("agora")).toHaveTextContent("Banco (agente financeiro)");
    expect(screen.getByTestId("agora")).toHaveTextContent("Caixa");
    cleanup();
    st.valores = { ...st.valores, banco: "outro", banco_texto: null };
    setProcessosApi(adaptador({ status: "status_em_andamento", papel: "corretor", over: { status: async () => st } }).api);
    montar(`/processos/${st.processo_id}`);
    expect(await screen.findByTestId("agora")).toHaveTextContent("Outro banco");
    cleanup();
    const f = structuredClone(dados("ficha_em_andamento"));
    f.proposta.composicao_aceita = { ...f.proposta.ultima.composicao, banco: "inter" }; // what was accepted wins over the latest round
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    expect(await screen.findByTestId("agora")).toHaveTextContent("Inter");
  });

  it("a cash proposal shows no bank anywhere", async () => {
    const f = structuredClone(dados("ficha_em_andamento"));
    for (const r of f.proposta.rodadas) { r.composicao.saldo.via = "escritura"; delete r.composicao.banco; }
    f.proposta.ultima = f.proposta.rodadas.at(-1);
    f.proposta.composicao_aceita = f.proposta.ultima.composicao;
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(agora).not.toHaveTextContent("Banco (agente financeiro)");
  });
});

describe("the corretor of a staff proposal is chosen in Conferir", () => {
  it("a staff user cannot register without one: the error is on the Conferir step (never back on step 1); choosing one sends it", async () => {
    const { api, chamadas } = adaptador({ over: { equipe: async () => [{ user_id: "00000000-0000-4000-8000-0000000000a1", nome: "Ana Corretora", corretor: true, ativo: true }] as never } });
    setProcessosApi(api);
    montar("/processos/novo");
    await irAoPagamento();
    await pagarFinanciado("100000000", false);
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const registrar = await screen.findByRole("button", { name: "Registrar proposta" });
    await waitFor(() => expect(registrar).toBeEnabled());
    ator.click(registrar);
    expect(await screen.findByText("Escolha o corretor da proposta.")).toBeInTheDocument();
    expect(screen.getByTestId("conferir")).toBeInTheDocument(); // still on the last step
    expect(chamadas).toHaveLength(0);
    fireEvent.click(screen.getByLabelText("Ana Corretora"));
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).corretor_user_id).toBe("00000000-0000-4000-8000-0000000000a1");
  });
});
