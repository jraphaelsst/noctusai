/**
 * The Planilha of processes (owner 2026-12-26): every process one per row, the most advanced stage first; each row carries its actions --
 * "Abrir", and "Ações" with "Mover para …" (dono/admin) and every step the server allows on that process (read from its ficha only when the
 * menu opens). A write lands in the row at once (the list read that follows is held, so only the cache write can have changed it).
 * The corretor has no Planilha.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { montar } from "@/processos/testing/montar";
import type { Lista } from "@/processos/types";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); });

const CASA = "00000000-0000-4000-8000-000000000001";     // "Casa 2" (AP002), in Documentos
const SOBRADO = "00000000-0000-4000-8000-000000000004";  // "Sobrado 3" (AP003), in Sinal

/** The first read answers from the golden; every read after it hangs (the refetch a write settles with). */
function listaSegurada() {
  let leituras = 0;
  const base = golden("lista_staff").response.body as Lista;
  return async () => { leituras += 1; if (leituras > 1) return new Promise<Lista>(() => {}); return structuredClone(base); };
}

function respostaDeMover(id: string, para: string) {
  const d = structuredClone(dados("cmd_certificado_de_assinatura_enviado")) as any;
  d.processo_id = id;
  d.ficha.processo_id = id;
  d.ficha.versao += 1;
  d.ficha.status = { codigo: para, rotulo: para[0]!.toUpperCase() + para.slice(1) };
  return d;
}

const linhas = () => screen.getAllByTestId("linha-planilha");
const ordem = () => linhas().map((l) => l.getAttribute("data-processo"));
const linhaDe = (id: string) => document.querySelector(`[data-testid="linha-planilha"][data-processo="${id}"]`) as HTMLElement | null;

describe("the Planilha", () => {
  it("one row per process, the most advanced stage first, with the columns a manager reads", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento" }).api);
    montar("/processos/planilha");
    const tabela = await screen.findByTestId("tabela-processos");
    const cabecalho = within(tabela).getAllByRole("columnheader").map((c) => c.textContent);
    expect(cabecalho).toEqual(["Etapa", "Imóvel", "Comprador", "Corretor", "Valor", "Próximo passo", "Com quem", "Prazo", "Última atividade", "Ações"]);
    expect(ordem()).toEqual([SOBRADO, CASA]);                       // Sinal is further along than Documentos (the server sent Documentos first)
    const casa = within(linhaDe(CASA)!);
    expect(casa.getByText("AP002")).toBeInTheDocument();
    expect(casa.getByText("Falta pedir os documentos.")).toBeInTheDocument();
    expect(casa.getByRole("link", { name: /Abrir/ })).toHaveAttribute("href", `/processos/${CASA}`);
    expect(screen.getByTestId("info-planilha")).toHaveTextContent("2 processos, da etapa mais adiantada para a mais nova");
  });

  it("'Ações' moves a running sale (dono/admin): the row changes stage and place at once", async () => {
    const chamadas: { id: string; evento: string; body: Record<string, unknown> }[] = [];
    const comando = async (id: string, evento: string, body: Record<string, unknown>) => { chamadas.push({ id, evento, body }); return respostaDeMover(id, String(body.etapa)); };
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { lista: listaSegurada() as never, comando: comando as never } }).api);
    montar("/processos/planilha");
    await screen.findByTestId("tabela-processos");
    fireEvent.click(within(linhaDe(CASA)!).getByRole("button", { name: /Ações/ }));
    const menu = screen.getByRole("group", { name: "Ações de Casa 2" });
    expect(within(menu).queryByRole("button", { name: "Mover para Documentos" })).toBeNull();   // never the current stage
    expect(within(menu).queryByRole("button", { name: "Mover para Registro" })).toBeNull();      // a cash sale has no Registro track
    fireEvent.click(within(menu).getByRole("button", { name: "Mover para Escritura" }));
    await waitFor(() => expect(linhaDe(CASA)).toHaveAttribute("data-status", "escritura"));
    expect(chamadas[0]).toMatchObject({ id: CASA, evento: "etapa_movida_manualmente", body: { etapa: "escritura" } });
    expect(ordem()).toEqual([CASA, SOBRADO]);                       // now the most advanced: first
  });

  it("'Ações' lists the steps the server allows on that process, and one of them runs from the row", async () => {
    const base = adaptador({ ficha: "ficha_em_andamento", over: { lista: listaSegurada() as never } });
    setProcessosApi(base.api);
    montar("/processos/planilha");
    await screen.findByTestId("tabela-processos");
    fireEvent.click(within(linhaDe(CASA)!).getByRole("button", { name: /Ações/ }));
    const menu = screen.getByRole("group", { name: "Ações de Casa 2" });
    expect(await within(menu).findByRole("button", { name: "Encerrar a venda" })).toBeInTheDocument();
    expect(within(menu).getByRole("button", { name: "Cancelar a venda" })).toBeInTheDocument();
    expect(within(menu).getByRole("button", { name: "Arquivar" })).toBeInTheDocument();      // the owner's, because the server says `pode.arquivar`

    expect(within(menu).getByRole("button", { name: "Encerrar a venda" })).toHaveAttribute("aria-disabled", "true");   // the server blocks it: steps missing

    fireEvent.click(within(menu).getByRole("button", { name: "Cancelar a venda" }));
    const dialogo = await screen.findByRole("dialog");
    fireEvent.change(within(dialogo).getByRole("textbox", { name: /Motivo/ }), { target: { value: "O comprador desistiu" } });
    fireEvent.click(within(dialogo).getByRole("button", { name: "Sim, confirmar" }));
    await waitFor(() => expect(linhaDe(CASA)).toBeNull());          // an ended sale leaves "Em andamento" in the same write
    expect(ordem()).toEqual([SOBRADO]);
  });

  it("the corretor has no Planilha", async () => {
    setProcessosApi(adaptador({ papel: "corretor" }).api);
    montar("/processos/planilha");
    await screen.findByTestId("section-tab-encerrados");
    expect(screen.queryByTestId("section-tab-planilha")).toBeNull();
    expect(screen.queryByTestId("tabela-processos")).toBeNull();
  });
});
