/** Painel › Funil de conversão: totals, the breakdown table (pt-BR percentages, dashes for rates with no denominator), sort by a rate,
 * the dimension selector re-querying, and the loading / empty / 403 / error states. */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const api = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));

import { FunilConversao, ordenar } from "./FunilConversao";
import type { FunilConversao as Funil, LinhaFunil } from "@/hooks/useAssistantValor";

const linha = (rotulo: string, leads: number, fech: number, lf: number | null, over: Partial<LinhaFunil> = {}): LinhaFunil => ({
  chave: rotulo, rotulo, leads, qualificados: leads, visitas_confirmadas: 1, visitas_realizadas: 1, propostas: 1, propostas_aceitas: 1, fechamentos: fech,
  propostas_recusadas: 0, propostas_total: 1,
  taxas: { qualificacao: 1, confirmacao: 0.5, comparecimento: 1, proposta: 1, aceite: 1, fechamento: 1, lead_fechamento: lf }, ...over,
});
const FUNIL: Funil = {
  desde: "2026-12-01", ate: "2026-12-30", dimensao: "origem",
  total: linha("Total", 3, 1, 1 / 3),
  linhas: [linha("ZAP", 2, 1, 0.5), linha("Instagram", 1, 0, null)],
};

function setup() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(<QueryClientProvider client={qc}><FunilConversao dias={30} /></QueryClientProvider>);
}

beforeEach(() => api.get.mockReset());
afterEach(cleanup);

describe("FunilConversao", () => {
  it("shows a skeleton while loading, then totals and the table with pt-BR percentages", async () => {
    api.get.mockResolvedValue({ data: FUNIL });
    setup();
    expect(screen.getByTestId("funil-skeleton")).toBeTruthy();
    await screen.findByTestId("funil-tabela");
    expect(screen.getByTestId("funil-lead-fechamento").textContent).toContain("33,3%");
    expect(within(screen.getByTestId("funil-etapa-leads")).getByText("3")).toBeTruthy();
    const linhas = screen.getAllByTestId("funil-linha");
    expect(linhas[0].textContent).toContain("ZAP");
    expect(linhas[1].textContent).toContain("—"); // Instagram: lead->fechamento has no number
    expect(api.get).toHaveBeenCalledWith(expect.stringContaining("dimensao=origem"));
  });

  it("changing the dimension queries again", async () => {
    api.get.mockResolvedValue({ data: FUNIL });
    setup();
    await screen.findByTestId("funil-tabela");
    fireEvent.change(screen.getByLabelText("Dividir por"), { target: { value: "corretor" } });
    await waitFor(() => expect(api.get).toHaveBeenCalledWith(expect.stringContaining("dimensao=corretor")));
  });

  it("sorts by a rate on click, rows without the rate last", async () => {
    api.get.mockResolvedValue({ data: { ...FUNIL, linhas: [linha("Instagram", 1, 0, null), linha("ZAP", 2, 1, 0.5), linha("Meta", 1, 0, 0.1)] } });
    setup();
    await screen.findByTestId("funil-tabela");
    fireEvent.click(screen.getByTestId("ordenar-lead_fechamento"));
    expect(screen.getAllByTestId("funil-linha").map((r) => r.textContent?.slice(0, 5))).toEqual(["ZAP1", "Meta1", "Insta"]);
  });

  it("empty cohort, 403 and server error each have their own message", async () => {
    api.get.mockResolvedValueOnce({ data: { ...FUNIL, total: linha("Total", 0, 0, null), linhas: [] } });
    setup();
    await screen.findByTestId("funil-vazio");
    cleanup();
    api.get.mockRejectedValueOnce(Object.assign(new Error("no"), { status: 403 }));
    setup();
    await screen.findByTestId("funil-proibido");
    cleanup();
    api.get.mockRejectedValueOnce(new Error("boom"));
    setup();
    await screen.findByTestId("funil-erro");
  });
});

describe("ordenar", () => {
  it("is a no-op without an order", () => {
    const ls = [linha("A", 1, 0, 0.2), linha("B", 1, 0, 0.9)];
    expect(ordenar(ls, null)).toBe(ls);
    expect(ordenar(ls, { por: "lead_fechamento", sentido: -1 }).map((l) => l.rotulo)).toEqual(["B", "A"]);
  });
});
