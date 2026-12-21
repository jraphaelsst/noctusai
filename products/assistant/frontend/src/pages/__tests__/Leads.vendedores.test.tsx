/**
 * The "Vendedores" block of the lead's Resumo, from the backend's REAL goldens (`vendedor*`): who sells the property (owner and spouse), what
 * is missing, and the bodies the screen builds compared with the golden requests. Nothing here is a hand-written server answer.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setPreVendaApi } from "@/leads/api";
import { setFichaApi } from "@/leads/ficha";
import { adaptador, dados, golden } from "@/leads/testing/goldens";
import { montarLeads } from "@/leads/testing/montar";
import { vendedoresApi } from "@/leads/testing/vendedores";
import { setVendedoresApi, type VendedoresDoLead } from "@/leads/vendedores";

afterEach(() => { cleanup(); setPreVendaApi(null); setFichaApi(null); setVendedoresApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

async function abrir(leitura: string, respostas: Parameters<typeof vendedoresApi>[1] = {}) {
  setPreVendaApi(adaptador({ ficha: "ficha_credito_aprovado" }).api);
  const v = vendedoresApi(leitura, respostas);
  setVendedoresApi(v.api);
  montarLeads(`/leads/${dados("ficha_credito_aprovado").id}`);
  const bloco = await screen.findByTestId("vendedores");
  await waitFor(() => expect(bloco).toHaveTextContent(/Buscar no Vista|proprietário/i));
  return { ...v, bloco };
}
const campo = (rotulo: string | RegExp, i = 0) => screen.getAllByLabelText(rotulo)[i];

describe("Vendedores of a lead", () => {
  it("shows the owner and the spouse, with the documents masked and what is missing", async () => {
    const { bloco } = await abrir("vendedores");
    const [dona] = dados<VendedoresDoLead>("vendedores").vendedores;
    if (dona.tipo !== "pessoa") throw new Error("the golden's owner is a person");
    const cartao = await within(bloco).findByTestId("vendedor");
    expect(cartao).toHaveTextContent(dona.nome!);
    expect(cartao).toHaveTextContent("veio do Vista");
    expect(cartao).toHaveTextContent(dona.cpf!);
    expect(dona.cpf).toMatch(/^\*/);
    expect(within(cartao).getByTestId("conjuge-do-vendedor")).toHaveTextContent(dona.conjuge!.nome!);
    expect(cartao).toHaveTextContent("Falta:");
  });

  it("asks Vista now and shows the answer at once", async () => {
    const { bloco, escritas } = await abrir("vendedores_vazio", { importar: "vendedores_importar" });
    expect(within(bloco).queryByTestId("vendedor")).toBeNull();
    fireEvent.click(await within(bloco).findByRole("button", { name: "Buscar no Vista" }));
    expect(await within(bloco).findByTestId("vendedor")).toHaveTextContent(dados<VendedoresDoLead>("vendedores_importar").vendedores[0].nome!);
    expect(escritas.map((e) => e.acao)).toEqual(["importar"]);
  });

  it("registers a seller and the spouse with the body the server expects", async () => {
    const pedido = golden("vendedor_registrar").request.body;
    const { bloco, escritas } = await abrir("vendedores_vazio", { registrar: "vendedor_registrar" });
    fireEvent.click(await within(bloco).findByRole("button", { name: "Cadastrar vendedor" }));
    fireEvent.change(await screen.findByLabelText("Nome do proprietário"), { target: { value: pedido.nome } });
    fireEvent.change(campo("Celular com DDD"), { target: { value: pedido.celular.replace("+55", "") } });
    expect(screen.queryByTestId("campos-conjuge")).toBeNull();
    fireEvent.change(campo("Estado civil"), { target: { value: pedido.estado_civil } });
    fireEvent.change(await screen.findByLabelText("Nome do cônjuge"), { target: { value: pedido.conjuge.nome } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar vendedor" }));
    await waitFor(() => expect(escritas).toHaveLength(1));
    expect(escritas[0].corpo).toEqual(pedido);
    expect(await within(bloco).findByText(pedido.nome)).toBeInTheDocument();
  });

  it("editing sends only what changed, never the masked documents", async () => {
    const pedido = golden("vendedor_editar").request.body;
    const { bloco, escritas } = await abrir("vendedores", { editar: "vendedor_editar" });
    fireEvent.click(await within(bloco).findByRole("button", { name: /^Editar / }));
    await screen.findByLabelText("Nome do proprietário");
    fireEvent.change(campo("Profissão"), { target: { value: pedido.profissao } });
    fireEvent.change(campo("E-mail", 1), { target: { value: pedido.conjuge.email } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar vendedor" }));
    await waitFor(() => expect(escritas).toHaveLength(1));
    expect(escritas[0].corpo).toEqual(pedido);
  });

  it("keeps a refusal in the drawer, next to what was typed", async () => {
    const { bloco } = await abrir("vendedores", { editar: "err_422_vendedor_cpf" });
    fireEvent.click(await within(bloco).findByRole("button", { name: /^Editar / }));
    await screen.findByLabelText("Nome do proprietário");
    fireEvent.change(campo("Profissão"), { target: { value: "Arquiteta" } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar vendedor" }));
    expect(await screen.findByTestId("recusa-do-formulario")).toBeInTheDocument();
    expect(campo("Profissão")).toHaveValue("Arquiteta");
    expect(campo("CPF")).toHaveAttribute("aria-invalid", "true");
  });

  it("takes an owner off only after the question", async () => {
    const { bloco, escritas } = await abrir("vendedores", { tirar: "vendedor_tirar" });
    fireEvent.click(await within(bloco).findByRole("button", { name: /^Tirar / }));
    expect(escritas).toEqual([]);
    fireEvent.click(await screen.findByRole("button", { name: "Sim, tirar" }));
    await waitFor(() => expect(within(bloco).queryByTestId("vendedor")).toBeNull());
    expect(escritas[0]).toMatchObject({ acao: "tirar", id: dados<VendedoresDoLead>("vendedores").vendedores[0].id });
  });

  it("offers no button to who may only read", async () => {
    const { bloco } = await abrir("vendedores_admin_so_le");
    await waitFor(() => expect(bloco).not.toHaveAttribute("aria-busy"));
    expect(within(bloco).queryAllByRole("button")).toEqual([]);
  });
});
