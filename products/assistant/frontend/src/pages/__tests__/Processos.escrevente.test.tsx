/**
 * "Nova proposta", Pagamento: the "Escrevente responsável" appears ONLY for a cash sale (hidden until "À vista" is chosen, dropped when
 * the form goes back to financed), "Outro" opens a box for the name, it is optional, and its options come from the catalog. And the
 * installments: "Adicionar parcela" sits right under the Entrada for a financed and a cash sale, with no "Mais detalhes" in the way.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { adaptador } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";
import { irAoPagamento } from "@/processos/testing/gestos";

afterEach(() => { cleanup(); setProcessosApi(null); });

async function abrir() {
  const { api, chamadas } = adaptador({ papel: "corretor" });
  setProcessosApi(api);
  montar("/processos/novo");
  await irAoPagamento();
  ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
  return chamadas;
}

const escolher = async (forma: RegExp) => fireEvent.click(await screen.findByLabelText(forma));

async function registrar() {
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  const btn = await screen.findByRole("button", { name: "Registrar proposta" });
  await waitFor(() => expect(btn).toBeEnabled());
  ator.click(btn);
}

describe("Escrevente responsável (venda à vista)", () => {
  it("fica escondido até escolher À vista e some de novo no financiado", async () => {
    await abrir();
    expect(screen.queryByText("Escrevente responsável")).toBeNull();            // nothing chosen yet
    await escolher(/^À vista/);
    expect(await screen.findByText("Escrevente responsável")).toBeInTheDocument();
    for (const rotulo of ["Dorival", "Antônio", "Escrevente do cliente", "Outro"]) expect(screen.getByLabelText(rotulo)).toBeInTheDocument();
    await escolher(/^Financiado/);
    expect(screen.queryByText("Escrevente responsável")).toBeNull();
  });

  it("'Outro' abre a caixa do nome e o corpo leva o nome digitado", async () => {
    const chamadas = await abrir();
    await escolher(/^À vista/);
    expect(screen.queryByLabelText("Nome do escrevente")).toBeNull();
    fireEvent.click(await screen.findByLabelText("Outro"));
    ator.type(await screen.findByLabelText("Nome do escrevente"), "Fulana de Tal");
    await registrar();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).forma).toBe("a_vista");
    expect((chamadas[0]!.body as any).escrevente).toEqual({ codigo: "outro", nome: "Fulana de Tal" });
  });

  it("'Outro' sem nome pede o nome antes de continuar", async () => {
    await abrir();
    await escolher(/^À vista/);
    fireEvent.click(await screen.findByLabelText("Outro"));
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Digite o nome do escrevente.")).toBeInTheDocument();
  });

  it("é opcional: sem escolher, o corpo não leva escrevente", async () => {
    const chamadas = await abrir();
    await escolher(/^À vista/);
    await registrar();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body as any).not.toHaveProperty("escrevente");
  });

  it("trocar para financiado depois de escolher descarta o valor", async () => {
    const chamadas = await abrir();
    await escolher(/^À vista/);
    fireEvent.click(await screen.findByLabelText("Dorival"));
    await escolher(/^Financiado/);
    fireEvent.click(await screen.findByLabelText("Caixa"));
    fireEvent.click(await screen.findByLabelText(/^Sim, no aplicativo do banco/));
    await registrar();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).forma).toBe("financiado");
    expect(chamadas[0]!.body as any).not.toHaveProperty("escrevente");
  });
});

describe("Parcelas visíveis sem 'Mais detalhes'", () => {
  it.each([["financiado", /^Financiado/], ["à vista", /^À vista/]])("%s: 'Adicionar parcela' está logo abaixo da Entrada e cria a parcela 2", async (_nome, forma) => {
    await abrir();
    await escolher(forma);
    expect(screen.getByRole("button", { name: "Mais detalhes" })).toBeInTheDocument();       // still closed: the button does not live in it
    const adicionar = await screen.findByRole("button", { name: "Adicionar parcela" });
    fireEvent.click(adicionar);
    expect(await screen.findByLabelText("Parcela 2")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Tirar a parcela 2" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Tirar a parcela 2" }));
    expect(screen.queryByLabelText("Parcela 2")).toBeNull();
  });

  it("o saldo desconta todas as parcelas", async () => {
    await abrir();
    await escolher(/^À vista/);
    ator.type(screen.getByLabelText("Entrada"), "10000000");
    fireEvent.click(await screen.findByRole("button", { name: "Adicionar parcela" }));
    ator.type(await screen.findByLabelText("Parcela 2"), "20000000");
    expect(screen.getByTestId("saldo")).toHaveTextContent(/700\.000,00/);
  });
});
