import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const api = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));
// The conversion funnel has its own suite (FunilConversao.test.tsx); this page test stubs it rather than shaping its payload.
vi.mock("@/components/julia/painel/FunilConversao", () => ({ FunilConversao: () => <div data-testid="funil-stub" /> }));
vi.mock("recharts", async () => {
  const React = await import("react");
  const Nil = () => null;
  return {
    ResponsiveContainer: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>,
    BarChart: Nil, Bar: Nil, XAxis: Nil, YAxis: Nil, CartesianGrid: Nil, Tooltip: Nil, Legend: Nil,
  };
});

import JuliaPainel from "./Painel";

const BASE = {
  atividades: { consumo: { turnos: 120, custo_usd: 1.5, limite_diario_usd: 5 }, cobrancas: 4, pre_agendamentos: 7 },
  funil: { topo: 200, atendidos: 150, enviados: 50 },
  por_canal: [{ canal: "WhatsApp", total: 120 }],
  status_por_canal: [{ canal: "WhatsApp", enviado: 50, nao_pronto: 10, erro: 2 }],
  por_hora: Array.from({ length: 24 }, (_, i) => i),
  fora_horario_pct: 35,
  por_dia_semana: [1, 2, 3, 4, 5, 6, 7],
  melhor_dia: 6,
  seis_meses: [{ mes: "2026-10", enviado: 5, nao_enviado: 3 }],
};

const VALOR = {
  desde: "2026-11-13", ate: "2026-12-12",
  leads_qualificados: { total: 9, estagio_minimo: 4, lead_pronto: 5 },
  visitas_confirmadas: { total: 8 },
  visitas_resultado: {
    confirmadas: 8, realizadas: 5, pendentes: 1, taxa_comparecimento: 0.625,
    nao_realizadas: { total: 2, por_motivo: { cliente_nao_compareceu: 1, cliente_desistiu: 0, imovel_indisponivel: 0, outro: 1 } },
  },
  tempo_primeira_resposta: { n: 6, mediana_corrido_s: 90, mediana_util_s: null, n_sem_util: 6, por_agente: 5, por_humano: 1 },
};

function setup(data: unknown = BASE) {
  api.get.mockImplementation(async (url: string) => (url.startsWith("/api/assistant/valor/resumo") ? { data: VALOR } : { data }));
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<MemoryRouter><QueryClientProvider client={qc}><JuliaPainel /></QueryClientProvider></MemoryRouter>);
}

beforeEach(() => vi.clearAllMocks());
afterEach(cleanup);

describe("Painel", () => {
  it("renders atividades with links and funnel percentages", async () => {
    setup();
    expect(await screen.findByText("120 turnos")).toBeTruthy();
    expect(screen.getByTestId("atividade-cobrancas").getAttribute("href")).toBe("/julia/notificacoes?tipo=cobranca_atendimento");
    expect(screen.getByTestId("atividade-pre-agendamentos").getAttribute("href")).toBe("/julia/visitas");
    expect(screen.getByTestId("funil-topo-pct").textContent).toBe("100%");
    expect(screen.getByTestId("funil-atendidos-pct").textContent).toBe("75%");
    expect(screen.getByTestId("funil-enviados-pct").textContent).toBe("25%");
    expect(screen.getByTestId("dados-por-canal").textContent).toContain("WhatsApp: 120");
    expect(screen.getByText(/35% fora do horário comercial/)).toBeTruthy();
    expect(screen.getByText(/Melhor dia da semana: Domingo/)).toBeTruthy();
  });

  it("shows 'Consumo indisponível' when consumo is null", async () => {
    setup({ ...BASE, atividades: { ...BASE.atividades, consumo: null } });
    expect(await screen.findByText("Consumo indisponível")).toBeTruthy();
  });

  it("shows the empty-month state", async () => {
    setup({ ...BASE, funil: { topo: 0, atendidos: 0, enviados: 0 } });
    expect(await screen.findByTestId("painel-vazio")).toBeTruthy();
    expect(screen.getByTestId("funil-topo-pct").textContent).toBe("0%");
  });

  it("refetches with the new month keeping data on screen", async () => {
    setup();
    await screen.findByText("120 turnos");
    fireEvent.change(screen.getByLabelText("Mês"), { target: { value: "2026-09" } });
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/julia/painel?mes=2026-09"));
    expect(screen.queryByTestId("painel-skeleton")).toBeNull();
  });

  it("shows the Assistant value metric: leads, confirmed -> realizadas with the rate, not-realizadas by reason, first reply", async () => {
    setup();
    expect((await screen.findByTestId("valor-leads")).textContent).toContain("9");
    expect(screen.getByTestId("valor-visitas").textContent).toContain("8 → 5");
    expect(screen.getByTestId("valor-taxa").textContent).toBe("Comparecimento: 62,5%");
    expect(screen.getByTestId("motivo-cliente_nao_compareceu").textContent).toBe("Cliente não compareceu: 1");
    expect(screen.getByTestId("valor-mediana").textContent).toBe("2 min");
    expect(screen.getByTestId("valor-primeira-resposta").textContent).toContain("Em horário útil: —");
    expect(api.get.mock.calls.some(([u]) => String(u).startsWith("/api/assistant/valor/resumo?desde="))).toBe(true);
  });

  it("refetches the value metric when the period changes", async () => {
    setup();
    await screen.findByTestId("valor-leads");
    api.get.mockClear();
    fireEvent.change(screen.getByLabelText("Período"), { target: { value: "7" } });
    await waitFor(() => expect(api.get.mock.calls.some(([u]) => String(u).startsWith("/api/assistant/valor/resumo"))).toBe(true));
  });

  it("explains a 403 (non-admin) instead of an error, and shows a real error otherwise", async () => {
    api.get.mockImplementation(async (url: string) => {
      if (url.startsWith("/api/assistant/valor/resumo")) throw Object.assign(new Error("forbidden"), { status: 403 });
      return { data: BASE };
    });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<MemoryRouter><QueryClientProvider client={qc}><JuliaPainel /></QueryClientProvider></MemoryRouter>);
    expect(await screen.findByTestId("valor-proibido")).toBeTruthy();
    expect(await screen.findByText("120 turnos")).toBeTruthy();  // the rest of the Painel is unaffected
  });

  it("shows an alert when the value metric fails for another reason", async () => {
    api.get.mockImplementation(async (url: string) => {
      if (url.startsWith("/api/assistant/valor/resumo")) throw new Error("boom");
      return { data: BASE };
    });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<MemoryRouter><QueryClientProvider client={qc}><JuliaPainel /></QueryClientProvider></MemoryRouter>);
    expect((await screen.findByTestId("valor-erro")).textContent).toContain("boom");
  });

  it("says so when the period has no results", async () => {
    api.get.mockImplementation(async (url: string) => (url.startsWith("/api/assistant/valor/resumo")
      ? { data: { ...VALOR, leads_qualificados: { total: 0, estagio_minimo: 0, lead_pronto: 0 },
          visitas_resultado: { ...VALOR.visitas_resultado, confirmadas: 0, realizadas: 0, pendentes: 0, taxa_comparecimento: null,
            nao_realizadas: { total: 0, por_motivo: VALOR.visitas_resultado.nao_realizadas.por_motivo } },
          tempo_primeira_resposta: { ...VALOR.tempo_primeira_resposta, n: 0, mediana_corrido_s: null } } }
      : { data: BASE }));
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<MemoryRouter><QueryClientProvider client={qc}><JuliaPainel /></QueryClientProvider></MemoryRouter>);
    expect(await screen.findByTestId("valor-vazio")).toBeTruthy();
    expect(screen.getByTestId("valor-taxa").textContent).toBe("Comparecimento: —");
  });
});
