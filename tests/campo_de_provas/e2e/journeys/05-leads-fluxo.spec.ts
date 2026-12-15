import { expect, test } from "@playwright/test";
import { caso, casoDoLead, comando, configurar, darPapeis, eventosDo, hojeSP, inserirLead } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { db, world } from "../support/world";

// Lead module, journey 2 -- THE WHOLE CASE THROUGH THE SCREEN: coordination picks the broker -> (next day) management books the visit ->
// the visit happened -> proposal, which really creates the sale in Processos and links it. After each step the database and the event
// history are read back. The ficha computes "due" with the app's own clock, which the running app cannot inject; the manager therefore uses "Já tenho notícia". The declared seam `vencerHoje` (support/leads.ts) moves only the read-model lists (tarefas), covered in spec 06.

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }, { chave: "nao_atende", rotulo: "Nao atende mais" }],
});

test("do lead novo ate a proposta, pelas telas, com o banco e o historico conferidos", async ({ browser }, info) => {
  test.setTimeout(480_000);
  const org = world.orgs.a;
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  await darPapeis("gerencia", ["gerencia"]);

  const lead = await inserirLead({ nome: `Lead de ponta a ponta ${info.project.name}`, codigo: "CP0005" });
  const casoId = (await casoDoLead(org, lead.id))!;
  expect(casoId, "o intake abriu o caso").toBeTruthy();
  expect((await caso(casoId)).situacao).toBe("novo");
  const eventosAntes = (await eventosDo(casoId)).length;

  // 1. coordination chooses the broker
  const coord = await comoPessoa(browser, info, "coordenacao");
  await coord.page.goto(`/leads/${casoId}`);
  await expect(coord.page.getByText("Quem vai atender?").first()).toBeVisible({ timeout: 20_000 });
  await coord.page.getByRole("button", { name: "Escolher o corretor" }).click();
  await coord.page.getByRole("radio", { name: /Corretor Roster Um/ }).click();
  await coord.page.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("com_corretor");
  const c1 = await caso(casoId);
  expect(c1.corretor_id).toBe(world.roster.a[0]);
  expect(c1.volta_em, "volta amanha").toBe(hojeSP(1));
  const ev1 = await eventosDo(casoId);
  expect(ev1.length, "a escolha do corretor ficou no historico").toBeGreaterThan(eventosAntes);
  await coord.ctx.close();

  // 2. management books the visit. The ficha computes "due" from the case's own history with the app's clock (no seam moves it), so the
  // manager uses the real "Já tenho notícia" answer, which opens the question before the due day.
  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
  await expect(ger.page.getByText(/O que .* disse\?/).first()).toBeVisible({ timeout: 20_000 });
  await ger.page.getByRole("button", { name: "Visita marcada" }).click();
  await ger.page.getByRole("button", { name: "Amanhã" }).click();
  await ger.page.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("visita_marcada");
  const marcou = (await eventosDo(casoId)).find((e) => /visita_marcada/.test(e.event_type));
  expect(marcou, "o historico guarda a visita marcada").toBeTruthy();
  expect(JSON.stringify(marcou!.data), "com o dia da visita").toContain(hojeSP(1));

  // 3. the visit happened
  await ger.page.reload();
  await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
  await expect(ger.page.getByText("A visita aconteceu?").first()).toBeVisible({ timeout: 20_000 });
  await ger.page.getByRole("button", { name: "Sim, aconteceu" }).click();
  // "Quando foi a visita?": the visit was booked for tomorrow with no hour, so the drawer offers now; the manager is registering it
  // late and types the hour it really happened (midnight today: always already past). That typed moment is what the history keeps.
  const gaveta = ger.page.getByRole("dialog");
  await expect(gaveta.getByLabel("Quando foi a visita?")).toBeVisible({ timeout: 20_000 });
  await gaveta.getByLabel("Hora", { exact: true }).fill("00:00");
  await gaveta.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("visitou");
  const [feita] = await db(`es_events?stream_id=eq.${casoId}&event_type=eq.visita_feita&select=occurred_at`);
  expect(new Date(feita.occurred_at).getTime(), "o historico guarda a hora em que a visita aconteceu, a digitada").toBe(
    new Date(`${hojeSP()}T00:00:00-03:00`).getTime());
  expect((await caso(casoId)).visitas).toBe(1);
  await ger.ctx.close();

  // 4. proposal: really creates the sale in Processos and links it (the owner holds both roles)
  const dono = await comoPessoa(browser, info, "dono");
  await dono.page.goto(`/leads/${casoId}`);
  await dono.page.getByRole("button", { name: "Quer fazer proposta" }).click();
  await dono.page.getByRole("button", { name: "À vista" }).click();
  await dono.page.waitForURL(/\/processos\/novo/);
  for (let i = 0; i < 5 && !(await dono.page.locator("#np-pag-valor").isVisible()); i++) {
    await dono.page.getByRole("button", { name: "Continuar" }).click();
  }
  await dono.page.locator("#np-pag-valor").fill("25000000");
  await dono.page.getByText("À vista", { exact: true }).click();
  await dono.page.getByRole("button", { name: "Continuar" }).click();
  await dono.page.getByText(world.people.corretor.nome, { exact: true }).click();
  await dono.page.getByRole("button", { name: "Registrar proposta" }).click();
  await dono.page.waitForURL(new RegExp(`/leads/${casoId}`), { timeout: 30_000 });
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("proposta");

  // what the database recorded: the sale exists, once, and the lead points at it
  const vinculos = await db(`es_events?stream_id=eq.${casoId}&select=event_type,data&order=version.asc`);
  const processoIds = JSON.stringify(vinculos).match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g) ?? [];
  const reais = await db(`processo_indice?org_id=eq.${org}&processo_id=in.(${[...new Set(processoIds)].join(",")})&select=processo_id,imovel_codigo`);
  expect(reais.length, "a venda criada e ligada ao lead").toBe(1);
  expect(reais[0].imovel_codigo).toBe("CP0005");
  await dono.ctx.close();
});

test("a resposta do registro da proposta se perde na rede e e tentada de novo: uma unica venda, o lead ligado uma vez", async ({ browser }, info) => {
  // The link is IN the create (one write, `proposta_registrada.caso_id`, processos-lead-e-aviso-anuncio): the fault is now the create's own
  // answer lost on the way back. The server wrote the sale; the screen saw a failure; the person clicks again with the SAME key.
  test.setTimeout(480_000);
  const org = world.orgs.a;
  await configurar(ligado());
  await darPapeis("gerencia", ["gerencia"]);
  const lead = await inserirLead({ nome: `Lead ligacao falha ${info.project.name}`, codigo: "CP0006", diasAtras: 2 });
  const casoId = (await casoDoLead(org, lead.id))!;
  const pronto = await comando("gerencia", casoId, "conferir", { situacao: "visitou", corretor_id: world.roster.a[0] });
  expect(pronto.status, pronto.text.slice(0, 200)).toBe(200);
  const antes = (await db(`processo_indice?org_id=eq.${org}&imovel_codigo=eq.CP0006&select=processo_id`)).length;

  const dono = await comoPessoa(browser, info, "dono");
  let perdidas = 0;
  // browser-side fault: the FIRST create reaches the server (and is written) but its answer never reaches the screen
  await dono.page.route("**/api/processos/", async (route) => {
    if (route.request().method() !== "POST" || perdidas++ > 0) return route.continue();
    await route.fetch();
    return route.abort("failed");
  });
  await dono.page.goto(`/leads/${casoId}`);
  await dono.page.getByRole("button", { name: "Quer fazer proposta" }).click();
  await dono.page.getByRole("button", { name: "À vista" }).click();
  await dono.page.waitForURL(/\/processos\/novo/);
  // a lead put at "Já visitou" by `conferir` names no visited property: the form asks for it (sugeridaDaProposta "perguntar")
  await dono.page.locator("#np-imovel-busca").fill("CP0006");
  await dono.page.getByRole("button", { name: /CP0006/ }).click();
  for (let i = 0; i < 5 && !(await dono.page.locator("#np-pag-valor").isVisible()); i++) await dono.page.getByRole("button", { name: "Continuar" }).click();
  await dono.page.locator("#np-pag-valor").fill("25000000");
  await dono.page.getByText("À vista", { exact: true }).click();
  await dono.page.getByRole("button", { name: "Continuar" }).click();
  await dono.page.getByText(world.people.corretor.nome, { exact: true }).click();
  await dono.page.getByRole("button", { name: "Registrar proposta" }).click();
  await expect.poll(() => perdidas, { timeout: 30_000 }).toBe(1);
  // the screen did not see the answer, but the sale exists, once, already linked to its lead
  await expect.poll(async () => (await db(`processo_indice?org_id=eq.${org}&imovel_codigo=eq.CP0006&select=processo_id`)).length, { timeout: 20_000 })
    .toBe(antes + 1);
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("proposta");
  await dono.page.waitForTimeout(1500);
  if (/\/processos\/novo/.test(dono.page.url())) await dono.page.getByRole("button", { name: "Registrar proposta" }).click();   // the person tries again (same key)
  await dono.page.waitForURL(new RegExp(`/leads/${casoId}`), { timeout: 30_000 });
  expect((await db(`processo_indice?org_id=eq.${org}&imovel_codigo=eq.CP0006&select=processo_id`)).length, "nenhuma segunda venda").toBe(antes + 1);
  const ligacoes = (await eventosDo(casoId)).filter((e) => e.event_type === "proposta_vinculada");
  expect(ligacoes.length, "o lead ligado uma vez").toBe(1);
  await dono.ctx.close();
});
