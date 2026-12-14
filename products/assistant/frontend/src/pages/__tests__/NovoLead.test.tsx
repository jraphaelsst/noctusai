/** "Novo lead": the button, the drawer, the cache write (the board shows the lead at once), the idempotent double tap, the re-entry. */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { ApiError } from "@noctusai/lib";
import { setPreVendaApi } from "@/leads/api";
import { setNovoLeadApi, type NovoLeadApi, type ResultadoNovoLead } from "@/leads/novoLead";
import { adaptador, dados } from "@/leads/testing/goldens";
import { montarLeads } from "@/leads/testing/montar";

afterEach(() => { cleanup(); setPreVendaApi(null); setNovoLeadApi(null); window.sessionStorage.clear(); });

const ORIGENS = [
  { slug: "zap", label: "ZAP Imóveis", categoria: "portal", destaque: true },
  { slug: "meta-lead-ads", label: "Meta Ads", categoria: "social", destaque: true },
  { slug: "site", label: "Site", categoria: "direto", destaque: false },
];

function resultado(reentrada = false): ResultadoNovoLead {
  const caso = { ...dados("ficha_novo"), id: "caso-manual", cliente: { ...dados("ficha_novo").cliente, nome: "Cliente Manual" } };
  return { caso_id: caso.id, lead_id: "l1", cliente_id: "c1", reentrada, situacao: "novo", origem: { slug: "zap", label: "ZAP Imóveis" }, caso };
}

function novoApi(over: Partial<NovoLeadApi> = {}) {
  const chamadas: { corpo: any; key: string }[] = [];
  const api: NovoLeadApi = { origens: async () => ORIGENS, criar: async (corpo, key) => { chamadas.push({ corpo, key }); return resultado(); }, ...over };
  setNovoLeadApi(api);
  return chamadas;
}

let qcAtual: ReturnType<typeof montarLeads>;
async function abrir() {
  setPreVendaApi(adaptador().api);
  qcAtual = montarLeads("/leads/todos");
  fireEvent.click(await screen.findByRole("button", { name: "Novo lead" }));
  return screen.findByRole("dialog");
}

async function preencher(gav: HTMLElement) {
  fireEvent.change(within(gav).getByLabelText("Nome do cliente"), { target: { value: "Cliente Manual" } });
  fireEvent.change(within(gav).getByLabelText(/Celular com DDD/), { target: { value: "11988880202" } });
  fireEvent.click(await within(gav).findByRole("radio", { name: /ZAP/ }));
}

describe("Novo lead", () => {
  it("lists the sources the server sent, portals and Meta first, the others folded", async () => {
    novoApi();
    const gav = await abrir();
    const radios = await within(gav).findAllByRole("radio");
    expect(radios.map((r) => r.textContent)).toEqual(["ZAP Imóveis", "Meta Ads"]);
    fireEvent.click(within(gav).getByRole("button", { name: "Ver outras origens" }));
    expect(within(gav).getByRole("radio", { name: /Site/ })).toBeInTheDocument();
  });

  it("asks for what is missing next to the field and sends nothing", async () => {
    const chamadas = novoApi();
    const gav = await abrir();
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    expect(await within(gav).findByText("Digite o nome do cliente.")).toBeInTheDocument();
    expect(within(gav).getByText("Escolha de onde o lead veio.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
  });

  it("a double tap sends ONE request key, and the board shows the new lead at once", async () => {
    const chamadas = novoApi();
    // After the save the list read never answers: whatever the screen shows came from the cache write, not from a refetch.
    const base = adaptador().api;
    setPreVendaApi({ ...base, lista: ((...a: Parameters<typeof base.lista>) => (chamadas.length ? new Promise(() => {}) : base.lista(...a))) as typeof base.lista });
    qcAtual = montarLeads("/leads/todos");
    await screen.findByTestId("lista-leads");
    expect(screen.queryByText("Cliente Manual")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Novo lead" }));
    const gav = await screen.findByRole("dialog");
    await preencher(gav);
    const salvar = within(gav).getByRole("button", { name: "Salvar lead" });
    fireEvent.click(salvar);
    fireEvent.click(salvar);
    await waitFor(() => expect(chamadas.length).toBeGreaterThanOrEqual(1));
    expect(new Set(chamadas.map((c) => c.key)).size).toBe(1);
    expect(chamadas[0].corpo).toMatchObject({ nome: "Cliente Manual", origem: "zap", telefone: expect.stringMatching(/^\+55/) });
    expect(await screen.findByText("Lead de Cliente Manual cadastrado.")).toBeInTheDocument();
    // the answer's case is in the cache for its page (written from the answer; the list refetch settles in the background)
    expect(qcAtual.getQueryData(["leads", "caso", "caso-manual"])).toBeTruthy();
    expect(await within(screen.getByTestId("lista-leads")).findByText("Cliente Manual")).toBeInTheDocument();
  });

  it("a person who already has a case is taken to that lead, with a plain sentence", async () => {
    novoApi({ criar: async () => resultado(true) });
    const gav = await abrir();
    await preencher(gav);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(await screen.findByText(/já está em atendimento/)).toBeInTheDocument();
  });

  it("a refusal is written inside the drawer and what was typed stays", async () => {
    novoApi({ criar: async () => { throw new ApiError(422, "recusado", { detail: "Essa origem não está disponível.", code: "origem_invalida" }); } });
    const gav = await abrir();
    await preencher(gav);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    expect((await within(gav).findAllByText("Essa origem não está disponível.")).length).toBeGreaterThan(0);   // in the alert and on the field
    expect(within(gav).getByLabelText("Nome do cliente")).toHaveValue("Cliente Manual");
  });

  it("a 422 that names fields (campos[]) marks each field in the drawer, and the sentence is shown", async () => {
    novoApi({
      criar: async () => {
        throw new ApiError(422, "recusado", {
          detail: "Há campos com valor inválido.", code: "campo_invalido",
          campos: [{ chave: "telefone", mensagem: "Digite o telefone com DDD." }, { chave: "imovel_codigo", mensagem: "Formato inválido." }],
        });
      },
    });
    const gav = await abrir();
    await preencher(gav);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    expect(await within(gav).findByText("Digite o telefone com DDD.")).toBeInTheDocument();
    expect(within(gav).getByText("Formato inválido.")).toBeInTheDocument();
    expect(within(gav).getByLabelText("Nome do cliente")).toHaveValue("Cliente Manual");
  });

  it("an unknown property code refused by the server is written on the code field", async () => {
    novoApi({ criar: async () => { throw new ApiError(422, "recusado", { detail: "Não encontrei esse imóvel pelo código.", code: "imovel_invalido" }); } });
    const gav = await abrir();
    await preencher(gav);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    expect((await within(gav).findAllByText("Não encontrei esse imóvel pelo código.")).length).toBeGreaterThan(0);
  });

  it("no button for an admin who can read the leads but has no working role", async () => {
    novoApi();
    setPreVendaApi(adaptador({ papeis: ["admin"] }).api);
    montarLeads("/leads/todos");
    await screen.findByRole("tablist");
    expect(screen.queryByRole("button", { name: "Novo lead" })).toBeNull();
  });
});

describe("Novo lead: 'Chegou em' (a lead typed in late keeps its real arrival)", () => {
  it("comes filled with now and is NOT sent when untouched (the server's now is the arrival)", async () => {
    const chamadas = novoApi();
    const gav = await abrir();
    expect((within(gav).getByLabelText("Chegou em") as HTMLInputElement).value).toMatch(/^\d{2}\/\d{2}\/\d{4}$/);
    expect((within(gav).getByLabelText("Hora") as HTMLInputElement).value).toMatch(/^\d{2}:\d{2}$/);
    await preencher(gav);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.corpo).not.toHaveProperty("chegou_em");
  });

  it("a past day and hour are sent as the instant with the org's offset", async () => {
    const chamadas = novoApi();
    const gav = await abrir();
    await preencher(gav);
    fireEvent.change(within(gav).getByLabelText("Chegou em"), { target: { value: "28/11/2026" } });
    fireEvent.change(within(gav).getByLabelText("Hora"), { target: { value: "14:20" } });
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.corpo.chegou_em).toBe("2026-11-28T14:20:00-03:00");
  });

  it("a moment in the future is refused next to the field and nothing is sent", async () => {
    const chamadas = novoApi();
    const gav = await abrir();
    await preencher(gav);
    const amanha = new Date(Date.now() + 2 * 86400000);
    const br = new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit", year: "numeric" }).format(amanha);
    const dia = within(gav).getByLabelText("Chegou em");
    fireEvent.change(dia, { target: { value: br } });
    fireEvent.blur(dia);
    fireEvent.click(within(gav).getByRole("button", { name: "Salvar lead" }));
    expect((await within(gav).findAllByText(/não pode ser depois de/)).length).toBeGreaterThan(0);
    expect(chamadas).toHaveLength(0);
  });
});
