/** Painel › Funil de conversão: the lead part (unit: lead) and the proposta part (unit: proposta) with the boundary between them, step
 * rates in pt-BR (dash when nobody reached the stage), sort by a step rate, the closing-source notice, the proposta drill-down, and the
 * loading / empty / 403 / error states. */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const api = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));

import { FunilConversao, ordenar } from "./FunilConversao";
import type { FunilConversao as Funil, LinhaFunilLeads, LinhaFunilPropostas } from "@/hooks/useAssistantValor";

const ETL = ["leads", "qualificados", "visita_marcada", "visita_realizada", "com_proposta"];
const cel = (etapa: string, n: number | null, avancaram: number | null) => ({
  etapa, n, avancaram, taxa: n && avancaram !== null ? avancaram / n : null, implicitos: 0,
});
const leads = (rotulo: string, ns: number[], chave: string | null = rotulo): LinhaFunilLeads => ({
  chave, rotulo, etapas: ETL.map((e, i) => cel(e, ns[i], i < ns.length - 1 ? ns[i + 1] : null)),
});
const props = (rotulo: string, ns: (number | null)[], chave: string | null = rotulo): LinhaFunilPropostas => ({
  chave, rotulo,
  etapas: [cel("criadas", ns[0], ns[1]), cel("aceitas", ns[1], ns[2]), cel("fechadas", ns[2], null)],
  desfechos: { aberta: 1, recusada: 1, aceita: 1, fechada: ns[2], distratada: ns[2] === null ? null : 0 },
});
const FUNIL: Funil = {
  desde: "2026-12-01", ate: "2026-12-30", dimensao: "origem",
  leads: { unidade: "lead", total: leads("Total", [4, 3, 2, 2, 1]), linhas: [leads("ZAP", [3, 3, 2, 2, 1]), leads("(sem informação)", [1, 0, 0, 0, 0], null)] },
  propostas: {
    unidade: "proposta", fechamento_fonte: "indisponivel", leads_com_proposta: 1, negocios_sem_proposta: null,
    total: props("Total", [3, 1, null]), linhas: [props("ZAP", [3, 1, null])],
  },
};

function setup() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(<QueryClientProvider client={qc}><FunilConversao dias={30} /></QueryClientProvider>);
}

beforeEach(() => api.get.mockReset());
afterEach(cleanup);

describe("FunilConversao", () => {
  it("shows the lead part, the unit boundary and the proposta part with step rates in pt-BR", async () => {
    api.get.mockResolvedValue({ data: FUNIL });
    setup();
    expect(screen.getByTestId("funil-skeleton")).toBeTruthy();
    await screen.findByTestId("funil-leads-tabela");
    expect(screen.getByTestId("funil-unidade-lead").textContent).toContain("unidade: lead");
    expect(screen.getByTestId("funil-unidade-proposta").textContent).toContain("unidade: proposta");
    expect(screen.getByTestId("funil-fronteira").textContent).toContain("1 leads com proposta geraram 3 propostas");
    const total = screen.getByTestId("funil-leads-total");
    expect(total.textContent).toContain("75%"); // 3 of the 4 leads were qualified
    const semInfo = screen.getAllByTestId("funil-leads-linha")[1];
    expect(semInfo.textContent).toContain("(sem informação)");
    expect(semInfo.textContent).toContain("—"); // nobody reached "qualificados" in that row: no rate
    expect(screen.getByTestId("funil-fechamento-indisponivel")).toBeTruthy();
    expect(within(screen.getByTestId("funil-propostas-total")).getByText("33,3%", { exact: false })).toBeTruthy();
    expect(api.get).toHaveBeenCalledWith(expect.stringContaining("dimensao=origem"));
  });

  it("changing the dimension queries again", async () => {
    api.get.mockResolvedValue({ data: FUNIL });
    setup();
    await screen.findByTestId("funil-leads-tabela");
    fireEvent.change(screen.getByLabelText("Dividir por"), { target: { value: "corretor" } });
    await waitFor(() => expect(api.get).toHaveBeenCalledWith(expect.stringContaining("dimensao=corretor")));
  });

  it("sorts the lead rows by a step rate, rows without the rate last", async () => {
    api.get.mockResolvedValue({ data: { ...FUNIL, leads: { ...FUNIL.leads, linhas: [
      leads("Inst", [1, 0, 0, 0, 0]), leads("ZAP", [2, 2, 1, 1, 0]), leads("Meta", [4, 1, 0, 0, 0]), leads("Nada", [0, 0, 0, 0, 0]),
    ] } } });
    setup();
    await screen.findByTestId("funil-leads-tabela");
    fireEvent.click(screen.getByTestId("ordenar-funil-leads-leads"));
    expect(screen.getAllByTestId("funil-leads-linha").map((r) => r.textContent?.slice(0, 4))).toEqual(["ZAP2", "Meta", "Inst", "Nada"]);
  });

  it("clicking a proposta row lists its propostas, and the outcome filter re-queries", async () => {
    api.get.mockImplementation(async (url?: unknown) => (String(url).includes("/propostas?") ? { data: { total: 1, fechamento_fonte: "indisponivel", itens: [{
      proposta_id: "p1", lead_id: "l1", atendimento_id: "a1", imovel_codigo: "ONE1", desfecho: "recusada", criada_em: "2026-12-02T10:00:00Z",
      aceita_em: null, recusada_em: "2026-12-03T10:00:00Z", fechado_em: null, distratado_em: null, corretores: [{ id: "c1", nome: "Ana" }], responsavel: null,
    }] } } : { data: FUNIL }));
    setup();
    await screen.findByTestId("funil-propostas-tabela");
    fireEvent.click(within(screen.getAllByTestId("funil-propostas-linha")[0]).getByRole("button", { name: "ZAP" }));
    const item = await screen.findByTestId("propostas-item");
    expect(item.textContent).toContain("ONE1");
    expect(item.textContent).toContain("Recusada");
    expect(item.textContent).toContain("Ana");
    expect(api.get).toHaveBeenCalledWith(expect.stringMatching(/valor\/propostas\?.*dimensao=origem.*chave=ZAP/));
    fireEvent.change(screen.getByLabelText("Desfecho"), { target: { value: "aceita" } });
    await waitFor(() => expect(api.get).toHaveBeenCalledWith(expect.stringContaining("desfecho=aceita")));
  });

  it("empty cohort, 403 and server error each have their own message", async () => {
    api.get.mockResolvedValueOnce({ data: { ...FUNIL, leads: { ...FUNIL.leads, total: leads("Total", [0, 0, 0, 0, 0]), linhas: [] } } });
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
  it("is a no-op without an order and sorts by one stage's step rate", () => {
    const ls = [leads("A", [5, 1, 0, 0, 0]), leads("B", [2, 2, 0, 0, 0])];
    expect(ordenar(ls, null)).toBe(ls);
    expect(ordenar(ls, { etapa: "leads", sentido: -1 }).map((l) => l.rotulo)).toEqual(["B", "A"]);
  });
});
