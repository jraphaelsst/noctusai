/**
 * The sales board moves a card: staff (dono, admin) drag it or use "Mover para…" on the card; going back asks for a reason in a small dialog;
 * the card changes column and the counts change in the same write (the list read that follows is held, so only the cache write can have moved
 * them); a refusal shows its message; a corretor is not offered the move. The drag itself needs real layout (it is walked in the campo-de-provas
 * journey); here the keyboard-and-pointer alternative drives the same `ask -> policy -> reason -> onMove` path the drop uses.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ListaCasos } from "@/processos/components/ListaCasos";
import { politicaDoQuadro } from "@/processos/components/Quadro";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { montarNo } from "@/processos/testing/montar";
import type { Lista } from "@/processos/types";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); });

const ID = "00000000-0000-4000-8000-000000000001";   // "Casa 2", in Documentos
const ID_SINAL = "00000000-0000-4000-8000-000000000004";   // "Sobrado 3", in Sinal

/** The first read answers from the golden; every read after it hangs (the refetch the mutation settles with). */
function listaSegurada() {
  let leituras = 0;
  const base = golden("lista_staff").response.body as Lista;
  return async () => { leituras += 1; if (leituras > 1) return new Promise<Lista>(() => {}); return structuredClone(base); };
}

/** The answer of a move: the command golden's shape, with the ficha of the card's id in the stage it was moved to. */
function respostaDeMover(id: string, para: string) {
  const d = structuredClone(dados("cmd_certificado_de_assinatura_enviado")) as any;
  d.processo_id = id;
  d.ficha.processo_id = id;
  d.ficha.versao += 1;
  d.ficha.status = { codigo: para, rotulo: para[0]!.toUpperCase() + para.slice(1) };
  return d;
}

function montarQuadro(over: Record<string, unknown> = {}, papel?: "corretor") {
  const chamadas: { id: string; evento: string; body: Record<string, unknown> }[] = [];
  const comando = async (id: string, evento: string, body: Record<string, unknown>) => { chamadas.push({ id, evento, body }); return respostaDeMover(id, String(body.etapa)); };
  setProcessosApi(adaptador({ papel, over: { lista: listaSegurada() as never, comando: comando as never, ...over } }).api);
  montarNo(<ListaCasos filtro="abertos" />);
  return chamadas;
}

const abrirQuadro = async () => {
  await screen.findByTestId("lista-processos");
  fireEvent.click(screen.getByRole("button", { name: "Kanban" }));
  return screen.findByTestId("quadro-processos");
};
const contagem = (codigo: string): number => Number(screen.queryByTestId(`quadro-contagem-${codigo}`)?.textContent?.trim() || 0);
const cartao = (id: string) => document.querySelector(`[data-kanban-card-id="${id}"]`) as HTMLElement;
const colunaDe = (id: string) => cartao(id)?.closest("[data-kanban-column-id]")?.getAttribute("data-kanban-column-id");

describe("the policy of the sales board", () => {
  it("only the stages of a running sale; going back asks for a reason; closing and cancelling go by their own buttons", () => {
    expect(politicaDoQuadro("documentos", "contrato")).toEqual({ allowed: true, needsReason: false });
    expect(politicaDoQuadro("registro", "documentos")).toEqual({ allowed: true, needsReason: true });
    expect(politicaDoQuadro("documentos", "documentos")).toEqual({ allowed: false });
    expect(politicaDoQuadro("concluida", "documentos")).toEqual({ allowed: false });          // an ended sale does not move
    expect(politicaDoQuadro("em_avaliacao", "documentos")).toEqual({ allowed: false });       // a proposal is not a running sale
    const fim = politicaDoQuadro("documentos", "concluida");
    expect(fim.allowed).toBe(false);
    expect((fim as { why?: string }).why).toMatch(/botão próprio/);
  });
});

describe("a staff person moves a card", () => {
  it("forward: no reason, the card is in the new column at once and the counts follow (the list read is held)", async () => {
    const chamadas = montarQuadro();
    const quadro = await abrirQuadro();
    expect(colunaDe(ID)).toBe("documentos");
    const antesDocumentos = contagem("documentos");
    expect(antesDocumentos).toBe(1);

    fireEvent.click(within(cartao(ID)).getByRole("button", { name: /Mover para…/ }));
    expect(screen.getByRole("menu", { name: /Casa 2/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("menuitem", { name: "Mover para Contrato" }));

    await waitFor(() => expect(colunaDe(ID)).toBe("contrato"));
    expect(chamadas).toHaveLength(1);
    expect(chamadas[0]).toMatchObject({ id: ID, evento: "etapa_movida_manualmente", body: { etapa: "contrato" } });
    expect(chamadas[0]!.body).not.toHaveProperty("motivo");
    const versaoDaLinha = (golden("lista_staff").response.body as { data: { processo_id: string; versao: number }[] }).data.find((l) => l.processo_id === ID)!.versao;
    expect(chamadas[0]!.body.expected_version, "the ficha is not in the cache: the row's version is sent").toBe(versaoDaLinha);   // the golden row of Casa 2
    expect(contagem("documentos")).toBe(antesDocumentos - 1);
    expect(contagem("contrato")).toBe(1);
    expect(within(quadro).queryByRole("form")).toBeNull();
  });

  it("the menu offers the stages of a running sale only, never the current one, never closing or cancelling", async () => {
    montarQuadro();
    await abrirQuadro();
    fireEvent.click(within(cartao(ID)).getByRole("button", { name: /Mover para…/ }));
    const opcoes = screen.getAllByRole("menuitem").map((o) => o.textContent);
    expect(opcoes).toContain("Mover para Contrato");
    expect(opcoes).not.toContain("Mover para Documentos");
    expect(opcoes.join("|")).not.toMatch(/Conclu|Cancel|Recusad|Desist|Preterid/);
  });

  it("back: a small dialog asks for the reason; an empty one is refused on screen and nothing is sent; with a reason the card goes back", async () => {
    const chamadas = montarQuadro();
    await abrirQuadro();
    expect(colunaDe(ID_SINAL)).toBe("sinal");

    fireEvent.click(within(cartao(ID_SINAL)).getByRole("button", { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mover para Documentos" }));
    const form = await screen.findByRole("form", { name: "Voltar para Documentos" });
    expect(chamadas).toHaveLength(0);                                                   // asked before saving, not after

    fireEvent.click(within(form).getByRole("button", { name: "Mover" }));
    expect(within(form).getByText("Escreva o motivo para continuar.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);

    fireEvent.change(within(form).getByLabelText("Motivo"), { target: { value: "O comprador pediu para rever" } });
    fireEvent.click(within(form).getByRole("button", { name: "Mover" }));
    await waitFor(() => expect(colunaDe(ID_SINAL)).toBe("documentos"));
    expect(chamadas[0]).toMatchObject({ id: ID_SINAL, body: { etapa: "documentos", motivo: "O comprador pediu para rever" } });
    expect(screen.queryByRole("form", { name: "Voltar para Documentos" })).toBeNull();
    expect(contagem("sinal")).toBe(0);
    expect(contagem("documentos")).toBe(2);
  });

  it("cancelling the dialog leaves the card where it was and sends nothing", async () => {
    const chamadas = montarQuadro();
    await abrirQuadro();
    fireEvent.click(within(cartao(ID_SINAL)).getByRole("button", { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mover para Documentos" }));
    const form = await screen.findByRole("form", { name: "Voltar para Documentos" });
    fireEvent.click(within(form).getByRole("button", { name: "Cancelar" }));
    await waitFor(() => expect(screen.queryByRole("form", { name: "Voltar para Documentos" })).toBeNull());
    expect(colunaDe(ID_SINAL)).toBe("sinal");
    expect(chamadas).toHaveLength(0);
  });

  it("a refusal shows its message and the card stays", async () => {
    montarQuadro({ comando: (async () => { throw new Error("Esta venda não tem essa etapa."); }) as never });
    await abrirQuadro();
    fireEvent.click(within(cartao(ID)).getByRole("button", { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mover para Financiamento" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Esta venda não tem essa etapa.");
    expect(colunaDe(ID)).toBe("documentos");
    expect(contagem("documentos")).toBe(1);
  });
});

describe("a corretor", () => {
  it("sees the board and is not offered the move: no menu, no drag handle on the cards", async () => {
    montarQuadro({}, "corretor");
    const quadro = await abrirQuadro();
    const cartoes = quadro.querySelectorAll("[data-kanban-card-id]");
    expect(cartoes.length).toBeGreaterThan(0);
    expect(within(quadro).queryByRole("button", { name: /Mover para…/ })).toBeNull();
    for (const c of cartoes) expect(c).not.toHaveAttribute("aria-roledescription", "sortable");
  });
});
