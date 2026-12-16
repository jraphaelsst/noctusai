/** "Planilha": what the office sees and changes, over the backend's own answers (no response is written by hand). */
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

import { ator, semCodigoCru, textoVisivel } from "@/processos/testing/montar";
import { corpo, golden, recusa } from "../testing/goldens";
import { desmontar, montarPlanilha } from "../testing/montar";
import type { LinhaLead, PaginaTabela } from "../types";

afterEach(() => { cleanup(); desmontar(); });
const NOVEMBRO = "/leads/planilha?visao=mes&ref=2026-11-30";
const linhas = () => within(screen.getByTestId("planilha-linhas")).getAllByRole("listitem");
const endereco = () => screen.getByTestId("endereco").textContent;

describe("the table", () => {
  it("shows every lead of the month, the server's total, and says how it differs from the board", async () => {
    montarPlanilha(NOVEMBRO);
    await screen.findByTestId("planilha-linhas");
    const g = corpo<PaginaTabela>("tabela_mes");
    expect(linhas()).toHaveLength(g.data.length);
    for (const l of g.data) if (l.cliente_nome) expect(screen.getByText(l.cliente_nome)).toBeInTheDocument();
    expect(screen.getByTestId("planilha-total")).toHaveTextContent(`${g.total} leads`);
    expect(screen.getByTestId("planilha-periodo")).toHaveTextContent("novembro de 2026");
    expect(screen.getByTestId("planilha-frase")).toHaveTextContent("um por linha");
    expect(within(screen.getByTestId("planilha-frase")).getByRole("link", { name: "Todos" })).toHaveAttribute("href", "/leads/todos");
    semCodigoCru(textoVisivel());
  });

  it("a canal the spreadsheet wrote in its own way is shown as it was written, not hidden", async () => {
    montarPlanilha(NOVEMBRO);
    await screen.findByTestId("planilha-linhas");
    const cru = corpo<PaginaTabela>("tabela_mes").data.find((l) => !l.origem && l.origem_raw)!;
    expect(screen.getByText(cru.origem_raw!)).toBeInTheDocument();
  });

  it("month, week and chosen dates live in the address, and so do the filters", async () => {
    const { consultas } = montarPlanilha(NOVEMBRO);
    await screen.findByTestId("planilha-linhas");
    ator.click(screen.getByRole("button", { name: "Mês anterior" }));
    expect(screen.getByTestId("planilha-periodo")).toHaveTextContent("outubro de 2026");
    ator.click(screen.getByRole("button", { name: "Semana" }));
    expect(endereco()).toContain("visao=semana");
    ator.click(screen.getByRole("button", { name: "Outras datas" }));
    expect(screen.getByLabelText(/^De/)).toBeInTheDocument();
    const canal = corpo("opcoes").data.canais[1];
    await screen.findByRole("option", { name: canal.label });
    ator.choose(screen.getByLabelText("Filtrar por canal"), canal.id);
    await waitFor(() => expect(consultas.at(-1)).toMatchObject({ visao: "livre", canal: canal.id, page: 1 }));
    ator.click(screen.getByRole("button", { name: "Limpar filtros" }));
    expect(endereco()).not.toContain("canal=");
  });

  it("an empty month says so in words", async () => {
    montarPlanilha(NOVEMBRO, { nomes: { tabela: "tabela_vazia" } });
    expect(await screen.findByTestId("planilha-vazia")).toHaveTextContent("Nenhum lead neste período.");
  });

  it("dates the wrong way round are said on the field and nothing is asked", async () => {
    const { consultas } = montarPlanilha("/leads/planilha?visao=livre&de=2026-11-30&ate=2026-11-01");
    expect(await screen.findByText("O fim vem antes do começo.")).toBeInTheDocument();
    expect(consultas).toHaveLength(0);
  });
});

describe("adding a line", () => {
  const abrir = async () => { await screen.findByTestId("planilha-linhas"); ator.click(screen.getByRole("button", { name: "Adicionar à planilha" })); await screen.findByLabelText("Código do imóvel"); };

  it("sends the golden request and the new line is on the screen with no new read", async () => {
    const { gravados } = montarPlanilha(NOVEMBRO); // the adapter answers no table read after the write
    await abrir();
    const b = golden("lead_novo").request.body;
    const d = within(screen.getByRole("dialog"));
    await d.findByRole("option", { name: "Bia Teste" });
    ator.type(d.getByLabelText(/Dia em que chegou/), "30/11/2026");
    ator.type(d.getByLabelText("Código do imóvel"), b.codigo_imovel);
    ator.type(d.getByLabelText("Nome do cliente"), b.cliente_nome);
    ator.type(d.getByLabelText("Telefone ou e-mail"), b.contato);
    ator.choose(d.getByLabelText("Canal (de onde veio)"), b.origem_id);
    ator.choose(d.getByLabelText("Negócio"), b.transacao);
    ator.choose(d.getByLabelText("Atendente"), b.atendente_id);
    ator.choose(d.getByLabelText("Corretor"), b.corretor_id);
    ator.click(d.getByRole("button", { name: /Mais campos/ }));
    ator.choose(d.getByLabelText("Temperatura"), b.temperatura);
    ator.choose(d.getByLabelText("Tipo do anúncio"), b.anuncio_tier);
    ator.type(d.getByLabelText("Observações"), b.observacoes);
    ator.click(d.getByRole("button", { name: "Adicionar" }));
    expect(await screen.findByTestId("aviso")).toHaveTextContent("Lead adicionado à planilha.");
    expect(gravados).toEqual([{ metodo: "criar", args: [b] }]);
    expect(screen.getByText(b.cliente_nome)).toBeInTheDocument();
    expect(screen.getByTestId("planilha-total")).toHaveTextContent("6 leads");
  });

  it("without the property code nothing is sent and the field says why", async () => {
    const { gravados } = montarPlanilha(NOVEMBRO);
    await abrir();
    ator.click(screen.getByRole("button", { name: "Adicionar" }));
    expect(await screen.findByText("Digite o código do imóvel.")).toBeInTheDocument();
    expect(gravados).toHaveLength(0);
  });
});

describe("correcting a line", () => {
  it("sends only what changed, and the row takes the server's answer", async () => {
    const r = corpo<{ data: LinhaLead }>("lead_editado").data;
    const { gravados } = montarPlanilha(`${NOVEMBRO}&linha=${r.id}`);
    const pedido = golden("lead_editado").request.body;
    const nome = await screen.findByLabelText("Nome do cliente");
    const d = within(screen.getByRole("dialog"));
    await d.findByRole("option", { name: "Site" });
    // the old spelling is told, so the person knows which canal to choose
    expect(d.getByText("Na planilha antiga estava “PLACA AZUL”.")).toBeInTheDocument();
    ator.type(nome, pedido.cliente_nome);
    ator.choose(d.getByLabelText("Canal (de onde veio)"), pedido.origem_id);
    ator.click(d.getByRole("button", { name: /Mais campos/ }));
    ator.choose(d.getByLabelText("Temperatura"), pedido.temperatura);
    ator.click(d.getByRole("button", { name: "Salvar" }));
    expect(await screen.findByTestId("aviso")).toHaveTextContent("Lead corrigido.");
    expect(gravados).toEqual([{ metodo: "editar", args: [r.id, pedido] }]);
    // the router commits the closed row inside a transition (react-router's
    // MemoryRouter wraps navigation in startTransition), so the urgent "Lead
    // corrigido." render can land first; the address is awaited, not read.
    await waitFor(() => expect(endereco()).not.toContain("linha="));
  });

  it("a refusal is written on the field it names, the drawer stays and what was typed too", async () => {
    const l = corpo<PaginaTabela>("tabela_mes").data[0];
    montarPlanilha(`${NOVEMBRO}&linha=${l.id}`, { over: { editar: async () => { throw recusa("err_imovel_desconhecido"); } } });
    const codigo = await screen.findByLabelText("Código do imóvel");
    ator.type(codigo, "ZZ999");
    ator.click(screen.getByRole("button", { name: "Salvar" }));
    const erro = await screen.findByText(/Imóvel ZZ999 não está cadastrado/);
    expect(screen.getByLabelText("Código do imóvel")).toHaveAttribute("aria-describedby", erro.closest("[id]")!.id);
    expect(screen.getByLabelText("Código do imóvel")).toHaveValue("ZZ999");
    expect(screen.getByLabelText("Código do imóvel")).toHaveAttribute("aria-invalid", "true");
  });
});
