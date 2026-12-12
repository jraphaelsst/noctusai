/**
 * Every proposal comes from a lead, and from a visit that happened (owner 2026-12-11):
 *  - the Processos header offers "Novo lead", never a loose "Nova proposta";
 *  - `/processos/novo` without a lead creates nothing: "Comece pelo lead", with the way to Leads;
 *  - a visited property offers "Fazer proposta" and the form opens with THAT property and that lead;
 *  - a visit with no property recorded: the form asks which property;
 *  - the same client may have several proposals at once: the lead lists each one (property + stage + link).
 * Responses come from the goldens of both modules (derived, never invented).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { ConfirmProvider } from "@noctusai/lib/components";
import { setPreVendaApi } from "@/leads/api";
import { adaptador as adaptadorLead, dados as dadosLead } from "@/leads/testing/goldens";
import { setProcessosApi } from "@/processos/api";
import { adaptador as adaptadorProcessos, dados as dadosProcessos } from "@/processos/testing/goldens";
import { cliente, montar } from "@/processos/testing/montar";
import NovaPropostaRota from "@/pages/processos/NovaPropostaRota";
import LeadFicha from "@/pages/leads/LeadFicha";
import LeadsLista from "@/pages/leads/LeadsLista";

afterEach(() => { cleanup(); setPreVendaApi(null); setProcessosApi(null); window.sessionStorage.clear(); });

const IMOVEL_A = { codigo: "AP001", titulo: "Apartamento 3 quartos", valor_centavos: 45000000, referencia: null };
const IMOVEL_B = { codigo: "CA777", titulo: "Casa com quintal", valor_centavos: 70000000, referencia: null };

/** Where "Fazer proposta" lands: shows the state it carries (what the form would be filled with). */
function ProcessoNovo() {
  const { state } = useLocation();
  return <pre data-testid="processos-novo">{JSON.stringify(state)}</pre>;
}

function montarLead(path: string) {
  const qc = cliente();
  render(
    <QueryClientProvider client={qc}>
      <ConfirmProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/leads" element={<LeadsLista />} />
            <Route path="/leads/:id/*" element={<LeadFicha />} />
            <Route path="/processos/novo" element={<ProcessoNovo />} />
            <Route path="/processos/:id" element={<div data-testid="processo-aberto" />} />
          </Routes>
        </MemoryRouter>
      </ConfirmProvider>
    </QueryClientProvider>,
  );
  return qc;
}

/** The lead of the "visitou" situation with the given visited properties (the real golden, with the new fields filled in). */
function fichaVisitou(visitados: unknown[]) {
  const base = dadosLead("cmd_visita_resultado");
  return { ...base, visitados, visita_imovel: null };
}
const apiLead = (ficha: any) => adaptadorLead({ ficha: "cmd_visita_resultado", over: { caso: async () => ficha } });

describe("the Processos header", () => {
  it("offers 'Novo lead' (to the Leads screen) and no loose 'Nova proposta'", async () => {
    setProcessosApi(adaptadorProcessos().api);
    setPreVendaApi(adaptadorLead({ ficha: "cmd_visita_resultado" }).api);          // the coordination: may register a lead
    montar("/processos/todos");
    const novo = await screen.findByRole("link", { name: "Novo lead" });
    expect(novo).toHaveAttribute("href", "/leads?novo=1");
    expect(screen.queryByRole("link", { name: "Nova proposta" })).toBeNull();
  });

  it("shows no 'Novo lead' to someone who may not register leads, and still no 'Nova proposta'", async () => {
    setProcessosApi(adaptadorProcessos().api);
    setPreVendaApi(adaptadorLead({ ficha: "cmd_visita_resultado", papeis: ["admin"] }).api);
    montar("/processos/todos");
    await screen.findByRole("heading", { name: "Processos de venda" });
    await waitFor(() => expect(screen.queryByRole("link", { name: "Novo lead" })).toBeNull());
    expect(screen.queryByRole("link", { name: "Nova proposta" })).toBeNull();
  });
});

describe("/processos/novo without a lead", () => {
  it("creates nothing: says to start from the lead and points to Leads", async () => {
    const { chamadas } = adaptadorProcessos();
    const qc = cliente();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/processos/novo"]}>
          <Routes><Route path="/processos/novo" element={<NovaPropostaRota />} /></Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );
    const aviso = await screen.findByTestId("comece-pelo-lead");
    expect(within(aviso).getByRole("heading", { name: "Comece pelo lead" })).toBeInTheDocument();
    expect(within(aviso).getByRole("link", { name: "Ir para os leads" })).toHaveAttribute("href", "/leads");
    expect(screen.queryByRole("button", { name: /Continuar/ })).toBeNull();
    expect(chamadas).toHaveLength(0);
  });
});

describe("'Fazer proposta' belongs to a visited property", () => {
  it("one visited property: the proposal opens with that property and that lead", async () => {
    const ficha = { ...fichaVisitou([IMOVEL_B]), forma_pagamento: "a_vista" };
    setPreVendaApi(apiLead(ficha).api);
    montarLead(`/leads/${ficha.id}`);
    fireEvent.click(await screen.findByRole("button", { name: "Fazer a proposta" }));
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.id).toBe(ficha.id);
    expect(estado.lead.sugerida.imovel_codigo).toBe("CA777");
    expect(estado.lead.sugerida.imovel_titulo).toBe("Casa com quintal");
  });

  it("two visited properties: one button each, and each opens the form with its own property", async () => {
    const ficha = { ...fichaVisitou([IMOVEL_A, IMOVEL_B]), forma_pagamento: "a_vista" };
    setPreVendaApi(apiLead(ficha).api);
    montarLead(`/leads/${ficha.id}`);
    fireEvent.click(await screen.findByRole("button", { name: "Fazer proposta: Casa com quintal" }));
    expect(screen.queryByRole("button", { name: "Fazer proposta: Apartamento 3 quartos" })).toBeNull();       // gone with the page change
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.sugerida.imovel_codigo).toBe("CA777");
  });

  it("two visited properties offer both buttons", async () => {
    const ficha = { ...fichaVisitou([IMOVEL_A, IMOVEL_B]), forma_pagamento: "a_vista" };
    setPreVendaApi(apiLead(ficha).api);
    montarLead(`/leads/${ficha.id}`);
    expect(await screen.findByRole("button", { name: "Fazer proposta: Apartamento 3 quartos" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Fazer proposta: Casa com quintal" })).toBeInTheDocument();
  });

  it("a visit with no property recorded: the form is opened WITHOUT a property, so it asks which", async () => {
    const ficha = { ...fichaVisitou([]), forma_pagamento: "a_vista" };
    setPreVendaApi(apiLead(ficha).api);
    montarLead(`/leads/${ficha.id}`);
    fireEvent.click(await screen.findByRole("button", { name: "Fazer a proposta" }));
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.id).toBe(ficha.id);
    expect(estado.lead.sugerida.imovel_codigo).toBeNull();
  });
});

describe("a lead with several proposals at the same time", () => {
  it("lists each one with its property, its stage and the link to it", async () => {
    const ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"];
    const ficha = { ...dadosLead("ficha_proposta"), processos: ids };
    const statusDe = (titulo: string, codigo: string, etapa: string) => ({ ...dadosProcessos("status_recebida"), imovel: { codigo, titulo }, etapa_didatica: { rotulo: etapa, explicacao: "x" } });
    const porId: Record<string, any> = {
      [ids[0]!]: statusDe("Apartamento 3 quartos", "AP001", "Proposta recebida"),
      [ids[1]!]: statusDe("Casa com quintal", "CA777", "Em negociação"),
    };
    setProcessosApi(adaptadorProcessos({ over: { status: async (id: string) => porId[id] } }).api);
    setPreVendaApi(adaptadorLead({ ficha: "ficha_proposta", over: { caso: async () => ficha } }).api);
    montarLead(`/leads/${ficha.id}`);
    const linhas = await screen.findAllByTestId("proposta-do-lead");
    expect(linhas).toHaveLength(2);
    await waitFor(() => expect(linhas[0]).toHaveTextContent("Apartamento 3 quartos"));
    expect(linhas[0]).toHaveTextContent("Proposta recebida");
    expect(linhas[1]).toHaveTextContent("Casa com quintal");
    expect(linhas[1]).toHaveTextContent("Em negociação");
    expect(within(linhas[0]!).getByRole("link", { name: "Ver o processo 1" })).toHaveAttribute("href", `/processos/${ids[0]}`);
    expect(within(linhas[1]!).getByRole("link", { name: "Ver o processo 2" })).toHaveAttribute("href", `/processos/${ids[1]}`);
    expect(screen.getByText("2 propostas ao mesmo tempo")).toBeInTheDocument();
  });

  it("'Fazer outra proposta' opens the form without a property (the next deal is for another one)", async () => {
    const ficha = { ...dadosLead("ficha_proposta"), visitados: [IMOVEL_A] };
    setProcessosApi(adaptadorProcessos({ status: "status_recebida" }).api);
    setPreVendaApi(adaptadorLead({ ficha: "ficha_proposta", over: { caso: async () => ficha } }).api);
    montarLead(`/leads/${ficha.id}`);
    await screen.findAllByTestId("proposta-do-lead");
    fireEvent.click(screen.getByRole("button", { name: /Mais opções/ }));
    fireEvent.click(screen.getByRole("button", { name: "Fazer outra proposta" }));
    const estado = JSON.parse((await screen.findByTestId("processos-novo")).textContent ?? "{}");
    expect(estado.lead.sugerida.imovel_codigo).toBeNull();
  });
});
