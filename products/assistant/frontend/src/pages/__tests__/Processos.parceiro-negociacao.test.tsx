/**
 * "Imóvel de parceiro" in the short registration (partner select + inline "+") and the red "Em negociação" flag on a property row.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { recusa, adaptador } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const NOVO = { codigo: "SW-0009", titulo: "Casa da parceria", bairro: "Centro", valor_tabela_centavos: 45_000_000, corretor_principal: null };
const PARCEIRAS = [{ id: "11111111-1111-4111-8111-111111111111", nome: "Beta Imóveis" }];

function abrir(extra: Record<string, unknown> = {}) {
  const { api, chamadas } = adaptador({ papel: "corretor", over: { imoveis: async () => [], parceiras: async () => PARCEIRAS, ...extra } as never });
  setProcessosApi(api);
  montar("/processos/novo");
  return chamadas;
}

async function preencherImovel() {
  ator.click(await screen.findByRole("button", { name: "O imóvel não está na lista — cadastrar" }));
  ator.type(await screen.findByLabelText("Nome do imóvel"), "Casa da parceria");
  ator.type(screen.getByLabelText("Rua"), "Rua das Flores");
  ator.type(screen.getByLabelText("Número"), "10");
  ator.type(screen.getByLabelText("Bairro"), "Centro");
  ator.type(screen.getByLabelText("Cidade"), "Santos");
  ator.type(screen.getByLabelText("Estado (sigla)"), "sp");
  ator.type(screen.getByLabelText("Valor de venda"), "45000000");
}

describe("Imóvel de parceiro no cadastro curto", () => {
  it("sem marcar, nada de parceira aparece nem vai no corpo", async () => {
    const corpos: Record<string, unknown>[] = [];
    abrir({ cadastrarImovel: async (b: Record<string, unknown>) => (corpos.push(b), NOVO) });
    await preencherImovel();
    expect(screen.queryByLabelText("Imobiliária parceira")).not.toBeInTheDocument();
    ator.click(screen.getByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 })).toBeInTheDocument();
    expect(corpos[0]).not.toHaveProperty("parceira_id");
  });

  it("marcando, escolhe a imobiliária da lista e segue com o parceira_id", async () => {
    const corpos: Record<string, unknown>[] = [];
    abrir({ cadastrarImovel: async (b: Record<string, unknown>) => (corpos.push(b), NOVO) });
    await preencherImovel();
    ator.click(screen.getByLabelText(/Imóvel de parceiro/));
    await screen.findByRole("option", { name: "Beta Imóveis" });
    ator.choose(screen.getByLabelText("Imobiliária parceira"), PARCEIRAS[0]!.id);
    ator.click(screen.getByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 })).toBeInTheDocument();
    expect(corpos[0]).toMatchObject({ titulo: "Casa da parceria", parceira_id: PARCEIRAS[0]!.id });
  });

  it("marcado sem escolher: pede a imobiliária em palavras simples e não envia", async () => {
    const corpos: Record<string, unknown>[] = [];
    abrir({ cadastrarImovel: async (b: Record<string, unknown>) => (corpos.push(b), NOVO) });
    await preencherImovel();
    ator.click(screen.getByLabelText(/Imóvel de parceiro/));
    ator.click(screen.getByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByText(/Escolha a imobiliária parceira ou adicione uma nova/)).toBeInTheDocument();
    expect(corpos).toHaveLength(0);
  });

  it("o + adiciona a imobiliária pelo nome, ela aparece escolhida na hora e o cadastro segue com ela", async () => {
    const corpos: Record<string, unknown>[] = [];
    const nomes: string[] = [];
    abrir({
      cadastrarImovel: async (b: Record<string, unknown>) => (corpos.push(b), NOVO),
      cadastrarParceira: async (nome: string) => (nomes.push(nome), { id: "22222222-2222-4222-8222-222222222222", nome: "Casa Azul", criada: true }),
    });
    await preencherImovel();
    ator.click(screen.getByLabelText(/Imóvel de parceiro/));
    ator.click(await screen.findByRole("button", { name: "Adicionar imobiliária parceira", expanded: false }));
    ator.type(await screen.findByLabelText("Nome da imobiliária"), "casa azul");
    ator.click(screen.getByRole("button", { name: "Adicionar à lista" }));
    expect(await screen.findByText(/“Casa Azul” foi adicionada e já está escolhida/)).toBeInTheDocument();
    const select = screen.getByLabelText("Imobiliária parceira") as HTMLSelectElement;
    await waitFor(() => expect(select.value).toBe("22222222-2222-4222-8222-222222222222"));
    expect(within(select).getByRole("option", { name: "Casa Azul" })).toBeInTheDocument();
    expect(nomes).toEqual(["casa azul"]);
    ator.click(screen.getByRole("button", { name: "Cadastrar e usar este imóvel" }));
    expect(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 })).toBeInTheDocument();
    expect(corpos[0]).toMatchObject({ parceira_id: "22222222-2222-4222-8222-222222222222" });
  });

  it("nome que já existe: avisa que já estava na lista e deixa escolhida", async () => {
    abrir({ cadastrarParceira: async () => ({ ...PARCEIRAS[0]!, criada: false }) });
    await preencherImovel();
    ator.click(screen.getByLabelText(/Imóvel de parceiro/));
    ator.click(await screen.findByRole("button", { name: "Adicionar imobiliária parceira", expanded: false }));
    ator.type(await screen.findByLabelText("Nome da imobiliária"), "BETA imoveis");
    ator.click(screen.getByRole("button", { name: "Adicionar à lista" }));
    expect(await screen.findByText(/já estava na lista/)).toBeInTheDocument();
    expect((screen.getByLabelText("Imobiliária parceira") as HTMLSelectElement).value).toBe(PARCEIRAS[0]!.id);
  });

  it("recusa do servidor ao adicionar aparece escrita, nunca em silêncio", async () => {
    abrir({ cadastrarParceira: async () => { throw recusa(422, { code: "campo_invalido", detail: "Revise o nome.", campos: [{ chave: "nome", mensagem: "Digite o nome da imobiliária." }] }); } });
    await preencherImovel();
    ator.click(screen.getByLabelText(/Imóvel de parceiro/));
    ator.click(await screen.findByRole("button", { name: "Adicionar imobiliária parceira", expanded: false }));
    ator.type(await screen.findByLabelText("Nome da imobiliária"), "x");
    ator.click(screen.getByRole("button", { name: "Adicionar à lista" }));
    expect(await screen.findByText(/Digite o nome da imobiliária|Revise o nome|Não consegui adicionar/)).toBeInTheDocument();
  });
});

describe("Aviso vermelho 'Em negociação' na lista de imóveis", () => {
  const LINHAS = [
    { codigo: "AP001", titulo: "Apto com proposta", bairro: "Centro", valor_tabela_centavos: 100_000_000, corretor_principal: null, em_negociacao: true },
    { codigo: "AP002", titulo: "Apto livre", bairro: "Centro", valor_tabela_centavos: 90_000_000, corretor_principal: null, em_negociacao: false, parceira: { id: "x", nome: "Beta Imóveis" } },
  ];

  it("aparece só no imóvel com proposta aberta, em texto, sem bloquear a escolha", async () => {
    abrir({ imoveis: async () => LINHAS });
    const linha1 = (await screen.findByText("Apto com proposta")).closest("button")!;
    expect(within(linha1).getByTestId("em-negociacao")).toHaveTextContent("Em negociação");
    const linha2 = screen.getByText("Apto livre").closest("button")!;
    expect(within(linha2).queryByTestId("em-negociacao")).not.toBeInTheDocument();
    expect(linha2).toHaveTextContent("Parceiro: Beta Imóveis");
    expect(linha1).toBeEnabled();                                          // it does not block: the property can still be picked
  });
});
