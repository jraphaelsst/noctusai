/**
 * The card walks: a command answer that changes the stage puts the row in its new column of the board and under its new heading of
 * the list AT ONCE -- the list read that follows is held for the whole test, so only the cache write can have moved it. Answers come
 * from the goldens (`cmd_*`), the first list row is the process the golden answers about.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ListaCasos } from "@/processos/components/ListaCasos";
import { useComando } from "@/processos/hooks";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { montarNo } from "@/processos/testing/montar";
import type { Lista } from "@/processos/types";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); });

const ID = "00000000-0000-4000-8000-000000000001";

function Botao({ evento }: { evento: string }) {
  const c = useComando(ID);
  return <button type="button" onClick={() => c.mutate({ evento, payload: {}, semVersao: true })}>enviar {evento}</button>;
}

/** The first read answers from the golden; every read after it hangs (the refetch the mutation settles with). */
function listaSegurada(filtro: "abertos" | "todos" | "encerrados", mudar?: (l: Lista) => Lista) {
  let leituras = 0;
  const base = golden(filtro === "encerrados" ? "lista_encerrados" : "lista_staff").response.body as Lista;
  return {
    leituras: () => leituras,
    lista: async () => { leituras += 1; if (leituras > 1) return new Promise<Lista>(() => {}); return mudar ? mudar(structuredClone(base)) : structuredClone(base); },
  };
}

describe("a command that moves the stage moves the card, no refetch needed", () => {
  it("kanban: the card leaves Documentos and is in Financiamento at once, with the bar and the count", async () => {
    const seg = listaSegurada("abertos");
    setProcessosApi(adaptador({ over: { lista: seg.lista as never } }).api);
    montarNo(<><ListaCasos filtro="abertos" /><Botao evento="certificado_de_assinatura_enviado" /></>);
    await screen.findByTestId("lista-processos");
    fireEvent.click(screen.getByRole("button", { name: "Kanban" }));
    const quadro = await screen.findByTestId("quadro-processos");
    expect(within(quadro).getByTestId("quadro-contagem-documentos")).toHaveTextContent("1");
    expect(Number(within(quadro).queryByTestId("quadro-contagem-financiamento")?.textContent?.trim() || 0)).toBe(0); // empty columns may be hidden or shown

    fireEvent.click(screen.getByRole("button", { name: "enviar certificado_de_assinatura_enviado" }));
    await waitFor(() => expect(screen.getByTestId("quadro-contagem-financiamento")).toHaveTextContent("1"));
    expect(Number(screen.queryByTestId("quadro-contagem-documentos")?.textContent?.trim() || 0)).toBe(0);
    expect(seg.leituras()).toBeGreaterThan(1); // the settle refetch WAS asked, and is still hanging: nothing but the cache write moved the card
  });

  it("list: the row sits under the Financiamento heading, exactly once, and no heading is split or doubled", async () => {
    const seg = listaSegurada("abertos");
    setProcessosApi(adaptador({ over: { lista: seg.lista as never } }).api);
    montarNo(<><ListaCasos filtro="abertos" /><Botao evento="certificado_de_assinatura_enviado" /></>);
    const lista = await screen.findByTestId("lista-processos");
    const antes = within(lista).getAllByTestId("grupo-lista").map((g) => g.textContent);
    expect(antes.join("|")).toContain("Documentos");

    fireEvent.click(screen.getByRole("button", { name: "enviar certificado_de_assinatura_enviado" }));
    await waitFor(() => expect(within(screen.getByTestId("lista-processos")).getAllByTestId("grupo-lista").map((g) => g.textContent).join("|")).toContain("Financiamento"));
    const grupos = within(screen.getByTestId("lista-processos")).getAllByTestId("grupo-lista").map((g) => g.textContent ?? "");
    const nomes = grupos.map((g) => g.replace(/\d+$/, ""));
    expect(new Set(nomes).size, `um título por etapa: ${grupos.join(" | ")}`).toBe(nomes.length);
    expect(nomes.indexOf("Financiamento")).toBeGreaterThan(nomes.indexOf("Sinal")); // funnel order: the heading is where the stage belongs
    expect(screen.getByTestId("lista-processos").querySelectorAll(`a[href="/processos/${ID}"]`)).toHaveLength(1);
  });

  it("an ended sale leaves 'Em andamento' and the open counters follow", async () => {
    const seg = listaSegurada("abertos");
    setProcessosApi(adaptador({ over: { lista: seg.lista as never } }).api);
    montarNo(<><ListaCasos filtro="abertos" /><Botao evento="processo_cancelado" /></>);
    const lista = await screen.findByTestId("lista-processos");
    expect(within(lista).getAllByRole("link", { name: /Casa 2/ })).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "enviar processo_cancelado" }));
    await waitFor(() => expect(within(screen.getByTestId("lista-processos")).queryAllByRole("link", { name: /Casa 2/ })).toHaveLength(0));
    expect(screen.getByTestId("info-lista")).toHaveTextContent(/^1 processo/);
  });

  it("a cancelled sale that is reopened enters the open list at the place of its stage", async () => {
    const seg = listaSegurada("abertos");
    // the cancelled case is in the closed list, not in this one; reopening answers with a running ficha
    setProcessosApi(adaptador({ over: { lista: (async () => { const l = await seg.lista(); l.data = l.data.filter((x) => x.processo_id !== ID); l.total = l.data.length; return l; }) as never } }).api);
    montarNo(<><ListaCasos filtro="abertos" /><Botao evento="processo_reaberto" /></>);
    const lista = await screen.findByTestId("lista-processos");
    expect(within(lista).queryAllByRole("link", { name: /Casa 2/ })).toHaveLength(0);
    fireEvent.click(screen.getByRole("button", { name: "enviar processo_reaberto" }));
    await waitFor(() => expect(within(screen.getByTestId("lista-processos")).queryAllByRole("link", { name: /Casa 2/ })).toHaveLength(1));
  });

  it("the golden answer carries what the row needs (status, progress, who has it)", () => {
    const f = dados("cmd_certificado_de_assinatura_enviado").ficha;
    expect(f.status.codigo).toBe("financiamento");
    expect(f.progresso.feitas).toBe(3);
    expect(f.agora.com_quem.nome).toBeTruthy();
  });
});
