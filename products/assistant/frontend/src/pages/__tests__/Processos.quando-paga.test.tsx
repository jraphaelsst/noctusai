/**
 * "Quando a parcela é paga": the options follow the kind of sale (boleto and deed only in cash, the bank contract only financed),
 * "Em dias corridos" asks for the days AND where they count from, and the first option is the private contract (code unchanged).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { composicaoVazia, deComposicao, toComposicao, validarComposicao } from "@/processos/components/ComposicaoForm";
import { linhasDoPagamento } from "@/processos/valores";
import { adaptador, dados } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";
import { irAoPagamento } from "@/processos/testing/gestos";

afterEach(() => { cleanup(); setProcessosApi(null); });

async function pagamento(financiado: boolean) {
  const { api, chamadas } = adaptador({ papel: "corretor" });
  setProcessosApi(api);
  montar("/processos/novo");
  await irAoPagamento();
  ator.type(screen.getByLabelText("Valor total da proposta"), "100000000");
  if (financiado) {
    fireEvent.click(screen.getByLabelText(/^Financiado/));
    fireEvent.click(await screen.findByLabelText("Caixa"));
    fireEvent.click(await screen.findByLabelText(/^Sim, no aplicativo do banco/));
  } else {
    fireEvent.click(screen.getByLabelText(/^À vista/));
  }
  ator.type(screen.getByLabelText("Entrada"), "15000000");
  return chamadas;
}

const opcoes = (rotulo: string) => Array.from((screen.getByLabelText(rotulo) as HTMLSelectElement).options).map((o) => o.textContent);

describe("Quando a parcela é paga", () => {
  it("cash sale: contract, certidões, boleto, deed, days, date (no bank contract)", async () => {
    await pagamento(false);
    expect(opcoes("Quando a entrada é paga")).toEqual([
      "Escolha…", "Na assinatura do contrato particular", "Na entrega das certidões dos vendedores", "Na apresentação do boleto",
      "Na assinatura da escritura", "Em dias corridos", "Em uma data"]);
  });

  it("financed sale: no boleto and no deed; the bank contract is there", async () => {
    await pagamento(true);
    expect(opcoes("Quando a entrada é paga")).toEqual([
      "Escolha…", "Na assinatura do contrato particular", "Na entrega das certidões dos vendedores",
      "Na assinatura do contrato do financiamento", "Em dias corridos", "Em uma data"]);
  });

  it("'Em dias corridos' asks the days and where they count from, and sends them", async () => {
    const chamadas = await pagamento(false);
    ator.choose(screen.getByLabelText("Quando a entrada é paga"), "dias_corridos");
    expect(screen.getByLabelText("Em quantos dias corridos a entrada é paga")).toBeInTheDocument();
    expect(opcoes("Contando a partir de")).toEqual([
      "Escolha…", "Na assinatura do contrato particular", "Na entrega das certidões dos vendedores", "Na apresentação do boleto", "Na assinatura da escritura"]);
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findByText("Digite em quantos dias corridos esta parcela é paga.")).toBeInTheDocument();
    expect(screen.getByText("Escolha a partir de quando os dias contam.")).toBeInTheDocument();
    ator.type(screen.getByLabelText("Em quantos dias corridos a entrada é paga"), "30");
    ator.choose(screen.getByLabelText("Contando a partir de"), "na_apresentacao_do_boleto");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    const conferir = await screen.findByTestId("conferir");
    expect(conferir).toHaveTextContent("30 dias corridos após a apresentação do boleto");
    const registrar = await screen.findByRole("button", { name: "Registrar proposta" });
    await waitFor(() => expect(registrar).toBeEnabled());
    ator.click(registrar);
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect((chamadas[0]!.body as any).composicao.entradas).toEqual([{ valor_centavos: 15_000_000, marco: "dias_corridos", dias: 30, apos: "na_apresentacao_do_boleto" }]);
  });
});

describe("a composição em dias corridos", () => {
  const base = { ...composicaoVazia(), valor: 100_000_000, via: "escritura" as const };
  const e = (o: object) => ({ valor: 1_000, marco: "dias_corridos", data: "", dias: null as number | null, apos: "", ...o });

  it("validates dias >= 1 and the starting event", () => {
    expect(validarComposicao({ ...base, entradas: [e({})] }).entradasDias).toBeDefined();
    expect(validarComposicao({ ...base, entradas: [e({ dias: 0, apos: "na_assinatura" })] }).entradasDias).toBeDefined();
    expect(validarComposicao({ ...base, entradas: [e({ dias: 5 })] }).entradasApos).toBeDefined();
    expect(validarComposicao({ ...base, entradas: [e({ dias: 5, apos: "na_assinatura" })] }).entradasDias).toBeUndefined();
  });

  it("round-trips through the wire and reads in plain words", () => {
    const s = { ...base, entradas: [e({ dias: 45, apos: "na_assinatura" })] };
    const c = toComposicao(s);
    expect(c.entradas).toEqual([{ valor_centavos: 1_000, marco: "dias_corridos", dias: 45, apos: "na_assinatura" }]);
    expect(deComposicao(c).entradas[0]).toMatchObject({ dias: 45, apos: "na_assinatura" });
    const linhas = linhasDoPagamento(c, dados("catalogo") as any);
    expect(linhas.find((l) => l.rotulo === "Entrada")?.quando).toBe("45 dias corridos após a assinatura do contrato particular");
  });
});
