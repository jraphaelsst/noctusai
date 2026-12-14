import { expect, test } from "@playwright/test";
import { Venda, eventosDoProcesso } from "../support/venda";
import { leadParaProposta } from "../support/leads";
import { abrirPropostaDoLead, confirmarValorSeAparecer, propostaRegistradaNoLead } from "../support/telas";
import { entrar, world } from "../support/world";

// Nova proposta, Pagamento step: Sinal, Entrada and "FGTS?" are on the screen without opening anything; the financing value is calculated;
// "when is it paid" shows only after a value; "FGTS: Sim" with no value survives saving and reads "Sim, valor a definir" on Conferir,
// on the stored history and on the sale page.
test("sinal + entrada + FGTS 'Sim' sem valor: Conferir mostra cada linha e a venda guarda o FGTS", async ({ page }, info) => {
  await entrar(page, "dono");
  const comprador = `Valores Campo ${info.project.name} ${Date.now() % 100000}`;

  const casoId = await leadParaProposta({ nome: comprador, credito: true });     // a proposal is born from a lead; financed: credit approved on it
  await abrirPropostaDoLead(page, casoId, true);
  await page.locator("#np-imovel-busca").fill("CP0004");
  await page.getByRole("button", { name: /CP0004/ }).click();
  await page.locator("#np-comprador").fill(comprador);
  await page.getByRole("button", { name: "Continuar" }).click();

  await page.locator("#np-pag-valor").fill("100000000");
  await page.getByText("Financiado", { exact: true }).click();
  await page.getByText("Caixa", { exact: true }).click();
  await page.getByText("Sim, no aplicativo do banco", { exact: true }).click();   // rev10: credit already approved

  // everything is in sight: no "Mais detalhes" needed, and the financing value is a read-only line
  await expect(page.locator("#np-pag-sinal")).toBeVisible();
  await expect(page.locator("#np-pag-ent-0")).toBeVisible();
  await expect(page.getByText("FGTS?", { exact: true })).toBeVisible();
  await expect(page.getByText("Quando a entrada é paga")).toHaveCount(0);
  await expect(page.getByTestId("saldo")).toContainText("1.000.000,00");

  await page.locator("#np-pag-sinal").fill("5000000");
  await page.getByText("Em até 48 horas", { exact: true }).click();
  await page.locator("#np-pag-ent-0").fill("15000000");
  await page.locator("#np-pag-ent-0-marco").selectOption("na_assinatura");
  await page.getByText("Sim", { exact: true }).click();
  await expect(page.getByTestId("saldo")).toContainText("800.000,00");      // 1.000.000 - sinal - entrada; the FGTS amount stays blank

  await page.getByRole("button", { name: "Continuar" }).click();
  const conferir = page.getByTestId("conferir");
  await expect(conferir).toContainText(comprador);
  for (const [rotulo, texto] of [["Sinal", "50.000,00"], ["Entrada", "150.000,00"], ["FGTS", "Sim, valor a definir"], ["Valor do financiamento", "800.000,00"]]) {
    await expect(conferir.locator("div", { has: page.locator("dt", { hasText: new RegExp(`^${rotulo}$`) }) }).last()).toContainText(texto);
  }

  await page.getByText(world.people["corretor"].nome, { exact: true }).click();
  await page.getByRole("button", { name: "Registrar proposta" }).click();
  await page.waitForTimeout(500);
  await confirmarValorSeAparecer(page);
  const pid = await propostaRegistradaNoLead(page, casoId);

  // what was stored: the flag and the amounts, in the event history (the balance is the calculated one)
  const registrada = (await eventosDoProcesso(pid)).find((e: any) => e.event_type === "proposta_registrada");
  expect(registrada, "evento proposta_registrada").toBeTruthy();
  const comp = JSON.parse(JSON.stringify(registrada.data)).composicao ?? JSON.parse(JSON.stringify(registrada.data));
  expect(comp.usa_fgts).toBe(true);
  expect(comp.fgts_centavos).toBe(0);
  expect(comp.sinal.valor_centavos).toBe(5_000_000);
  expect(comp.entradas[0].valor_centavos).toBe(15_000_000);
  expect(comp.saldo.valor_centavos).toBe(80_000_000);

  // the sale reads it back
  const ultima = (await new Venda(pid, "financiado").ficha()).proposta.ultima.composicao;
  expect(ultima.usa_fgts).toBe(true);

  // and the sale page shows the rows
  await page.goto(`/processos/${pid}`);
  const detalhes = page.locator("#det-h").locator("xpath=ancestor::*[self::section or self::div][1]");
  await expect(page.getByText("Sim, valor a definir")).toBeVisible();
  await expect(detalhes).toContainText("800.000,00");
});
