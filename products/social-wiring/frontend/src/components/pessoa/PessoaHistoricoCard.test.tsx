/** PessoaHistoricoCard — leads with intention/stage, negociações with the person's role, rows link to the Assistant sale. */
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ usePessoaHistorico: vi.fn(), useVinculosDaPessoa: vi.fn() }));
vi.mock("@/hooks/usePessoaHistorico", () => ({ usePessoaHistorico: m.usePessoaHistorico }));
vi.mock("@/hooks/useEmpresaSocios", () => ({ useVinculosDaPessoa: m.useVinculosDaPessoa }));

import type { ReactElement } from "react";
import { cleanup, render as rtlRender, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

const render = (ui: ReactElement) => rtlRender(<MemoryRouter>{ui}</MemoryRouter>);
const SEM_VINCULOS = { isPending: false, isError: false, data: { empresas: [], conjuges_por_venda: [] } };

import { PessoaHistoricoCard, processoHref } from "./PessoaHistoricoCard";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("PessoaHistoricoCard", () => {
  it("shows the person's companies and the spouse recorded IN EACH sale (X in one, Y in another)", () => {
    m.usePessoaHistorico.mockReturnValue({ isPending: false, isError: false, data: { cliente_id: "c1", leads: [], atendimentos: [], negociacoes: [
      { processo_id: "pz", papeis: ["vendedor"], imovel_codigo: "IMVZ", etapa: "Documentos", estado: "em_andamento", data: "2026-12-02T10:00:00Z" },
      { processo_id: "pw", papeis: ["conjuge"], imovel_codigo: "IMVW", etapa: "Proposta", estado: "em_analise", data: "2026-12-01T10:00:00Z" },
    ] } });
    m.useVinculosDaPessoa.mockReturnValue({ isPending: false, isError: false, data: {
      empresas: [{ empresa_id: "e1", razao_social: "Empresa Exemplo LTDA", papeis: ["socio", "administrador"], participacao_pct: 50, desde: null, ate: null }],
      conjuges_por_venda: [
        { processo_id: "pz", conjuge_id: "x", conjuge_nome: "Pessoa X", lado: "vendedor", regime_de_bens: null, data_casamento: null, desde: null, imovel_codigo: "IMVZ" },
        { processo_id: "pw", conjuge_id: "y", conjuge_nome: "Pessoa Y", lado: "comprador", regime_de_bens: null, data_casamento: null, desde: null, imovel_codigo: "IMVW" },
      ] } });
    render(<PessoaHistoricoCard clienteId="c1" />);
    expect(screen.getByTestId("pessoa-historico-conjuge-pz").textContent).toContain("Pessoa X");
    expect(screen.getByTestId("pessoa-historico-conjuge-pw").textContent).toContain("Pessoa Y");
    expect(screen.getByTestId("pessoa-historico-negociacao-pw").textContent).toContain("Cônjuge");
    const empresas = screen.getByTestId("pessoa-historico-empresas");
    expect(empresas.textContent).toContain("Empresa Exemplo LTDA");
    expect(empresas.textContent).toContain("Administrador");
    expect(empresas.querySelector("a")?.getAttribute("href")).toBe("/empresas/e1");
  });

  it("lists leads and negociações with role and a cross-product link", () => {
    m.useVinculosDaPessoa.mockReturnValue(SEM_VINCULOS);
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
    m.useVinculosDaPessoa.mockReturnValue(SEM_VINCULOS);
    render(<PessoaHistoricoCard clienteId="c1" />);
    expect(screen.getByTestId("pessoa-historico-erro")).toBeTruthy();
  });
});
