/** LeadFunilPanel — person link, intention + stage, and the two compare-and-set moves (they send the funil the screen saw). */
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ useLeadFunil: vi.fn(), estagio: vi.fn(), intencao: vi.fn() }));
vi.mock("@/hooks/useLeadFunil", () => ({
  useLeadFunil: m.useLeadFunil,
  useLeadFunilMutations: () => ({
    mudarEstagio: { mutate: m.estagio, isPending: false },
    mudarIntencao: { mutate: m.intencao, isPending: false },
  }),
}));
vi.mock("@/lib/erroServidor", () => ({ toastServerError: vi.fn() }));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import { LeadFunilPanel } from "./LeadFunilPanel";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const funil = {
  lead_id: "l1",
  funil: "comprar:qualificado",
  intencao: "comprar",
  estagio: "qualificado",
  terminal: false,
  intencoes: [
    { valor: "comprar", rotulo: "Comprar" },
    { valor: "vender", rotulo: "Vender" },
  ],
  estagios: [
    { valor: "chegou", rotulo: "Chegou" },
    { valor: "qualificado", rotulo: "Qualificado" },
    { valor: "visita", rotulo: "Visita" },
  ],
  pessoa: { id: "p1", nome: "Pessoa Teste" },
  historico: [
    { em: "2026-12-01T10:00:00Z", evento: "imported_initial_state", intencao: "comprar", estagio: "chegou", de_intencao: null, de_estagio: null, ator_kind: "system" },
    { em: "2026-12-02T10:00:00Z", evento: "lead_qualificado", intencao: "comprar", estagio: "qualificado", de_intencao: "comprar", de_estagio: "chegou", ator_kind: "user" },
  ],
};

function renderPanel() {
  return render(
    <MemoryRouter>
      <LeadFunilPanel leadId="l1" />
    </MemoryRouter>,
  );
}

describe("LeadFunilPanel", () => {
  it("shows the person, intention, current stage and dated history", () => {
    m.useLeadFunil.mockReturnValue({ isPending: false, isError: false, data: funil });
    renderPanel();
    expect(screen.getByTestId("lead-funil-pessoa").getAttribute("href")).toBe("/clientes/p1");
    expect(screen.getByTestId("lead-funil-intencao").textContent).toBe("Comprar");
    expect(screen.getByTestId("lead-funil-estagio-qualificado").getAttribute("aria-current")).toBe("step");
    expect(screen.getByTestId("lead-funil-historico").textContent).toContain("Lead registrado");
  });

  it("advancing sends the funil the screen saw", () => {
    m.useLeadFunil.mockReturnValue({ isPending: false, isError: false, data: funil });
    renderPanel();
    fireEvent.click(screen.getByTestId("lead-funil-estagio-visita"));
    expect(m.estagio.mock.calls[0][0]).toEqual({ de: "comprar:qualificado", para: "visita" });
  });

  it("switching intention targets the other one", () => {
    m.useLeadFunil.mockReturnValue({ isPending: false, isError: false, data: funil });
    renderPanel();
    fireEvent.click(screen.getByTestId("lead-funil-trocar-intencao"));
    expect(m.intencao.mock.calls[0][0]).toEqual({ de: "comprar:qualificado", para: "vender" });
  });

  it("a lead with no person says so; an error is never a blank", () => {
    m.useLeadFunil.mockReturnValue({ isPending: false, isError: false, data: { ...funil, pessoa: null } });
    renderPanel();
    expect(screen.getByTestId("lead-funil-sem-pessoa")).toBeTruthy();
    cleanup();
    m.useLeadFunil.mockReturnValue({ isPending: false, isError: true, data: undefined });
    renderPanel();
    expect(screen.getByTestId("lead-funil-erro")).toBeTruthy();
  });
});
