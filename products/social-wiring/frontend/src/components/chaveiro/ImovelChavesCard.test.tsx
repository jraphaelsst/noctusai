import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ useChaves: vi.fn() }));
vi.mock("@/hooks/useChaveiro", async (orig) => ({
  ...(await orig<typeof import("@/hooks/useChaveiro")>()),
  useChaves: m.useChaves,
}));
vi.mock("@/components/chaveiro/NovaChaveDrawer", () => ({ NovaChaveDrawer: () => null }));

import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import { ImovelChavesCard } from "./ImovelChavesCard";
import type { Chave } from "@/hooks/useChaveiro";

afterEach(() => {
  cleanup();
  m.useChaves.mockReset();
});

const chave = (n: number, over: Partial<Chave> = {}): Chave => ({
  id: `id-${n}`, referencia: `CH-00000${n}`, numero: n, codigo_imovel: "ONE9001", tipo: "portao", tipo_rotulo: "Portão",
  descricao: null, status: "no_escritorio", status_rotulo: "No escritório", portador_atual: null,
  created_at: "2026-12-16T10:00:00Z", updated_at: "2026-12-16T10:00:00Z", ...over,
});

const sinais = (chaves: Chave[] | undefined, extra = {}) => ({
  data: chaves ? { chaves, total: chaves.length, por_status: {} } : undefined,
  showSkeleton: !chaves, isRefreshing: false, isError: false, ...extra,
});

const doRender = () => render(<MemoryRouter><ImovelChavesCard codigo="one9001" /></MemoryRouter>);

describe("ImovelChavesCard", () => {
  it("asks for this imóvel's keys (code upper-cased) and links each to its chaveiro page", () => {
    m.useChaves.mockReturnValue(sinais([
      chave(1),
      chave(2, { status: "retirada", status_rotulo: "Retirada",
        portador_atual: { tipo: "corretor", nome: "Corretora Teste", desde: "2026-12-16T13:00:00Z", prazo_devolucao: null } }),
    ]));
    doRender();
    expect(m.useChaves).toHaveBeenCalledWith({ codigo_imovel: "ONE9001" });
    const links = screen.getAllByRole("link");
    expect(links.map((l) => l.getAttribute("href"))).toEqual(["/chaveiro/CH-000001", "/chaveiro/CH-000002"]);
    expect(screen.getByText(/com Corretora Teste desde/)).toBeTruthy();
    expect(screen.getByText("Chaves (2)")).toBeTruthy();
  });

  it("never claims 'no keys' while loading", () => {
    m.useChaves.mockReturnValue(sinais(undefined));
    doRender();
    expect(screen.getByTestId("chaves-loading")).toBeTruthy();
    expect(screen.queryByTestId("chaves-vazio")).toBeNull();
  });

  it("says so when the imóvel has no key, and offers to register one", () => {
    m.useChaves.mockReturnValue(sinais([]));
    doRender();
    expect(screen.getByTestId("chaves-vazio")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Cadastrar" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Etiquetas" })).toBeNull();
  });

  it("shows a read error instead of an empty list", () => {
    m.useChaves.mockReturnValue(sinais(undefined, { showSkeleton: false, isError: true }));
    doRender();
    expect(screen.getByTestId("chaves-erro")).toBeTruthy();
  });
});
