/** Gestures of the rev8 screens, shared by the Processos tests: a step wherever it lives (header, tab, "Mais ações") and the Nova proposta steps. */
import { expect } from "vitest";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";

import { dados } from "./goldens";
import { ator } from "./montar";

/** The three answers of a negotiation read shorter on the case's own buttons than the server's label (a menu row keeps the long one). */
const NA_TELA: Record<string, string> = {
  "Aceitar a proposta": "Aceitar proposta", "Recusar a proposta": "Recusar",
  "Fazer contraproposta do vendedor": "Fazer contraproposta", "Registrar contraproposta do comprador": "Fazer contraproposta",
};
export const naTela = (rotulo: string): string => NA_TELA[rotulo] ?? rotulo;

/** Opens the "Mais detalhes" fold of the payment step if it is still closed. */
export function abrirDetalhes() {
  const b = screen.queryByRole("button", { name: /Mais detalhes/ });
  if (b) fireEvent.click(b);
}

/** The buttons of a step: by the server's label first; the shorter on-screen label only when no button has the long one. */
export const botoesDe = (rotulo: string, extra: { hidden?: boolean } = {}) => {
  const exatos = screen.queryAllByRole("button", { name: rotulo, ...extra });
  return exatos.length || naTela(rotulo) === rotulo ? exatos : screen.queryAllByRole("button", { name: naTela(rotulo), ...extra });
};

/** Presses the step named `rotulo` wherever it is drawn (the quiet menu is opened first when the step lives there) and returns its form. */
export async function abrirPasso(rotulo: string): Promise<HTMLElement> {
  await waitFor(() => expect(botoesDe(rotulo, { hidden: true }).length).toBeGreaterThan(0));
  const botoes = botoesDe(rotulo, { hidden: true });
  const visivel = botoes.find((b) => !b.closest("[hidden]"));
  if (!visivel) {
    // The step is in the quiet menu, or in the "Em nome de quem?" group behind the one "Fazer contraproposta" button: open the right one.
    const noMenu = botoes.some((b) => b.closest("#mais-acoes"));
    fireEvent.click(screen.getByRole("button", { name: noMenu ? "Mais ações" : "Fazer contraproposta" }));
  }
  fireEvent.click(visivel ?? botoesDe(rotulo)[0]!);
  return screen.findByRole("form", { name: rotulo });
}

/** Answers a Sim/Não question of the payment step by its own legend (there are several on the same screen). */
export const responder = (pergunta: string, resposta: "Sim" | "Não") =>
  fireEvent.click(within(screen.getByRole("group", { name: pergunta })).getByLabelText(resposta));

/** Nova proposta up to the payment step: the property, then the buyer. */
export async function irAoPagamento(comprador = "Helena Vasconcelos Teste") {
  await screen.findByTestId("progresso");
  ator.click(await screen.findByRole("button", { name: new RegExp(dados("imoveis")[0].codigo) }, { timeout: 3000 }));
  ator.type(await screen.findByLabelText("Nome do comprador", {}, { timeout: 3000 }), comprador);
  ator.click(screen.getByRole("button", { name: "Continuar" }));
  await screen.findByLabelText("Valor total da proposta");
}

/** The payment step: total, financing at the bank (Caixa, done with the agency) and optionally a down payment. */
export async function pagarFinanciado(digitos: string, comSinal = true) {
  ator.type(screen.getByLabelText("Valor total da proposta"), digitos);
  fireEvent.click(screen.getByLabelText(/^Financiado/));
  fireEvent.click(await screen.findByLabelText("Caixa"));
  fireEvent.click(await screen.findByLabelText(/^Sim, no aplicativo do banco/));
  if (comSinal) {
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
