import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({
  useParceiros: vi.fn(),
  useClientesBusca: vi.fn(),
  useImovelProprietarios: vi.fn(),
  useLeadCorretores: vi.fn(),
}));
vi.mock("@/hooks/useParceiros", async (orig) => ({
  ...(await orig<typeof import("@/hooks/useParceiros")>()),
  useParceiros: m.useParceiros,
}));
vi.mock("@/hooks/useClientes", () => ({ useClientesBusca: m.useClientesBusca }));
vi.mock("@/hooks/useImovelRelacionamentos", () => ({ useImovelProprietarios: m.useImovelProprietarios }));
vi.mock("@/hooks/useLeadsCorretores", () => ({ useLeadCorretores: m.useLeadCorretores }));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { PortadorPicker } from "./PortadorPicker";
import type { PessoaExistente } from "@/hooks/useChaveiro";

afterEach(() => {
  cleanup();
  Object.values(m).forEach((f) => f.mockReset());
});

function preparar() {
  m.useParceiros.mockReturnValue({ data: [] });
  m.useClientesBusca.mockReturnValue({ data: undefined, isFetching: false });
  m.useLeadCorretores.mockReturnValue({ data: [] });
  m.useImovelProprietarios.mockReturnValue({
    data: { items: [
      { id: "p1", cliente_id: "cli-1", empresa_id: null, nome: "Dona Teste", tipo_pessoa: "PF" },
      { id: "p2", cliente_id: null, empresa_id: "emp-1", nome: "Empresa Teste", tipo_pessoa: "PJ" },
    ], total: 2 },
  });
}

describe("PortadorPicker", () => {
  it("an owner is picked from the imóvel's owners as a cliente reference", () => {
    preparar();
    const onChange = vi.fn();
    render(<PortadorPicker tipo="proprietario" codigoImovel="ONE9001" aberto existente={null} onChange={onChange} />);
    expect(m.useImovelProprietarios).toHaveBeenCalledWith("ONE9001");
    expect(screen.queryByRole("option", { name: "Empresa Teste" })).toBeNull(); // only people hold a key
    fireEvent.change(screen.getByLabelText("Proprietário"), { target: { value: "cli-1" } });
    expect(onChange).toHaveBeenLastCalledWith({ ref: { tipo: "proprietario", cliente_id: "cli-1" }, sujo: true });
  });

  it("a new owner is typed in once as a novo_cliente", () => {
    preparar();
    const onChange = vi.fn();
    render(<PortadorPicker tipo="novo_proprietario" codigoImovel="ONE9001" aberto existente={null} onChange={onChange} />);
    fireEvent.change(screen.getByLabelText("Novo proprietário"), { target: { value: "__nova__" } });
    fireEvent.change(screen.getByLabelText("Nome completo"), { target: { value: "Pessoa Nova Teste" } });
    expect(onChange).toHaveBeenLastCalledWith({
      ref: { tipo: "novo_proprietario", novo_cliente: { nome: "Pessoa Nova Teste", cpf: undefined, celular: undefined } },
      sujo: true,
    });
  });

  it("a CPF that is already someone's shows that person, and confirming switches to them", () => {
    preparar();
    const onChange = vi.fn();
    const existente: PessoaExistente = { tipo: "cliente", id: "cli-9", nome: "Pessoa Cadastrada", cpf_mascarado: "***.444.777-**" };
    render(<PortadorPicker tipo="proprietario" codigoImovel="ONE9001" aberto existente={existente} onChange={onChange} />);
    expect(screen.getByTestId("pessoa-existente").textContent).toContain("Pessoa Cadastrada");
    fireEvent.click(screen.getByRole("button", { name: "Sim, usar Pessoa Cadastrada" }));
    expect(onChange).toHaveBeenLastCalledWith({ ref: { tipo: "proprietario", cliente_id: "cli-9" }, sujo: true });
  });

  it("a new partner corretor needs the full minimum and is registered in Parceiros", () => {
    preparar();
    const onChange = vi.fn();
    render(<PortadorPicker tipo="corretor_parceiro" codigoImovel="ONE9001" aberto existente={null} onChange={onChange} />);
    expect(m.useParceiros).toHaveBeenCalledWith({ enabled: true });
    const digitar = (rotulo: string, valor: string) =>
      fireEvent.change(screen.getByLabelText(rotulo), { target: { value: valor } });
    digitar("Nome completo", "Parceiro Teste");
    digitar("CPF", "529.982.247-25");
    digitar("RG", "12.345.678-9");
    digitar("E-mail", "parceiro@example.test");
    digitar("Telefone", "+5511900000000");
    expect(onChange).toHaveBeenLastCalledWith({ ref: null, sujo: true }); // no agency yet: not ready
    digitar("Imobiliária que representa", "Casa Parceira Teste");
    expect(onChange).toHaveBeenLastCalledWith({
      ref: { tipo: "corretor_parceiro", novo_parceiro: {
        nome: "Parceiro Teste", cpf: "529.982.247-25", rg: "12.345.678-9", email: "parceiro@example.test",
        telefone: "+5511900000000", imobiliaria: "Casa Parceira Teste",
      } },
      sujo: true,
    });
  });
});
