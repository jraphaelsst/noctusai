/**
 * "Nova proposta", Pagamento + Conferir: Sinal, Entrada and "FGTS?" are always on the screen (no "Mais detalhes" to open), the financing
 * value is calculated and read-only, "when is it paid" is asked only once an amount is typed, and "FGTS: Sim" without an amount survives
 * as `usa_fgts` and reads "Sim, valor a definir". Old compositions (no key) load unchanged.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { deComposicao, resumoCondicoes, toComposicao } from "@/processos/components/ComposicaoForm";
import { linhasDoPagamento } from "@/processos/valores";
import { adaptador, dados } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";
import { irAoPagamento, responder } from "@/processos/testing/gestos";

afterEach(() => { cleanup(); setProcessosApi(null); });

async function registrarDoResumo() {
  const registrar = await screen.findByRole("button", { name: "Registrar proposta" });
  await waitFor(() => expect(registrar).toBeEnabled());
  ator.click(registrar);
}

async function pagamento() {
  const { api, chamadas } = adaptador({ papel: "corretor" });
  setProcessosApi(api);
  montar("/processos/novo");
  await irAoPagamento();
  ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
  fireEvent.click(screen.getByLabelText(/^Financiado/));
  fireEvent.click(await screen.findByLabelText("Caixa"));
  fireEvent.click(await screen.findByLabelText(/^Sim, no aplicativo do banco/));
  return chamadas;
}

describe("Pagamento: os valores ficam à vista", () => {
  it("shows Sinal, Entrada and FGTS? without opening anything, and the financing line is calculated", async () => {
    await pagamento();
    expect(screen.queryByRole("button", { name: /Mais detalhes/ })).not.toBeNull();
    expect(screen.getByLabelText("Sinal")).toBeInTheDocument();
    expect(screen.getByLabelText("Entrada")).toBeInTheDocument();
    expect(screen.getByText("FGTS?")).toBeInTheDocument();
    const linha = screen.getByTestId("saldo");
    expect(linha).toHaveTextContent("Valor do financiamento");
    expect(linha).toHaveTextContent(/1\.000\.000,00/);
    ator.type(screen.getByLabelText("Sinal"), "5000000");
    ator.type(screen.getByLabelText("Entrada"), "15000000");
    expect(screen.getByTestId("saldo")).toHaveTextContent(/800\.000,00/);
    expect(screen.getByTestId("saldo").querySelector("input")).toBeNull();           // read-only: nothing to type in
  });

  it("asks 'when is it paid' only once a value is typed, and never invents the answer", async () => {
    await pagamento();
    expect(screen.queryByText("Quando o sinal é pago")).toBeNull();
    expect(screen.queryByLabelText("Quando a entrada é paga")).toBeNull();
    ator.type(screen.getByLabelText("Sinal"), "5000000");
    ator.type(screen.getByLabelText("Entrada"), "15000000");
    expect(screen.getByText("Quando o sinal é pago")).toBeInTheDocument();
    expect(screen.getByLabelText("Quando a entrada é paga")).toHaveValue("");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Escolha quando o sinal será pago.")).toBeInTheDocument();
    expect(screen.getByText("Escolha quando a entrada é paga.")).toBeInTheDocument();
  });

  it("FGTS 'Sim' reveals an optional value; 'Não' hides it again", async () => {
    await pagamento();
    expect(screen.queryByLabelText("Valor do FGTS")).toBeNull();
    responder("FGTS?", "Sim");
    ator.type(screen.getByLabelText("Valor do FGTS"), "5000000");
    expect(screen.getByTestId("saldo")).toHaveTextContent(/950\.000,00/);
    responder("FGTS?", "Não");
    expect(screen.queryByLabelText("Valor do FGTS")).toBeNull();
    expect(screen.getByTestId("saldo")).toHaveTextContent(/1\.000\.000,00/);
  });

  it("Conferir lists Sinal, Entrada, FGTS and the financing value as separate rows; FGTS 'Sim' with no value is sent as usa_fgts", async () => {
    const chamadas = await pagamento();
    ator.type(screen.getByLabelText("Sinal"), "5000000");
    fireEvent.click(screen.getByLabelText("Em até 48 horas"));
    ator.type(screen.getByLabelText("Entrada"), "15000000");
    ator.choose(screen.getByLabelText("Quando a entrada é paga"), "na_assinatura");
    responder("FGTS?", "Sim");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const conferir = await screen.findByTestId("conferir");
    const linha = (rotulo: string) => within(conferir).getByText(rotulo).closest("div")!;
    expect(linha("Sinal")).toHaveTextContent(/50\.000,00/);
    expect(linha("Entrada")).toHaveTextContent(/150\.000,00/);
    expect(linha("FGTS")).toHaveTextContent("Sim, valor a definir");
    expect(linha("Valor do financiamento")).toHaveTextContent(/800\.000,00/);
    await registrarDoResumo();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const comp = (chamadas[0]!.body as any).composicao;
    expect(comp).toMatchObject({ fgts_centavos: 0, usa_fgts: true, saldo: { valor_centavos: 80_000_000, via: "financiamento_bancario" } });
    expect(comp.entradas).toEqual([{ valor_centavos: 15_000_000, marco: "na_assinatura" }]);
  });

  it("permuta and CLT: the swap's value leaves the balance, both are sent and read back; unanswered sends nothing", async () => {
    const chamadas = await pagamento();
    expect(screen.queryByLabelText("Valor do imóvel dado em permuta")).toBeNull();
    responder("Tem permuta?", "Sim");
    ator.type(screen.getByLabelText("Valor do imóvel dado em permuta"), "30000000");
    expect(screen.getByTestId("saldo")).toHaveTextContent(/700\.000,00/);
    responder("O comprador é CLT?", "Não");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const conferir = await screen.findByTestId("conferir");
    expect(within(conferir).getByText("Imóvel em permuta").closest("div")).toHaveTextContent(/300\.000,00/);
    expect(within(conferir).getByText("Comprador é CLT").closest("div")).toHaveTextContent("Não");
    await registrarDoResumo();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    const comp = (chamadas[0]!.body as any).composicao;
    expect(comp).toMatchObject({ permuta_centavos: 30_000_000, comprador_clt: false, saldo: { valor_centavos: 70_000_000 } });
    expect(comp).not.toHaveProperty("tem_permuta");                                    // the amount says it
  });

  it("without FGTS the body has no usa_fgts and the row says Não", async () => {
    const chamadas = await pagamento();
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const conferir = await screen.findByTestId("conferir");
    expect(within(conferir).getByText("FGTS").closest("div")).toHaveTextContent("Não");
    expect(within(conferir).getByText("Sinal").closest("div")).toHaveTextContent("Sem sinal");
    await registrarDoResumo();
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]!.body as any).not.toHaveProperty("composicao.usa_fgts");
  });
});

describe("composição: o texto e o estado", () => {
  const antiga = dados("ficha_em_negociacao").proposta.rodadas[0].composicao;

  it("an old composition (no usa_fgts) round-trips unchanged; one with only the flag keeps it", () => {
    expect(toComposicao(deComposicao(antiga))).not.toHaveProperty("usa_fgts");
    const sim = { ...antiga, fgts_centavos: 0, usa_fgts: true };
    expect(deComposicao(sim).fgtsUsa).toBe(true);
    expect(toComposicao(deComposicao(sim))).toMatchObject({ fgts_centavos: 0, usa_fgts: true });
    const comValor = { ...antiga, fgts_centavos: 5_000_000, usa_fgts: true };
    expect(toComposicao(deComposicao(comValor))).not.toHaveProperty("usa_fgts");           // the amount says it
  });

  it("a swap without a value and the CLT answer survive the round trip; an old composition has neither", () => {
    const velha = toComposicao(deComposicao(antiga));
    for (const k of ["tem_permuta", "permuta_centavos", "comprador_clt"]) expect(velha).not.toHaveProperty(k);
    const nova = { ...antiga, saldo: { ...antiga.saldo, via: "financiamento_bancario" }, tem_permuta: true, comprador_clt: true };
    expect(toComposicao(deComposicao(nova))).toMatchObject({ tem_permuta: true, comprador_clt: true });
    expect(linhasDoPagamento(nova).find((l) => l.rotulo === "Imóvel em permuta")?.valor).toBe("Sim, valor a definir");
  });

  it("the rows read the same for a typed proposal and one the server returned", () => {
    const sim = { ...antiga, fgts_centavos: 0, usa_fgts: true };
    expect(linhasDoPagamento(sim).find((l) => l.rotulo === "FGTS")?.valor).toBe("Sim, valor a definir");
    expect(linhasDoPagamento({ ...antiga, fgts_centavos: 0 }).find((l) => l.rotulo === "FGTS")?.valor).toBe("Não");
    expect(linhasDoPagamento({ ...antiga, saldo: { ...antiga.saldo, via: "escritura" } }).map((l) => l.rotulo)).toContain("Saldo na escritura");
  });

  it("the 'same conditions' line of a counter-proposal carries the entry, the FGTS and the balance", () => {
    const s = deComposicao({ ...antiga, fgts_centavos: 0, usa_fgts: true });
    const texto = resumoCondicoes(s, { bancos: [], marcos_da_entrada: [], sinal_vencimentos: [] } as any);
    expect(texto).toContain("FGTS (valor a definir)");
    expect(texto).toMatch(/sinal|entrada|saldo na escritura|financiamento/);
  });
});
