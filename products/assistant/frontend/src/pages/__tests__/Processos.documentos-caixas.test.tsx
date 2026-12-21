/**
 * Each file of the sale lives with its owner (owner decision 2026-12-18): a property's file answers its row from the property's record, and an
 * upload whose owner is not known yet counts all the same and says "sem dono definido". Never a block.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import { idDaLinha } from "@/processos/components/caso/PreparoDaMinuta";
import type { DocumentosDosLeads, ItemDocumento } from "@/processos/types";
import { adaptador } from "@/processos/testing/goldens";
import { montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";
const DOC = "00000000-0000-4000-8000-0000000000d1";
const item = (chave: string, parte: string, over: Partial<ItemDocumento> = {}) =>
  ({ chave, rotulo: chave, parte, tipo: "pessoal", situacao: "falta", documento_ids: [], opcional: false, dado: false, ...over }) as unknown as ItemDocumento;
const montar = (itens: ItemDocumento[], resposta: DocumentosDosLeads) => {
  setProcessosApi(adaptador({ over: { documentosDosLeads: async () => resposta } as never }).api);
  montarNo(<ChecklistPorEtapa processoId={PID} etapas={[{ etapa: "documentos", rotulo: "Documentos", itens }] as never} />);
};

describe("Documentos na caixa do dono", () => {
  it("marca o envio sem dono definido, que continua recebido, e só ele", async () => {
    montar([item("identidade_vendedor", "vendedor", { situacao: "recebido", documento_ids: [DOC] }), item("iptu", "imovel", { situacao: "recebido", documento_ids: ["outro"] })],
      { linhas: [], sem_dono: [DOC] });
    expect(await screen.findByText(/sem dono definido/)).toBeInTheDocument();
    const linha = document.getElementById(idDaLinha("vendedor", "identidade_vendedor"))!;
    expect(linha).toHaveAttribute("data-situacao", "recebido");
    expect(within(linha).getByText(/Recebido · sem dono definido/)).toBeInTheDocument();
    expect(screen.getAllByText(/sem dono definido/)).toHaveLength(1);
  });

  it("a matrícula guardada no imóvel conta como recebida e diz onde está", async () => {
    montar([item("matricula", "imovel", { tipo: "certidao" as never })], { sem_dono: [], linhas: [{
      chave: "matricula", rotulo: "Matrícula", parte: "imovel", completo: true, documento_ids: [DOC], falta_de: [], vencidas: [],
      documentos: [{ origem: "imovel", documento_id: DOC, cliente_id: null, pessoa: null, tipo: "matricula", nome: "matricula.pdf", criado_em: null }] }] as never });
    expect(await screen.findByText("Recebido · no Social Wiring (cadastro do imóvel)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Abrir matricula.pdf (Social Wiring)" })).toBeInTheDocument();
  });
});
