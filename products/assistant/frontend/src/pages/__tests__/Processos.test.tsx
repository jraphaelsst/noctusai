/**
 * The three screens of Processos de venda (rev6), rendered from SW-golden-shaped responses (`processos/__fixtures__`): the list,
 * one case (AGORA card, buttons only from `passos_possiveis`, role only from GET /eu), and Nova proposta. Every write body the
 * screen builds is asserted by deep equality; a refusal is asserted to stay next to its button; no global read toast.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { createQueryClient } from "@noctusai/lib";
import ProcessosLista from "../processos/ProcessosLista";
import ProcessoFicha from "../processos/ProcessoFicha";
import RegistrarProposta from "../processos/RegistrarProposta";
import { setProcessosApi } from "@/processos/api";
import { FX, golden, recusa } from "@/processos/__fixtures__/adapter";
import { montarCorpo } from "@/processos/components/Passos";
import { toast } from "sonner";

const P = FX.fichaRecebida.processo_id;

/** The few gestures these tests need, over fireEvent (the product does not depend on user-event). */
const ator = () => ({
  click: async (el: Element) => { fireEvent.click(el); },
  type: async (el: Element, texto: string) => { fireEvent.change(el, { target: { value: texto } }); },
  selectOptions: async (el: Element, valor: string) => { fireEvent.change(el, { target: { value: valor } }); },
});

function mount(path: string) {
  const qc = createQueryClient(); // the seed's real client: its global "Erro ao carregar dados" toast is what must stay silent
  qc.setDefaultOptions({ queries: { retry: false, staleTime: 0 } });
  render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/processos" element={<ProcessosLista />} />
          <Route path="/processos/novo" element={<RegistrarProposta />} />
          <Route path="/processos/:id" element={<ProcessoFicha />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return qc;
}

beforeEach(() => {
  vi.mocked(toast.error).mockClear();
});
afterEach(() => {
  cleanup();
  setProcessosApi(null);
});

describe("lista", () => {
  it("shows a skeleton, then a card per case with 'Agora', 'Com' and the deadline in words; late is said in words", async () => {
    setProcessosApi(golden().api);
    mount("/processos");
    expect(screen.getByRole("status")).toBeInTheDocument();
    const list = await screen.findByTestId("lista-processos");
    expect(within(list).getByText("Casa 5 — Granja Viana")).toBeInTheDocument();
    expect(within(list).getByText(/Avaliar a proposta de R\$ 800\.000,00/)).toBeInTheDocument();
    expect(within(list).getByText("Gilson")).toBeInTheDocument();
    expect(within(list).getByText("Atrasado")).toBeInTheDocument();
    expect(within(list).getByRole("link")).toHaveAttribute("href", `/processos/${P}`);
    for (const nome of ["Para eu fazer", "Todos", "Encerrados"]) expect(screen.getByRole("button", { name: new RegExp(nome) })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Nova proposta/ })).toHaveAttribute("href", "/processos/novo");
    expect(screen.getByLabelText("Procurar um processo")).toBeInTheDocument(); // a visible label, not a placeholder
  });

  it("an org the module does not serve gets one calm screen: no skeleton left, no error toast", async () => {
    setProcessosApi(golden({ over: { lista: async () => { throw recusa(403, { code: "org_sem_processos", detail: "x" }); } } }).api);
    mount("/processos");
    expect(await screen.findByText("Esta organização não usa Processos de venda")).toBeInTheDocument();
    expect(screen.queryByRole("status")).toBeNull();
    expect(toast.error).not.toHaveBeenCalled();
  });

  it("a failed read says so in words with a retry button and raises NO global toast", async () => {
    setProcessosApi(golden({ over: { lista: async () => { throw recusa(500, {}); } } }).api);
    mount("/processos");
    expect(await screen.findByText(/Não consegui carregar esta página/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Tentar de novo" })).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });
});

describe("processo", () => {
  it("shows the AGORA card with ONE big button from passos_possiveis; the others sit under 'Outras opções'", async () => {
    setProcessosApi(golden().api);
    mount(`/processos/${P}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).getByText(/Avaliar a proposta de R\$ 800\.000,00/)).toBeInTheDocument();
    expect(within(agora).getByRole("button", { name: "Aceitar a proposta" })).toBeInTheDocument();
    const outras = within(agora).getByText("Outras opções").closest("details")!;
    expect(within(outras).getByRole("button", { name: "Recusar a proposta", hidden: true })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "Casa 5 — Granja Viana" })).toBeInTheDocument();
    expect(screen.queryByRole("tab")).toBeNull(); // no tabs
  });

  it("accepting asks only what the server asks, focuses the first wrong field, then sends the exact body and refreshes the card from the answer", async () => {
    const user = ator();
    const { api, chamadas } = golden();
    setProcessosApi(api);
    mount(`/processos/${P}`);
    await user.click(await screen.findByRole("button", { name: "Aceitar a proposta" }));
    const form = await screen.findByRole("form", { name: "Aceitar a proposta" });
    await user.click(within(form).getByRole("button", { name: "Confirmar" }));
    const como = within(form).getByLabelText("Como será pago");
    await waitFor(() => expect(como).toHaveFocus());
    expect(within(form).getByText("Escolha uma opção.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);

    await user.selectOptions(como, "financiado");
    await user.click(within(form).getByRole("button", { name: "Confirmar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ tipo: "comando", evento: "proposta_aceita" });
    expect(chamadas[0]!.body).toEqual({
      expected_version: 3,
      modalidade: "financiado",
      composicao: {
        valor_proposto_centavos: 80000000,
        sinal: { valor_centavos: 2000000, vencimento: "ate_24h" },
        entradas: [],
        fgts_centavos: 0,
        saldo: { valor_centavos: 78000000, via: "financiamento_bancario" },
        banco: "itau",
        origem_financiamento: "ja_aprovado_fora",
      },
    });
    expect(chamadas[0]!.body).not.toHaveProperty("valor_tabela_centavos");
    // the answer already carries the refreshed case: the card changes without another read
    expect(await screen.findByText(/Esperar o comprador pagar o sinal/)).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Sinal foi pago" }).length).toBeGreaterThan(0);
    expect(screen.getByText(/Pronto: aceitar a proposta/)).toBeInTheDocument();
  });

  it("a dangerous step asks 'Tem certeza?' and sends the reason where the server said (motivo)", async () => {
    const user = ator();
    const { api, chamadas } = golden();
    setProcessosApi(api);
    mount(`/processos/${P}`);
    await user.click(await screen.findByText("Outras opções"));
    await user.click(screen.getByRole("button", { name: "Recusar a proposta" }));
    const form = await screen.findByRole("form", { name: "Recusar a proposta" });
    expect(within(form).getByText(/Tem certeza/)).toBeInTheDocument();
    await user.type(within(form).getByLabelText("Por que está recusando"), "Valor abaixo do combinado");
    await user.click(within(form).getByRole("button", { name: /Sim, recusar a proposta/ }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ evento: "proposta_recusada", body: { expected_version: 3, motivo: "Valor abaixo do combinado" } });
  });

  it("a refusal stays next to the button, in words, with 'Atualizar' when the case changed; no toast", async () => {
    const user = ator();
    const { api } = golden({ over: { comando: async () => { throw recusa(409, { code: "versao_desatualizada" }); } } });
    setProcessosApi(api);
    mount(`/processos/${P}`);
    await user.click(await screen.findByText("Outras opções"));
    await user.click(screen.getByRole("button", { name: "Recusar a proposta" }));
    const form = await screen.findByRole("form", { name: "Recusar a proposta" });
    await user.type(within(form).getByLabelText("Por que está recusando"), "x");
    await user.click(within(form).getByRole("button", { name: /Sim, recusar/ }));
    const alerta = await screen.findByRole("alert");
    expect(alerta).toHaveTextContent(/mudou enquanto você mexia nele/);
    expect(within(alerta).getByRole("button", { name: "Atualizar" })).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });

  it("the Financeiro section exists for the dono only; the role comes from GET /eu", async () => {
    setProcessosApi(golden().api);
    mount(`/processos/${P}`);
    expect(await screen.findByText("Financeiro (só o dono vê)")).toBeInTheDocument();
    cleanup();
    setProcessosApi(golden({ papel: "corretor" }).api);
    mount(`/processos/${P}`);
    await screen.findByTestId("agora");
    expect(screen.queryByText("Financeiro (só o dono vê)")).toBeNull();
    expect(screen.getByText(/Aguardando a avaliação da ONE/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Aceitar a proposta" })).toBeNull(); // not offered => not drawn
  });

  it("montarCorpo puts each answer where `onde` says", () => {
    const passo = FX.fichaAndamento.passos_possiveis[0] as never;
    expect(montarCorpo(passo, { valor_pago_centavos: 2000000, data_pagamento: "2026-12-07" })).toEqual({
      trilha: "sinal",
      data: { valor_pago_centavos: 2000000, data_pagamento: "2026-12-07" },
    });
  });
});

describe("nova proposta", () => {
  it("an empty submit marks every missing field in words and focuses the first one; nothing is sent", async () => {
    const user = ator();
    const { api, chamadas } = golden();
    setProcessosApi(api);
    mount("/processos/novo");
    const enviar = await screen.findByRole("button", { name: "Registrar proposta" });
    await waitFor(() => expect(enviar).toBeEnabled()); // enabled once the catalogue (banks, due dates) has loaded
    await user.click(enviar);
    const busca = screen.getByLabelText("Qual é o imóvel?");
    await waitFor(() => expect(busca).toHaveFocus());
    expect(screen.getByText("Escolha o imóvel da proposta.")).toBeInTheDocument();
    expect(screen.getByText("Digite o nome do comprador.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
  });

  it("registers with the exact body: balance calculated, no valor_tabela_centavos, corretor preselected to himself", async () => {
    const user = ator();
    const { api, chamadas } = golden();
    setProcessosApi(api);
    mount("/processos/novo");
    await screen.findByRole("button", { name: "Registrar proposta" });
    await user.type(screen.getByLabelText("Qual é o imóvel?"), "Casa 5");
    await user.click(await screen.findByRole("button", { name: /Casa 5 — Granja Viana · CA0005/ }, { timeout: 3000 }));
    expect(await screen.findByLabelText("Corretor")).toHaveValue(FX.euDono.user_id);
    await user.type(screen.getByLabelText("Nome do comprador"), "Ana Souza");
    await user.type(screen.getByLabelText("Valor total da proposta"), "80000000");
    await user.type(screen.getByLabelText("Sinal"), "2000000");
    await user.selectOptions(screen.getByLabelText("Quando o sinal é pago"), "ate_24h");
    await user.selectOptions(screen.getByLabelText("Banco"), "itau");
    await user.selectOptions(screen.getByLabelText("Como o financiamento será feito"), "ja_aprovado_fora");
    expect(screen.getByTestId("saldo")).toHaveTextContent(/780\.000,00/); // calculated, never typed
    await user.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toEqual({
      imovel_codigo: "CA0005",
      comprador_nome: "Ana Souza",
      forma: "financiado",
      corretor_user_id: FX.euDono.user_id,
      composicao: {
        valor_proposto_centavos: 80000000,
        sinal: { valor_centavos: 2000000, vencimento: "ate_24h" },
        entradas: [],
        fgts_centavos: 0,
        saldo: { valor_centavos: 78000000, via: "financiamento_bancario" },
        banco: "itau",
        origem_financiamento: "ja_aprovado_fora",
      },
    });
  });

  it("a server 422 names the field: the message sits at that field and it takes the focus", async () => {
    const user = ator();
    const { api } = golden({ over: { registrar: async () => { throw recusa(422, { code: "campo_invalido", detail: "Confira os campos.", campos: [{ chave: "comprador_nome", mensagem: "Nome inválido." }] }); } } });
    setProcessosApi(api);
    mount("/processos/novo");
    await screen.findByRole("button", { name: "Registrar proposta" });
    await user.type(screen.getByLabelText("Qual é o imóvel?"), "Casa 5");
    await user.click(await screen.findByRole("button", { name: /CA0005/ }, { timeout: 3000 }));
    await user.type(screen.getByLabelText("Nome do comprador"), "A");
    await user.type(screen.getByLabelText("Valor total da proposta"), "1000000");
    await user.selectOptions(screen.getByLabelText("Quando o sinal é pago"), "ate_24h");
    await user.selectOptions(screen.getByLabelText("Banco"), "itau");
    await user.selectOptions(screen.getByLabelText("Como o financiamento será feito"), "ja_aprovado_fora");
    await user.click(screen.getByRole("button", { name: "Registrar proposta" }));
    expect(await screen.findByText("Nome inválido.")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByLabelText("Nome do comprador")).toHaveFocus());
  });
});
