/**
 * ParcelaFormDialog — the migration-192 payment shapes
 * (contrato-pagamentos-CONTRACT §1): a parcela split among several
 * favorecidos (value OR percentage, exclusive with the single favorecido),
 * and `valor_fgts` on the financing parcela. Synthetic data only.
 */
import { afterEach, describe, expect, it, vi } from "vitest";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
});

vi.mock("@/components/ui/select", async () => {
  const React = await import("react");
  const Ctx = React.createContext<{ onValueChange?: (v: string) => void }>({});
  return {
    Select: ({ value, onValueChange, children }: any) =>
      React.createElement(Ctx.Provider, { value: { onValueChange } }, React.createElement("div", { "data-value": value }, children)),
    SelectTrigger: ({ children, ...rest }: any) => React.createElement("div", { role: "combobox", ...rest }, children),
    SelectValue: () => null,
    SelectContent: ({ children }: any) => React.createElement("div", null, children),
    SelectItem: ({ value, children }: any) => {
      const ctx = React.useContext(Ctx);
      return React.createElement("button", { type: "button", "data-value": value, onClick: () => ctx.onValueChange?.(value) }, children);
    },
  };
});

import { ParcelaFormDialog, type ParcelaEditavel } from "./ParcelaFormDialog";

const FAVS = [
  { id: "f1", nome: "Vendedora Um" },
  { id: "f2", nome: "Vendedor Dois" },
];

function parcela(over: Partial<ParcelaEditavel> = {}): ParcelaEditavel {
  return {
    tipo: "sinal",
    valor: "60000.00",
    vencimento: null,
    evento: "na assinatura",
    forma_pagamento: "PIX",
    favorecido_id: "f1",
    confissao_divida: false,
    ...over,
  };
}

async function render(over: Record<string, unknown> = {}) {
  const rtl = await import("@testing-library/react");
  const onSubmit = vi.fn();
  rtl.render(
    <ParcelaFormDialog
      open
      onOpenChange={vi.fn()}
      parcela={null}
      favorecidos={FAVS}
      permutaAtivos={[]}
      permitePagamentoDetalhado
      onSubmit={onSubmit}
      saving={false}
      error={null}
      {...over}
    />,
  );
  const escolher = (testId: string, value: string) =>
    rtl.fireEvent.click(
      (rtl.screen.getByTestId(testId).parentElement as HTMLElement).querySelector(
        `button[data-value="${value}"]`,
      ) as HTMLElement,
    );
  return { ...rtl, onSubmit, escolher };
}

describe("ParcelaFormDialog — divisão entre favorecidos", () => {
  it("🔴 switching a single-payee parcela to a split sends favorecido_id: null + the shares in ONE request", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({ parcela: parcela() });
    fireEvent.click(screen.getByTestId("parc-dividir"));
    // The current payee seeds the first share.
    escolher("parc-divisao-favorecido-1", "f2");
    fireEvent.change(screen.getByTestId("parc-divisao-valor-0"), { target: { value: "30.000,00" } });
    fireEvent.change(screen.getByTestId("parc-divisao-valor-1"), { target: { value: "30.000,00" } });
    expect(screen.getByTestId("parc-divisao-conciliacao").textContent).toContain("o valor da parcela");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    const payload = onSubmit.mock.calls[0][0];
    expect(payload.favorecido_id).toBeNull();
    expect(payload.favorecidos_divisao).toEqual([
      { favorecido_id: "f1", valor: "30000.00" },
      { favorecido_id: "f2", valor: "30000.00" },
    ]);
  });

  it("by percentage: a share that does not close yet is saveable, and says so", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({ parcela: parcela() });
    fireEvent.click(screen.getByTestId("parc-dividir"));
    escolher("parc-divisao-modo", "percentual");
    escolher("parc-divisao-favorecido-1", "f2");
    fireEvent.change(screen.getByTestId("parc-divisao-valor-0"), { target: { value: "50" } });
    fireEvent.change(screen.getByTestId("parc-divisao-valor-1"), { target: { value: "40" } });
    expect(screen.getByTestId("parc-divisao-conciliacao").textContent).toContain("devem somar 100%");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0].favorecidos_divisao).toEqual([
      { favorecido_id: "f1", percentual: "50" },
      { favorecido_id: "f2", percentual: "40" },
    ]);
  });

  it("refuses what the server would: one share, a repeated favorecido", async () => {
    const { screen, fireEvent, escolher } = await render({ parcela: parcela() });
    fireEvent.click(screen.getByTestId("parc-dividir"));
    escolher("parc-divisao-favorecido-1", "f1");
    expect(screen.getByTestId("parc-divisao-erros").textContent).toContain("aparece duas vezes");
    expect((screen.getByTestId("negest-parcela-salvar") as HTMLButtonElement).disabled).toBe(true);
  });

  it("🔴 turning a stored split off sends favorecidos_divisao: [] with the single payee", async () => {
    const { screen, fireEvent, onSubmit } = await render({
      parcela: parcela({
        favorecido_id: null,
        favorecidos_divisao: [
          { id: "d1", favorecido_id: "f1", valor: "30000.00", percentual: null, ordem: 0 },
          { id: "d2", favorecido_id: "f2", valor: "30000.00", percentual: null, ordem: 1 },
        ],
      }),
    });
    expect((screen.getByTestId("parc-divisao-valor-0") as HTMLInputElement).value).toBe("30.000,00");
    fireEvent.click(screen.getByTestId("parc-dividir"));
    fireEvent.click(screen.getByText("Vendedor Dois"));
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    const payload = onSubmit.mock.calls[0][0];
    expect(payload.favorecidos_divisao).toEqual([]);
    expect(payload.favorecido_id).toBe("f2");
  });

  it("is not offered on a tipo that is not paid into an account, nor without the feature", async () => {
    const a = await render({ parcela: parcela({ tipo: "financiamento" }) });
    expect(a.screen.queryByTestId("parc-dividir")).toBeNull();
    a.cleanup();
    const b = await render({ parcela: parcela(), permitePagamentoDetalhado: false });
    expect(b.screen.queryByTestId("parc-dividir")).toBeNull();
  });
});

describe("ParcelaFormDialog — FGTS", () => {
  it("🔴 valor_fgts on the financing parcela must be below its value", async () => {
    const { screen, fireEvent, onSubmit } = await render({
      parcela: parcela({ tipo: "financiamento", valor: "400000.00", favorecido_id: null }),
    });
    fireEvent.change(screen.getByTestId("parc-valor-fgts"), { target: { value: "400.000,00" } });
    expect(screen.getByTestId("parc-valor-fgts-erro")).toBeTruthy();
    expect((screen.getByTestId("negest-parcela-salvar") as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(screen.getByTestId("parc-valor-fgts"), { target: { value: "100.000,00" } });
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0].valor_fgts).toBe("100000.00");
  });

  it("moving away from financiamento clears a stored valor_fgts in the same request", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({
      parcela: parcela({ tipo: "financiamento", valor_fgts: "100000.00", favorecido_id: null }),
    });
    escolher("parc-tipo", "direta");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0].valor_fgts).toBeNull();
  });

  it("the separate 'fgts' tipo is offered again", async () => {
    const { screen } = await render();
    const tipos = screen.getByTestId("parc-tipo").parentElement as HTMLElement;
    expect(tipos.querySelector('button[data-value="fgts"]')).toBeTruthy();
  });
});

describe("ParcelaFormDialog — forma de pagamento longa (owner, 2026-10-03)", () => {
  // 65 chars — the live shape a 50-char cap refused (synthetic wording).
  const FORMA_LONGA = "Transferência bancária com recursos do financiamento Banco Exemplo";

  it("🔴 a forma longer than 50 characters is typed in full and sent verbatim", async () => {
    const { screen, fireEvent, onSubmit } = await render({ parcela: parcela({ tipo: "financiamento", forma_pagamento: null }) });
    const userEvent = (await import("@testing-library/user-event")).default;
    const user = userEvent.setup();
    expect(FORMA_LONGA.length).toBeGreaterThan(60);

    await user.type(screen.getByTestId("parc-forma"), FORMA_LONGA);
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));

    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit.mock.calls[0][0].forma_pagamento).toBe(FORMA_LONGA);
  });

  it("🔴 a refused save is announced ON the dialog (role=alert) and scrolled into view", async () => {
    const scroll = vi.fn();
    Element.prototype.scrollIntoView = scroll;
    const rtl = await render({ parcela: parcela() });
    expect(rtl.screen.queryByRole("alert")).toBeNull();

    rtl.cleanup();
    await render({
      parcela: parcela(),
      error: "forma_pagamento: Deve ter no máximo 2000 caracteres",
    });

    const alerta = rtl.screen.getByRole("alert");
    expect(alerta.textContent).toContain("forma_pagamento: Deve ter no máximo 2000 caracteres");
    expect(scroll).toHaveBeenCalled();
  });
});

describe("ParcelaFormDialog — evento vocabulary", () => {
  it("picks the office phrasing and sends it verbatim", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({ parcela: parcela({ evento: null }) });
    escolher("parc-evento", "assinatura");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0].evento).toBe("no ato da assinatura do presente instrumento");
  });

  it("prazo: N days renders the extenso; blocks saving until N is valid", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({ parcela: parcela({ evento: null }) });
    escolher("parc-evento", "prazo");
    expect((screen.getByTestId("negest-parcela-salvar") as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(screen.getByTestId("parc-evento-dias"), { target: { value: "45" } });
    expect(screen.getByTestId("parc-evento-previa").textContent).toContain("45 (quarenta e cinco) dias corridos");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0].evento).toBe(
      "com prazo máximo de pagamento de 45 (quarenta e cinco) dias corridos, a contar da assinatura do presente instrumento",
    );
  });

  it("free text fallback and round-trip of a stored office phrasing", async () => {
    const a = await render({ parcela: parcela({ evento: "na entrega das chaves" }) });
    expect((a.screen.getByTestId("parc-evento-texto") as HTMLInputElement).value).toBe("na entrega das chaves");
    a.cleanup();
    const b = await render({ parcela: parcela({ evento: "por ocasião da assinatura do Contrato de Financiamento Imobiliário" }) });
    expect(b.screen.queryByTestId("parc-evento-texto")).toBeNull();
    expect(b.screen.getByTestId("parc-evento-previa").textContent).toContain("Contrato de Financiamento Imobiliário");
  });
});

describe("ParcelaFormDialog — prazo por mês (Migration 294)", () => {
  it("🔴 'Até o mês de…' sends the month as the 1st + vencimento_precisao: 'mes'", async () => {
    const { screen, fireEvent, onSubmit } = await render({
      parcela: parcela({ tipo: "direta", evento: null }),
      permiteVencimentoMes: true,
    });
    fireEvent.click(screen.getByTestId("parc-venc-ate-mes"));
    fireEvent.change(screen.getByTestId("parc-venc-mes"), { target: { value: "2027-05" } });
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    const payload = onSubmit.mock.calls[0][0];
    expect(payload.vencimento).toBe("2027-05-01");
    expect(payload.vencimento_precisao).toBe("mes");
  });

  it("reopens a stored month-precision parcela in month mode; an exact date stays 'dia'", async () => {
    const a = await render({
      parcela: parcela({ vencimento: "2027-05-01", vencimento_precisao: "mes", evento: null }),
      permiteVencimentoMes: true,
    });
    expect((a.screen.getByTestId("parc-venc-mes") as HTMLInputElement).value).toBe("2027-05");
    a.cleanup();
    const b = await render({ parcela: parcela({ vencimento: "2027-05-31", evento: null }), permiteVencimentoMes: true });
    b.fireEvent.click(b.screen.getByTestId("negest-parcela-salvar"));
    expect(b.onSubmit.mock.calls[0][0].vencimento_precisao).toBe("dia");
  });

  it("is not offered (and not sent) without the feature (aditivo schedule)", async () => {
    const { screen, fireEvent, onSubmit } = await render({ parcela: parcela() });
    expect(screen.queryByTestId("parc-venc-ate-mes")).toBeNull();
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect("vencimento_precisao" in onSubmit.mock.calls[0][0]).toBe(false);
  });
});

const MARCOS = [
  { chave: "data", rotulo: "Em uma data", aceita_prazo_dias: false },
  { chave: "assinatura_contrato_particular", rotulo: "Na assinatura do contrato particular", aceita_prazo_dias: true },
  { chave: "apresentacao_boleto_financiamento", rotulo: "Na apresentação do boleto do financiamento", aceita_prazo_dias: true },
  { chave: "assinatura_escritura", rotulo: "Na assinatura da escritura", aceita_prazo_dias: true },
];

describe("ParcelaFormDialog — marcos de vencimento", () => {
  it("🔴 an event marco sends the marco + dias and NO date", async () => {
    const { screen, fireEvent, onSubmit, escolher } = await render({
      parcela: parcela({ tipo: "intermediaria", vencimento: "2027-01-10", evento: null }),
      marcosPrazo: MARCOS,
      permiteVencimentoMes: true,
    });
    escolher("parc-marco", "assinatura_escritura");
    expect(screen.queryByTestId("parc-venc")).toBeNull();
    fireEvent.change(screen.getByTestId("parc-marco-dias"), { target: { value: "30" } });
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    const payload = onSubmit.mock.calls[0][0];
    expect(payload.vencimento_marco).toBe("assinatura_escritura");
    expect(payload.vencimento_prazo_dias).toBe(30);
    expect(payload.vencimento).toBeNull();
    expect(payload.vencimento_precisao).toBe("dia");
  });

  it("an event marco without dias is 'no próprio ato' (null dias)", async () => {
    const { fireEvent, screen, onSubmit, escolher } = await render({
      parcela: parcela({ evento: null }),
      marcosPrazo: MARCOS,
    });
    escolher("parc-marco", "apresentacao_boleto_financiamento");
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      vencimento_marco: "apresentacao_boleto_financiamento",
      vencimento_prazo_dias: null,
      vencimento: null,
    });
  });

  it("invalid dias block the save and say why", async () => {
    const { fireEvent, screen, escolher } = await render({ parcela: parcela({ evento: null }), marcosPrazo: MARCOS });
    escolher("parc-marco", "assinatura_contrato_particular");
    fireEvent.change(screen.getByTestId("parc-marco-dias"), { target: { value: "-3" } });
    expect(screen.getByTestId("parc-marco-dias-erro")).toBeTruthy();
    expect((screen.getByTestId("negest-parcela-salvar") as HTMLButtonElement).disabled).toBe(true);
  });

  it("a stored date reopens as 'Em uma data'; 'data' without a date cannot be saved", async () => {
    const a = await render({ parcela: parcela({ vencimento: "2027-03-01", evento: null }), marcosPrazo: MARCOS });
    expect((a.screen.getByTestId("parc-venc") as HTMLInputElement).value).toBe("2027-03-01");
    a.fireEvent.click(a.screen.getByTestId("negest-parcela-salvar"));
    expect(a.onSubmit.mock.calls[0][0]).toMatchObject({ vencimento: "2027-03-01", vencimento_marco: "data" });
    a.cleanup();
    const b = await render({ parcela: parcela({ evento: null }), marcosPrazo: MARCOS });
    b.escolher("parc-marco", "data");
    expect((b.screen.getByTestId("negest-parcela-salvar") as HTMLButtonElement).disabled).toBe(true);
  });

  it("a stored event marco reopens selected with its dias", async () => {
    const { screen } = await render({
      parcela: parcela({ evento: null, vencimento_marco: "assinatura_escritura", vencimento_prazo_dias: 15 }),
      marcosPrazo: MARCOS,
    });
    expect((screen.getByTestId("parc-marco-dias") as HTMLInputElement).value).toBe("15");
  });

  it("without the vocabulary (aditivo schedule) nothing about marcos is shown or sent", async () => {
    const { screen, fireEvent, onSubmit } = await render({ parcela: parcela() });
    expect(screen.queryByTestId("parc-marco")).toBeNull();
    fireEvent.click(screen.getByTestId("negest-parcela-salvar"));
    expect("vencimento_marco" in onSubmit.mock.calls[0][0]).toBe(false);
  });
});
