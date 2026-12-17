/** EmpresaPage — the EMPRESA box: its people with their roles, its own documents and the sales it is in (synthetic data only). */
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ useEmpresa: vi.fn(), useSociosDaEmpresa: vi.fn(), useNegociacoesDaEmpresa: vi.fn(), useDesvincularSocio: vi.fn(),
  useEmpresaDocumentos: vi.fn(), mutate: vi.fn() }));
vi.mock("@/hooks/useEmpresaSocios", () => ({ useEmpresa: m.useEmpresa, useSociosDaEmpresa: m.useSociosDaEmpresa,
  useNegociacoesDaEmpresa: m.useNegociacoesDaEmpresa, useDesvincularSocio: m.useDesvincularSocio, useVinculosDaPessoa: vi.fn() }));
vi.mock("@/hooks/useEmpresas", () => ({ useEmpresaDocumentos: m.useEmpresaDocumentos }));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import EmpresaPage from "./EmpresaPage";

afterEach(() => { cleanup(); vi.clearAllMocks(); });
const ok = <T,>(data: T) => ({ isPending: false, isError: false, data });

describe("EmpresaPage", () => {
  it("shows the company's people, documents and sales, and ends a link", () => {
    m.useEmpresa.mockReturnValue(ok({ id: "e1", cnpj: "11.222.333/0001-81", razao_social: "Empresa Exemplo LTDA", nome_fantasia: null }));
    m.useSociosDaEmpresa.mockReturnValue(ok({ items: [{ cliente_id: "c1", nome: "Ana Exemplo", papeis: ["socio", "administrador"], participacao_pct: 50,
      desde: "2019-03-01", ate: null, origem: "manual" }], eventos: [{ evento: "socio_vinculado", cliente_id: "c1", nome: "Ana Exemplo", por: null, quando: "2026-12-16T10:00:00Z" }] }));
    m.useEmpresaDocumentos.mockReturnValue(ok({ items: [{ id: "d1", tipo_documento: "contrato_social", created_at: "2026-12-16T10:00:00Z" }] }));
    m.useNegociacoesDaEmpresa.mockReturnValue(ok({ items: [{ processo_id: "p1", papel: "comprador", lado: "comprador", imovel_codigo: "IMV1", terminal: false, desde: null }] }));
    m.useDesvincularSocio.mockReturnValue({ isPending: false, mutate: m.mutate });
    render(<MemoryRouter initialEntries={["/empresas/e1"]}><Routes><Route path="/empresas/:empresaId" element={<EmpresaPage />} /></Routes></MemoryRouter>);
    expect(screen.getByText("Empresa Exemplo LTDA")).toBeTruthy();
    const socios = screen.getByTestId("empresa-socios");
    expect(socios.textContent).toContain("Ana Exemplo");
    expect(socios.textContent).toContain("Administrador");
    expect(screen.getByTestId("empresa-eventos").textContent).toContain("Ana Exemplo entrou");
    expect(screen.getByTestId("empresa-documentos").textContent).toContain("Contrato social");
    expect(screen.getByTestId("empresa-negociacoes").textContent).toContain("Compradora");
    fireEvent.click(screen.getByRole("button", { name: "Encerrar o vínculo de Ana Exemplo" }));
    expect(m.mutate.mock.calls[0][0]).toBe("c1");
  });
});
