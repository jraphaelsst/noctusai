/**
 * The lead's "Documentos" tab, from the backend's REAL goldens (`documentos_lead*`, `doc_*`): the minimum documentation per lead stage with
 * what is missing, the upload on a row with WHO SHOULD HAVE COLLECTED it pre-filled with the lead's broker (one click), and the body the
 * screen builds compared with the golden request. Nothing here is a hand-written server answer.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setPreVendaApi } from "@/leads/api";
import { setFichaApi } from "@/leads/ficha";
import { adaptador, dados, golden } from "@/leads/testing/goldens";
import { montarLeads } from "@/leads/testing/montar";

afterEach(() => { cleanup(); setPreVendaApi(null); setFichaApi(null); window.sessionStorage.clear(); window.localStorage.clear(); });

/** Goldens normalize ids PER FILE: the roster golden's "Corretor A" (the lead's broker in the scenario) is re-keyed to the id the
 *  documents golden gave him, so the pre-filled select can be checked. Names and the rest of the roster are the golden's. */
const roster = () => {
  const [a, ...resto] = dados<{ id: string; nome: string }[]>("corretores");
  return [{ ...a, id: dados("documentos_lead").corretor_id }, ...resto];
};

async function abrirDocumentos() {
  const r = adaptador({ ficha: "ficha_credito_aprovado", over: { corretores: async () => roster() } });
  setPreVendaApi(r.api);
  montarLeads(`/leads/${dados("ficha_credito_aprovado").id}/documentos`);
  const painel = await screen.findByTestId("documentos-lead");
  return { ...r, painel };
}

describe("Documentos of a lead", () => {
  it("shows every lead stage of the template and what is still missing", async () => {
    const { painel } = await abrirDocumentos();
    const g = dados("documentos_lead");
    for (const e of g.etapas.filter((x) => x.itens.length > 0)) expect(within(painel).getByRole("heading", { name: new RegExp(e.rotulo) })).toBeInTheDocument();
    const antes = painel.querySelector('[data-etapa="antes_da_visita"]') as HTMLElement;
    expect(within(antes).getByText("Ainda falta")).toBeInTheDocument();
    // credit approved in the bank's own app: the buyer runs the financing alone, so no credit paper is asked (owner + Marina 2026-12-21)
    expect(g.etapas.find((x) => x.etapa === "credito")?.itens).toEqual([]);
    expect(painel.querySelector('[data-etapa="credito"]')).toBeNull();
  });

  it("pre-fills who should have collected it with the lead's broker and sends the golden's body", async () => {
    const { painel, envios } = await abrirDocumentos();
    const quem = within(painel).getByLabelText("Quem deveria ter coletado") as HTMLSelectElement;
    expect(quem.value).toBe(dados("documentos_lead").corretor_id);
    fireEvent.change(within(painel).getByLabelText("Quem mandou (se souber)"), { target: { value: dados("documentos_lead").corretor_id } });
    fireEvent.change(within(painel).getByLabelText("Por onde chegou"), { target: { value: "whatsapp" } });
    const arquivo = new File(["%PDF"], "rg.pdf", { type: "application/pdf" });
    fireEvent.change(within(painel).getByLabelText(/Escolher o arquivo: Documento de identidade/), { target: { files: [arquivo] } });
    await waitFor(() => expect(envios).toHaveLength(1));
    const req = golden("doc_upload_iniciar").request.body;
    const enviado = envios[0].envio;
    for (const k of ["categoria", "responsavel_coleta_tipo", "canal"]) expect(enviado[k]).toBe(req[k]);
    expect(enviado.responsavel_coleta_corretor_id).toBe(dados("documentos_lead").corretor_id);
    await waitFor(() => expect((screen.getByTestId("documentos-lead").querySelector('[data-chave="identidade_comprador"]') as HTMLElement).dataset.situacao).toBe("recebido"));
  });

  it("lets the office take the responsibility itself", async () => {
    const { painel, envios } = await abrirDocumentos();
    fireEvent.change(within(painel).getByLabelText("Quem deveria ter coletado"), { target: { value: "escritorio" } });
    fireEvent.change(within(painel).getByLabelText(/Escolher o arquivo: Matrícula do imóvel/), { target: { files: [new File(["%PDF"], "m.pdf", { type: "application/pdf" })] } });
    await waitFor(() => expect(envios).toHaveLength(1));
    expect(envios[0].envio).toMatchObject({ categoria: "matricula", responsavel_coleta_tipo: "escritorio", responsavel_coleta_corretor_id: null });
  });
});
