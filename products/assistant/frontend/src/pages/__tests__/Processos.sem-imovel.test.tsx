/**
 * "Nova proposta", step 1, when the property is not in the list (a partner sale): both ways out are offered, "cadastrar" registers the
 * property and selects it, "Seguir sem imóvel" goes on with none (the body carries no `imovel_codigo`, the summary says so).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { adaptador } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const NOVO = { codigo: "SW-0007", titulo: "Casa da parceria", bairro: "Centro", valor_tabela_centavos: 45_000_000, corretor_principal: null };

function abrir(extra: Record<string, unknown> = {}) {
  const { api, chamadas } = adaptador({ papel: "corretor", over: { imoveis: async () => [], ...extra } as never });
  setProcessosApi(api);
  montar("/processos/novo");
  return chamadas;
}

describe("Nova proposta sem imóvel na lista", () => {
  it("com a lista vazia, as duas saídas aparecem em vez de ficar travado", async () => {
    abrir();
    expect(await screen.findByRole("button", { name: "O imóvel não está na lista — cadastrar" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Seguir sem imóvel" })).toBeInTheDocument();
  });

  it("'Seguir sem imóvel' vai para o comprador e registra sem código de imóvel", async () => {
    const chamadas = abrir();
    ator.click(await screen.findByRole("button", { name: "Seguir sem imóvel" }));
    ator.type(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 }), "Helena Teste");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    await screen.findByLabelText("Valor total da proposta");
    ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
    fireEvent.click(await screen.findByLabelText(/^À vista/));
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Sem imóvel vinculado")).toBeInTheDocument();
    const btn = await screen.findByRole("button", { name: "Registrar proposta" });
    await waitFor(() => expect(btn).toBeEnabled());
    ator.click(btn);
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).not.toHaveProperty("imovel_codigo");
  });

  it("'cadastrar' registra o imóvel, seleciona e segue para o comprador", async () => {
    const corpos: Record<string, unknown>[] = [];
    abrir({ cadastrarImovel: async (body: Record<string, unknown>) => { corpos.push(body); return NOVO; } });
    ator.click(await screen.findByRole("button", { name: "O imóvel não está na lista — cadastrar" }));
    ator.type(await screen.findByLabelText("Nome do imóvel"), "Casa da parceria");
    ator.type(screen.getByLabelText("Rua"), "Rua das Flores");
    ator.type(screen.getByLabelText("Número"), "10");
    ator.type(screen.getByLabelText("Bairro"), "Centro");
    ator.type(screen.getByLabelText("Cidade"), "Santos");
    ator.type(screen.getByLabelText("Estado (sigla)"), "sp");
    ator.type(screen.getByLabelText("Valor de venda"), "45000000");
    ator.click(screen.getByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 })).toBeInTheDocument();
    expect(corpos).toHaveLength(1);
    expect(corpos[0]).toMatchObject({ titulo: "Casa da parceria", valor_venda: 450000, endereco: { uf: "SP", cidade: "Santos" } });
  });

  it("falta de dados no cadastro pede o campo e não envia", async () => {
    const corpos: Record<string, unknown>[] = [];
    abrir({ cadastrarImovel: async (body: Record<string, unknown>) => { corpos.push(body); return NOVO; } });
    ator.click(await screen.findByRole("button", { name: "O imóvel não está na lista — cadastrar" }));
    ator.click(await screen.findByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByText("Digite o valor de venda do imóvel.")).toBeInTheDocument();
    expect(corpos).toHaveLength(0);
  });
});
