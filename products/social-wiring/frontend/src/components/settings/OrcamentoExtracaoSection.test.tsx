/**
 * Configurações → Leitura de documentos (monthly document-reading budget): loading never lies, the summary shows limit,
 * spend, percent, thresholds and whether paid reading is paused, an invalid value is refused before the request, a save
 * sends the number and writes the answer into the cache, a refused save keeps the typed value and shows the server's
 * sentence. Synthetic values only.
 */
import React from "react";
import * as rtl from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

afterEach(() => rtl.cleanup());

vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

const api = vi.hoisted(() => ({ get: vi.fn(), put: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("@noctusai/seed/infra", () => ({ api }));

import { toast } from "sonner";
import { OrcamentoExtracaoSection, lerValor } from "./OrcamentoExtracaoSection";
import { ORCAMENTO_EXTRACAO_KEY } from "@/hooks/useOrcamentoExtracao";

const estado = (over: Record<string, unknown> = {}) => ({
  orcamento_mensal_brl: 200,
  padrao: true,
  gasto_mes_brl: 150,
  uso_percentual: 75,
  limiar_atual: null,
  leitura_paga_permitida: true,
  limiares: [80, 90, 95, 100],
  ...over,
});

let qc: QueryClient;
function renderSection() {
  return rtl.render(
    <QueryClientProvider client={qc}>
      <OrcamentoExtracaoSection />
    </QueryClientProvider>,
  );
}
const input = () => rtl.screen.getByTestId("orcamento-input") as HTMLInputElement;
const salvar = () => rtl.screen.getByTestId("orcamento-salvar") as HTMLButtonElement;

beforeEach(() => {
  qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  Object.values(api).forEach((m) => m.mockReset());
  vi.clearAllMocks();
});

describe("lerValor", () => {
  it("accepts reais with a comma, refuses zero, negatives, text and values over the ceiling", () => {
    expect(lerValor("250")).toBe(250);
    expect(lerValor("250,50")).toBe(250.5);
    expect(lerValor("1.000,00")).toBe(1000);
    expect(lerValor("0")).toBeNull();
    expect(lerValor("-5")).toBeNull();
    expect(lerValor("abc")).toBeNull();
    expect(lerValor("1000001")).toBeNull();
  });
});

describe("OrcamentoExtracaoSection", () => {
  it("shows a spinner, not an empty section, while the first load is pending", () => {
    api.get.mockReturnValue(new Promise(() => {}));
    renderSection();
    expect(rtl.screen.getByTestId("orcamento-carregando")).toBeTruthy();
    expect(rtl.screen.queryByText("Orçamento de leitura de documentos")).toBeNull();
  });

  it("shows the limit, the spend, the percent, the thresholds and that reading is running", async () => {
    api.get.mockResolvedValue(estado({ limiar_atual: 80, gasto_mes_brl: 160, uso_percentual: 80 }));
    renderSection();
    await rtl.screen.findByTestId("orcamento-resumo");
    expect(rtl.screen.getByTestId("orcamento-gasto").textContent).toContain("160,00");
    expect(rtl.screen.getByTestId("orcamento-limite").textContent).toContain("200,00");
    expect(rtl.screen.getByTestId("orcamento-uso").textContent).toBe("80%");
    expect(rtl.screen.getByTestId("orcamento-limiar-80").textContent).toContain("atingido");
    expect(rtl.screen.getByTestId("orcamento-limiar-90").textContent).toContain("ainda não");
    expect(rtl.screen.getByTestId("orcamento-status-ok")).toBeTruthy();
    expect(rtl.screen.queryByTestId("orcamento-status-pausada")).toBeNull();
  });

  it("says plainly that paid reading is paused at 100%", async () => {
    api.get.mockResolvedValue(
      estado({ limiar_atual: 100, gasto_mes_brl: 200, uso_percentual: 100, leitura_paga_permitida: false }),
    );
    renderSection();
    const aviso = await rtl.screen.findByTestId("orcamento-status-pausada");
    expect(aviso.textContent).toContain("Leitura paga pausada");
    expect(rtl.screen.getByTestId("orcamento-limiar-100").textContent).toContain("atingido");
  });

  it("shows a retry, not a blank page, when the first load fails", async () => {
    api.get.mockRejectedValueOnce(new Error("falha")).mockResolvedValueOnce(estado());
    renderSection();
    await rtl.screen.findByTestId("orcamento-erro");
    rtl.fireEvent.click(rtl.screen.getByTestId("orcamento-tentar-novamente"));
    await rtl.screen.findByTestId("orcamento-resumo");
  });

  it("refuses an invalid value before any request and flags the unsaved edit", async () => {
    api.get.mockResolvedValue(estado());
    renderSection();
    await rtl.screen.findByTestId("orcamento-resumo");
    expect(salvar().disabled).toBe(true);
    rtl.fireEvent.change(input(), { target: { value: "0" } });
    expect(rtl.screen.getByTestId("orcamento-erro-valor")).toBeTruthy();
    expect(salvar().disabled).toBe(true);
    expect(api.put).not.toHaveBeenCalled();
  });

  it("saves the typed limit and writes the answer into the cache", async () => {
    api.get.mockResolvedValue(estado({ limiar_atual: 80, uso_percentual: 80, gasto_mes_brl: 160 }));
    const salvo = estado({ orcamento_mensal_brl: 400, padrao: false, uso_percentual: 40, gasto_mes_brl: 160 });
    // A real server answers the settle refetch with the saved state too, so the fake does the same.
    api.put.mockImplementation(async () => {
      api.get.mockResolvedValue(salvo);
      return salvo;
    });
    renderSection();
    await rtl.screen.findByTestId("orcamento-resumo");
    rtl.fireEvent.change(input(), { target: { value: "400" } });
    rtl.fireEvent.click(salvar());
    await rtl.waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/card-hub/extracao/orcamento", { orcamento_mensal_brl: 400 }));
    await rtl.waitFor(() =>
      expect((qc.getQueryData(ORCAMENTO_EXTRACAO_KEY) as { orcamento_mensal_brl: number }).orcamento_mensal_brl).toBe(400),
    );
    await rtl.waitFor(() => expect(rtl.screen.getByTestId("orcamento-limite").textContent).toContain("400,00"));
    expect(toast.success).toHaveBeenCalled();
  });

  it("keeps the typed value and shows the server's sentence when the save is refused", async () => {
    api.get.mockResolvedValue(estado());
    api.put.mockRejectedValue({ body: { error: { message: "Restrito a administradores da plataforma NoctusAI." } } });
    renderSection();
    await rtl.screen.findByTestId("orcamento-resumo");
    rtl.fireEvent.change(input(), { target: { value: "300" } });
    rtl.fireEvent.click(salvar());
    await rtl.waitFor(() =>
      expect(toast.error).toHaveBeenCalledWith("Restrito a administradores da plataforma NoctusAI."),
    );
    expect(input().value).toBe("300");
  });
});
