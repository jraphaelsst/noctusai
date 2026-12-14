/**
 * Sale documents say who should have collected them (2026-12-11), the same way the lead's documents do: one form above the checklist,
 * pre-filled with the case's broker (one click), and every upload sends the four fields. Every answer comes from the SW goldens.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import type { ColetaDocumentos, EtapaDocumentos, ProcessoFicha } from "@/processos/types";
import { adaptador, dados } from "@/processos/testing/goldens";
import { ator, montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";

function etapas(): EtapaDocumentos[] {
  return dados<ProcessoFicha>("ficha_contrato__em_redacao").documentos_por_etapa ?? [];
}

const ROTULO = "Escolher o arquivo: Documento de identidade (RG e CPF, CNH ou CIN) do comprador";
const escolher = (input: HTMLElement) => fireEvent.change(input, { target: { files: [new File(["%PDF"], "rg.pdf", { type: "application/pdf" })] } });

describe("Documentos da venda: quem deveria ter coletado", () => {
  it("pré-seleciona o corretor do caso e envia os quatro campos com o arquivo", async () => {
    const { api, chamadas } = adaptador();
    setProcessosApi(api);
    const coleta = dados<ColetaDocumentos>("documentos_coleta");
    const corretor = coleta.corretores.find((c) => c.id === coleta.corretor_id)!;
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas()} />);
    const quem = await screen.findByLabelText("Quem deveria ter coletado");
    expect(quem).toHaveDisplayValue(corretor.nome);
    expect(screen.queryByRole("option", { name: "Corretor Antigo" })).not.toBeInTheDocument();     // an inactive broker is not offered
    ator.choose(screen.getByLabelText("Por onde chegou"), "whatsapp");
    escolher(screen.getByLabelText(ROTULO));
    await waitFor(() => expect(chamadas.some((c) => c.tipo === "upload")).toBe(true));
    const enviado = chamadas.find((c) => c.tipo === "upload")!.body;
    expect(enviado).toMatchObject({ categoria: "identidade_comprador", responsavel_coleta_tipo: "corretor", responsavel_coleta_corretor_id: corretor.id,
                                    recebido_de_corretor_id: null, canal: "whatsapp" });
  });

  it("o escritório também pode ser quem deveria ter coletado", async () => {
    const { api, chamadas } = adaptador();
    setProcessosApi(api);
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas()} />);
    ator.choose(await screen.findByLabelText("Quem deveria ter coletado"), "escritorio");
    escolher(screen.getByLabelText(ROTULO));
    await waitFor(() => expect(chamadas.some((c) => c.tipo === "upload")).toBe(true));
    expect(chamadas.find((c) => c.tipo === "upload")!.body).toMatchObject({ responsavel_coleta_tipo: "escritorio", responsavel_coleta_corretor_id: null });
  });
});
