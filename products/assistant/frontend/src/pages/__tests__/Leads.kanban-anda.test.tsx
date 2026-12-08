/**
 * The lead walks: a command answer that changes the situation puts the lead in its new column of the board (a column appears when its
 * first card enters, goes when its last leaves) and takes it out of a list it no longer belongs to, AT ONCE: the list read that
 * follows is held for the whole test, so only the cache write can have moved it. Answers come from the goldens (`cmd_*`).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setPreVendaApi } from "@/leads/api";
import { ListaLeads } from "@/leads/components/ListaLeads";
import { useComandoLead } from "@/leads/hooks";
import { adaptador, golden } from "@/leads/testing/goldens";
import { montarNo } from "@/processos/testing/montar";
import type { ListaLeads as Lista } from "@/leads/types";

afterEach(() => { cleanup(); setPreVendaApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

const ID = "00000000-0000-4000-8000-000000000001";

function Botao({ comando }: { comando: string }) {
  const c = useComandoLead(ID);
  return <button type="button" onClick={() => c.mutate({ comando, payload: {}, key: `k-${comando}` })}>enviar {comando}</button>;
}

/** The first read answers from the golden; every read after it hangs (the refetch the mutation settles with). */
function segurada(nome: string) {
  let n = 0;
  return async () => { n += 1; if (n > 1) return new Promise<Lista>(() => {}); return structuredClone(golden(nome).response.body.data ?? golden(nome).response.body) as Lista; };
}

/** Cards counted in a column; a column that is not drawn counts 0 (the board may hide or show empty columns). */
const contagem = (codigo: string): number => Number(screen.queryByTestId(`quadro-contagem-${codigo}`)?.textContent?.trim() || 0);

describe("a lead command moves the card, no refetch needed", () => {
  it("kanban: Visita marcada -> Já visitou: the old column goes, the new one appears with the card", async () => {
    setPreVendaApi(adaptador({ ficha: "ficha_novo", over: { lista: segurada("lista_busca") as never } }).api);
    montarNo(<><ListaLeads aba="todos" /><Botao comando="visita_resultado" /></>);
    await screen.findByTestId("lista-leads");
    fireEvent.click(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-leads");
    expect(within(quadro).getByTestId("quadro-contagem-visita_marcada")).toHaveTextContent("1");
    expect(contagem("visitou")).toBe(0);

    fireEvent.click(screen.getByRole("button", { name: "enviar visita_resultado" }));
    await waitFor(() => expect(screen.getByTestId("quadro-contagem-visitou")).toHaveTextContent("1"));
    expect(contagem("visita_marcada")).toBe(0);
  });

  it("an ended lead leaves 'Todos' and is counted nowhere on the board", async () => {
    setPreVendaApi(adaptador({ ficha: "ficha_novo", over: { lista: segurada("lista_busca") as never } }).api);
    montarNo(<><ListaLeads aba="todos" /><Botao comando="encerrar" /></>);
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getAllByRole("link")).toHaveLength(2);
    fireEvent.click(screen.getByRole("button", { name: "enviar encerrar" }));
    await waitFor(() => expect(within(screen.getByTestId("lista-leads")).getAllByRole("link")).toHaveLength(1));
    expect(screen.getByTestId("info-lista")).toHaveTextContent(/^1 lead/);
  });

  it("'Minhas tarefas': a lead that no longer has a task for the viewer leaves the tab", async () => {
    setPreVendaApi(adaptador({ ficha: "ficha_novo", over: { lista: segurada("lista_tarefas_coordenacao") as never } }).api);
    montarNo(<><ListaLeads aba="tarefas" minhas /><Botao comando="designar" /></>);
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getAllByRole("link")).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "enviar designar" }));
    await waitFor(() => expect(screen.queryByTestId("lista-leads")).toBeNull());
  });

  it("a lead reopened from 'Encerrados' leaves that tab (it is open again)", async () => {
    setPreVendaApi(adaptador({ ficha: "ficha_novo", over: { lista: segurada("lista_encerrados") as never } }).api);
    montarNo(<><ListaLeads aba="encerrados" /><Botao comando="reabrir" /></>);
    const lista = await screen.findByTestId("lista-leads");
    expect(within(lista).getAllByRole("link")).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "enviar reabrir" }));
    await waitFor(() => expect(screen.queryByTestId("lista-leads")).toBeNull());
  });
});
