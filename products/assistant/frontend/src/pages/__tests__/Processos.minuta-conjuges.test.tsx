/**
 * Where each spouse in the generated contract came from (2026-12-17; owner 2026-12-16: the spouse is per negotiation): the sale's own spouse,
 * or -- while the sale has none -- the atendimento's, with a warning that asks the team to record it in the sale.
 * Every answer comes from the SW goldens.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { Arquivos } from "@/processos/components/CasoSecoes";
import type { ProntidaoMinuta } from "@/processos/types";
import { adaptador, dados } from "@/processos/testing/goldens";
import { montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";

function abrir(golden: string) {
  const p = dados<ProntidaoMinuta>(golden);
  setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao", over: { prontidaoMinuta: async () => p } as never }).api);
  montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
  return p;
}

describe("Cônjuges no contrato", () => {
  it("avisa quando o cônjuge veio do atendimento e não desta venda", async () => {
    const p = abrir("minuta_prontidao_conjuge_do_atendimento");
    const [c] = p.conjuges ?? [];
    expect(c.origem).toBe("atendimento");
    const bloco = await screen.findByTestId("minuta-conjuges");
    expect(bloco).toHaveTextContent(c.conjuge_nome!);
    expect(bloco).toHaveTextContent("Vindo do atendimento: ainda não registrado nesta venda");
    expect(screen.getByTestId("minuta-conjuge-do-atendimento")).toHaveTextContent(/Registre o cônjuge na venda/);
  });

  it("mostra o cônjuge da venda, sem aviso, e a troca como diferença", async () => {
    const p = abrir("minuta_prontidao_conjuge_da_venda");
    const [c] = p.conjuges ?? [];
    expect(c.origem).toBe("venda");
    const bloco = await screen.findByTestId("minuta-conjuges");
    expect(bloco).toHaveTextContent(c.conjuge_nome!);
    expect(bloco).toHaveTextContent("Registrado nesta venda");
    expect(bloco).toHaveTextContent("casamento em 03/02/2010");
    expect(screen.queryByTestId("minuta-conjuge-do-atendimento")).toBeNull();
    expect(screen.getByTestId("minuta-diferencas")).toHaveTextContent(`Na venda: ${c.conjuge_nome}`);
  });

  it("uma venda sem cônjuge no contrato não mostra o bloco", async () => {
    abrir("minuta_prontidao_pronta");
    await screen.findByRole("button", { name: "Gerar minuta" });
    expect(screen.queryByTestId("minuta-conjuges")).toBeNull();
  });
});
