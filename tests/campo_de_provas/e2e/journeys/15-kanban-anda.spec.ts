import { expect, test, type Page } from "@playwright/test";
import { Listas, conferirNasDuas, irParaAba, naLista, noQuadro, vista, type Modulo, type Vista } from "../support/kanban";
import { caso, casoDoLead, comando, configurar, darPapeis, hojeSP, inserirLead } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { confirmarValorSeAparecer, contratoPelaTela, carregada, passoPelaTela, propostaPelaTela } from "../support/telas";
import { Venda } from "../support/venda";
import { entrar, world } from "../support/world";

// THE CARD WALKS. After EVERY click of a sale or a lead -- and without loading the page again -- the person goes back inside the app and the
// card must be (a) in the column and under the stage heading the SERVER says, (b) exactly once on the board and in the list, (c) with every
// column count equal to the cards drawn, (d) out of the lists it no longer belongs to. The lists' own read is HELD while we look, so only what
// the app wrote into its cache from the command's answer can have moved the card ("at once"); the read is then let go and the screen must stay
// where the server's own order puts it. Both ways of reading (Lista and Kanban) are checked every time, whether the empty columns are drawn or not.
// Everything is done by clicking; the API is only read (which step is next, where the server says the case is).

test.describe.configure({ mode: "serial" });

const ENCERRADOS = new Set(["concluida", "recusada", "desistida", "preterida", "cancelada"]);
const abaDe = (f: any): string => (ENCERRADOS.has(f.status.codigo) ? "encerrados" : f.fase === "proposta" ? "propostas" : "vendas");
const lerSegurado = 2500;   // how long a held screen may take to show what the cache already knows (a write is immediate; this is only render time)

interface Tela { page: Page; listas: Listas; vista: Vista; aba: string; passou: string[]; registro: string[]; reloads: number }
const nova = (page: Page): Tela => ({ page, listas: new Listas(page), vista: "Lista", aba: "propostas", passou: [], registro: [], reloads: 0 });

/** The lists of the module in the cache: the page is loaded ONCE (a reload empties it), every tab visited, then the wanted tab. */
async function aquecer(t: Tela, aba: string): Promise<void> {
  t.listas.soltar();
  await t.page.goto(`/processos/${aba}`);
  for (const a of ["propostas", "vendas", "encerrados", aba]) {
    await irParaAba(t.page, a);
    await expect(t.page.getByTestId("lista-processos").or(t.page.getByTestId("quadro-processos")).or(t.page.getByText("Nenhum processo encontrado."))).toBeVisible({ timeout: 30_000 });
  }
  t.aba = aba;
  t.reloads += 1;
}

async function abrir(t: Tela, pid: string): Promise<void> {
  t.vista = t.vista === "Lista" ? "Kanban" : "Lista";   // the way in alternates: a row of the list, a card of the board
  await vista(t.page, t.vista);
  const alvo = t.vista === "Lista" ? t.page.locator(`[data-testid="lista-processos"] a[href="/processos/${pid}"]`) : t.page.locator(`[data-kanban-card-id="${pid}"]`);
  await alvo.first().click();
  await t.page.waitForURL(new RegExp(`/processos/${pid}`));
}

async function aposVoltar(t: Tela, modulo: Modulo, id: string, onde: { aba: string; coluna: string; rotulo: string }, nome: string, aceitaDepois = false): Promise<void> {
  const { page } = t;
  await page.getByRole("link", { name: /Voltar para a lista/ }).click();
  await expect(page.getByTestId(`lista-${modulo}`).or(page.getByTestId(`quadro-${modulo}`)).or(page.getByTestId("lista-vazia")).or(page.getByText("Nenhum processo encontrado."))).toBeVisible({ timeout: 15_000 });
  if (t.aba !== onde.aba) {
    // the list we are back on is the one the person left: the card has to be gone from it already
    const ficou = await conferirNasDuas(page, modulo, id, null, lerSegurado);
    expect(ficou, `${nome}: o cartao deixa a aba ${t.aba} ao mesmo tempo`).toBeNull();
    await irParaAba(page, onde.aba);
    await expect(page.getByTestId(`lista-${modulo}`).or(page.getByTestId(`quadro-${modulo}`)).or(page.getByTestId("lista-vazia")).or(page.getByText("Nenhum processo encontrado."))).toBeVisible({ timeout: 15_000 });
    t.aba = onde.aba;
  }
  const erro = await conferirNasDuas(page, modulo, id, { coluna: onde.coluna, rotulo: onde.rotulo }, lerSegurado);
  const leituras = t.listas.seguradas;
  let quando = "agora";
  if (erro) {
    expect(aceitaDepois, `${nome}: o cartao nao andou com a resposta do comando (${erro}); leituras seguradas: ${leituras}`).toBe(true);
    quando = "depois";
  }
  t.listas.soltar();
  const final = await conferirNasDuas(page, modulo, id, { coluna: onde.coluna, rotulo: onde.rotulo }, 15_000);
  expect(final, `${nome}: depois que o servidor responde a lista, o cartao tem de estar onde ele diz`).toBeNull();
  const linha = `KANBAN-ANDA ${modulo} ${nome} -> ${onde.coluna} (${onde.aba}): ${quando}; vistas ${t.vista}; leituras seguradas ${leituras}`;
  t.registro.push(linha);
  console.log(linha);
}

/** One step of a sale by clicking: open the card from the list or the board, press the step, go back, look. */
async function andar(t: Tela, v: Venda, cmd: string, o: { trilha?: string; depois?: boolean } = {}): Promise<void> {
  await abrir(t, v.pid);
  t.listas.segurar();
  await passoPelaTela(t.page, v, cmd, "dono", { trilha: o.trilha, dentro: true });
  const f = await v.ficha();
  if (t.passou.at(-1) !== f.status.codigo) t.passou.push(f.status.codigo);
  await aposVoltar(t, "processos", v.pid, { aba: abaDe(f), coluna: f.status.codigo, rotulo: f.status.rotulo }, cmd, o.depois);
}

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

async function ateConcluir(t: Tela, aprov: Page, v: Venda, devolver: boolean): Promise<void> {
  let devolvido = !devolver;
  for (let i = 0; i < 90; i++) {
    const itens = await v.passos("dono");
    if (!itens.some((p) => p.comando === "notas_fiscais_concluidas" && !p.bloqueado) && itens.find((p) => p.comando === "processo_encerrado" && !p.bloqueado)) { await andar(t, v, "processo_encerrado"); return; }
    const proximo = itens.find((p) => p.trilha && FELIZ.includes(p.comando) && (!p.bloqueado || p.bloqueado.startsWith("Envie primeiro")));
    if (!proximo) throw new Error(`sem proximo passo; a ficha oferece: ${itens.map((p) => `${p.comando}${p.bloqueado ? "(bloqueado)" : ""}`).join(",")}`);
    if (proximo.bloqueado) {   // the contract is a FILE: the screen of the upload loads the page (the cache is rebuilt after it)
      await abrir(t, v.pid);
      await contratoPelaTela(t.page, v, devolvido ? "contrato-final.pdf" : "contrato-v1.pdf", "dono");
      await aquecer(t, abaDe(await v.ficha()));
      continue;
    }
    if (proximo.comando === "minuta_aprovada") {
      if (!devolvido) {
        devolvido = true;
        await passoPelaTela(aprov, v, "minuta_devolvida", "aprovador");
        await abrir(t, v.pid);
        await contratoPelaTela(t.page, v, "contrato-v2.pdf", "dono");
        await aquecer(t, abaDe(await v.ficha()));
        await andar(t, v, "minuta_enviada_para_aprovacao");
        continue;
      }
      await passoPelaTela(aprov, v, "minuta_aprovada", "aprovador");   // another person's click: this person's cache is not the one that moves
      continue;
    }
    await andar(t, v, proximo.comando, { trilha: proximo.trilha });
  }
  throw new Error("a venda nao chegou a concluida");
}

/** This file's own properties (seeded for it, no other journey touches them): CP0101-0106 on the desktop, CP0111-0116 on the phone. */
const meu = (info: { project: { name: string } }, k: number) => `CP${String((info.project.name === "desktop" ? 101 : 111) + k).padStart(4, "0")}`;

const NA_ORDEM = (passou: string[], esperado: string[]) => expect(passou, `etapas percorridas: ${passou.join(" > ")}`).toEqual(esperado);

async function vendaInteira(browser: any, info: any, codigoImovel: string, financiado: boolean): Promise<void> {
  const ctx = await browser.newContext({ baseURL: info.project.use.baseURL, viewport: info.project.use.viewport, userAgent: info.project.use.userAgent, deviceScaleFactor: info.project.use.deviceScaleFactor, isMobile: info.project.use.isMobile, hasTouch: info.project.use.hasTouch, locale: "pt-BR" });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30_000);
  await entrar(page, "dono");
  const aprov = await comoPessoa(browser, info, "aprovador");
  const t = nova(page);
  try {
    const v = await propostaPelaTela(page, { codigo: codigoImovel, comprador: `Anda ${financiado ? "Financiada" : "A Vista"} ${info.project.name}`, corretor: "corretor", financiado });
    t.passou.push((await v.ficha()).status.codigo);
    await aquecer(t, "propostas");
    await andar(t, v, "proposta_aceita");
    await ateConcluir(t, aprov.page, v, financiado);
    NA_ORDEM(t.passou, ["nova", "documentos", "contrato", "sinal", "contrato", financiado ? "financiamento" : "escritura", ...(financiado ? ["registro"] : []), "encerramento", "concluida"]);
    console.log(`KANBAN-ANDA resumo ${financiado ? "financiada" : "a vista"} ${info.project.name}: ${t.passou.join(" > ")}; passos ${t.registro.length}, pagina carregada ${t.reloads}x; ${t.registro.filter((r) => r.includes(": agora")).length} deles ja no mesmo instante`);
  } finally {
    await ctx.close();
    await aprov.ctx.close();
  }
}

test("venda a vista: depois de cada clique o cartao esta na coluna e sob o titulo que o servidor diz, nas duas formas de ver, sem recarregar", async ({ browser }, info) => {
  test.setTimeout(1_200_000);
  await vendaInteira(browser, info, meu(info, 0), false);
});

test("venda financiada (contrato devolvido e reenviado): o cartao anda a cada clique ate concluida", async ({ browser }, info) => {
  test.setTimeout(1_200_000);
  await vendaInteira(browser, info, meu(info, 1), true);
});

test("propostas: recusada, preterida pela aceita de outra, cancelada e reaberta: o cartao sai e entra nas listas certas", async ({ browser }, info) => {
  test.setTimeout(900_000);
  const ctx = await browser.newContext({ baseURL: info.project.use.baseURL, viewport: info.project.use.viewport, userAgent: info.project.use.userAgent, deviceScaleFactor: info.project.use.deviceScaleFactor, isMobile: info.project.use.isMobile, hasTouch: info.project.use.hasTouch, locale: "pt-BR" });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30_000);
  await entrar(page, "dono");
  const t = nova(page);
  try {
    // refused: leaves the open lists, enters the ended ones as "Recusada"
    const imovelA = meu(info, 2);
    const recusada = await propostaPelaTela(page, { codigo: imovelA, comprador: `Recusada Anda ${info.project.name}`, corretor: "corretor2", financiado: false });
    await aquecer(t, "propostas");
    await andar(t, recusada, "proposta_recusada");
    expect((await recusada.ficha()).status.codigo).toBe("recusada");

    // cancelled and reopened (the property is free again after the refusal)
    const cancelada = await propostaPelaTela(page, { codigo: imovelA, comprador: `Cancela Anda ${info.project.name}`, corretor: "corretor2", financiado: false });
    await aquecer(t, "propostas");
    await andar(t, cancelada, "proposta_aceita");
    await andar(t, cancelada, "processo_cancelado");
    expect((await cancelada.ficha()).status.codigo).toBe("cancelada");
    await andar(t, cancelada, "processo_reaberto");
    expect(ENCERRADOS.has((await cancelada.ficha()).status.codigo)).toBe(false);

    // two proposals on one property: accepting one retires the other ("preterida"). The answer is about ONE sale; the other card moves when the list is read again
    const imovelB = meu(info, 3);
    const preterida = await propostaPelaTela(page, { codigo: imovelB, comprador: `Preterida Anda ${info.project.name}`, corretor: "corretor", financiado: false });
    const vencedora = await propostaPelaTela(page, { codigo: imovelB, comprador: `Vencedora Anda ${info.project.name}`, corretor: "corretor", financiado: false });
    await aquecer(t, "propostas");
    await andar(t, vencedora, "proposta_aceita");
    await expect.poll(async () => (await preterida.ficha()).status.codigo, { timeout: 20_000 }).toBe("preterida");
    await irParaAba(page, "propostas");
    await expect.poll(async () => (await naLista(page, "processos", preterida.pid)).vezes + (await noQuadro(page, preterida.pid)).vezes, { message: "a preterida sai das propostas quando o servidor responde a lista", timeout: 20_000 }).toBe(0);
    const erro = await conferirNasDuas(page, "processos", preterida.pid, null, 20_000);
    expect(erro, "a preterida some das propostas").toBeNull();
    await irParaAba(page, "encerrados");
    const naEncerrada = await conferirNasDuas(page, "processos", preterida.pid, { coluna: "preterida", rotulo: "Preterida" }, 20_000);
    expect(naEncerrada, "a preterida aparece em Encerrados").toBeNull();
    console.log(`KANBAN-ANDA preterida: a outra proposta sai quando o servidor responde a lista (nao no instante do clique: a resposta e sobre uma venda so)`);
  } finally {
    await ctx.close();
  }
});

// ---- LEADS ---------------------------------------------------------------------------------------------------------------------------------

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }, { chave: "nao_atende", rotulo: "Nao atende mais" }],
});

const ROTULO_LEAD: Record<string, string> = { novo: "Novo", com_corretor: "Com o corretor", visita_marcada: "Visita marcada", visitou: "Já visitou", proposta: "Proposta", encerrado: "Encerrado" };

async function abrirLead(t: Tela, id: string): Promise<void> {
  t.vista = t.vista === "Lista" ? "Kanban" : "Lista";
  await vista(t.page, t.vista);
  const alvo = t.vista === "Lista" ? t.page.locator(`[data-testid="lista-leads"] a[href="/leads/${id}"]`) : t.page.locator(`[data-kanban-card-id="${id}"]`);
  await alvo.first().click();
  await t.page.waitForURL(new RegExp(`/leads/${id}`));
}

async function aquecerLeads(t: Tela, aba: string): Promise<void> {
  t.listas.soltar();
  await t.page.goto(`/leads/${aba}`);
  for (const a of ["encerrados", "todos", aba]) {
    await irParaAba(t.page, a);
    await expect(t.page.getByTestId("lista-leads").or(t.page.getByTestId("quadro-leads")).or(t.page.getByTestId("lista-vazia"))).toBeVisible({ timeout: 30_000 });
  }
  t.aba = aba;
}

async function passoLead(t: Tela, id: string, nome: string, fazer: () => Promise<void>, situacao: string): Promise<void> {
  await abrirLead(t, id);
  t.listas.segurar();
  await fazer();
  await expect.poll(async () => (await caso(id)).situacao, { message: `${nome}: o servidor andou`, timeout: 30_000 }).toBe(situacao);
  t.passou.push(situacao);
  const aba = situacao === "encerrado" ? "encerrados" : "todos";
  await aposVoltar(t, "leads", id, { aba, coluna: situacao, rotulo: ROTULO_LEAD[situacao] ?? situacao }, nome);
}

test("lead: do novo a proposta, depois encerrado e reaberto: o cartao anda a cada clique, nas duas formas de ver", async ({ browser }, info) => {
  test.setTimeout(900_000);
  const org = world.orgs.a;
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  await darPapeis("gerencia", ["gerencia"]);
  const lead = await inserirLead({ nome: `Lead Anda ${info.project.name}`, codigo: meu(info, 4) });
  const casoId = (await casoDoLead(org, lead.id))!;
  expect(casoId, "o intake abriu o caso").toBeTruthy();
  const lead2 = await inserirLead({ nome: `Lead Encerra Anda ${info.project.name}`, codigo: meu(info, 5) });
  const caso2 = (await casoDoLead(org, lead2.id))!;
  expect(caso2, "o intake abriu o segundo caso").toBeTruthy();
  expect((await comando("coordenacao", caso2, "designar", { corretor_id: world.roster.a[0] })).status).toBe(200);

  const coord = await comoPessoa(browser, info, "coordenacao");
  const ger = await comoPessoa(browser, info, "gerencia");
  const dono = await comoPessoa(browser, info, "dono");
  for (const p of [coord.page, ger.page, dono.page]) p.setDefaultTimeout(30_000);   // a missing control fails in 30 s with its name
  const tc = nova(coord.page), tg = nova(ger.page), td = nova(dono.page);
  try {
    // 1. novo -> com_corretor (coordination picks the broker)
    await aquecerLeads(tc, "todos");
    await passoLead(tc, casoId, "designar", async () => {
      await expect(coord.page.getByText("Quem vai atender?").first()).toBeVisible({ timeout: 20_000 });
      await coord.page.getByRole("button", { name: "Escolher o corretor" }).click();
      await coord.page.getByRole("radio", { name: /Corretor Roster Um/ }).click();
      await coord.page.getByRole("button", { name: "Salvar" }).click();
    }, "com_corretor");

    // 2. com_corretor -> visita_marcada, 3. -> visitou (management)
    await aquecerLeads(tg, "todos");
    await passoLead(tg, casoId, "marcar_visita", async () => {
      await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
      await expect(ger.page.getByText(/O que .* disse\?/).first()).toBeVisible({ timeout: 20_000 });
      await ger.page.getByRole("button", { name: "Visita marcada" }).click();
      await ger.page.getByRole("button", { name: "Amanhã" }).click();
      await ger.page.getByRole("button", { name: "Salvar" }).click();
    }, "visita_marcada");
    await passoLead(tg, casoId, "visita_resultado", async () => {
      await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
      await expect(ger.page.getByText("A visita aconteceu?").first()).toBeVisible({ timeout: 20_000 });
      await ger.page.getByRole("button", { name: "Sim, aconteceu" }).click();
      // "Quando foi a visita?" opens with the moment already filled (booked for tomorrow, so now): a person just confirms it
      await ger.page.getByRole("dialog").getByRole("button", { name: "Salvar" }).click();
    }, "visitou");

    // 4. visitou -> proposta (the owner registers the proposal in Processos, which links back)
    await aquecerLeads(td, "todos");
    await passoLead(td, casoId, "registrar_proposta", async () => {
      await dono.page.getByRole("button", { name: "Quer fazer proposta" }).click();
      await dono.page.getByRole("button", { name: "À vista" }).click();
      await dono.page.waitForURL(/\/processos\/novo/);
      for (let i = 0; i < 5 && !(await dono.page.locator("#np-pag-valor").isVisible()); i++) await dono.page.getByRole("button", { name: "Continuar" }).click();
      await dono.page.locator("#np-pag-valor").fill("15000000");
      await dono.page.getByText("À vista", { exact: true }).click();
      await dono.page.getByRole("button", { name: "Continuar" }).click();
      await dono.page.getByText(world.people.corretor.nome, { exact: true }).click();
      await dono.page.getByRole("button", { name: "Registrar proposta" }).click();
      await confirmarValorSeAparecer(dono.page);
      await dono.page.waitForURL(new RegExp(`/leads/${casoId}`), { timeout: 30_000 });
      await carregada(dono.page);
    }, "proposta");
    expect(tc.passou.concat(tg.passou, td.passou)).toEqual(["com_corretor", "visita_marcada", "visitou", "proposta"]);

    // 5. a lead ended and reopened: leaves "Todos", enters "Encerrados", and back
    const te = nova(ger.page);
    te.vista = tg.vista;
    await aquecerLeads(te, "todos");
    await passoLead(te, caso2, "encerrar", async () => {
      // "Sem interesse" is an answer of the card itself (the menu never repeats the card's answers)
      // (a card with no answer due yet first asks "Já tenho notícia")
      await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
      await ger.page.getByText("Sem interesse", { exact: true }).first().click();
      await ger.page.getByRole("radio", { name: "Sem interesse" }).click();
      await ger.page.getByRole("button", { name: "Encerrar", exact: true }).last().click();
    }, "encerrado");
    await passoLead(te, caso2, "reabrir", async () => { await ger.page.getByRole("button", { name: "Reabrir", exact: true }).click(); }, "com_corretor");
  } finally {
    await coord.ctx.close();
    await ger.ctx.close();
    await dono.ctx.close();
  }
});
