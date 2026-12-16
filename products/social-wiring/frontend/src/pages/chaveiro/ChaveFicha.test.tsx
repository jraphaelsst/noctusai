import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ useChave: vi.fn(), mutate: vi.fn(), abrirPdf: vi.fn() }));
vi.mock("@/hooks/useChaveiro", async (orig) => ({
  ...(await orig<typeof import("@/hooks/useChaveiro")>()),
  useChave: m.useChave,
  useMovimentoSimples: () => ({ mutate: m.mutate, isPending: false, isError: false }),
  abrirPdf: m.abrirPdf,
}));
vi.mock("@/components/chaveiro/MovimentoAssinadoDrawer", () => ({
  MovimentoAssinadoDrawer: ({ acao }: { acao: string }) => <div data-testid="drawer-assinado">{acao}</div>,
}));
vi.mock("@noctusai/lib/design-system", async (orig) => ({
  ...(await orig<typeof import("@noctusai/lib/design-system")>()),
  useBreadcrumbTrail: () => undefined,
}));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import ChaveFicha from "./ChaveFicha";
import type { ChaveDetalhe } from "@/hooks/useChaveiro";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const detalhe = (over: Partial<ChaveDetalhe> = {}): ChaveDetalhe => ({
  chave: {
    id: "id-1", referencia: "CH-000001", numero: 1, codigo_imovel: "ONE9001", tipo: "portao", tipo_rotulo: "Portão",
    descricao: "Portão social", status: "retirada", status_rotulo: "Retirada",
    portador_atual: { tipo: "corretor_parceiro", nome: "Parceiro Teste", desde: "2026-12-16T13:00:00Z", prazo_devolucao: null },
    created_at: "2026-12-16T10:00:00Z", updated_at: "2026-12-16T13:00:00Z",
  },
  historico: [
    { id: "ev-2", seq: 2, tipo: "chave_retirada", rotulo: "Retirada", de: "no_escritorio", para: "retirada",
      quando: "2026-12-16T13:00:00Z", ator_id: null, portador: { tipo: "corretor_parceiro", nome: "Parceiro Teste" },
      observacao: null, finalidade: "Visita", prazo_devolucao: null,
      termo: { assinado_em: "2026-12-16T13:00:00Z", assinante: "Parceiro Teste" } },
    { id: "ev-1", seq: 1, tipo: "created", rotulo: "Chave cadastrada", de: null, para: "no_escritorio",
      quando: "2026-12-16T10:00:00Z", ator_id: null, portador: null, observacao: null, finalidade: null,
      prazo_devolucao: null, termo: null },
  ],
  acoes: ["chave_devolvida", "chave_entregue_ao_proprietario", "chave_perdida"],
  ...over,
});

const doRender = () => render(
  <MemoryRouter initialEntries={["/chaveiro/CH-000001"]}>
    <Routes><Route path="/chaveiro/:ref" element={<ChaveFicha />} /></Routes>
  </MemoryRouter>,
);

describe("ChaveFicha", () => {
  it("shows who has the key, only the actions its situation allows, and the history", () => {
    m.useChave.mockReturnValue({ data: detalhe(), showSkeleton: false, isError: false, refetch: vi.fn() });
    doRender();
    expect(m.useChave).toHaveBeenCalledWith("CH-000001");
    const acoes = screen.getByTestId("chave-acoes");
    const botoes = Array.from(acoes.querySelectorAll("button")).map((b) => b.textContent);
    expect(botoes).toEqual(["Devolver ao escritório", "Entregar ao proprietário", "Marcar como perdida", "Imprimir etiqueta"]);
    expect(screen.queryByText("Retirar")).toBeNull();
    expect(screen.getByText("Retirada — Parceiro Teste")).toBeTruthy();
    expect(screen.getByText("Chave cadastrada")).toBeTruthy();
  });

  it("opens the signed termo of a withdrawal and prints the key's label", () => {
    m.useChave.mockReturnValue({ data: detalhe(), showSkeleton: false, isError: false, refetch: vi.fn() });
    m.abrirPdf.mockResolvedValue(undefined);
    doRender();
    fireEvent.click(screen.getByText("Ver termo assinado por Parceiro Teste"));
    expect(m.abrirPdf).toHaveBeenCalledWith("/api/chaveiro/CH-000001/termos/ev-2.pdf");
    fireEvent.click(screen.getByText("Imprimir etiqueta"));
    expect(m.abrirPdf).toHaveBeenLastCalledWith("/api/chaveiro/etiquetas.pdf?ids=CH-000001&formato=a4");
  });

  it("a handover opens the signing drawer; a return asks and records", () => {
    m.useChave.mockReturnValue({ data: detalhe(), showSkeleton: false, isError: false, refetch: vi.fn() });
    doRender();
    fireEvent.click(screen.getByText("Entregar ao proprietário"));
    expect(screen.getByTestId("drawer-assinado").textContent).toBe("entregar_proprietario");
    fireEvent.click(screen.getByText("Devolver ao escritório"));
    fireEvent.submit(screen.getByTestId("form-movimento-simples"));
    expect(m.mutate).toHaveBeenCalledWith({ verbo: "devolver", observacao: "" }, expect.anything());
  });

  it("never draws a page while loading", () => {
    m.useChave.mockReturnValue({ data: undefined, showSkeleton: true, isError: false, refetch: vi.fn() });
    doRender();
    expect(screen.queryByTestId("chave-acoes")).toBeNull();
  });
});
