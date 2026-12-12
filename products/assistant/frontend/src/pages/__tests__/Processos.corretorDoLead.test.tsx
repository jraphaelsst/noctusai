/** Nova proposta opened from a lead: a suggested broker with no platform account is never preselected nor sent. */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { ConfirmProvider } from "@noctusai/lib/components";
import { setProcessosApi } from "@/processos/api";
import { adaptador } from "@/processos/testing/goldens";
import { cliente, ator } from "@/processos/testing/montar";
import { irAoPagamento, pagarFinanciado } from "@/processos/testing/gestos";
import RegistrarProposta from "@/pages/processos/RegistrarProposta";

afterEach(() => { cleanup(); setProcessosApi(null); });

const ANA = "00000000-0000-4000-8000-0000000000a1";
const VISTA_SO = "11111111-1111-4111-8111-111111111111";

function daLead(corretorId: string, nome: string | null = "Bruno Vista") {
  const lead = { id: "L1", nome: "Cliente", telefone: null, forma: null, credito: null,
    sugerida: { cliente_id: "C1", imovel_codigo: null, corretor_id: corretorId, corretor_nome: nome } };
  render(
    <QueryClientProvider client={cliente()}><ConfirmProvider>
      <MemoryRouter initialEntries={[{ pathname: "/processos/novo", state: { lead } }]}>
        <Routes><Route path="/processos/novo" element={<RegistrarProposta />} /></Routes>
      </MemoryRouter>
    </ConfirmProvider></QueryClientProvider>,
  );
}

async function ateConferir() {
  await irAoPagamento();
  await pagarFinanciado("100000000", false);
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  await screen.findByRole("button", { name: "Registrar proposta" });
}

const equipe = () => [{ user_id: ANA, nome: "Ana Corretora", corretor: true, ativo: true }] as never;

describe("corretor sugerido pelo lead", () => {
  it("a broker without platform access is not sent: hint shown, nothing preselected", async () => {
    const { api, chamadas } = adaptador({ over: { equipe: async () => equipe() } });
    setProcessosApi(api);
    daLead(VISTA_SO);
    await ateConferir();
    expect(await screen.findByTestId("corretor-sem-acesso")).toHaveTextContent("O corretor do lead (Bruno Vista) não tem acesso à plataforma. Escolha quem acompanha a venda.");
    expect(screen.getByLabelText("Ana Corretora")).not.toBeChecked();
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    expect(await screen.findByText("Escolha o corretor da proposta.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
    fireEvent.click(screen.getByLabelText("Ana Corretora"));
    ator.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).corretor_user_id).toBe(ANA);
    // owner 2026-12-12: the create command carries the lead; the server writes the link in the same transaction (no second call)
    expect((chamadas[0]!.body as any).caso_id).toBe("L1");
  });

  it("a suggested broker that is selectable is kept, with no hint", async () => {
    const { api } = adaptador({ over: { equipe: async () => equipe() } });
    setProcessosApi(api);
    daLead(ANA, "Ana Corretora");
    await ateConferir();
    await waitFor(() => expect(screen.getByRole("radio", { name: /Ana Corretora/ })).toBeChecked());
    expect(screen.queryByTestId("corretor-sem-acesso")).toBeNull();
  });
});
