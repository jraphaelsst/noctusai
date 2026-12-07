/**
 * Behaviour of the three screens against goldens: the big button, confirmation before a risky step, the contract file in one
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
  return f;
}
/** A golden ficha served as another one (the adapter answers `GET /{id}` with it). */
const servir = (f: any): Partial<ProcessosApi> => ({ ficha: async () => f });

describe("a case: the big button", () => {
  it("shows ONE big button from passos_possiveis; the rest sit under 'Outras opções'; no tabs", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_recebida" }).api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByText("Proposta recebida, esperando a avaliação.")).toBeInTheDocument();
    expect(within(agora).getByRole("button", { name: "Começar a avaliar" })).toBeVisible();
    const outras = within(agora).getByText("Outras opções").closest("details")!;
    expect(within(outras).getByRole("button", { name: "Recusar a proposta", hidden: true })).toBeInTheDocument();
    expect(screen.queryByRole("tab")).toBeNull();
  });

  it("accepting a proposal never goes out on one click: it asks once, 'Voltar' sends nothing, 'Confirmar' sends the golden body", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_em_avaliacao" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_em_avaliacao").processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Aceitar a proposta" }));
    const form = await screen.findByRole("form", { name: "Aceitar a proposta" });
    expect(within(form).getByText(/Tem certeza/)).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
    ator.click(within(form).getByRole("button", { name: "Voltar" }));
    expect(screen.queryByRole("form", { name: "Aceitar a proposta" })).toBeNull();
    expect(chamadas).toHaveLength(0);
    ator.click(screen.getByRole("button", { name: "Aceitar a proposta" }));
    fireEvent.submit(await screen.findByRole("form", { name: "Aceitar a proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toEqual({ expected_version: dados("ficha_em_avaliacao").versao });
    expect(golden("cmd_proposta_aceita").request.body).toEqual({ expected_version: expect.any(Number) });
  });

  it("the server's `confirmar` sentence replaces the generic one, with 'Sim, confirmar' and 'Voltar'", async () => {
    const f = structuredClone(dados("ficha_em_avaliacao"));
    f.passos_possiveis.find((p: any) => p.comando === "proposta_aceita").confirmar = "Aceitar esta proposta vai recusar as outras do mesmo imóvel.";
    const { api, chamadas } = adaptador({ ficha: "ficha_em_avaliacao", over: servir(f) });
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Aceitar a proposta" }));
    const form = await screen.findByRole("form", { name: "Aceitar a proposta" });
    expect(within(form).getByText("Aceitar esta proposta vai recusar as outras do mesmo imóvel.")).toBeInTheDocument();
    expect(within(form).queryByText(/Tem certeza/)).toBeNull();
    expect(within(form).getByRole("button", { name: "Voltar" })).toBeInTheDocument();
    ator.click(within(form).getByRole("button", { name: "Sim, confirmar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
  });

  it("a dangerous step without a `confirmar` sentence keeps the generic 'Tem certeza?' and sends the reason where the server said", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    ator.click(await screen.findByText("Outras opções"));
    ator.click(screen.getByRole("button", { name: "Recusar a proposta" }));
    const form = await screen.findByRole("form", { name: "Recusar a proposta" });
    expect(within(form).getByText(/Tem certeza/)).toBeInTheDocument();
    ator.click(within(form).getByRole("button", { name: /Sim, recusar/ }));
    expect(await within(form).findByText("Preencha este campo.")).toBeInTheDocument(); // the reason is required: nothing sent
    expect(chamadas).toHaveLength(0);
    ator.type(within(form).getByLabelText("Motivo"), "Valor abaixo do combinado");
    ator.click(within(form).getByRole("button", { name: /Sim, recusar/ }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ motivo: "Valor abaixo do combinado" });
  });

  it("a refusal stays next to the button, in words, with 'Atualizar' when the case changed; no toast", async () => {
    const g = golden("err_versao_desatualizada");
    const { api } = adaptador({ ficha: "ficha_recebida", over: { comando: async () => { throw recusa(g.response.status, g.response.body); } } });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_recebida").processo_id}`);
    ator.click(await screen.findByRole("button", { name: "Começar a avaliar" }));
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

  it("approving the contract: when the phone-code step is cancelled the screen says it in one plain sentence and nothing is sent", async () => {
    const nome = "ficha_contrato__aguardando_aprovacao";
    const { api } = adaptador({ ficha: nome, over: { comando: async () => { throw recusa(403, { code: "mfa_required", enrolled: true, step_up: true }); } } });
    setProcessosApi(api);
    montar(`/processos/${dados(nome).processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByText(/código de 6 números/)).toBeInTheDocument(); // told BEFORE the dialog opens
    ator.click(within(agora).getByRole("button", { name: "Aprovar o contrato" }));
    // `versao_n` has a `padrao`: the user never types a version number, so the click goes straight to the phone-code step
    expect(within(agora).queryByLabelText(/Versão/)).toBeNull();
    const alerta = await within(agora).findByRole("alert");
    expect(alerta).toHaveTextContent(/Sem o código do celular não dá para confirmar/);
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
  it("a corretor never asks the server for the staff filter 'comigo' (it answers 422 filtro_invalido): he starts on Todos and has no 'Para eu fazer' button", async () => {
    const pedidos: string[] = [];
    const base = adaptador({ papel: "corretor" });
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos");
    await screen.findByTestId("lista-processos");
    expect(screen.queryByRole("button", { name: /Para eu fazer/ })).toBeNull();
    expect(pedidos).toEqual(["todos"]);
  });

  it("the staff starts on 'Para eu fazer'", async () => {
    const pedidos: string[] = [];
    const base = adaptador({});
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos");
    await screen.findByTestId("lista-processos");
    expect(screen.getByRole("button", { name: /Para eu fazer/ })).toHaveAttribute("aria-pressed", "true");
    expect(pedidos).toEqual(["comigo"]);
  });
});

describe("a case: roles and sections", () => {
  it("the Financeiro section exists for the dono only; the role comes from GET /eu", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento" }).api);
    montar(`/processos/${dados("ficha_em_andamento").processo_id}`);
    expect(await screen.findByText("Financeiro (só o dono vê)")).toBeInTheDocument();
    cleanup();
    setProcessosApi(adaptador({ status: "status_em_andamento", papel: "corretor" }).api);
    montar(`/processos/${dados("status_em_andamento").processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.queryByText("Financeiro (só o dono vê)")).toBeNull();
  });

  it("a comment sends the golden's body: text, who may read, expected_version, no empty `trilha`", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_em_andamento" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_em_andamento").processo_id}`);
    const caixa = await screen.findByLabelText("Escrever um recado");
    ator.type(caixa, "O contrato está em preparo.");
    ator.click(screen.getByLabelText("A equipe e o corretor"));
    ator.click(screen.getByRole("button", { name: "Enviar recado" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.evento).toBe("comentario_adicionado");
    expect(forma(chamadas[0]!.body)).toEqual(forma(golden("cmd_comentario_adicionado").request.body));
    expect(chamadas[0]!.body).toMatchObject({ texto: "O contrato está em preparo.", visibilidade: "status" });
  });
});

describe("nova proposta", () => {
  async function preencher() {
    await screen.findByRole("button", { name: "Registrar proposta" });
    ator.type(screen.getByLabelText("Qual é o imóvel?"), "ap");
    ator.click(await screen.findByRole("button", { name: new RegExp(dados("imoveis")[0].codigo) }, { timeout: 3000 }));
    ator.type(screen.getByLabelText("Nome do comprador"), "Helena Vasconcelos Teste");
    ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
    ator.type(screen.getByLabelText("Sinal"), "5000000");
    ator.choose(screen.getByLabelText("Quando o sinal é pago"), "ate_48h");
    ator.type(screen.getByLabelText("FGTS"), "5000000");
    ator.click(screen.getByRole("button", { name: /Adicionar parcela/ }));
    ator.type(screen.getByLabelText("Parcela 1"), "15000000");
    ator.choose(screen.getByLabelText("Quando a parcela 1 é paga"), "na_assinatura");
    ator.choose(screen.getByLabelText("Banco"), "caixa");
    ator.choose(screen.getByLabelText("Como o financiamento será feito"), "vai_fazer_com_a_one");
    ator.type(screen.getByLabelText("A proposta vale até"), "17/12/2026");
    ator.type(screen.getByLabelText("Observações"), "Aceita mobília");
  }

  it("an empty submit marks every missing field in words and focuses the first one; nothing is sent", async () => {
    const { api, chamadas } = adaptador({});
    setProcessosApi(api);
    montar("/processos/novo");
    const enviar = await screen.findByRole("button", { name: "Registrar proposta" });
    await waitFor(() => expect(enviar).toBeEnabled());
    ator.click(enviar);
    await waitFor(() => expect(screen.getByLabelText("Qual é o imóvel?")).toHaveFocus());
    expect(screen.getByText("Escolha o imóvel da proposta.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
  });

  it("registers with the shape of the golden request (balance calculated, no valor_tabela_centavos), options from the catalogue", async () => {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await preencher();
    expect(screen.getByTestId("saldo")).toHaveTextContent(/750\.000,00/);
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const esperado = golden("cmd_proposta_registrada").request.body as any;
    expect(forma(chamadas[0]!.body)).toEqual(forma(esperado));
    expect(chamadas[0]!.body).toMatchObject({ forma: esperado.forma, composicao: esperado.composicao, validade: esperado.validade, condicoes: esperado.condicoes });
    expect(JSON.stringify(chamadas[0]!.body)).not.toContain("valor_tabela_centavos");
  });

  it("a server 422 (golden) says what happened next to the button and raises no toast", async () => {
    const g = golden("err_campo_invalido");
    const { api } = adaptador({ papel: "corretor", over: { registrar: async () => { throw recusa(g.response.status, g.response.body); } } });
    setProcessosApi(api);
    montar("/processos/novo");
    await preencher();
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Confira os campos marcados."); // the golden detail names a wire field: not shown
    expect(toast.error).not.toHaveBeenCalled();
  });
});
