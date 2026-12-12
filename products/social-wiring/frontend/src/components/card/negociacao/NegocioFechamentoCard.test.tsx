/**
 * NegocioFechamentoCard — the deal-closing card: every state (loading, error,
 * no sinal, open, closed, distratado), the sinal confirmation and estorno
 * writes, and the distrato dialog that shows the SERVER's money consequence
 * before confirming. Synthetic data only.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { NegocioEstado } from "@/types/negocioFechamento";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
});

vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

const mockEstado = vi.fn();
const mockConfirmar = vi.fn();
const mockEstornar = vi.fn();
const mockDistratar = vi.fn();
vi.mock("@/hooks/useNegocioFechamento", () => ({
  useNegocioEstado: () => mockEstado(),
  useConfirmarSinal: () => ({ mutate: mockConfirmar, isPending: false }),
  useEstornarSinal: () => ({ mutate: mockEstornar, isPending: false }),
  useDistratar: () => ({ mutate: mockDistratar, isPending: false }),
}));

import NegocioFechamentoCard, { consequenciaTexto } from "./NegocioFechamentoCard";

function estado(over: Partial<NegocioEstado> = {}): NegocioEstado {
  return {
    atendimento_id: "a1",
    contrato_assinado: null,
    sinais: [{ parcela_id: "p1", valor: 10000, confirmacao: null }],
    sinais_total: 1,
    sinais_confirmados: 0,
    sinal_valor_confirmado: 0,
    condicoes_atendidas: false,
    fechado: false,
    fechado_em: null,
    distrato: null,
    distrato_previa: {
      comprador: { sinal_valor: 10000, sinal_retido: true, multa_valor: 0 },
      vendedor: { sinal_valor: 10000, sinal_retido: false, multa_valor: 10000 },
    },
    ...over,
  };
}

const CONFIRMADO = {
  evento_id: "ev1", valor: 10000, pago_em: "2026-12-01", quem: "u1", quando: "2026-12-01T12:00:00Z",
  comprovante_documento_id: null,
};

async function render(e: NegocioEstado | null, extra: Record<string, unknown> = {}) {
  mockEstado.mockReturnValue({ data: e ?? undefined, isPending: false, isError: false, refetch: vi.fn(), ...extra });
  const rtl = await import("@testing-library/react");
  rtl.render(<NegocioFechamentoCard clienteId="c1" />);
  return rtl;
}

beforeEach(() => vi.clearAllMocks());

describe("estados", () => {
  it("carregando", async () => {
    const { screen } = await render(null, { isPending: true });
    expect(screen.getByTestId("negocio-carregando").textContent).toContain("Carregando");
  });

  it("erro com tentar novamente", async () => {
    const refetch = vi.fn();
    const { screen, fireEvent } = await render(null, { isError: true, refetch });
    fireEvent.click(screen.getByText("Tentar novamente"));
    expect(refetch).toHaveBeenCalled();
  });

  it("sem parcela de sinal: diz o que fazer", async () => {
    const { screen } = await render(estado({ sinais: [], sinais_total: 0 }));
    expect(screen.getByTestId("negocio-sem-sinal")).toBeTruthy();
    expect(screen.getByTestId("negocio-status").textContent).toBe("Em aberto");
  });

  it("fechado: mostra a data e oferece o distrato; sem estorno escondido", async () => {
    const { screen } = await render(
      estado({
        contrato_assinado: { contrato_id: "k1", assinado_em: "2026-12-01T10:00:00Z", evento_id: "e0" },
        sinais: [{ parcela_id: "p1", valor: 10000, confirmacao: CONFIRMADO }],
        sinais_confirmados: 1, fechado: true, fechado_em: "2026-12-02T10:00:00Z", condicoes_atendidas: true,
      }),
    );
    expect(screen.getByTestId("negocio-status").textContent).toContain("Fechado em");
    expect(screen.getByTestId("negocio-item-contrato").getAttribute("data-ok")).toBe("true");
    expect(screen.getByTestId("negocio-item-sinal").getAttribute("data-ok")).toBe("true");
    expect(screen.getByTestId("negocio-distratar")).toBeTruthy();
    expect(screen.getByTestId("negocio-estornar-p1")).toBeTruthy();
  });

  it("em aberto não oferece distrato", async () => {
    const { screen } = await render(estado());
    expect(screen.queryByTestId("negocio-distratar")).toBeNull();
  });

  it("distratado: mostra quem desistiu e o dinheiro; nenhuma ação", async () => {
    const { screen } = await render(
      estado({
        distrato: {
          evento_id: "d1", distratado_em: "2026-12-05T10:00:00Z", quem: "u1", parte_desistente: "vendedor",
          sinal_valor: 10000, sinal_retido: false, multa_valor: 10000, motivo: "oferta maior",
        },
        sinais: [{ parcela_id: "p1", valor: 10000, confirmacao: CONFIRMADO }],
      }),
    );
    expect(screen.getByTestId("negocio-status").textContent).toContain("Distratado");
    expect(screen.getByTestId("negocio-distrato").textContent).toContain("O vendedor desistiu");
    expect(screen.queryByTestId("negocio-estornar-p1")).toBeNull();
    expect(screen.queryByTestId("negocio-distratar")).toBeNull();
  });
});

describe("confirmar pagamento do sinal", () => {
  it("🔴 envia parcela, valor (decimal) e data", async () => {
    const { screen, fireEvent } = await render(estado());
    fireEvent.click(screen.getByTestId("negocio-confirmar-p1"));
    fireEvent.change(screen.getByTestId("negocio-confirmar-valor"), { target: { value: "9.500,00" } });
    fireEvent.change(screen.getByTestId("negocio-confirmar-data"), { target: { value: "2026-11-30" } });
    fireEvent.click(screen.getByTestId("negocio-confirmar-salvar"));
    expect(mockConfirmar.mock.calls[0][0]).toEqual({ parcela_id: "p1", valor: "9500.00", pago_em: "2026-11-30" });
  });

  it("a recusa do servidor aparece no diálogo", async () => {
    mockConfirmar.mockImplementation((_b, opts) =>
      opts.onError({ status: 409, body: { error: { message: "o pagamento deste sinal já está confirmado" } } }),
    );
    const { screen, fireEvent } = await render(estado());
    fireEvent.click(screen.getByTestId("negocio-confirmar-p1"));
    fireEvent.click(screen.getByTestId("negocio-confirmar-salvar"));
    expect(screen.getByTestId("negocio-confirmar-erro")).toBeTruthy();
  });
});

describe("estorno", () => {
  it("exige motivo e estorna a confirmação certa", async () => {
    const { screen, fireEvent } = await render(
      estado({ sinais: [{ parcela_id: "p1", valor: 10000, confirmacao: CONFIRMADO }], sinais_confirmados: 1 }),
    );
    fireEvent.click(screen.getByTestId("negocio-estornar-p1"));
    expect((screen.getByTestId("negocio-estorno-salvar") as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(screen.getByTestId("negocio-estorno-motivo"), { target: { value: " PIX devolvido " } });
    fireEvent.click(screen.getByTestId("negocio-estorno-salvar"));
    expect(mockEstornar.mock.calls[0][0]).toEqual({ eventoId: "ev1", motivo: "PIX devolvido" });
  });
});

describe("distrato", () => {
  const fechado = () =>
    estado({
      contrato_assinado: { contrato_id: "k1", assinado_em: "2026-12-01T10:00:00Z", evento_id: "e0" },
      sinais: [{ parcela_id: "p1", valor: 10000, confirmacao: CONFIRMADO }],
      sinais_confirmados: 1, fechado: true, fechado_em: "2026-12-02T10:00:00Z", condicoes_atendidas: true,
      sinal_valor_confirmado: 10000,
    });

  it("🔴 mostra a consequência do servidor ANTES de confirmar, e só envia quem desistiu", async () => {
    const { screen, fireEvent } = await render(fechado());
    fireEvent.click(screen.getByTestId("negocio-distratar"));
    expect((screen.getByTestId("negocio-distrato-salvar") as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId("negocio-distrato-parte-vendedor"));
    const previa = screen.getByTestId("negocio-distrato-previa").textContent ?? "";
    expect(previa).toContain("devolve o sinal");
    expect(previa).toContain("multa");
    fireEvent.click(screen.getByTestId("negocio-distrato-parte-comprador"));
    expect(screen.getByTestId("negocio-distrato-previa").textContent).toContain("perde o sinal");
    fireEvent.change(screen.getByTestId("negocio-distrato-motivo"), { target: { value: "desistiu" } });
    fireEvent.click(screen.getByTestId("negocio-distrato-salvar"));
    expect(mockDistratar.mock.calls[0][0]).toEqual({ parte_desistente: "comprador", motivo: "desistiu" });
  });

  it("consequenciaTexto: comprador perde o sinal; vendedor devolve e paga multa igual", () => {
    expect(consequenciaTexto("comprador", 10000, 0)).toMatch(/perde o sinal de R\$\s?10\.000,00.*Não há multa/);
    expect(consequenciaTexto("vendedor", 10000, 10000)).toMatch(/total de R\$\s?20\.000,00/);
  });
});
