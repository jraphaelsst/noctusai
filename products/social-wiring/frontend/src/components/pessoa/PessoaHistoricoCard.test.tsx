/** PessoaHistoricoCard — leads with intention/stage, negociações with the person's role, rows link to the Assistant sale. */
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ usePessoaHistorico: vi.fn() }));
vi.mock("@/hooks/usePessoaHistorico", () => ({ usePessoaHistorico: m.usePessoaHistorico }));

import { cleanup, render, screen } from "@testing-library/react";

import { PessoaHistoricoCard, processoHref } from "./PessoaHistoricoCard";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("PessoaHistoricoCard", () => {
  it("lists leads and negociações with role and a cross-product link", () => {
    m.usePessoaHistorico.mockReturnValue({
      isPending: false,
      isError: false,
      data: {
        cliente_id: "c1",
        leads: [{ lead_id: "l1", intencao: "vender", estagio: "fotos", rotulo_estagio: "Fotos", origem: "Portal", imovel_codigo: null, data: "2026-12-01" }],
        atendimentos: [],
        negociacoes: [{ processo_id: "p1", papeis: ["vendedor"], imovel_codigo: "IMV1", etapa: "Proposta", estado: "em_analise", data: "2026-12-02T10:00:00Z" }],
      },
    });
    render(<PessoaHistoricoCard clienteId="c1" />);
    expect(screen.getByTestId("pessoa-historico-leads").textContent).toContain("Vender");
    expect(screen.getByTestId("pessoa-historico-leads").textContent).toContain("Fotos");
    const row = screen.getByTestId("pessoa-historico-negociacao-p1");
    expect(row.textContent).toContain("Vendedor");
    expect(row.textContent).toContain("IMV1");
    expect(row.getAttribute("href")).toBe(processoHref("p1"));
    expect(processoHref("p1")).toMatch(/\/processos\/p1$/);
    expect(screen.getByTestId("pessoa-historico-atendimentos-vazio")).toBeTruthy();
  });

  it("an error is said, never a blank card", () => {
    m.usePessoaHistorico.mockReturnValue({ isPending: false, isError: true, data: undefined });
    render(<PessoaHistoricoCard clienteId="c1" />);
    expect(screen.getByTestId("pessoa-historico-erro")).toBeTruthy();
  });
});
