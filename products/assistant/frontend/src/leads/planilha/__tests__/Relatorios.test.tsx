/** "Relatórios": the list, one report, the custom one, the files and the delivery history, over the backend's own answers. */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

import { ator, semCodigoCru, textoVisivel } from "@/processos/testing/montar";
import { corpo, golden, recusa } from "../testing/goldens";
import { desmontar, montarPlanilha } from "../testing/montar";

afterEach(() => { cleanup(); desmontar(); vi.restoreAllMocks(); });
const ID = corpo("relatorio_mensal").data.id;

describe("the list", () => {
  it("names each report in words and links to it", async () => {
    montarPlanilha("/leads/relatorios");
    const lista = within(await screen.findByTestId("lista-relatorios"));
    expect(lista.getByRole("link", { name: /Leads de novembro de 2026/ })).toHaveAttribute("href", `/leads/relatorios/${corpo("relatorios").data[1].id}`);
    expect(await lista.findByText(/Canal: Tráfego pago · Negócio: Venda/)).toBeInTheDocument();
    semCodigoCru(textoVisivel());
  });
  it("with none yet, says how to make the first", async () => {
    montarPlanilha("/leads/relatorios", { nomes: { relatorios: "relatorios_vazio" } });
    expect(await screen.findByTestId("relatorios-vazio")).toHaveTextContent("Gerar personalizado");
  });
});

describe("the custom report", () => {
  const abrir = async () => { await screen.findByTestId("lista-relatorios"); ator.click(screen.getByRole("button", { name: "Gerar personalizado" })); return within(await screen.findByRole("dialog")); };
  it("sends the golden request and opens the new report", async () => {
    const { gravados } = montarPlanilha("/leads/relatorios", { nomes: { relatorio: "relatorio_gerado" } });
    const d = await abrir();
    const b = golden("relatorio_gerado").request.body;
    ator.type(d.getByLabelText(/Do dia/), "01/11/2026");
    ator.type(d.getByLabelText(/Até o dia/), "15/11/2026");
    ator.click(d.getByRole("button", { name: /Só uma parte dos leads/ }));
    await d.findByRole("option", { name: "Tráfego pago" });
    ator.choose(d.getByLabelText("Canal"), b.filtros.canal_id[0]);
    ator.choose(d.getByLabelText("Negócio"), b.filtros.transacao);
    ator.click(d.getByRole("button", { name: "Gerar relatório" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Leads de 01/11/2026 a 15/11/2026" })).toBeInTheDocument();
    expect(gravados).toEqual([{ metodo: "gerar", args: [b] }]);
    expect(screen.getByTestId("relatorio-filtros")).toHaveTextContent("Só uma parte dos leads. Canal: Tráfego pago · Negócio: Venda");
  });
  it("the server's refusal lands on the date it names", async () => {
    montarPlanilha("/leads/relatorios", { over: { gerar: async () => { throw recusa("err_periodo_invertido"); } } });
    const d = await abrir();
    ator.click(d.getByRole("button", { name: "Gerar relatório" }));
    expect(await d.findByText("A data final é anterior à inicial.")).toBeInTheDocument();
    await waitFor(() => expect(d.getByLabelText(/Até o dia/)).toHaveAttribute("aria-invalid", "true"));
  });
});

describe("one report", () => {
  it("shows the server's numbers, opens the same lines, and never the note for developers", async () => {
    montarPlanilha(`/leads/relatorios/${ID}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Leads de novembro de 2026" })).toBeInTheDocument();
    const p = corpo("relatorio_mensal").data.payload;
    expect(screen.getByRole("link", { name: String(p.leads.total) })).toHaveAttribute("href", "/leads/planilha?visao=livre&de=2026-11-01&ate=2026-11-30");
    expect(screen.getByText("1 (agora 5, +400%)")).toBeInTheDocument();
    expect(screen.getByText("R$ 850.000")).toBeInTheDocument();
    for (const g of p.leads.por_canal) expect(screen.getAllByText(g.label).length).toBeGreaterThan(0);
    expect(screen.getByText("4 leads estão sem atendente")).toBeInTheDocument();
    expect(textoVisivel()).not.toContain("NOC-REMEDIATE");
    semCodigoCru(textoVisivel());
  });
  it("a delivery that was only a test is said as one", async () => {
    montarPlanilha(`/leads/relatorios/${ID}`);
    expect(await screen.findByTestId("historico-entrega")).toHaveTextContent("WhatsApp: foi só um teste, ninguém recebeu");
  });
  it("downloads the file under a name with the period, and says when it could not", async () => {
    const nomes: string[] = [];
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) { nomes.push(this.download); });
    URL.createObjectURL = () => "blob:x"; URL.revokeObjectURL = () => {};
    const { gravados } = montarPlanilha(`/leads/relatorios/${ID}`);
    ator.click(await screen.findByRole("button", { name: "Baixar Excel" }));
    await waitFor(() => expect(nomes).toEqual(["leads-2026-11-01-a-2026-11-30.xlsx"]));
    expect(gravados).toEqual([{ metodo: "exportar", args: [ID, "xlsx"] }]);
    cleanup();
    montarPlanilha(`/leads/relatorios/${ID}`, { over: { exportar: async () => { throw recusa("err_403_nao_dono"); } } });
    ator.click(await screen.findByRole("button", { name: "Baixar PDF" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Você não tem permissão para esta ação.");
  });
  it("a link to a report that does not exist is not a broken page, and it is never taken for a lead", async () => {
    const { ApiError } = await import("@noctusai/lib");
    montarPlanilha("/leads/relatorios/nada", { over: { relatorio: async () => { throw new ApiError(404, "x", { detail: "Relatório não encontrado.", code: "nao_encontrado" }); } } });
    expect(await screen.findByTestId("relatorio-inexistente")).toBeInTheDocument();
  });
});
