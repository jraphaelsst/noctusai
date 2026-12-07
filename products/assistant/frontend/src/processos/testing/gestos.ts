/** Gestures of the rev8 screens, shared by the Processos tests: a step wherever it lives (header, tab, "Mais ações") and the Nova proposta steps. */
import { expect } from "vitest";
import { fireEvent, screen, waitFor } from "@testing-library/react";

import { dados } from "./goldens";
import { ator } from "./montar";

/** Presses the step named `rotulo` wherever it is drawn (the quiet menu is opened first when the step lives there) and returns its form. */
export async function abrirPasso(rotulo: string): Promise<HTMLElement> {
  await screen.findAllByRole("button", { name: rotulo, hidden: true });
  const botoes = screen.getAllByRole("button", { name: rotulo, hidden: true });
  const visivel = botoes.find((b) => !b.closest("[hidden]"));
  if (!visivel) {
    // The step is in the quiet menu, or in the "Em nome de quem?" group behind the one "Fazer contraproposta" button: open the right one.
    const noMenu = botoes.some((b) => b.closest("#mais-acoes"));
    fireEvent.click(screen.getByRole("button", { name: noMenu ? "Mais ações" : "Fazer contraproposta" }));
  }
  fireEvent.click(visivel ?? screen.getAllByRole("button", { name: rotulo })[0]!);
  return screen.findByRole("form", { name: rotulo });
}

/** Nova proposta up to the payment step: the property, then the buyer. */
export async function irAoPagamento(comprador = "Helena Vasconcelos Teste") {
  await screen.findByTestId("progresso");
  ator.type(screen.getByLabelText("Imóvel"), "ap");
  ator.click(await screen.findByRole("button", { name: new RegExp(dados("imoveis")[0].codigo) }, { timeout: 3000 }));
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  ator.type(await screen.findByLabelText("Nome do comprador"), comprador);
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  await screen.findByLabelText("Valor total da proposta");
}

/** The payment step: total, financing at the bank (Caixa, done with the agency) and optionally a down payment. */
export async function pagarFinanciado(digitos: string, comSinal = true) {
  ator.type(screen.getByLabelText("Valor total da proposta"), digitos);
  fireEvent.click(screen.getByLabelText(/^Financiado/));
  fireEvent.click(await screen.findByLabelText("Caixa"));
  fireEvent.click(screen.getByLabelText("Vai fazer com a imobiliária"));
  if (comSinal) {
    fireEvent.click(screen.getByRole("button", { name: /Adicionar sinal/ }));
    ator.type(await screen.findByLabelText("Sinal"), "5000000");
    fireEvent.click(screen.getByLabelText("Em até 48 horas"));
  }
}

/** Continue from the payment step to the summary and press the last button. */
export async function conferirERegistrar() {
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  const registrar = await screen.findByRole("button", { name: "Registrar proposta" });
  await waitFor(() => expect(registrar).toBeEnabled());
  ator.click(registrar);
}

/** Opens a tab of the module or of a case by its name (the tabs are Radix tabs: they act on the mouse-down, like a real click). */
export function abrirAba(nome: string | RegExp) {
  const aba = screen.getByRole("tab", { name: nome });
  fireEvent.mouseDown(aba, { button: 0, ctrlKey: false });
  fireEvent.click(aba);
}
