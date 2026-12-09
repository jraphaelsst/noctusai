import { expect, test } from "@playwright/test";
import { PV, caso, casoDoLead, comando, configurar, darPapeis, dbInsert, eventosDo, hojeSP, inserirLead, vencerHoje } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { bff, db, world } from "../support/world";

// Lead module, journey 8 -- THE FICHA OF A CAMPAIGN LEAD: the reference apart from the title, the campaign answers filled in and labelled,
// the property's captador and who the case waits under, a person's own answer winning, the two small icons (next date, next step) changed
// through the screen and read back from the database + history, the standard step restoring the standard wording, a role without the
// right unable to change them, a lead whose property is not in Vista, and the broker drawer starting on the captador.
// Contract: products/social-wiring/projects/pre-venda-CONTRACT.md § 5b. Invented data only.

const ligado = (extra: object = {}) => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"], ...extra },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }],
});

// one property per device: the two projects share one database, and (org, codigo, chave) of imovel_corretores is unique
const codigoDe = (projeto: string): string => (projeto === "celular" ? "CP0022" : "CP0021");

test.describe.configure({ mode: "serial" });

test("lead de campanha: referencia a parte, respostas da campanha, captador, responsavel, icones de data e passo, e quem nao pode", async ({ browser }, info) => {
  test.setTimeout(480_000);
  const org = world.orgs.a;
  const CODIGO = codigoDe(info.project.name);
  const [captador, , responsavel] = world.roster.a;

  // the property's main broker as the intake stored it (named by Vista) -> a roster broker
  await dbInsert("imovel_corretores", {
    org_id: org, codigo_canonical: CODIGO, chave: "10", vista_corretor_codigo: "10", nome: "Corretor Roster Um", ordem: 0,
    corretor_id: captador, papel: "principal", principal: true, principal_origem: "vista", ativo: true,
  });
  await configurar(ligado({ responsavel_id: responsavel }));
  await darPapeis("coordenacao", ["coordenacao"]);
  await darPapeis("gerencia", ["gerencia"]);

  // a campaign lead (the Meta form answers live on the lead row)
  const nome = `Lead de campanha ${info.project.name}`;
  const lead = await inserirLead({ nome, codigo: CODIGO });
  const patch = await fetch(`${world.supabase_url}/rest/v1/leads?id=eq.${lead.id}`, {
    method: "PATCH",
    headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Content-Profile": "social_wiring", "Content-Type": "application/json" },
    body: JSON.stringify({ qualificacao_form: { orcamento_texto: "Até R$ 900 mil", fase_compra_texto: "Pesquisando" } }),
  });
  expect(patch.ok, "formulario da campanha gravado").toBe(true);
  const casoId = (await casoDoLead(org, lead.id))!;
  expect(casoId, "o intake abriu o caso").toBeTruthy();
  const antes = (await eventosDo(casoId)).length;

  // 1. coordination opens the ficha: reference apart, campaign answers, captador, responsavel
  const coord = await comoPessoa(browser, info, "coordenacao");
  await coord.page.goto(`/leads/${casoId}`);
  await expect(coord.page.getByTestId("referencia").first()).toHaveText(CODIGO, { timeout: 20_000 });
  const agora = coord.page.getByTestId("agora");
  await expect(agora.getByText("Captador").locator("xpath=following-sibling::*[1]")).toContainText("Corretor Roster Um");
  await expect(agora.getByText("Responsável").locator("xpath=following-sibling::*[1]")).toContainText("Corretor Roster Tres");
  await coord.page.getByRole("tab", { name: "Cliente" }).click();
  const campanha = coord.page.getByTestId("perfil-campanha");
  await expect(campanha).toContainText("Até R$ 900 mil");
  await expect(coord.page.getByText("Como chegou").locator("xpath=following-sibling::*[1]")).toContainText("Meta (formulario)");
  expect((await eventosDo(casoId)).length, "ler a ficha nao grava nada").toBe(antes);
  await coord.page.getByRole("tab", { name: "Resumo" }).click();

  // 2. the manual-choice drawer starts on the captador; confirming sends it
  await coord.page.getByRole("button", { name: "Escolher o corretor" }).click();
  await expect(coord.page.getByRole("radio", { name: /Corretor Roster Um/ })).toHaveAttribute("aria-checked", "true");
  await coord.page.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("com_corretor");
  expect((await caso(casoId)).corretor_id, "ficou com o captador").toBe(captador);
  await coord.ctx.close();

  // 3. a person's own answer wins over the campaign (and the campaign never overwrites it)
  const salvou = await comando("coordenacao", casoId, "salvar_perfil", { campos: { faixa_valor: "Até R$ 700 mil" } });
  expect(salvou.status, salvou.text.slice(0, 200)).toBe(200);
  const ficha = await bff("gerencia", "GET", `${PV}/${casoId}`);
  expect(ficha.json.data.perfil.faixa_valor).toBe("Até R$ 700 mil");
  expect(ficha.json.data.perfil_campanha.faixa_valor, "a campanha nao repete o que a pessoa respondeu").toBeUndefined();

  // 4. management changes the next date and the next step by the icons
  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Mudar a próxima data" }).click();
  await ger.page.getByRole("button", { name: "Outro dia" }).click();
  await ger.page.locator('input[type="date"]').fill(hojeSP(3));
  await ger.page.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).volta_em, { timeout: 20_000 }).toBe(hojeSP(3));
  expect((await caso(casoId)).situacao, "mudar a data nao muda a etapa").toBe("com_corretor");

  await ger.page.getByRole("button", { name: "Escrever o próximo passo" }).click();
  await ger.page.getByRole("dialog").getByRole("textbox").fill("Mandar a planta do imovel pelo WhatsApp do corretor");
  await ger.page.getByRole("button", { name: "Salvar" }).click();
  await expect(ger.page.getByTestId("passo-livre")).toContainText("Mandar a planta", { timeout: 20_000 });
  expect((await caso(casoId)).situacao, "o texto livre nao muda a etapa").toBe("com_corretor");
  const tipos = (await eventosDo(casoId)).map((e) => e.event_type).join(",");
  expect(tipos).toMatch(/retorno_remarcado/);
  expect(tipos).toMatch(/proximo_passo_escrito/);
  expect(JSON.stringify((await eventosDo(casoId)).map((e) => e.data)), "o texto mora no dossie, nao no evento").not.toContain("Mandar a planta");

  // the standard buttons stay exactly the same
  await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
  await expect(ger.page.getByRole("button", { name: "Visita marcada" })).toBeVisible();

  // the free wording is on the list row too
  await vencerHoje(casoId);                                   // the clock seam: the due day arrives, the row carries the task
  // find the lead by its own name (the volume journey leaves 100+ leads, this one is not on the first page of an unfiltered list)
  const lista = await bff("gerencia", "GET", `${PV}/?aba=tarefas&q=${encodeURIComponent(nome)}`);
  expect(lista.status, lista.text.slice(0, 200)).toBe(200);
  const linha = (lista.json.itens as { id: string; tarefa: string | null }[]).find((i) => i.id === casoId);
  expect(linha, "o caso aparece nas tarefas da gerencia").toBeTruthy();
  expect(linha!.tarefa, "a linha da lista traz o passo livre").toContain("Mandar a planta");
  await ger.ctx.close();

  // 5. a standard step restores the standard wording
  const visita = await comando("gerencia", casoId, "marcar_visita", { data: hojeSP(4) });
  expect(visita.status, visita.text.slice(0, 200)).toBe(200);
  const depois = await bff("gerencia", "GET", `${PV}/${casoId}`);
  expect(depois.json.data.passo_livre ?? null, "voltou ao passo padrao").toBeNull();
  expect(JSON.stringify(depois.json.data.tarefa ?? "")).not.toContain("Mandar a planta");

  // 6. who may not: the coordinator cannot change the date of a case already with a broker (strict 403); a member without a role neither
  const novoDia = await comando("coordenacao", casoId, "remarcar", { volta_em: hojeSP(6) });
  expect(novoDia.status).toBe(403);
  const leitor = await comando("posvenda", casoId, "definir_passo", { texto: "x" });          // admin: reads only
  expect(leitor.status).toBe(403);
  expect(leitor.json?.code).toBe("papel_insuficiente");
  expect((await comando("posvenda", casoId, "remarcar", { volta_em: hojeSP(6) })).status).toBe(403);
  // a date in the past is refused with a clear answer
  const passada = await comando("gerencia", casoId, "remarcar", { volta_em: hojeSP(-2) });
  expect(passada.status).toBe(422);
});

test("lead cujo imovel nao esta no Vista (lancamento): mostra o nome, sem referencia, sem captador, sem erro", async ({ browser }, info) => {
  test.setTimeout(240_000);
  const org = world.orgs.a;
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  const lead = await inserirLead({ nome: `Lead lancamento ${info.project.name}`, codigo: "Residencial Aurora" });
  const casoId = (await casoDoLead(org, lead.id))!;
  expect(casoId).toBeTruthy();

  const r = await bff("coordenacao", "GET", `${PV}/${casoId}`);
  expect(r.status).toBe(200);
  expect(r.json.data.captador ?? null).toBeNull();
  expect(r.json.data.imovel?.titulo).toBe("Residencial Aurora");
  expect(r.json.data.imovel?.referencia ?? null).toBeNull();

  const coord = await comoPessoa(browser, info, "coordenacao");
  await coord.page.goto(`/leads/${casoId}`);
  await expect(coord.page.getByText("Residencial Aurora").first()).toBeVisible({ timeout: 20_000 });
  await expect(coord.page.getByTestId("referencia")).toHaveCount(0);
  await expect(coord.page.getByText(/não foi possível|erro/i)).toHaveCount(0);
  await coord.ctx.close();
  expect((await db(`pre_venda_casos?caso_id=eq.${casoId}&select=situacao`))[0].situacao).toBe("novo");
});
