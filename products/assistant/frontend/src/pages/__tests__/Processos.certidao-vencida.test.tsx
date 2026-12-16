/**
 * A certidão counts for 30 days from issue (owner rule 2026-12-16): older, the sale's checklist and the contract's readiness say
 * "Certidão vencida em dd/mm/aaaa — refazer". It only warns, it never blocks. Every answer comes from the SW goldens
 * (`ficha_certidao_vencida`, `minuta_prontidao_certidao_vencida`, written by the SW suite from the real router).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import { DocumentosFaltando, idDaLinha } from "@/processos/components/caso/PreparoDaMinuta";
import type { ProcessoFicha, ProntidaoMinuta } from "@/processos/types";
import { adaptador, dados } from "@/processos/testing/goldens";
import { montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";
const AVISO = "Certidão vencida em 07/12/2026 — refazer";

describe("Certidão vencida (mais de 30 dias)", () => {
  it("a linha do checklist diz quando venceu e pede para refazer, e conta como pendente na etapa", async () => {
    setProcessosApi(adaptador().api);
    const etapas = dados<ProcessoFicha>("ficha_certidao_vencida").documentos_por_etapa ?? [];
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas} />);
    await screen.findAllByText(AVISO);
    const linha = document.getElementById(idDaLinha("imovel", "cnd_iptu"))!;
    expect(linha).toHaveAttribute("data-situacao", "vencida");
    expect(within(linha).getByText(AVISO)).toBeInTheDocument();
    expect(within(linha).queryByRole("button", { name: /Voltar para ainda falta/ })).not.toBeInTheDocument();
  });

  it("a prontidão do contrato lista a certidão vencida como aviso, com a data", () => {
    const p = dados<ProntidaoMinuta>("minuta_prontidao_certidao_vencida");
    expect(p.documentos_faltando.some((d) => d.motivo === "vencida")).toBe(true);
    montarNo(<DocumentosFaltando itens={p.documentos_faltando} />);
    expect(screen.getAllByText(new RegExp(AVISO)).length).toBe(p.documentos_faltando.filter((d) => d.motivo === "vencida").length);
  });
});
