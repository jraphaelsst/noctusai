/**
 * The owner's "Arquivar" / "Desarquivar" in "Mais ações": shown only where the server says `pode.arquivar` / `pode.desarquivar` (owner), also on an ended
 * case; the reason is required; the command goes out with it; afterwards a toast and the list.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { toast } from "sonner";
import { setProcessosApi } from "@/processos/api";
import { adaptador, dados } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); vi.mocked(toast.success).mockClear(); });

function ficha(nome: string, pode: Record<string, boolean>, extra: Record<string, unknown> = {}) {
  const f = structuredClone(dados(nome));
  f.pode = { ...f.pode, ...pode };
  return Object.assign(f, extra);
}
const abrirMenu = () => fireEvent.click(screen.getByRole("button", { name: /Mais ações/ }));

describe("Arquivar (owner only)", () => {
  it("is in 'Mais ações' when the server says the owner may, and is not when it does not", async () => {
    const f = ficha("ficha_em_andamento", { arquivar: true, desarquivar: false });
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    await screen.findByTestId("agora");
    abrirMenu();
    expect(screen.getByRole("button", { name: "Arquivar" })).toBeInTheDocument();
    cleanup();
    const g = ficha("ficha_em_andamento", { arquivar: false, desarquivar: false });
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => g } }).api);
    montar(`/processos/${g.processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.queryByRole("button", { name: "Arquivar" })).toBeNull();
  });

  it("the reason is required: without it nothing is sent; with it the command goes out, a toast and the list", async () => {
    const f = ficha("ficha_em_andamento", { arquivar: true, desarquivar: false });
    const chamadas: { evento: string; body: Record<string, unknown> }[] = [];
    const arquivada = { ...structuredClone(f), arquivado: true, pode: { ...f.pode, arquivar: false, desarquivar: true } };
    const base = adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } });
    setProcessosApi({
      ...base.api,
      comando: async (_id: string, evento: string, body: Record<string, unknown>) => {
        chamadas.push({ evento, body });
        return { processo_id: f.processo_id, versao: f.versao + 1, eventos: [], visao: "ficha", ficha: arquivada };
      },
    } as never);
    montar(`/processos/${f.processo_id}`);
    await screen.findByTestId("agora");
    abrirMenu();
    ator.click(screen.getByRole("button", { name: "Arquivar" }));
    const dialogo = await screen.findByRole("dialog");
    fireEvent.click(within(dialogo).getByRole("button", { name: "Sim, arquivar" }));
    expect(await within(dialogo).findByText("Escreva o motivo.")).toBeInTheDocument();
    expect(chamadas).toHaveLength(0);
    fireEvent.change(within(dialogo).getByLabelText("Motivo"), { target: { value: "Cadastro duplicado" } });
    fireEvent.click(within(dialogo).getByRole("button", { name: "Sim, arquivar" }));
    await waitFor(() => expect(chamadas).toEqual([{ evento: "processo_arquivado", body: expect.objectContaining({ motivo: "Cadastro duplicado" }) }]));
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith("Processo arquivado."));
    await screen.findByTestId("lista-processos");
  });

  it("an archived case offers 'Desarquivar' to the owner", async () => {
    const f = ficha("ficha_em_andamento", { arquivar: false, desarquivar: true }, { arquivado: true });
    setProcessosApi(adaptador({ ficha: "ficha_em_andamento", over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    await screen.findByTestId("agora");
    abrirMenu();
    expect(screen.getByRole("button", { name: "Desarquivar" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Arquivar" })).toBeNull();
  });
});
