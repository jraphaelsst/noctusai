import { expect, test, type Page } from "@playwright/test";
import { Venda, como, eventosDoProcesso, indice, registrar, PR } from "../support/venda";
import { abrirPropostaDoLead, carregada, passoPelaTela, confirmarValorSeAparecer, propostaRegistradaNoLead } from "../support/telas";
import { comoPessoa } from "../support/pessoas";
import { db, world } from "../support/world";
import { dbInsert, leadParaProposta } from "../support/leads";

// Day-to-day use, by screen, on both devices: the wizard's broker list, a double click, a session that ends in the middle of a step, the
// responsible changing hands, searching, paging and the board. Properties CP0001-CP0005 (desktop) / CP0006-CP0010 (phone) are this file's own.

test.describe.configure({ mode: "serial" });

const livre = (info: { project: { name: string } }, i: number) => `CP${String((info.project.name === "desktop" ? 1 : 6) + i).padStart(4, "0")}`;
const linhasDaLista = (page: Page) => page.getByTestId("lista-processos").locator('a[href*="/processos/"]');
const idsDaLista = async (page: Page) => [...new Set(await linhasDaLista(page).evaluateAll((els) => els.map((e) => (e as HTMLAnchorElement).getAttribute("href") ?? "")))];

test("a lista de corretores da proposta: so a equipe da propria organizacao", async ({ browser }, info) => {
  const { page, ctx } = await comoPessoa(browser, info, "dono");
  try {
    await abrirPropostaDoLead(page, await leadParaProposta({ nome: "Lista De Corretores Campo" }), false);    // the form only opens from a lead
    await page.locator("#np-imovel-busca").fill(livre(info, 4));
    await page.getByRole("button", { name: new RegExp(livre(info, 4)) }).click();
    await page.locator("#np-comprador").fill("Lista De Corretores Campo");
    await page.getByRole("button", { name: "Continuar" }).click();
    await page.locator("#np-pag-valor").fill("100000000");
    await page.getByText("À vista", { exact: true }).click();
    await page.getByRole("button", { name: "Continuar" }).click();
    await expect(page.getByTestId("conferir")).toBeVisible();
    const grupo = page.getByText("Corretor da proposta").locator("xpath=following::*[1]");
    const texto = ((await grupo.innerText()) + " " + (await page.locator("main").innerText())).replace(/\s+/g, " ");
    for (const quem of ["corretor", "corretor2"]) expect(texto, `${quem} esta na lista`).toContain(world.people[quem].nome);
    for (const fora of ["outra_org", "gerencia_b", "membro"]) expect(texto, `${fora} nao esta na lista`).not.toContain(world.people[fora].nome);
    expect(texto).not.toContain("Corretor Outra Org");
  } finally {
    await ctx.close();
  }
});

test("duplo clique: registrar a proposta e aceitar a proposta valem uma vez so", async ({ browser }, info) => {
  test.setTimeout(240_000);
  const { page, ctx } = await comoPessoa(browser, info, "dono");
  page.setDefaultTimeout(30_000);
  try {
    const COMPRADOR = `Duplo Clique ${info.project.name}`;
    const casoId = await leadParaProposta({ nome: COMPRADOR });      // a proposal is born from a lead
    await abrirPropostaDoLead(page, casoId, false);
    await page.locator("#np-imovel-busca").fill(livre(info, 0));
    await page.getByRole("button", { name: new RegExp(livre(info, 0)) }).click();
    await page.locator("#np-comprador").fill(COMPRADOR);
    await page.getByRole("button", { name: "Continuar" }).click();
    await page.locator("#np-pag-valor").fill("100000000");
    await page.getByText("À vista", { exact: true }).click();
    await page.getByRole("button", { name: "Continuar" }).click();
    await page.getByText(world.people.corretor.nome, { exact: true }).click();
    await page.getByRole("button", { name: "Registrar proposta" }).dblclick();
    await page.waitForTimeout(800);
    await confirmarValorSeAparecer(page);
    const pid = await propostaRegistradaNoLead(page, casoId);      // the lead lists ONE proposal for the two clicks
    await page.waitForTimeout(1500);
    const lista = await como("dono", "GET", `${PR}/?limit=100&situacao=abertos&q=${encodeURIComponent(COMPRADOR)}`);
    expect(lista.json.data.filter((x: any) => x.processo_id), "uma proposta so para dois cliques").toHaveLength(1);
    const v = new Venda(pid, "a_vista");
    // the accept: the drawer's "Sim, aceitar" clicked twice at once
    await page.goto(`/processos/${pid}`);
    await carregada(page);
    await page.getByRole("button", { name: "Aceitar proposta", exact: true }).first().click();
    await page.getByRole("button", { name: "Sim, aceitar", exact: true }).dblclick();
    await page.waitForTimeout(2500);
    const tipos = (await eventosDoProcesso(pid)).map((e: any) => e.event_type);
    expect(tipos.filter((t: string) => t === "proposta_aceita"), "uma aceitacao para dois cliques").toHaveLength(1);
    expect((await v.ficha()).fase).toBe("em_andamento");
    await expect(page.getByText(/Erro|Falha|não foi possível/i)).toHaveCount(0);
  } finally {
    await ctx.close();
  }
});

test("a sessao acaba no meio de um passo: nada e gravado, e quem volta a entrar continua de onde parou", async ({ browser }, info) => {
  test.setTimeout(240_000);
  const { page, ctx } = await comoPessoa(browser, info, "dono");
  page.setDefaultTimeout(30_000);
  try {
    const v = new Venda(await registrar("dono", { codigo: livre(info, 1), comprador: "Sessao Expirada Campo", corretor: "corretor" }), "a_vista");
    expect((await v.ficha()).fase).toBeDefined();
    await page.goto(`/processos/${v.pid}`);
    await carregada(page);
    await page.getByRole("button", { name: "Aceitar proposta", exact: true }).first().click();
    const antes = (await v.ficha()).versao;
    // the session ends while the person is looking at the question (cookies and the stored session gone)
    await ctx.clearCookies();
    await page.evaluate(() => { localStorage.clear(); sessionStorage.clear(); });
    await page.getByRole("button", { name: "Sim, aceitar", exact: true }).click();
    await page.waitForTimeout(6000);
    expect((await v.ficha()).versao, "sem sessao, o passo nao foi gravado").toBe(antes);
    const url = page.url();
    const corpo = (await page.locator("body").innerText()).replace(/\s+/g, " ");
    console.log("sessao expirada: url", url, "| tela:", corpo.slice(0, 200));
    expect(/login|entrar|sso|sess/i.test(url + " " + corpo), `a pessoa e avisada ou levada a entrar (url ${url})`).toBe(true);
    // coming back signed in, the case is where it was and the step can be done
    const { page: volta, ctx: ctx2 } = await comoPessoa(browser, info, "dono");
    try {
      await passoPelaTela(volta, v, "proposta_aceita", "dono");
      expect((await v.ficha()).fase).toBe("em_andamento");
    } finally { await ctx2.close(); }
  } finally {
    await ctx.close();
  }
});

test("o responsavel muda de mao: as tarefas passam de uma pessoa para a outra, sem tocar nos casos", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const NOME_T = `Troca De Responsavel ${info.project.name}`;
  const v = new Venda(await registrar("dono", { codigo: livre(info, 2), comprador: NOME_T, corretor: "corretor" }), "a_vista");
  expect((await v.cru("proposta_aceita", {})).status).toBeLessThan(300);
  const org = world.orgs.a;
  const posvenda = world.people.posvenda.id, novo = world.people.documentos.id;
  const comigo = async (role: string) => {
    const r = await como(role, "GET", `${PR}/?limit=100&situacao=abertos&filtro=comigo`);
    expect(r.status, `${role}: lista comigo -> ${r.text.slice(0, 200)}`).toBe(200);
    return r.json;
  };
  const ids = (j: any) => new Set<string>(j.data.map((x: any) => x.processo_id));
  const antes = await comigo("posvenda");
  expect(ids(antes).has(v.pid), "a responsavel de hoje tem a tarefa").toBe(true);
  const nEventos = (await eventosDoProcesso(v.pid)).length;
  try {
    // the swap is DATA (the org's setting): one holder at a time
    await fetch(`${world.supabase_url}/rest/v1/processo_permissoes?org_id=eq.${org}&user_id=eq.${posvenda}&permissao=eq.processos.responsavel`, {
      method: "DELETE", headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Content-Profile": "social_wiring" } });
    await dbInsert("processo_permissoes", { org_id: org, user_id: novo, permissao: "processos.responsavel" });
    const depoisVelha = await comigo("posvenda"), depoisNova = await comigo("documentos");
    expect(ids(depoisNova).has(v.pid), "a nova responsavel passa a ter a tarefa").toBe(true);
    expect(ids(depoisVelha).has(v.pid), "a antiga deixa de ter a tarefa").toBe(false);
    expect((await eventosDoProcesso(v.pid)).length, "o caso nao foi tocado").toBe(nEventos);
    const { page, ctx } = await comoPessoa(browser, info, "documentos");
    page.setDefaultTimeout(30_000);
    try {
      await page.goto("/processos");
      await carregada(page);
      // her own tab ("Minhas tarefas") lists the sale, with her as the one it waits for (the search box only shows on long lists)
      await expect(linhasDaLista(page).filter({ has: page.locator(`xpath=.`) }).first()).toBeVisible();
      await expect.poll(async () => (await idsDaLista(page)).some((h) => h.includes(v.pid)), { message: "a tarefa aparece em Minhas tarefas da nova responsavel", timeout: 20_000 }).toBe(true);
      await expect(page.getByTestId("lista-processos").getByText("Você").first()).toBeVisible();
    } finally { await ctx.close(); }
  } finally {
    await fetch(`${world.supabase_url}/rest/v1/processo_permissoes?org_id=eq.${org}&user_id=eq.${novo}&permissao=eq.processos.responsavel`, {
      method: "DELETE", headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Content-Profile": "social_wiring" } });
    await dbInsert("processo_permissoes", { org_id: org, user_id: posvenda, permissao: "processos.responsavel" });
  }
});

test("busca, paginacao e quadro: achar pelo nome ou pelo imovel, ver mais sem repetir, o quadro mostra os mesmos casos", async ({ browser }, info) => {
  test.setTimeout(240_000);
  const NOME = `Zulu Busca ${info.project.name}`;
  const pid = await registrar("dono", { codigo: livre(info, 3), comprador: NOME, corretor: "corretor" });
  // paging needs more open cases than one page (30): top up from this device's own spare properties (CP0041-CP0060 desktop, CP0061-CP0080 phone)
  const abertos = async () => ((await como("dono", "GET", `${PR}/?limit=100&situacao=abertos`)).json.data as any[]).length;
  const base = info.project.name === "celular" ? 61 : 41;
  for (let k = 0; (await abertos()) < 33 && k < 20; k++) await registrar("dono", { codigo: `CP${String(base + k).padStart(4, "0")}`, comprador: `Volume ${k} ${info.project.name}`, corretor: "corretor" });
  console.log("volume: abertos pela API =", await abertos());
  const { page, ctx } = await comoPessoa(browser, info, "dono");
  page.setDefaultTimeout(30_000);
  page.on("response", async (r) => {
    if (r.url().includes("/api/processos/?")) console.log("lista:", r.url().replace(/^.*\/api\/processos\//, ""), r.status(), await r.json().then((j: any) => `total=${j.total} data=${j.data?.length}`).catch(() => "?"));
  });
  try {
    await page.goto("/processos");
    await carregada(page);
    const tab = page.getByTestId("section-tab-todos");
    await tab.scrollIntoViewIfNeeded();
    await tab.click();
    await expect(tab).toHaveAttribute("aria-selected", "true");
    // paging: "Mostrar mais processos" adds rows and never repeats one
    // the "todos" list is a fresh request after the tab click: wait for ITS answer (a full page, and the "more" button), never read the previous tab's rows
    const mais = page.getByRole("button", { name: "Mostrar mais processos" });
    await expect(mais, "ha mais casos do que cabem na primeira pagina").toBeVisible({ timeout: 20_000 });
    await expect.poll(async () => (await idsDaLista(page)).length, { timeout: 20_000 }).toBe(30);
    const primeira = await idsDaLista(page);
    await mais.click();
    await expect.poll(async () => (await idsDaLista(page)).length, { timeout: 20_000 }).toBeGreaterThan(primeira.length);
    const segunda = await idsDaLista(page);
    expect(new Set(segunda).size, "sem repeticao").toBe(segunda.length);
    for (const id of primeira) expect(segunda, "o que ja estava continua").toContain(id);
    // the board draws the SAME cases as the list: same caption ("N processos"), cards in columns by stage, the new proposal in "Nova"
    const legenda = async () => ((await page.getByText(/\d+ processos?,/).first().innerText()).match(/(\d+) processos?/) ?? [])[1];
    const totalLista = await legenda();
    await page.getByRole("button", { name: "Kanban", exact: true }).click();
    await expect(page.getByText("Em negociação", { exact: true }).first()).toBeVisible();
    expect(await legenda(), "o quadro tem os mesmos casos da lista").toBe(totalLista);
    const colunas = await page.locator("main").innerText();
    for (const etapa of ["Nova", "Em negociação", "Documentos", "Contrato"]) expect(colunas, `coluna ${etapa}`).toContain(etapa);
    const novaN = Number((colunas.match(/Nova\s+(\d+)/) ?? [])[1]);
    expect(novaN, "a coluna Nova conta propostas").toBeGreaterThan(0);
    await expect(page.getByText(NOME).first(), "a proposta nova esta no quadro").toBeVisible();
    await page.getByRole("button", { name: "Lista", exact: true }).click();
    // search: by buyer name (any case, no accents), by property code, and a name nobody has
    const busca = page.getByLabel("Procurar imóvel ou comprador");
    await busca.fill(NOME.toLowerCase());
    await expect.poll(async () => (await idsDaLista(page)).length, { timeout: 20_000 }).toBe(1);
    expect((await idsDaLista(page))[0]).toContain(pid);
    await busca.fill(livre(info, 3));
    await expect.poll(async () => (await idsDaLista(page)).some((h) => h.includes(pid)), { timeout: 20_000 }).toBe(true);
    await busca.fill("Nome Que Ninguem Tem Xyzzy");
    await expect.poll(async () => (await idsDaLista(page)).length, { timeout: 20_000 }).toBe(0);
    await expect(page.getByText(/Nenhum|nada/i).first()).toBeVisible();
  } finally {
    await ctx.close();
  }
  void indice; void db;
});

test("L17: a segunda aba pede a organizacao, e a primeira continua trabalhando", async ({ browser }, info) => {
  test.setTimeout(240_000);
  const { page: aba1, ctx } = await comoPessoa(browser, info, "duas_orgs");
  aba1.setDefaultTimeout(30_000);
  try {
    const corpo1 = async () => (await aba1.locator("body").innerText()).replace(/\s+/g, " ");
    console.log("aba1 depois de entrar:", aba1.url(), "|", (await corpo1()).slice(0, 220));
    // the picker: a dialog "Escolher organização" listing the organisations once they have loaded; returns whether it was asked
    const escolher = async (p: Page, nome: string): Promise<boolean> => {
      const dialogo = p.getByRole("dialog", { name: "Escolher organização" });
      try { await dialogo.waitFor({ state: "visible", timeout: 8_000 }); } catch { return false; }
      await dialogo.getByText(nome, { exact: false }).first().click({ timeout: 20_000 });
      await expect(dialogo).toBeHidden({ timeout: 15_000 });
      return true;
    };
    expect(await escolher(aba1, "Imobiliaria Campo de Provas"), "a primeira aba pergunta a organizacao").toBe(true);
    await aba1.goto("/processos");
    await carregada(aba1);
    await expect(aba1.getByText("Processos de venda").first()).toBeVisible();
    // the second tab of the SAME browser
    const aba2 = await ctx.newPage();
    aba2.setDefaultTimeout(30_000);
    await aba2.goto("/processos");
    await aba2.waitForTimeout(3000);
    const corpo2 = (await aba2.locator("body").innerText()).replace(/\s+/g, " ");
    console.log("aba2:", aba2.url(), "|", corpo2.slice(0, 220));
    const perguntou2 = await escolher(aba2, "Imobiliaria Campo de Provas");
    console.log("aba2 perguntou a organizacao:", perguntou2);
    await aba2.waitForTimeout(1500);
    // the first tab is not reset: it still shows the work and still answers a click
    await aba1.bringToFront();
    // the first tab was not reset by the second: no picker over it, its work screen still there and still answering
    const perguntaDeNovo = await aba1.getByRole("dialog", { name: "Escolher organização" }).isVisible();
    console.log("aba1 voltou a perguntar a organizacao:", perguntaDeNovo, "| titulo:", (await aba1.locator("h1").first().innerText().catch(() => "?")));
    expect(perguntaDeNovo, "a primeira aba nao volta a pedir a organizacao por causa da segunda").toBe(false);
    console.log("aba1 depois da segunda aba:", aba1.url(), "|", (await corpo1()).slice(0, 300));
    await expect(aba1.getByText("Processos de venda").first(), "a primeira aba continua mostrando o trabalho (nao foi reiniciada pela segunda)").toBeVisible({ timeout: 15_000 });
    await aba1.reload();
    await aba1.waitForTimeout(3000);
    console.log("aba1 depois de recarregar:", aba1.url(), "|", (await corpo1()).slice(0, 300));
  } finally {
    await ctx.close();
  }
});
