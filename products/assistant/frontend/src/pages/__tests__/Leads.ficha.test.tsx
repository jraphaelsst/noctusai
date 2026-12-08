/**
 * The lead's ficha, from the backend's REAL goldens: the reference apart from the title, what the campaign already tells (labelled), the
 * captador and who the lead waits under, the two small icons of "Detalhes" (the next date and a free next step, for this lead only), the
 * captador preselected in the broker drawer and in the "Novo lead" form, and the rows. Nothing here is a hand-written server answer.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setPreVendaApi } from "@/leads/api";
import { setFichaApi } from "@/leads/ficha";
import { adaptador, dados, golden } from "@/leads/testing/goldens";
import { fichaApi } from "@/leads/testing/ficha";
import { montarLeads } from "@/leads/testing/montar";
import { setNovoLeadApi } from "@/leads/novoLead";

afterEach(() => { cleanup(); setPreVendaApi(null); setFichaApi(null); setNovoLeadApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

const abrirAba = (nome: string) => { const t = screen.getByRole("tab", { name: nome }); fireEvent.mouseDown(t); fireEvent.click(t); };

async function abrirFicha(nome: string, opcoes: Parameters<typeof adaptador>[0] = {}) {
  const r = adaptador({ ficha: nome, ...opcoes });
  setPreVendaApi(r.api);
  montarLeads(`/leads/${dados(nome).id}`);
  const detalhes = await screen.findByTestId("agora");
  return { ...r, detalhes };
}

describe("a campaign lead, before it is distributed", () => {
  it("shows the reference apart from the title, the captador and who it waits under", async () => {
    const { detalhes } = await abrirFicha("ficha_campanha");
    const titulo = screen.getByRole("heading", { level: 1 }).parentElement!;
    expect(within(titulo).getByTestId("referencia")).toHaveTextContent("AP004");
    expect(titulo).toHaveTextContent("Casa de condomínio com piscina");
    expect(within(detalhes).getByText("Referência").nextElementSibling).toHaveTextContent("AP004");
    expect(within(detalhes).getByText("Imóvel").nextElementSibling).toHaveTextContent(/^Casa de condomínio com piscina$/);   // no "(AP004)" glued to the title
    expect(within(detalhes).getByText("Captador").nextElementSibling).toHaveTextContent("Corretor B");
    expect(within(detalhes).getByText("Responsável").nextElementSibling).toHaveTextContent("Corretor A");
    expect(within(detalhes).queryByText("Corretor")).toBeNull();
  });

  it("fills 'O que o cliente procura' from the campaign, labelled, and says how it arrived in words", async () => {
    await abrirFicha("ficha_campanha");
    abrirAba("Cliente");
    const cli = await screen.findByTestId("aba-cliente");
    const campanha = within(cli).getByTestId("perfil-campanha");
    expect(within(cli).getByText("Da campanha")).toBeInTheDocument();
    expect(campanha).toHaveTextContent("Granja Viana");
    expect(campanha).toHaveTextContent("Até R$ 900 mil");
    expect(campanha).toHaveTextContent("3 quartos");
    expect(within(cli).queryByText(/Ainda não sabemos/)).toBeNull();
    expect(within(cli).getByText("Como chegou").nextElementSibling).toHaveTextContent("Meta");
  });

  it("does not offer the date icon where there is no date, and 'Escolher o corretor' starts on the captador", async () => {
    const { detalhes } = await abrirFicha("ficha_campanha");
    expect(within(detalhes).queryByRole("button", { name: "Mudar a próxima data" })).toBeNull();
    fireEvent.click(await screen.findByRole("button", { name: "Escolher o corretor" }));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByRole("radio", { name: /Corretor B/ })).toHaveAttribute("aria-checked", "true");
    expect(within(gaveta).getByRole("radio", { name: /Corretor B/ })).toHaveTextContent("captador do imóvel");
    expect(within(gaveta).getByRole("radio", { name: "Corretor A" })).toHaveAttribute("aria-checked", "false");   // still changeable
  });

  const idDoCorretor = (nome: string) => dados("ficha_campanha").acoes.find((a: { comando: string }) => a.comando === "designar").campos[0].opcoes.find((o: { rotulo: string }) => o.rotulo === nome).valor;

  it("the broker drawer sends the preselected captador when the person only confirms", async () => {
    const { chamadas } = await abrirFicha("ficha_campanha");
    fireEvent.click(await screen.findByRole("button", { name: "Escolher o corretor" }));
    const gaveta = await screen.findByRole("dialog");
    fireEvent.click(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("designar");
    expect(chamadas[0]!.body.corretor_id).toBe(idDoCorretor("Corretor B"));
  });

  it("the broker drawer sends the other broker when the person changes the choice", async () => {
    const { chamadas } = await abrirFicha("ficha_campanha");
    fireEvent.click(await screen.findByRole("button", { name: "Escolher o corretor" }));
    const gaveta = await screen.findByRole("dialog");
    fireEvent.click(within(gaveta).getByRole("radio", { name: "Corretor A" }));
    fireEvent.click(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.corretor_id).toBe(idDoCorretor("Corretor A"));
  });

  it("a lead without a Vista property (a launch) shows its name, no reference, no captador, no error", async () => {
    const lancamento = { ...dados("ficha_campanha"), imovel: { codigo: "Residencial Aurora", titulo: "Residencial Aurora", valor_centavos: null, referencia: null }, captador: null };
    setPreVendaApi(adaptador({ over: { caso: async () => lancamento } }).api);
    montarLeads(`/leads/${lancamento.id}`);
    const detalhes = await screen.findByTestId("agora");
    expect(screen.getByRole("heading", { level: 1 }).parentElement).toHaveTextContent("Residencial Aurora");
    expect(screen.queryByTestId("referencia")).toBeNull();
    expect(within(detalhes).queryByText("Referência")).toBeNull();
    expect(within(detalhes).queryByText("Captador")).toBeNull();
    expect(within(detalhes).getByText("Imóvel").nextElementSibling).toHaveTextContent("Residencial Aurora");
  });

  it("a captador that is only the organisation's stand-in is not presented as a captador", async () => {
    const padrao = { ...dados("ficha_campanha"), captador: { id: "x", nome: "Corretor A", origem: "padrao" } };
    setPreVendaApi(adaptador({ over: { caso: async () => padrao } }).api);
    montarLeads(`/leads/${padrao.id}`);
    const detalhes = await screen.findByTestId("agora");
    expect(within(detalhes).getByText("Captador").nextElementSibling).toHaveTextContent("Corretor A (padrão)");
    fireEvent.click(await screen.findByRole("button", { name: "Escolher o corretor" }));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getAllByRole("radio").every((r) => r.getAttribute("aria-checked") === "false")).toBe(true);   // never preselected
  });
});

describe("the two small icons of 'Detalhes' (this lead only)", () => {
  it("have names for screen readers and sit beside the date and the next step", async () => {
    const { detalhes } = await abrirFicha("cmd_definir_passo");
    const data = within(detalhes).getByRole("button", { name: "Mudar a próxima data" });
    const passo = within(detalhes).getByRole("button", { name: "Escrever o próximo passo" });
    expect(data.parentElement).toHaveTextContent(/14\/12|14 de/i);
    expect(passo.parentElement).toHaveTextContent("Mandar a planta pelo WhatsApp do corretor");
    expect(screen.getByTestId("passo-livre")).toHaveTextContent("Mandar a planta pelo WhatsApp do corretor");
  });

  it("the date icon opens ONE question and sends only the day (the body of the golden)", async () => {
    const { detalhes, chamadas } = await abrirFicha("cmd_definir_passo_limpar");
    fireEvent.click(within(detalhes).getByRole("button", { name: "Mudar a próxima data" }));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByText("Mudar a próxima data")).toBeInTheDocument();
    fireEvent.click(within(gaveta).getByRole("button", { name: "Hoje" }));          // today is accepted
    fireEvent.click(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("remarcar");
    expect(Object.keys(chamadas[0]!.body).sort()).toEqual(Object.keys(golden("cmd_remarcar").request.body).sort());
    expect(chamadas[0]!.body.volta_em).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it("the pencil opens a single free-text field (no list) and sends the text", async () => {
    const { detalhes, chamadas } = await abrirFicha("cmd_definir_passo_limpar");
    fireEvent.click(within(detalhes).getByRole("button", { name: "Escrever o próximo passo" }));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).queryAllByRole("radio")).toHaveLength(0);
    const campo = within(gaveta).getByLabelText("O que fazer a seguir?");
    expect(within(gaveta).getByRole("button", { name: "Salvar" })).toBeDisabled();       // nothing written yet
    fireEvent.change(campo, { target: { value: "  Mandar a planta pelo WhatsApp do corretor  " } });
    fireEvent.click(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("definir_passo");
    expect(chamadas[0]!.body.texto).toBe("Mandar a planta pelo WhatsApp do corretor");
    expect(Object.keys(chamadas[0]!.body).sort()).toEqual(Object.keys(golden("cmd_definir_passo").request.body).sort());
  });

  it("clearing goes back to the standard step, and the drawer says what the standard wording is", async () => {
    let atual = dados("cmd_definir_passo");
    const limpar = adaptador({ ficha: "cmd_definir_passo", over: { caso: async () => atual, comando: async () => { atual = dados("cmd_definir_passo_limpar"); return atual; } } });
    setPreVendaApi(limpar.api);
    montarLeads(`/leads/${dados("cmd_definir_passo").id}`);
    const detalhes = await screen.findByTestId("agora");
    const chamadas: { body: Record<string, unknown> }[] = [];
    const original = limpar.api.comando;
    limpar.api.comando = async (id, c, body, key) => { chamadas.push({ body }); return original(id, c, body, key); };
    fireEvent.click(within(detalhes).getByRole("button", { name: "Escrever o próximo passo" }));
    const gaveta = await screen.findByRole("dialog");
    expect(gaveta).toHaveTextContent("Ao concluir um deles, este texto sai e volta o padrão");
    fireEvent.click(within(gaveta).getByRole("button", { name: "Voltar ao passo padrão" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.texto).toBe("");
    await waitFor(() => expect(screen.queryByTestId("passo-livre")).toBeNull());
  });

  it("the free text does not touch the standard buttons of the card", async () => {
    await abrirFicha("cmd_definir_passo");
    fireEvent.click(await screen.findByRole("button", { name: "Já tenho notícia" }));           // the standard question of the situation, as ever
    const com = await screen.findAllByRole("button");
    const nomes = com.map((b) => b.textContent);
    expect(nomes).toEqual(expect.arrayContaining(["Visita marcada", "Continua conversando"]));
    expect(nomes).not.toContain("Mudar a próxima data");     // the icons are not buttons of the card nor items of "Mais opções"
    fireEvent.click(screen.getByRole("button", { name: /Mais opções/ }));
    const menu = document.getElementById("mais-opcoes")!;
    expect(menu).not.toHaveTextContent("próximo passo");
    expect(menu).not.toHaveTextContent("Mudar a próxima data");
  });

  it("no icons when the module is off, or when the server does not list the commands for this person", async () => {
    const { detalhes } = await abrirFicha("cmd_definir_passo", { ativo: false });
    expect(within(detalhes).queryByRole("button", { name: "Mudar a próxima data" })).toBeNull();
    expect(within(detalhes).queryByRole("button", { name: "Escrever o próximo passo" })).toBeNull();
    cleanup();
    const semPermissao = { ...dados("cmd_definir_passo"), acoes: dados("cmd_definir_passo").acoes.filter((a: { comando: string }) => !["remarcar", "definir_passo"].includes(a.comando)) };
    setPreVendaApi(adaptador({ over: { caso: async () => semPermissao } }).api);
    montarLeads(`/leads/${semPermissao.id}`);
    const d2 = await screen.findByTestId("agora");
    expect(within(d2).queryByRole("button", { name: "Mudar a próxima data" })).toBeNull();
    expect(within(d2).queryByRole("button", { name: "Escrever o próximo passo" })).toBeNull();
    expect(d2).toHaveTextContent("Mandar a planta pelo WhatsApp do corretor");    // the wording is still shown, read only
  });
});

describe("the list", () => {
  it("shows the free wording and the reference on the same lines (no bigger row)", async () => {
    setPreVendaApi(adaptador({ lista: { todos: "lista_tarefas_passo_livre" } }).api);
    montarLeads("/leads/todos");
    expect(await screen.findByText("Mandar a planta pelo WhatsApp do corretor")).toBeInTheDocument();
    expect(screen.getAllByText("AP004").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Casa de condomínio com piscina").length).toBeGreaterThan(0);
  });
});

describe("Novo lead suggests the captador of the property", () => {
  it("preselects the broker once a known property is typed, still changeable", async () => {
    const f = fichaApi();
    setFichaApi(f.api);
    setNovoLeadApi({ origens: async () => [], criar: async () => { throw new Error("not here"); } });
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/todos");
    fireEvent.click(await screen.findByRole("button", { name: "Novo lead" }));
    const gav = await screen.findByRole("dialog");
    const select = within(gav).getByLabelText(/Corretor \(se já souber\)/) as HTMLSelectElement;
    expect(select.value).toBe("");
    fireEvent.change(within(gav).getByLabelText(/Código do imóvel/), { target: { value: "AP004" } });
    await waitFor(() => expect(f.pedidos).toEqual(["AP004"]), { timeout: 3000 });
    await waitFor(() => expect(select.selectedOptions[0]?.textContent).toBe("Corretor B"));
    expect(within(gav).getByText(/Sugerido: Corretor B, captador do imóvel/)).toBeInTheDocument();
    fireEvent.change(select, { target: { value: "" } });                    // the person changes it: it stays changed
    expect(select.value).toBe("");
  });

  it("suggests nothing for a property that is not known", async () => {
    const f = fichaApi();
    setFichaApi(f.api);
    setNovoLeadApi({ origens: async () => [], criar: async () => { throw new Error("not here"); } });
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/todos");
    fireEvent.click(await screen.findByRole("button", { name: "Novo lead" }));
    const gav = await screen.findByRole("dialog");
    fireEvent.change(within(gav).getByLabelText(/Código do imóvel/), { target: { value: "Residencial Aurora" } });
    await new Promise((r) => setTimeout(r, 600));
    expect((within(gav).getByLabelText(/Corretor \(se já souber\)/) as HTMLSelectElement).value).toBe("");
  });
});
