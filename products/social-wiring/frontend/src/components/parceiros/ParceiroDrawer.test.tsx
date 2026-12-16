import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ criar: vi.fn(), editar: vi.fn(), arquivar: vi.fn() }));
const mutacao = (mutate: ReturnType<typeof vi.fn>) => ({ mutate, isPending: false, isError: false, error: null });
vi.mock("@/hooks/useParceiros", async (orig) => ({
  ...(await orig<typeof import("@/hooks/useParceiros")>()),
  useCriarParceiro: () => mutacao(m.criar),
  useEditarParceiro: () => mutacao(m.editar),
  useArquivarParceiro: () => ({ mutate: m.arquivar, isPending: false, isError: false, error: null }),
}));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { ParceiroDrawer } from "./ParceiroDrawer";
import type { CorretorParceiro } from "@/hooks/useParceiros";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const PARCEIRO: CorretorParceiro = {
  id: "par-1", nome: "Parceiro Teste", cpf_mascarado: "***.982.247-**", rg_mascarado: "*********",
  email: "parceiro@example.test", telefone: "+5511900000000", creci: null,
  imobiliaria: { id: "ag-1", nome: "Casa Parceira Teste" }, imobiliaria_cnpj: null, arquivado_em: null,
};

describe("ParceiroDrawer", () => {
  it("editing sends only what changed; CPF / RG are never shown, only masked hints", () => {
    render(<ParceiroDrawer parceiro={PARCEIRO} aoFechar={() => undefined} />);
    expect((screen.getByLabelText("CPF") as HTMLInputElement).value).toBe("");
    expect(screen.getByText(/Atual: \*\*\*\.982\.247-\*\*/)).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Telefone"), { target: { value: "+5511900000002" } });
    fireEvent.submit(screen.getByTestId("form-parceiro"));
    expect(m.editar).toHaveBeenCalledWith({ id: "par-1", patch: { telefone: "+5511900000002" } }, expect.anything());
  });

  it("a CPF already on file names that person instead of a generic error", () => {
    m.editar.mockImplementation((_v: unknown, o: { onError: (e: unknown) => void }) => o.onError({ body: { error: {
      code: "PESSOA_JA_CADASTRADA", message: "CPF já cadastrado", details: { pessoa: {
        tipo: "corretor_parceiro", id: "par-9", nome: "Pessoa Cadastrada", cpf_mascarado: "***.444.777-**", arquivado: true,
      } } } } }));
    render(<ParceiroDrawer parceiro={PARCEIRO} aoFechar={() => undefined} />);
    fireEvent.change(screen.getByLabelText("CPF"), { target: { value: "111.444.777-35" } });
    fireEvent.submit(screen.getByTestId("form-parceiro"));
    expect(screen.getByText(/Pessoa Cadastrada/).textContent).toContain("arquivado");
  });

  it("archiving goes through the archive action", () => {
    render(<ParceiroDrawer parceiro={PARCEIRO} aoFechar={() => undefined} />);
    fireEvent.click(screen.getByRole("button", { name: "Arquivar" }));
    expect(m.arquivar).toHaveBeenCalledWith({ id: "par-1", acao: "arquivar" }, expect.anything());
  });
});
