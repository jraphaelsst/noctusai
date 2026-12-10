import { expect, test } from "@playwright/test";
import { Venda, como, registrar, PR } from "../support/venda";
import { PV, caso, casoDoLead, comando, configurar, darPapeis, hojeSP, inserirLead } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { emSP, irPara, maisDias, voltarAoRelogioReal } from "../support/relogio";
import { bff, world } from "../support/world";

// Deadlines over DAYS, with the test-only business clock (support/relogio.ts -> app/relogio.py): a sale step that turns overdue and stops
// being overdue when done; a lead's due day that rolls over several days, across the Sao Paulo midnight. The clock is stack-wide, so the
// tests are serial and every one puts it back. Properties CP0081-CP0090 (desktop) / CP0091-CP0100 (phone) are this file's own.

test.describe.configure({ mode: "serial" });
test.afterEach(() => voltarAoRelogioReal());

const dispositivo = (info: { project: { name: string } }) => info.project.name;
const imovel = (info: { project: { name: string } }, i: number) => `CP${String((dispositivo(info) === "desktop" ? 81 : 91) + i).padStart(4, "0")}`;

// ---------------------------------------------------------------------------------------------------- the sale

const lista = async (role: string, q: string) => (await como(role, "GET", `${PR}/?limit=100&situacao=abertos&q=${encodeURIComponent(q)}`)).json;
const atrasadosDe = async (role: string, q = "") => (await como(role, "GET", `${PR}/?limit=100&filtro=atrasados&q=${encodeURIComponent(q)}`)).json;
const contadorAtrasados = async (role: string) => (await como(role, "GET", `${PR}/?limit=1`)).json.meta.contadores.atrasados as number;

test("a venda: o passo que vence vira atrasado com os dias, aparece nas tarefas e nos contadores, e sai do atraso quando e feito", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const NOME = `Prazo Venda ${dispositivo(info)}`;
  const pid = await registrar("dono", { codigo: imovel(info, 0), comprador: NOME, corretor: "corretor" });
  const v = new Venda(pid, "a_vista");
  const itemDe = async (role = "dono") => (await lista(role, NOME)).data.find((x: any) => x.processo_id === pid);

  // today: the step has a due day ahead, nothing is late
  const hoje = await itemDe();
  const prazo: string = hoje.proxima_acao?.prazo;
  expect(prazo, `o primeiro passo tem prazo (${JSON.stringify(hoje.proxima_acao)})`).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  expect(["no_prazo", "vence_hoje"]).toContain(hoje.prazo_situacao);
  expect((await atrasadosDe("dono", NOME)).data.map((x: any) => x.processo_id), "hoje a venda nao esta atrasada").not.toContain(pid);
  const atrasadosHoje = await contadorAtrasados("dono");

  // the due day: due today, still not late
  irPara(emSP(prazo, "12:00:00"));
  expect((await itemDe()).prazo_situacao, "no dia do prazo: vence hoje").toBe("vence_hoje");
  expect((await atrasadosDe("dono", NOME)).data.map((x: any) => x.processo_id)).not.toContain(pid);

  // two days after: late, in the late list, in the counter, and in the responsible's own tasks
  irPara(emSP(maisDias(prazo, 2), "12:00:00"));
  const tarde = await itemDe();
  expect(tarde.prazo_situacao, "dois dias depois: atrasado").toBe("atrasado");
  const filtrada = await atrasadosDe("dono", NOME);
  const todosAtrasados = (await como("dono", "GET", `${PR}/?limit=1&filtro=atrasados`)).json;
  expect(filtrada.data.map((x: any) => x.processo_id), "a lista de atrasados tem a venda").toContain(pid);
  expect(todosAtrasados.meta.contadores.atrasados, "o contador e o total do filtro dizem o mesmo").toBe(todosAtrasados.total);
  expect(filtrada.meta.contadores.atrasados).toBeGreaterThan(atrasadosHoje);
  // whoever the step is waiting for (the list says who); the owner when it names nobody
  const quemId: string | undefined = tarde.proxima_acao?.responsavel?.user_id;
  const quem = Object.entries(world.people).find(([, pessoa]) => pessoa.id === quemId)?.[0] ?? "dono";
  console.log("passo espera por:", quem, JSON.stringify(tarde.proxima_acao));
  const comigo = (await como(quem, "GET", `${PR}/?limit=100&situacao=abertos&filtro=comigo`)).json;
  expect(comigo.data.map((x: any) => x.processo_id), `esta nas tarefas de quem responde (${quem})`).toContain(pid);

  // the screens: the responsible's "Minhas tarefas" row says late; the owner's panel counts it
  const resp = await comoPessoa(browser, info, quem);
  resp.page.setDefaultTimeout(30_000);
  try {
    await resp.page.goto("/processos");
    const linha = resp.page.getByTestId("lista-processos").locator(`a[href*="${pid}"]`).first();
    // the list is paged (30 at a time, most urgent first): with many open sales in the run (and the Sao Paulo midnight can fall in the middle of it,
    // giving this sale a later due day than the older ones) the sale sits on a later page -- the screen's own "Mostrar mais processos" brings it
    const mais = resp.page.getByRole("button", { name: "Mostrar mais processos" });
    for (let i = 0; i < 6 && !(await linha.isVisible()); i++) {
      if (!(await mais.isVisible().catch(() => false))) { await resp.page.waitForTimeout(1_000); continue; }
      await mais.click();
      await resp.page.waitForTimeout(1_000);
    }
    await expect(linha, "a venda esta em Minhas tarefas").toBeVisible({ timeout: 30_000 });
    await expect(linha.getByText(/Atrasad/i).first(), "a linha diz atrasado").toBeVisible();
  } finally { await resp.ctx.close(); }
  const dono = await comoPessoa(browser, info, "dono");
  dono.page.setDefaultTimeout(30_000);
  try {
    await dono.page.goto("/processos");
    await dono.page.getByTestId("section-tab-painel").click();
    await expect.poll(async () => (await dono.page.locator("main").innerText()).replace(/\s+/g, " "), { timeout: 30_000 })
      .toContain(`${todosAtrasados.meta.contadores.atrasados} com prazo atrasado`);
  } finally { await dono.ctx.close(); }

  // the step is done: the proposal is accepted and the case leaves the late list (its next step has its own, future, day)
  await v.ok("proposta_aceita");
  const depois = await itemDe();
  expect(depois.prazo_situacao, `feito o passo, nao esta mais atrasada (${JSON.stringify(depois.proxima_acao)})`).not.toBe("atrasado");
  expect((await atrasadosDe("dono", NOME)).data.map((x: any) => x.processo_id), "saiu da lista de atrasados").not.toContain(pid);
  const comigo2 = (await como(quem, "GET", `${PR}/?limit=100&situacao=abertos&filtro=comigo`)).json;
  const minha = comigo2.data.find((x: any) => x.processo_id === pid);
  expect(minha?.prazo_situacao ?? "fora", "nas tarefas de quem responde, ja sem atraso").not.toBe("atrasado");
});

// ---------------------------------------------------------------------------------------------------- the lead

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }],
});

/** A lead opened as a case by the intake and given to a broker: due TOMORROW (the first choice starts the follow-up clock). */
async function casoComCorretor(nome: string): Promise<{ id: string; hoje: string }> {
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  await darPapeis("gerencia", ["gerencia"]);
  const lead = await inserirLead({ nome });
  const id = (await casoDoLead(world.orgs.a, lead.id))!;
  expect(id, "o intake abriu o caso").toBeTruthy();
  const hoje = hojeSP(0);
  const r = await comando("coordenacao", id, "designar", { corretor_id: world.roster.a[0] });
  expect(r.status, `designar: ${r.text.slice(0, 200)}`).toBe(200);
  return { id, hoje };
}

const ficha = async (id: string) => (await bff("dono", "GET", `${PV}/${id}`)).json.data;
const tarefas = async (role: string, q: string) => (await bff(role, "GET", `${PV}/?aba=tarefas&limit=100&q=${encodeURIComponent(q)}`)).json;
const idsDe = (j: any) => new Set<string>((j?.itens ?? []).map((x: any) => x.id));

test("lead: com_corretor pergunta no dia seguinte; tentar_depois volta no dia escolhido e nao antes; os dias de atraso contam, na virada de Sao Paulo", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const NOME_L = `Lead Prazo Adiar ${dispositivo(info)}`;
  const { id, hoje } = await casoComCorretor(NOME_L);
  const amanha = maisDias(hoje, 1);
  expect((await caso(id)).volta_em, "designar: volta amanha").toBe(amanha);

  // today, until the last second: nothing is due
  irPara(emSP(hoje, "23:59:30"));
  let f = await ficha(id);
  expect(f.tarefa, "ate 23:59 de hoje o caso nao pede nada").toBeNull();
  expect(f.atrasado_dias).toBe(0);
  expect(idsDe(await tarefas("gerencia", NOME_L)).has(id), "nao esta nas tarefas").toBe(false);

  // 30 seconds later it is tomorrow in Sao Paulo: the question is due, not late
  irPara(emSP(amanha, "00:00:30"));
  f = await ficha(id);
  expect(f.tarefa, "depois da meia-noite de Sao Paulo o caso pede o retorno").not.toBeNull();
  expect(f.atrasado_dias, "vence hoje: ainda nao atrasou").toBe(0);
  expect(idsDe(await tarefas("gerencia", NOME_L)).has(id), "esta nas tarefas").toBe(true);

  // two more days: late by two
  irPara(emSP(maisDias(amanha, 2), "12:00:00"));
  f = await ficha(id);
  expect(f.atrasado_dias, "vencia ontem+1: dois dias de atraso").toBe(2);
  const linha = (await tarefas("gerencia", NOME_L)).itens.find((x: any) => x.id === id);
  expect(linha?.atrasado_dias, "a lista conta o mesmo atraso").toBe(2);
  const ger = await comoPessoa(browser, info, "gerencia");
  ger.page.setDefaultTimeout(30_000);
  try {
    await ger.page.goto(`/leads/${id}`);
    await expect(ger.page.getByText("Atrasado 2 dias").first(), "a ficha diz o atraso").toBeVisible({ timeout: 30_000 });
  } finally { await ger.ctx.close(); }

  // try again later: today is not allowed, the day after tomorrow is
  const hojeDoApp = maisDias(amanha, 2);
  const cedo = await comando("dono", id, "tentar_depois", { volta_em: hojeDoApp });
  expect(cedo.status, "voltar hoje e recusado").toBeGreaterThanOrEqual(400);
  const volta = maisDias(hojeDoApp, 2);
  const ok = await comando("dono", id, "tentar_depois", { volta_em: volta });
  expect(ok.status, `tentar_depois: ${ok.text.slice(0, 200)}`).toBe(200);
  f = await ficha(id);
  expect(f.volta_em).toBe(volta);
  expect(f.tarefa, "adiado: nao pede nada hoje").toBeNull();
  expect(f.atrasado_dias).toBe(0);

  // not before the chosen day, from the last second before it...
  irPara(emSP(maisDias(volta, -1), "23:59:30"));
  f = await ficha(id);
  expect(f.tarefa, "na vespera, ate a meia-noite, nada").toBeNull();
  expect(idsDe(await tarefas("gerencia", NOME_L)).has(id)).toBe(false);
  // ...and back on it
  irPara(emSP(volta, "00:00:30"));
  f = await ficha(id);
  expect(f.tarefa, "no dia escolhido volta").not.toBeNull();
  expect(f.atrasado_dias).toBe(0);
  expect(idsDe(await tarefas("gerencia", NOME_L)).has(id)).toBe(true);
  irPara(emSP(maisDias(volta, 1), "12:00:00"));
  expect((await ficha(id)).atrasado_dias, "um dia depois: atrasado 1").toBe(1);
});

test("lead: continuar_conversa leva o retorno ao dia escolhido, e so la o caso volta", async ({}, info) => {
  test.setTimeout(300_000);
  const { id, hoje } = await casoComCorretor(`Lead Prazo Conversa ${dispositivo(info)}`);
  const amanha = maisDias(hoje, 1);
  irPara(emSP(amanha, "10:00:00"));
  const volta = maisDias(amanha, 2);
  const cedo = await comando("dono", id, "continuar_conversa", { proximo_passo: "Mandar as fotos", volta_em: amanha });
  expect(cedo.status, "voltar no mesmo dia e recusado").toBeGreaterThanOrEqual(400);
  const ok = await comando("dono", id, "continuar_conversa", { proximo_passo: "Mandar as fotos", volta_em: volta });
  expect(ok.status, `continuar_conversa: ${ok.text.slice(0, 200)}`).toBe(200);
  expect((await caso(id)).situacao).toBe("conversando");

  irPara(emSP(maisDias(volta, -1), "12:00:00"));
  expect((await ficha(id)).tarefa, "um dia antes: nada").toBeNull();
  irPara(emSP(volta, "00:00:30"));
  let f = await ficha(id);
  expect(f.tarefa, "no dia: volta").not.toBeNull();
  expect(f.atrasado_dias).toBe(0);
  irPara(emSP(maisDias(volta, 3), "12:00:00"));
  f = await ficha(id);
  expect(f.atrasado_dias, "tres dias depois: atrasado 3").toBe(3);
  expect(f.proximo_passo).toBe("Mandar as fotos");
});

test("lead: o intake e a reconciliacao leem o mesmo relogio (um lead importado volta no dia do relogio, nao no do calendario)", async ({}, info) => {
  test.setTimeout(300_000);
  await configurar(ligado());
  const dia = maisDias(hojeSP(0), 2);
  irPara(emSP(dia, "12:00:00"));
  // a lead older than the cut-off is imported as "conferir", due on the day the intake's clock says it is
  const lead = await inserirLead({ nome: `Lead Prazo Importado ${dispositivo(info)}`, diasAtras: 2 });
  const id = (await casoDoLead(world.orgs.a, lead.id))!;
  expect(id, "o intake abriu o caso").toBeTruthy();
  const c = await caso(id);
  expect(c.situacao, "importado: conferir").toBe("conferir");
  expect(c.volta_em, "o dia de volta e o do relogio do app").toBe(dia);
});

test("o relogio de teste so mexe no prazo: a sessao e as chamadas de quem ja entrou seguem valendo", async ({}, info) => {
  irPara(emSP(maisDias(hojeSP(0), 5), "09:00:00"));
  const r = await como("dono", "GET", `${PR}/?limit=1`);
  expect(r.status, "com o relogio cinco dias a frente a sessao continua valendo").toBe(200);
  expect((await bff("dono", "GET", `${PV}/?aba=tarefas&limit=1`)).status).toBe(200);
});
