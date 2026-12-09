import { expect, test } from "@playwright/test";
import { Venda, como, dia, registrar, PR } from "../support/venda";
import { carregada } from "../support/telas";
import { comoPessoa } from "../support/pessoas";
import { emSP, irPara, maisDias, voltarAoRelogioReal } from "../support/relogio";

// The two small icons of an accepted sale's "Detalhes" (next date, next step): the wording is this sale's own, the date stays when only the wording
// changes -- also when it is overdue --, the standard steps are untouched. The clock is stack-wide, so the journey is serial and puts it back.
// Properties CP0141 (desktop) / CP0151 (phone) are this file's own.

test.describe.configure({ mode: "serial" });
test.afterEach(() => voltarAoRelogioReal());

test("venda: os icones da proxima data e do proximo passo; trocar so o texto mantem a data, ate a vencida", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const pid = await registrar("dono", { codigo: info.project.name === "desktop" ? "CP0141" : "CP0151", forma: "a_vista", corretor: "corretor", comprador: `Icones Do Passo ${info.project.name}` });
  const v = new Venda(pid, "a_vista");
  await v.ok("proposta_aceita");
  const passosAntes = (await v.passos()).map((p: any) => p.comando).sort();
  const principal = async () => { const f = await v.ficha(); return f.trilhas[f.etapa_principal.trilha].proxima_acao; };
  // an accepted sale starts with no date and no wording of its own: the standard step stands alone until a person sets one
  expect(await principal(), "a venda recem aceita ainda nao tem data nem texto proprio").toBeNull();

  const { page, ctx } = await comoPessoa(browser, info, "dono");
  page.setDefaultTimeout(30_000);
  try {
    await page.goto(`/processos/${pid}`);
    await carregada(page);
    const agora = page.getByTestId("agora");
    await expect(agora.getByRole("button", { name: "Mudar a próxima data" })).toBeVisible();
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Passo padrão");

    // the first date, by the icon: the quick day "Em 3 dias"
    await agora.getByRole("button", { name: "Mudar a próxima data" }).click();
    await page.getByTestId("gaveta").getByRole("button", { name: "Em 3 dias" }).click();
    await page.getByTestId("gaveta").getByRole("button", { name: "Salvar" }).click();
    await expect.poll(async () => (await principal())?.prazo, { message: "a data foi salva" }).toBe(dia(3));
    const prazo0: string = (await principal()).prazo;
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Passo padrão");
    expect((await principal()).livre ?? false, "so a data mudou: o texto continua o padrao").toBe(false);

    // the wording: this sale only, the date stays
    await agora.getByRole("button", { name: "Escrever o próximo passo" }).click();
    await page.getByTestId("gaveta").getByRole("textbox").fill("Combinar a assinatura com o comprador");
    await page.getByTestId("gaveta").getByRole("button", { name: "Salvar" }).click();
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Combinar a assinatura com o comprador");
    let pa = await principal();
    expect(pa.livre, "o texto e desta venda").toBe(true);
    expect(pa.prazo, "a data continua a mesma").toBe(prazo0);
    expect((await v.passos()).map((p: any) => p.comando).sort(), "os passos padrao nao mudam").toEqual(passosAntes);

    // the date: a quick day, the wording stays
    await agora.getByRole("button", { name: "Mudar a próxima data" }).click();
    await page.getByTestId("gaveta").getByRole("button", { name: "Em 1 semana" }).click();
    await page.getByTestId("gaveta").getByRole("button", { name: "Salvar" }).click();
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Combinar a assinatura com o comprador");
    pa = await principal();
    expect(pa.prazo, "a data foi salva").toBe(dia(7));
    expect(pa.livre).toBe(true);
    const prazo1: string = pa.prazo;

    // the date goes overdue; only the wording changes: the (overdue) date is kept, never dropped
    irPara(emSP(maisDias(prazo1, 3), "12:00:00"));
    await page.reload();
    await carregada(page);
    await agora.getByRole("button", { name: "Escrever o próximo passo" }).click();
    await page.getByTestId("gaveta").getByRole("textbox").fill("Combinar a assinatura com o comprador, por telefone");
    await page.getByTestId("gaveta").getByRole("button", { name: "Salvar" }).click();
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Combinar a assinatura com o comprador, por telefone");
    pa = await principal();
    expect(pa.prazo, "a data vencida continua a mesma").toBe(prazo1);

    // back to the standard wording: the date stays too
    await agora.getByRole("button", { name: "Escrever o próximo passo" }).click();
    await page.getByTestId("gaveta").getByRole("button", { name: "Voltar ao passo padrão" }).click();
    await expect(agora.getByTestId("passo-da-venda")).toHaveText("Passo padrão");
    pa = await principal();
    expect(pa.livre ?? false).toBe(false);
    expect(pa.prazo).toBe(prazo1);
  } finally {
    await ctx.close();
  }

  // who may not: the corretor of the sale cannot use the icons' command
  const f = await v.ficha();
  const r = await como("corretor", "POST", `${PR}/${pid}/comandos/proxima_acao_definida`, { expected_version: f.versao, trilha: f.etapa_principal.trilha, prazo: prazo1Seguro(f), texto: "x" });
  expect(r.status).toBe(403);
});

const prazo1Seguro = (f: any): string => f.trilhas[f.etapa_principal.trilha].proxima_acao?.prazo ?? dia(7);
