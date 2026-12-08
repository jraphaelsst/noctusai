/**
 * A step the server lists as blocked because ANOTHER sale holds the property is drawn as blocked, with the server's sentence and a link
 * to the case that holds it (the server refuses anyway; the screen only stops offering a button that cannot work). The response derives
 * from a golden (`ficha_em_negociacao`): only `bloqueado` / `bloqueado_por` of the accept step are set, nothing else is invented.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { adaptador, dados } from "@/processos/testing/goldens";
import { montar } from "@/processos/testing/montar";
import { abrirDetalhes } from "@/processos/testing/gestos";

afterEach(() => { cleanup(); setProcessosApi(null); });

const FRASE = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de aceitar esta proposta.";
const OUTRA = "11111111-2222-4333-8444-555555555555";

function fichaBloqueada(comLink: boolean) {
  const base = dados("ficha_em_negociacao");
  return {
    ...base,
    passos_possiveis: base.passos_possiveis.map((p: any) => (p.comando === "proposta_aceita"
      ? { ...p, bloqueado: FRASE, ...(comLink ? { bloqueado_por: { processo_id: OUTRA } } : {}) } : p)),
  };
}

async function abrir(comLink: boolean) {
  const f = fichaBloqueada(comLink);
  setProcessosApi(adaptador({ ficha: "ficha_em_negociacao", over: { ficha: async () => f } }).api);
  montar(`/processos/${f.processo_id}`);
  await screen.findByTestId("passos-da-etapa").catch(() => undefined);
  abrirDetalhes();
}

describe("a step blocked by another sale of the property", () => {
  it("shows the sentence and a link to the sale that holds it, and the button does nothing", async () => {
    await abrir(true);
    const frases = await screen.findAllByText(FRASE);
    expect(frases.length).toBeGreaterThan(0);
    const link = (await screen.findAllByTestId("bloqueado-link"))[0]!;
    expect(link).toHaveAttribute("href", `/processos/${OUTRA}`);
    expect(within(link.parentElement!).getAllByRole("button", { name: /Aceitar/ })[0]).toHaveAttribute("aria-disabled", "true");
  });

  it("without the holder (a caller who may not open it) the sentence stays and no link is drawn", async () => {
    await abrir(false);
    expect((await screen.findAllByText(FRASE)).length).toBeGreaterThan(0);
    expect(screen.queryByTestId("bloqueado-link")).toBeNull();
  });
});
