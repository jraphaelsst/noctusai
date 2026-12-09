import { expect, test, type Page } from "@playwright/test";
import { Venda, codigo, eventosDoProcesso, indice } from "../support/venda";
import { carregada, confirmarValorSeAparecer, contratoPelaTela, passoPelaTela, visiveis } from "../support/telas";
import { world } from "../support/world";
import { comoPessoa } from "../support/pessoas";

// The whole job the way a person does it, DESKTOP only: nothing here posts to the API. A step that cannot be completed by clicking is a product
// bug (the failure names the screen and the buttons it showed). The API is only read: which step is next, and that the click moved the case.

test.describe.configure({ mode: "serial" });

const FELIZ_FIM = ["processo_encerrado"];

/** Register the proposal through the wizard (journey 01's screens) and return the case. */
async function propostaPelaTela(page: Page, o: { codigo: string; comprador: string; corretor: string; financiado: boolean }): Promise<Venda> {
  await page.goto("/processos/novo");
  await expect(page.getByRole("heading", { name: "Nova proposta" })).toBeVisible();
  await page.locator("#np-imovel-busca").fill(o.codigo);
  await page.getByRole("button", { name: new RegExp(o.codigo) }).click();
  await page.locator("#np-comprador").fill(o.comprador);
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.locator("#np-pag-valor").fill("100000000");
  if (o.financiado) {
    await page.getByText("Financiado", { exact: true }).click();
    await page.getByText("Caixa", { exact: true }).click();
    await page.getByText("Sim, no aplicativo do banco", { exact: true }).click();   // rev10: credit already approved
    await expect(page.getByText("Escolha o banco.")).toHaveCount(0);
  } else {
    await page.getByText("À vista", { exact: true }).click();
  }
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page.getByTestId("conferir")).toContainText(o.comprador);
  await expect(page.getByTestId("conferir")).toContainText(o.financiado ? "Valor do financiamento" : "Saldo na escritura");
  await page.getByText(world.people[o.corretor].nome, { exact: true }).click();
  await page.getByRole("button", { name: "Registrar proposta" }).click();
  await page.waitForTimeout(500);
  await confirmarValorSeAparecer(page);
  await page.waitForURL(/\/processos\/[0-9a-f-]{36}/);
  const pid = page.url().match(/processos\/([0-9a-f-]{36})/)![1];
  return new Venda(pid, o.financiado ? "financiado" : "a_vista");
}

/** Walk the sale to closed by clicking, the next step each time. `aprovador` holds the approval step (no code is asked: the screen fails the journey if a prompt appears). */
async function ate_encerrar(donoPg: Page, aprovadorPg: Page, v: Venda, devolverUmaVez: boolean): Promise<string[]> {
  const feitos: string[] = [];
  let devolvido = !devolverUmaVez;
  const FELIZ = ["documentos_solicitados", "documentos_completos", "certidoes_emitidas", "documentos_aprovados_pelo_juridico", "minuta_enviada_para_aprovacao",
    "minuta_aprovada", "minuta_enviada_as_partes", "ccv_enviado_para_assinatura", "ccv_assinado", "sinal_pago", "simulacao_realizada", "analise_de_credito_iniciada",
    "credito_aprovado", "vistoria_agendada", "laudo_emitido", "analise_juridica_iniciada", "analise_juridica_concluida", "contrato_banco_enviado_ao_banco",
    "contrato_banco_em_analise_pelo_banco", "contrato_banco_aprovado", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "assinatura_banco_agendada",
    "contrato_banco_assinado", "minuta_da_escritura_recebida", "escritura_agendada", "escritura_assinada", "registro_protocolado", "registro_emolumentos_pagos",
    "registro_concluido", "vendedor_pago", "chaves_agendadas", "chaves_entregues", "nota_fiscal_solicitada", "nota_fiscal_emitida",
  "documentos_conferidos",
  "certidoes_do_contrato_emitidas",
  "certidoes_do_contrato_aprovadas",
  "partes_de_acordo",
  "certificado_de_assinatura_enviado",
  "escritura_devolvida_pelo_cartorio",
  "compradores_avisados_da_escritura",
  "registro_retirado_do_cartorio",
  "compradores_avisados_do_registro",
  "notas_fiscais_concluidas",
  "financiamento_concluido",
  "contrato_devolvido_ao_banco",
  "itbi_e_registro_com_o_banco",
  "registro_feito_pelo_banco"];
  for (let i = 0; i < 90; i++) {
    const itens = await v.passos("dono");
    const fim = itens.some((p) => p.comando === "notas_fiscais_concluidas" && !p.bloqueado) ? undefined : itens.find((p) => p.comando === "processo_encerrado" && !p.bloqueado);   // the invoices are said done before the sale closes
    if (fim) { await passoPelaTela(donoPg, v, "processo_encerrado", "dono"); feitos.push("processo_encerrado"); return feitos; }
    const proximo = itens.find((p) => p.trilha && FELIZ.includes(p.comando) && (!p.bloqueado || p.bloqueado.startsWith("Envie primeiro")));
    if (!proximo) throw new Error(`sem proximo passo; a ficha oferece: ${itens.map((p) => `${p.comando}${p.bloqueado ? "(bloqueado)" : ""}`).join(",")}`);
    if (proximo.bloqueado) { await contratoPelaTela(donoPg, v, devolvido ? "contrato-final.pdf" : "contrato-v1.pdf", "dono"); feitos.push("contrato_enviado"); continue; }
    if (proximo.comando === "minuta_aprovada") {
      if (!devolvido) {
        devolvido = true;
        await passoPelaTela(aprovadorPg, v, "minuta_devolvida", "aprovador");
        feitos.push("minuta_devolvida");
        await contratoPelaTela(donoPg, v, "contrato-v2.pdf", "dono");
        await passoPelaTela(donoPg, v, "minuta_enviada_para_aprovacao", "dono");
        continue;
      }
      await passoPelaTela(aprovadorPg, v, "minuta_aprovada", "aprovador");
      feitos.push("minuta_aprovada");
      continue;
    }
    await passoPelaTela(donoPg, v, proximo.comando, "dono", { trilha: proximo.trilha });
    feitos.push(proximo.comando);
  }
  throw new Error(`a venda nao chegou a encerrado pela tela: ${feitos.slice(-6).join(",")}`);
}

async function vendaCompleta(browser: any, info: any, n: number, financiado: boolean) {
  const { page: dono, ctx: donoCtx } = await comoPessoa(browser, info, "dono");
  dono.setDefaultTimeout(30_000);   // a missing control fails in 30 s with its name, never after the 15 minutes of the whole test
  const aprov = await comoPessoa(browser, info, "aprovador");
  try {
    const v = await propostaPelaTela(dono, { codigo: codigo(info, n), comprador: `Tela ${financiado ? "Financiada" : "A Vista"} Campo`, corretor: "corretor", financiado });
    expect((await indice(v.pid)).terminal).toBe(false);
    await passoPelaTela(dono, v, "proposta_aceita", "dono");
    expect((await v.ficha()).fase).toBe("em_andamento");
    const feitos = await ate_encerrar(dono, aprov.page, v, true);
    console.log(financiado ? "financiada pela tela:" : "a vista pela tela:", feitos.length, "passos");
    // what the screen says, and what the database and the history recorded
    await dono.goto(`/processos/${v.pid}`);
    await expect(dono.getByText("Venda concluída", { exact: false }).first()).toBeVisible({ timeout: 20_000 });
    const tipos = (await eventosDoProcesso(v.pid)).map((e: any) => e.event_type);
    for (const t of ["proposta_registrada", "proposta_aceita", "minuta_devolvida", "minuta_aprovada", "ccv_assinado", "certificado_de_assinatura_enviado", "chaves_entregues", "nota_fiscal_emitida", "notas_fiscais_concluidas", "processo_encerrado"]) {
      expect(tipos, `evento ${t}`).toContain(t);
    }
    expect(tipos).toContain(financiado ? "contrato_banco_assinado" : "escritura_assinada");
    // rev10: a financed sale registers and picks up; a cash sale gets the deed back and warns the buyers (the notary arranges the registry)
    for (const t of financiado ? ["registro_concluido", "registro_retirado_do_cartorio", "compradores_avisados_do_registro"] : ["escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura"]) expect(tipos, `evento ${t}`).toContain(t);
    expect((await indice(v.pid)).terminal).toBe(true);
    return v;
  } finally {
    await donoCtx.close();
    await aprov.ctx.close();
  }
}

test("venda a vista inteira pela tela: proposta, aceite, contrato (devolvido, corrigido, aprovado sem codigo) ate encerrar", async ({ browser }, info) => {
  test.setTimeout(900_000);
  await vendaCompleta(browser, info, 11, false);
});

test("venda financiada inteira pela tela, do aceite ao encerramento", async ({ browser }, info) => {
  test.setTimeout(900_000);
  await vendaCompleta(browser, info, 12, true);
});

test("cancelar e reabrir pela tela: a venda sai da lista, o imovel fica livre, o dono reabre", async ({ browser }, info) => {
  test.setTimeout(400_000);
  const { page: dono, ctx } = await comoPessoa(browser, info, "dono");
  dono.setDefaultTimeout(30_000);
  try {
    const v = await propostaPelaTela(dono, { codigo: codigo(info, 13), comprador: `Tela Cancela ${info.project.name}`, corretor: "corretor2", financiado: false });
    await passoPelaTela(dono, v, "proposta_aceita", "dono");
    const NOME = `Tela Cancela ${info.project.name}`;
    // a person finds a case by searching its name on a tab (the lists are paged, a name on screen cannot be faked by page 1)
    const achado = async (aba: string) => {
      await dono.goto("/processos");
      await carregada(dono);
      const tab = dono.getByTestId(`section-tab-${aba}`);
      await tab.scrollIntoViewIfNeeded();
      await tab.click();                       // the tab, as a person taps it (the phone shows a different row of tabs than the address)
      await expect(tab).toHaveAttribute("aria-selected", "true");
      await dono.getByLabel("Procurar imóvel ou comprador").fill(NOME);
      await dono.waitForTimeout(1500);
      return (await dono.getByText(NOME).count()) > 0;
    };
    expect(await achado("vendas"), "aceita: a venda esta nas vendas em andamento").toBe(true);
    await passoPelaTela(dono, v, "processo_cancelado", "dono");
    expect((await indice(v.pid)).terminal).toBe(true);
    expect(await achado("vendas"), "cancelada: some das vendas em andamento").toBe(false);
    expect(await achado("encerrados"), "cancelada: aparece nos encerrados").toBe(true);
    await passoPelaTela(dono, v, "processo_reaberto", "dono");
    expect((await indice(v.pid)).terminal).toBe(false);
    expect(await achado("vendas"), "reaberta: volta as vendas em andamento").toBe(true);
    expect(await achado("encerrados"), "reaberta: sai dos encerrados").toBe(false);
  } finally {
    await ctx.close();
  }
  void visiveis; void FELIZ_FIM;
});
