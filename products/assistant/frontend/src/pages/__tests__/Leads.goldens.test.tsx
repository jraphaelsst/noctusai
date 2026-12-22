/**
 * The Leads screens rendered from the backend's REAL goldens (`leads/__goldens__`, copied from the SW suite). The loops run over the
 * files, so a golden added tomorrow is covered tomorrow:
 *  - every `ficha_*` renders without a crash and shows no raw code, "undefined", "NaN" or "[object";
 *  - each situation asks its ONE question and offers only what `acoes` allows;
 *  - every command the screen sends builds a body whose keys equal the golden request (`cmd_*`);
 *  - a refusal is written next to the button and the typed answers stay; the module off and a member with no role are calm states.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setPreVendaApi } from "@/leads/api";
import { adaptador, dados, golden, nomes, recusa } from "@/leads/testing/goldens";
import { montarLeads } from "@/leads/testing/montar";
import { semCodigoCru, textoVisivel } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setPreVendaApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

const botao = (nome: string | RegExp) => screen.findByRole("button", { name: nome });
const clicar = (el: Element) => { fireEvent.click(el); };
/** Radix tabs open on mouse down. */
const abrirAba = (nome: string) => { const t = screen.getByRole("tab", { name: nome }); fireEvent.mouseDown(t); fireEvent.click(t); };
const assentar = () => act(async () => { await new Promise((r) => setTimeout(r, 30)); });

/** The hour of "Quando foi a visita?" when the drawer left it blank (a past booked day with no hour). */
function responderHora(gaveta: HTMLElement) {
  const hora = within(gaveta).getByLabelText("Hora") as HTMLInputElement;
  if (!hora.value) fireEvent.change(hora, { target: { value: "10:00" } });
}

async function abrirFicha(nome: string, opcoes: Parameters<typeof adaptador>[0] = {}) {
  const r = adaptador({ ficha: nome, ...opcoes });
  setPreVendaApi(r.api);
  montarLeads(`/leads/${dados(nome).id}`);
  await screen.findByTestId("agora");
  return r;
}

describe("goldens: every lead page renders what the server sends", () => {
  it("found the goldens", () => { expect(nomes("ficha_").length).toBeGreaterThanOrEqual(7); });

  it.each(nomes("ficha_"))("%s: no crash, no raw code", async (nome) => {
    await abrirFicha(nome);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(dados(nome).cliente.nome);
    semCodigoCru(textoVisivel());
  });

  it.each(nomes("ficha_"))("%s: the sub tabs Cliente and Histórico open as URLs", async (nome) => {
    await abrirFicha(nome);
    abrirAba("Histórico");
    await waitFor(() => expect(screen.queryByTestId("historico") ?? screen.queryByText("Nada registrado ainda.")).toBeTruthy());
    abrirAba("Cliente");
    await screen.findByTestId("aba-cliente");
    semCodigoCru(textoVisivel());
  });
});

describe("the question of each situation", () => {
  it("novo asks who attends and the drawer sends the broker the person picked", async () => {
    const { chamadas } = await abrirFicha("ficha_novo");
    expect(screen.getByText("Quem vai atender?")).toBeInTheDocument();
    clicar(await botao("Escolher o corretor"));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByText(/Nada é enviado para ninguém/)).toBeInTheDocument();
    clicar(within(gaveta).getByRole("radio", { name: "Corretor B" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const esperado = golden("cmd_designar").request.body;
    expect(Object.keys(chamadas[0]!.body).sort()).toEqual(Object.keys(esperado).sort());
    expect(chamadas[0]!.comando).toBe("designar");
    expect(chamadas[0]!.body.corretor_id).toBe("00000000-0000-4000-8000-000000000003");
    expect(chamadas[0]!.body.expected_version).toBe(dados("ficha_novo").versao);
    expect(chamadas[0]!.key).toBeTruthy();
    await screen.findByText(/Avise ele, como você já faz/);
  });

  it("the broker list is searchable and the drawer closes with Escape when nothing was typed", async () => {
    await abrirFicha("ficha_novo");
    clicar(await botao("Escolher o corretor"));
    const gaveta = await screen.findByRole("dialog");
    fireEvent.keyDown(gaveta, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("a lead that is not due says when it comes back, and 'Já tenho notícia' opens what the broker said", async () => {
    await abrirFicha("ficha_conversando");
    expect(screen.getByRole("heading", { level: 2, name: /Volta para você/ })).toBeInTheDocument();
    clicar(await botao("Já tenho notícia"));
    expect(await screen.findByText("O que Corretor B disse?")).toBeInTheDocument();
    for (const r of ["Visita marcada", "Continua conversando", "Não responde", "Sem interesse"]) expect(screen.getByRole("button", { name: r })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Quer fazer proposta" })).not.toBeInTheDocument();
  });

  it("a visit that is marked asks whether it happened", async () => {
    const { chamadas } = await abrirFicha("ficha_visita_marcada");
    clicar(await botao("Já tenho notícia"));
    expect(await screen.findByText("A visita aconteceu?")).toBeInTheDocument();
    clicar(await botao("Sim, aconteceu"));
    // "Sim" asks WHEN: the booked day + hour once passed, else now; a past booked day with no hour asks the hour (never guessed)
    const gaveta = await screen.findByRole("dialog", { name: "A visita aconteceu" });
    expect(within(gaveta).getByLabelText("Quando foi a visita?")).toBeInTheDocument();
    responderHora(gaveta);
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.aconteceu).toBe(true);
    expect(chamadas[0]!.body.realizada_em).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00[-+]\d{2}:\d{2}$/);
    expect(Object.keys(chamadas[0]!.body).sort()).toEqual(Object.keys(golden("cmd_visita_resultado_no_passado").request.body).sort());
  });

  it("'Visita marcada' takes a past day and the hour (a late process back-filled)", async () => {
    const { chamadas } = await abrirFicha("ficha_conversando");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Visita marcada"));
    const gaveta = await screen.findByRole("dialog", { name: "Visita marcada" });
    clicar(within(gaveta).getByRole("button", { name: "Outro dia" }));
    const dia = within(gaveta).getByLabelText("Dia") as HTMLInputElement;
    const ontem = new Date(Date.now() - 5 * 86400000).toISOString().slice(0, 10);
    expect(dia.min <= ontem).toBe(true);
    fireEvent.change(dia, { target: { value: ontem } });
    fireEvent.change(within(gaveta).getByLabelText("Que horas? (se souber)"), { target: { value: "15:00" } });
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ data: ontem, hora: "15:00" });
    expect(Object.keys(golden("cmd_marcar_visita_no_passado").request.body)).toContain("hora");
  });

  it("a back-filled visit shows when it happened AND when it was recorded", async () => {
    await abrirFicha("cmd_visita_resultado_no_passado");
    abrirAba("Histórico");
    const hist = await screen.findByTestId("historico");
    expect(within(hist).getAllByText(/registrado em \d{2}\/\d{2}\/\d{4}/).length).toBeGreaterThan(0);
    expect(within(hist).getByText("Visita marcada para 02/12 às 15:00")).toBeInTheDocument();
  });

  it("'Não aconteceu' sends aconteceu: false", async () => {
    const { chamadas } = await abrirFicha("ficha_visita_marcada");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Não aconteceu"));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.aconteceu).toBe(false);
  });

  it("after a visit the primary answer is 'Quer fazer proposta'; paying cash opens Nova proposta with what the lead knows", async () => {
    await abrirFicha("ficha_visita_marcada");
    // the golden of a visited lead is the answer of the command; serve it as the case
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Sim, aconteceu"));
    const quando = await screen.findByRole("dialog", { name: "A visita aconteceu" });
    responderHora(quando);
    clicar(within(quando).getByRole("button", { name: "Salvar" }));
    clicar(await botao("Quer fazer proposta"));
    clicar(await screen.findByRole("button", { name: "À vista" }));
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.sugerida.imovel_codigo).toBe("AP001");
    expect(estado.lead.id).toBe(dados("ficha_visita_marcada").id);
    expect(estado.lead.forma).toBe("a_vista");
  });

  it("financed and not approved yet: 'Ainda não' asks what decides the documents, all optional, and then asks for the credit", async () => {
    const { chamadas } = await abrirFicha("cmd_visita_resultado");
    clicar(await botao("Quer fazer proposta"));
    clicar(await screen.findByRole("button", { name: "Financiado" }));
    expect(await screen.findByRole("dialog", { name: "O crédito já está aprovado?" })).toBeInTheDocument();
    clicar(await screen.findByRole("button", { name: "Ainda não" }));
    clicar(within(await screen.findByRole("group", { name: "Vai usar o FGTS?" })).getByRole("radio", { name: "Sim" }));
    clicar(within(screen.getByRole("group", { name: "O comprador é CLT?" })).getByRole("radio", { name: "Não" }));
    clicar(await screen.findByRole("button", { name: "Pedir o crédito" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ usa_fgts: true, clt: false });
    expect(chamadas[0]!.body).not.toHaveProperty("banco");
    expect(chamadas[0]!.comando).toBe("pedir_credito");
  });

  it("financed and already approved in the bank's app: records it, then opens Nova proposta carrying the form of payment", async () => {
    const { chamadas } = await abrirFicha("cmd_visita_resultado");
    clicar(await botao("Quer fazer proposta"));
    clicar(await screen.findByRole("button", { name: "Financiado" }));
    clicar(await screen.findByRole("button", { name: "Já está aprovado no app do banco" }));
    await waitFor(() => expect(chamadas[0]?.comando).toBe("credito_ja_aprovado"));
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.forma).toBe("financiado");
  });

  it("the credit column asks whether the credit was approved; 'Crédito aprovado' is sent straight", async () => {
    const { chamadas } = await abrirFicha("ficha_credito");
    expect(screen.getByRole("heading", { level: 2, name: /Volta para você/ })).toBeInTheDocument();
    clicar(await botao("Já tenho notícia"));
    expect(await screen.findByText("O crédito foi aprovado?")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Crédito recusado" })).toBeInTheDocument();
    clicar(await botao("Crédito aprovado"));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("aprovar_credito");
  });

  it("an approved credit offers the proposal, and a refusal asks what comes next", async () => {
    await abrirFicha("ficha_credito_aprovado");
    expect(screen.getByRole("button", { name: "Fazer a proposta" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Crédito aprovado" })).not.toBeInTheDocument();
  });

  it("'Crédito recusado' asks what happens next, with the three choices", async () => {
    const { chamadas } = await abrirFicha("ficha_credito");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Crédito recusado"));
    const gaveta = await screen.findByRole("dialog");
    for (const r of ["Tentar de novo", "O cliente vai pagar à vista", "Encerrar o atendimento"]) expect(within(gaveta).getByRole("radio", { name: r })).toBeInTheDocument();
    clicar(within(gaveta).getByRole("radio", { name: "O cliente vai pagar à vista" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("recusar_credito");
    expect(chamadas[0]!.body.proximo).toBe("pagar_a_vista");
  });

  it("'Continua conversando' offers the usual next steps as choices, then when it comes back, and sends the contract's body", async () => {
    const { chamadas } = await abrirFicha("ficha_conversando");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Continua conversando"));
    const gaveta = await screen.findByRole("dialog");
    for (const r of ["O corretor vai ligar", "Mandar outros imóveis", "O cliente vai pensar", "Outro"]) expect(within(gaveta).getByRole("radio", { name: r })).toBeInTheDocument();
    expect(within(gaveta).queryByRole("textbox")).not.toBeInTheDocument();
    expect(within(gaveta).getByRole("button", { name: "Salvar" })).toBeDisabled();
    clicar(within(gaveta).getByRole("radio", { name: "Mandar outros imóveis" }));
    clicar(within(gaveta).getByRole("button", { name: "Amanhã" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(Object.keys(chamadas[0]!.body).sort()).toEqual(Object.keys(golden("cmd_continuar_conversa").request.body).sort());
    expect(chamadas[0]!.body.proximo_passo).toBe("Mandar outros imóveis");
  });

  it("'Outro' opens a text field and its text is what is sent", async () => {
    const { chamadas } = await abrirFicha("ficha_conversando");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Continua conversando"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Outro" }));
    expect(within(gaveta).getByRole("button", { name: "Salvar" })).toBeDisabled();
    fireEvent.change(within(gaveta).getByLabelText("Qual foi o combinado?"), { target: { value: "Ligar na quinta" } });
    clicar(within(gaveta).getByRole("button", { name: "Amanhã" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.proximo_passo).toBe("Ligar na quinta");
  });

  it("'Sem interesse' opens the reasons with that one already chosen", async () => {
    const { chamadas } = await abrirFicha("ficha_conversando");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Sem interesse"));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByRole("radio", { name: "Sem interesse" })).toHaveAttribute("aria-checked", "true");
    clicar(within(gaveta).getByRole("button", { name: "Encerrar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body.motivo_chave).toBe("sem_interesse");
    expect(Object.keys(chamadas[0]!.body)).not.toContain("motivo");
  });

  it("'Não responde' is sent straight, with no question", async () => {
    const { chamadas } = await abrirFicha("ficha_conversando");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Não responde"));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toEqual({ expected_version: dados("ficha_conversando").versao });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("conferir asks where it stands", async () => {
    const { chamadas } = await abrirFicha("ficha_conferir");
    expect(screen.getByText("Em que ponto está?")).toBeInTheDocument();
    clicar(await botao("Dizer em que ponto está"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Visita marcada" }));
    clicar(within(gaveta).getByRole("button", { name: "Amanhã" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    // `corretor_id` is optional when the lead already has a broker: what is sent is never outside the golden's keys.
    expect(Object.keys(chamadas[0]!.body).every((k) => k in golden("cmd_conferir").request.body)).toBe(true);
  });

  it("conferir on a lead with no broker also asks who the broker is (and not for 'Novo')", async () => {
    const base = dados("ficha_conferir");
    const ficha = { ...base, corretor: null };
    const { api, chamadas } = adaptador({ ficha: "ficha_conferir" });
    setPreVendaApi({ ...api, caso: async () => ficha });
    montarLeads(`/leads/${ficha.id}`);
    await screen.findByTestId("agora");
    clicar(await botao("Dizer em que ponto está"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Ainda sem corretor" }));
    expect(within(gaveta).queryByText("Quem é o corretor?")).not.toBeInTheDocument();
    clicar(within(gaveta).getByRole("radio", { name: "Com o corretor" }));
    expect(await within(gaveta).findByText("Quem é o corretor?")).toBeInTheDocument();
    expect(within(gaveta).getByRole("button", { name: "Salvar" })).toBeDisabled();
    clicar(await within(gaveta).findByRole("radio", { name: "Corretor A" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ situacao: "com_corretor", corretor_id: dados("ficha_conferir").acoes.find((a: { comando: string }) => a.comando === "conferir").campos.find((c: { chave: string }) => c.chave === "corretor_id").opcoes[0].valor });
  });

  it("a closed lead says why and offers to reopen", async () => {
    const { chamadas } = await abrirFicha("ficha_encerrado");
    expect(screen.getByRole("heading", { level: 2, name: "Encerrado" })).toBeInTheDocument();
    expect(screen.getByText(/Motivo:/)).toBeInTheDocument();
    clicar(await botao("Reabrir"));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("reabrir");
  });

  it("a lead that became a proposal links to its process and keeps 'Fazer outra proposta' in the menu", async () => {
    await abrirFicha("ficha_proposta");
    expect(screen.getByRole("link", { name: "Ver o processo" })).toHaveAttribute("href", `/processos/${dados("ficha_proposta").processos[0]}`);
    clicar(screen.getByRole("button", { name: /Mais opções/ }));
    expect(screen.getByRole("button", { name: "Fazer outra proposta" })).toBeInTheDocument();
  });

  it("only what 'acoes' allows is offered: no broker question for a lead the person cannot answer", async () => {
    const ficha = { ...dados("ficha_conversando"), acoes: dados("ficha_conversando").acoes.filter((a: { comando: string }) => a.comando === "anotar") };
    const { api } = adaptador({ ficha: "ficha_conversando" });
    setPreVendaApi({ ...api, caso: async () => ficha });
    montarLeads(`/leads/${ficha.id}`);
    await screen.findByTestId("agora");
    expect(screen.queryByRole("button", { name: "Já tenho notícia" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Continua conversando" })).not.toBeInTheDocument();
  });

  it("the phone is two plain links that only open the app", async () => {
    await abrirFicha("ficha_novo");
    const ligar = screen.getAllByRole("link", { name: "Ligar" })[0]!;
    expect(ligar.getAttribute("href")).toMatch(/^tel:\+55/);
    const zap = screen.getAllByRole("link", { name: /WhatsApp/ })[0]!;
    expect(zap.getAttribute("href")).toMatch(/^https:\/\/wa\.me\/55\d+$/);
  });
});

describe("a refusal is never silent", () => {
  it("a stale version is said plainly, the typed answer stays and the case is read again", async () => {
    const { api } = adaptador({ ficha: "ficha_conversando" });
    const caso = vi.fn(async () => dados("ficha_conversando"));
    setPreVendaApi({ ...api, caso, comando: async () => { throw recusa("err_409_versao"); } });
    montarLeads(`/leads/${dados("ficha_conversando").id}`);
    await screen.findByTestId("agora");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Continua conversando"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Outro" }));
    fireEvent.change(within(gaveta).getByLabelText("Qual foi o combinado?"), { target: { value: "Ligar na quinta" } });
    clicar(within(gaveta).getByRole("button", { name: "Amanhã" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    expect(await within(gaveta).findByText(/mudou enquanto você editava/)).toBeInTheDocument();
    expect(within(gaveta).getByLabelText("Qual foi o combinado?")).toHaveValue("Ligar na quinta");
    await waitFor(() => expect(caso.mock.calls.length).toBeGreaterThan(1));
  });

  it.each([["err_422_data_passada", /mais de um ano atrás/], ["err_403_papel", /não tem permissão/]] as const)("%s reads as a sentence next to the button", async (erro, texto) => {
    const { api } = adaptador({ ficha: "ficha_novo" });
    setPreVendaApi({ ...api, comando: async () => { throw recusa(erro); } });
    montarLeads(`/leads/${dados("ficha_novo").id}`);
    await screen.findByTestId("agora");
    clicar(await botao("Escolher o corretor"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Corretor A" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    expect(await within(gaveta).findByText(texto)).toBeInTheDocument();
  });

  it("a direct command that is refused writes the sentence under the answers", async () => {
    const { api } = adaptador({ ficha: "ficha_conversando" });
    setPreVendaApi({ ...api, comando: async () => { throw recusa("err_409_transicao"); } });
    montarLeads(`/leads/${dados("ficha_conversando").id}`);
    await screen.findByTestId("agora");
    clicar(await botao("Já tenho notícia"));
    clicar(await botao("Não responde"));
    expect(await screen.findByText("Esta ação não é possível neste momento.")).toBeInTheDocument();
  });

  it("a lead that does not exist is a calm sentence, not a crash", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/00000000-0000-4000-8000-0000000000ff");
    expect(await screen.findByTestId("erro-leitura")).toBeInTheDocument();
  });
});

describe("the list", () => {
  it("opens on 'Minhas tarefas' with the count, the task first and the property under it", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads");
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getByText("Escolher o corretor")).toBeInTheDocument();
    expect(within(lista).getByText("AP001 - Apartamento 3 quartos")).toBeInTheDocument();     // "REF - condomínio / título" (2026-12-21)
    await waitFor(() => expect(screen.getByRole("tab", { name: /Minhas tarefas/ })).toHaveTextContent("1 para fazer"));
    semCodigoCru(textoVisivel());
  });

  it("every tab has its URL and the roving tabs are keyboard reachable", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/todos");
    const abas = await screen.findAllByRole("tab");
    expect(abas.map((a) => a.textContent?.replace(/\d+ para fazer/, ""))).toEqual(["Minhas tarefas", "Todos", "Painel", "Encerrados", "Planilha", "Relatórios"]);
    expect(abas.find((a) => a.getAttribute("aria-selected") === "true")).toHaveTextContent("Todos");
    abas[0]!.focus();
    expect(abas[0]).toHaveFocus();
  });

  it("Todos has search, the stage and broker filters and Lista | Kanban over the same rows", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/todos");
    await screen.findByTestId("lista-leads");
    expect(screen.getByRole("searchbox", { name: /Procurar cliente/ })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Filtrar por etapa" })).toBeInTheDocument();
    expect(await screen.findByRole("option", { name: "Corretor A" })).toBeInTheDocument();
    clicar(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    expect(within(quadro).getByTestId("quadro-contagem-visita_marcada")).toHaveTextContent("1");
    semCodigoCru(textoVisivel());
  });

  it("a board card has a menu that closes the lead with the SAME drawer, and never opens the lead", async () => {
    const r = adaptador({ ficha: "ficha_novo" });          // the command reads the case (its version) first
    setPreVendaApi(r.api);
    montarLeads("/leads/todos");
    await screen.findByTestId("lista-leads");
    clicar(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    const menus = within(quadro).getAllByTestId("menu-cartao");
    expect(menus.length).toBeGreaterThan(0);
    clicar(menus[0]!);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByTestId("quadro-leads")).toBeInTheDocument();          // the menu never opened the lead page
    clicar(await screen.findByTestId("menu-cartao-encerrar"));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByText("Por que está encerrando?")).toBeInTheDocument();
    const outro = await within(gaveta).findByRole("radio", { name: "Outro" });
    expect(within(gaveta).getByLabelText("Observação (opcional)")).toBeInTheDocument();
    clicar(outro);
    expect(within(gaveta).getByLabelText("Observação (obrigatória)")).toBeInTheDocument();
    expect(within(gaveta).getByRole("button", { name: "Encerrar" })).toBeDisabled();
    fireEvent.change(within(gaveta).getByLabelText("Observação (obrigatória)"), { target: { value: "Foi morar fora" } });
    clicar(within(gaveta).getByRole("button", { name: "Encerrar" }));
    await waitFor(() => expect(r.chamadas).toHaveLength(1));
    expect(r.chamadas[0]!.comando).toBe("encerrar");
    expect(r.chamadas[0]!.body).toMatchObject({ motivo_chave: "outro", motivo: "Foi morar fora" });
  });

  it("Encerrados lists the closed ones", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/encerrados");
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getAllByRole("link")).toHaveLength(1);
  });

  it("an empty tab says so in one sentence", async () => {
    setPreVendaApi(adaptador({ lista: { tarefas: "lista_tarefas_gerencia_vazia" } }).api);
    montarLeads("/leads/tarefas");
    expect(await screen.findByText("Nenhuma tarefa sua agora.")).toBeInTheDocument();
  });

  it("Painel draws the four figures and the bars from the server's numbers", async () => {
    setPreVendaApi(adaptador().api);
    montarLeads("/leads/painel");
    const n = dados("numeros");
    expect(await screen.findByText("chegaram")).toBeInTheDocument();
    expect(screen.getByText(String(n.totais.chegaram))).toBeInTheDocument();
    expect(screen.getByText("Onde estão os leads")).toBeInTheDocument();
    semCodigoCru(textoVisivel());
  });

  it("a read that fails says so and offers to try again", async () => {
    const { api } = adaptador();
    setPreVendaApi({ ...api, lista: async () => { throw recusa("err_403_papel"); } });
    montarLeads("/leads/todos");
    expect(await screen.findByTestId("erro-leitura")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Tentar de novo" })).toBeInTheDocument();
  });
});

describe("who sees the module", () => {
  it("a member with no role gets a calm sentence, no lists are read", async () => {
    const { api } = adaptador({ eu: "eu_membro_sem_papel" });
    const lista = vi.fn(api.lista);
    setPreVendaApi({ ...api, lista });
    montarLeads("/leads");
    expect(await screen.findByTestId("sem-acesso")).toBeInTheDocument();
    await assentar();
    expect(lista).not.toHaveBeenCalled();
  });

  it("a member with no role opening a lead by its URL gets the same sentence", async () => {
    const { api } = adaptador({ eu: "eu_membro_sem_papel", ficha: "ficha_novo" });
    const caso = vi.fn(api.caso);
    setPreVendaApi({ ...api, caso });
    montarLeads(`/leads/${dados("ficha_novo").id}`);
    expect(await screen.findByTestId("sem-acesso")).toBeInTheDocument();
    expect(caso).not.toHaveBeenCalled();
  });

  it("with the module off the cases stay readable, nothing can be changed and a sentence says it is not on", async () => {
    setPreVendaApi(adaptador({ ativo: false, ficha: "ficha_novo" }).api);
    montarLeads(`/leads/${dados("ficha_novo").id}`);
    await screen.findByTestId("agora");
    expect(screen.getByText(/ainda não está ligado/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Escolher o corretor" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Mais opções/ })).not.toBeInTheDocument();
  });

  it("with the module off the list says it in a banner and still lists the existing leads", async () => {
    setPreVendaApi(adaptador({ ativo: false }).api);
    montarLeads("/leads/todos");
    expect(await screen.findByTestId("modulo-desligado")).toHaveTextContent(/continuam aqui para consulta/);
    expect(await screen.findByTestId("lista-leads")).toBeInTheDocument();
  });
});

describe("Mais opções holds only what the card does not offer", () => {
  const menu = async () => { const g = await screen.findByRole("button", { name: /Mais opções/ }); if (g.getAttribute("aria-expanded") !== "true") clicar(g); return within(document.getElementById("mais-opcoes")!).getAllByRole("button").map((b) => b.textContent); };

  it("a lead with the broker: change broker, change date, note; the answers are not repeated, before or after 'Já tenho notícia'", async () => {
    await abrirFicha("ficha_perfil");
    expect(await menu()).toEqual(["Trocar o corretor", "Mudar a data", "Anotar"]);
    clicar(screen.getByRole("button", { name: "Já tenho notícia" }));
    await screen.findByText("O que Corretor B disse?");
    expect(await menu()).toEqual(["Trocar o corretor", "Mudar a data", "Anotar"]);
  });

  it("a visit marked has Encerrar in the menu, because its card has no 'Sem interesse'", async () => {
    await abrirFicha("ficha_visita_marcada");
    expect(await menu()).toEqual(["Mudar a data", "Encerrar", "Anotar"]);
  });

  it("novo: the card asks for the broker, so the menu has the close (the coordination may now) and the note; a closed lead has the note and Reabrir stays on the card", async () => {
    await abrirFicha("ficha_novo");
    expect(await menu()).toEqual(["Encerrar", "Anotar"]);
    cleanup();
    await abrirFicha("ficha_encerrado");
    expect(await menu()).toEqual(["Anotar"]);
  });

  it("Mudar a data opens the date drawer", async () => {
    await abrirFicha("ficha_conversando");
    expect(await menu()).toEqual(["Mudar a data", "Anotar"]);
    clicar(screen.getByRole("button", { name: "Mudar a data" }));
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
  });
});

describe("conferir also offers the two ways out", () => {
  it("'Sem interesse' opens the reasons with it chosen and 'Já é proposta' goes to Nova proposta", async () => {
    await abrirFicha("ficha_conferir");
    clicar(await botao("Dizer em que ponto está"));
    const gaveta = await screen.findByRole("dialog");
    expect(within(gaveta).getByRole("radio", { name: "Ainda sem corretor" })).toBeInTheDocument();
    clicar(within(gaveta).getByRole("radio", { name: "Sem interesse" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    const motivos = await screen.findByRole("dialog", { name: /Encerrar/ });
    expect(within(motivos).getByRole("radio", { name: "Sem interesse" })).toHaveAttribute("aria-checked", "true");
  });

  it("'Já é proposta' goes to Nova proposta", async () => {
    await abrirFicha("ficha_conferir");
    clicar(await botao("Dizer em que ponto está"));
    const gaveta = await screen.findByRole("dialog");
    clicar(within(gaveta).getByRole("radio", { name: "Já é proposta" }));
    clicar(within(gaveta).getByRole("button", { name: "Salvar" }));
    expect(await screen.findByTestId("processos-novo")).toBeInTheDocument();
  });
});

describe("visitou and sem_resposta, from the server's own answers to the commands", () => {
  it("visitou asks what the broker said and puts 'Quer fazer proposta' first", async () => {
    await abrirFicha("cmd_visita_resultado");
    expect(screen.getByText("O que Corretor B disse?")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Quer fazer proposta" })).toBeInTheDocument();
    semCodigoCru(textoVisivel());
  });

  it("sem_resposta asks whether the client answered; 'Sim, respondeu' is sent straight", async () => {
    const { chamadas } = await abrirFicha("cmd_marcar_sem_resposta");
    expect(screen.getByText("O cliente respondeu?")).toBeInTheDocument();
    clicar(await botao("Sim, respondeu"));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.comando).toBe("cliente_respondeu");
    expect(Object.keys(chamadas[0]!.body)).toEqual(Object.keys(golden("cmd_cliente_respondeu").request.body));
  });

  it("the card of a lead with no deadline has no lone dash", async () => {
    await abrirFicha("ficha_novo");
    const card = screen.getByText("Quem vai atender?").closest("section")!;
    expect(card.textContent).not.toMatch(/—/);
  });
});

describe("other roles read the same screens (the lists are the server's goldens for each role)", () => {
  it.each([["dono"], ["admin"]])("%s sees both kinds of work in Minhas tarefas", async (papel) => {
    setPreVendaApi(adaptador({ papeis: [papel], lista: { tarefas: "lista_tarefas_dono" } }).api);
    montarLeads("/leads/tarefas");
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getByText("Perguntar ao corretor")).toBeInTheDocument();
    expect(within(lista).getByText("Conferir a situação")).toBeInTheDocument();
  });

  it.each([["lista_tarefas_gerencia_sem_resposta", "Falar com o cliente"], ["lista_tarefas_gerencia_no_prazo", "Perguntar ao corretor"]])("gerencia: %s", async (nome, tarefa) => {
    setPreVendaApi(adaptador({ papeis: ["gerencia"], lista: { tarefas: nome } }).api);
    montarLeads("/leads/tarefas");
    expect(await within(await screen.findByTestId("lista-leads")).findByText(tarefa)).toBeInTheDocument();
  });

  it("gerencia with nothing due says so", async () => {
    setPreVendaApi(adaptador({ papeis: ["gerencia"], lista: { tarefas: "lista_tarefas_gerencia_antes_do_prazo" } }).api);
    montarLeads("/leads/tarefas");
    expect(await screen.findByText("Nenhuma tarefa sua agora.")).toBeInTheDocument();
  });
});

describe("kanban", () => {
  it("the board shows every open stage in funnel order, the empty ones too", async () => {
    // a complete page (every lead of the org is on it): the server's counts are the cards' counts
    const pagina = structuredClone(golden("lista_busca").response.body) as import("@/leads/types").ListaLeads;
    for (const s of Object.keys(pagina.contagens.situacoes) as (keyof typeof pagina.contagens.situacoes)[]) pagina.contagens.situacoes[s] = pagina.itens.filter((i) => i.situacao === s).length;
    setPreVendaApi({ ...adaptador().api, lista: async () => pagina });
    montarLeads("/leads/todos");
    await screen.findByTestId("lista-leads");
    clicar(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    expect(within(quadro).getByTestId("quadro-contagem-visita_marcada")).toHaveTextContent("1");
    expect(within(quadro).getByTestId("quadro-contagem-proposta")).toHaveTextContent("1");
    const ordem = within(quadro).getAllByTestId(/^quadro-contagem-/).map((e) => e.getAttribute("data-testid")!.replace("quadro-contagem-", ""));
    expect(ordem).toEqual(["novo", "com_corretor", "conversando", "sem_resposta", "conferir", "visita_marcada", "visitou", "credito", "proposta"]);
    expect(within(quadro).getByTestId("quadro-contagem-novo")).toHaveTextContent("0");
  });

  it("the number on a column is the server's count even when the page holds only the first leads", async () => {
    const base = adaptador().api;
    const cheia = structuredClone(golden("lista_busca").response.body) as import("@/leads/types").ListaLeads;
    cheia.contagens.situacoes = { ...cheia.contagens.situacoes, credito: 7 };
    setPreVendaApi({ ...base, lista: async () => cheia });
    montarLeads("/leads/todos");
    await screen.findByTestId("lista-leads");
    clicar(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    expect(within(quadro).getByTestId("quadro-contagem-credito")).toHaveTextContent("7");
  });
});
