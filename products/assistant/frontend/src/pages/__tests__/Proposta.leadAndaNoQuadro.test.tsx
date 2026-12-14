/**
 * A proposal registered from a lead moves the lead to "Proposta" in the SAME server write, and the create answer is about the processo
 * only. The lead's card has to move at once: the case is read once after the create and written into every cached list row. The list
 * read that follows is held for the whole test, so only that cache write can have moved the card (campo de provas 15-kanban-anda).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { QueryClientProvider } from "@tanstack/react-query";
import { Link, MemoryRouter, Route, Routes } from "react-router-dom";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { ConfirmProvider } from "@noctusai/lib/components";
import { setProcessosApi } from "@/processos/api";
import { adaptador as adaptadorProcessos } from "@/processos/testing/goldens";
import { cliente, ator } from "@/processos/testing/montar";
import { irAoPagamento, pagarFinanciado } from "@/processos/testing/gestos";
import { setPreVendaApi } from "@/leads/api";
import { ListaLeads } from "@/leads/components/ListaLeads";
import { adaptador as adaptadorLeads, golden } from "@/leads/testing/goldens";
import type { ListaLeads as Lista } from "@/leads/types";
import RegistrarProposta from "@/pages/processos/RegistrarProposta";

afterEach(() => { cleanup(); setProcessosApi(null); setPreVendaApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

const ID = "00000000-0000-4000-8000-000000000001";
const ANA = "00000000-0000-4000-8000-0000000000a1";

/** The first list read answers from the golden; every read after it hangs (the refetch the write settles with). */
function segurada(nome: string) {
  let n = 0;
  return async () => { n += 1; if (n > 1) return new Promise<Lista>(() => {}); return structuredClone(golden(nome).response.body.data ?? golden(nome).response.body) as Lista; };
}

const contagem = (codigo: string): number => Number(screen.queryByTestId(`quadro-contagem-${codigo}`)?.textContent?.trim() || 0);

describe("a proposal from a lead moves the lead's card, no list read needed", () => {
  it("kanban: the lead leaves 'Visita marcada' and enters 'Proposta' when the create returns", async () => {
    // the lead's case after the create is the server's `ficha_proposta` (the case the next GET /{id} answers)
    setPreVendaApi(adaptadorLeads({ ficha: "ficha_proposta", over: { lista: segurada("lista_busca") as never } }).api);
    const { api, chamadas } = adaptadorProcessos({ over: { equipe: async () => [{ user_id: ANA, nome: "Ana Corretora", corretor: true, ativo: true }] as never } });
    setProcessosApi(api);
    const lead = { id: ID, nome: "Cliente", telefone: null, forma: null, credito: null, sugerida: { cliente_id: "C1", imovel_codigo: null, corretor_id: ANA, corretor_nome: "Ana Corretora" } };
    render(
      <QueryClientProvider client={cliente()}><ConfirmProvider>
        <MemoryRouter initialEntries={["/leads"]}>
          <Routes>
            <Route path="/leads" element={<><ListaLeads aba="todos" /><Link to="/processos/novo" state={{ lead }}>fazer proposta</Link></>} />
            <Route path="/processos/novo" element={<RegistrarProposta />} />
            {/* back from the lead to the board: the list is drawn from the cache (its read hangs) */}
            <Route path="/leads/:id" element={<><p>ficha do lead</p><ListaLeads aba="todos" /></>} />
          </Routes>
        </MemoryRouter>
      </ConfirmProvider></QueryClientProvider>,
    );
    await screen.findByTestId("lista-leads");
    fireEvent.click(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    expect(within(quadro).getByTestId("quadro-contagem-visita_marcada")).toHaveTextContent("1");
    const antes = contagem("proposta");
    ator.click(screen.getByRole("link", { name: "fazer proposta" }));

    await irAoPagamento();
    await pagarFinanciado("100000000", false);
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    await waitFor(() => expect(screen.getByRole("radio", { name: /Ana Corretora/ })).toBeChecked());
    ator.click(await screen.findByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "registrar")).toHaveLength(1));
    await screen.findByText("ficha do lead");
    fireEvent.click(await screen.findByRole("button", { name: "Kanban" }));
    await screen.findByTestId("quadro-leads");

    await waitFor(() => expect(contagem("proposta")).toBe(antes + 1));
    expect(contagem("visita_marcada")).toBe(0);
  });
});
