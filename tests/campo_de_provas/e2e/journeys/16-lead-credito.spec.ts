import { expect, test } from "@playwright/test";
import { PV, caso, casoDoLead, comando, configurar, darPapeis, eventosDo, hojeSP, inserirLead } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { bff, world } from "../support/world";

// Leads, the credit stage -- the operation's rule, through the screen: when the client wants the property and will pay with financing, the
// credit is approved BEFORE the proposal. Four journeys: financed (waits in "Aprovação de crédito", approved with us, then proposal), refused
// (comes back as cash), already approved in the client's own bank app (straight to the proposal), cash (straight to the proposal). The
// database and the event history are read back after each step; the server refusal of a financed proposal without credit is read through
// the door of the module (the screen never offers it).

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }],
});

async function leadVisitado(nome: string, codigo: string): Promise<string> {
  const lead = await inserirLead({ nome, codigo, diasAtras: 2 });
  const casoId = (await casoDoLead(world.orgs.a, lead.id))!;
  const pronto = await comando("gerencia", casoId, "conferir", { situacao: "visitou", corretor_id: world.roster.a[0] });
  expect(pronto.status, pronto.text.slice(0, 200)).toBe(200);
  return casoId;
}

const tipos = async (casoId: string) => (await eventosDo(casoId)).map((e) => e.event_type as string);

test("financiado: espera na coluna, o credito e aprovado conosco, so entao a proposta", async ({ browser }, info) => {
  test.setTimeout(480_000);
  await configurar(ligado());
  await darPapeis("gerencia", ["gerencia"]);
  const casoId = await leadVisitado(`Lead credito conosco ${info.project.name}`, "CP0016");

  // the other device's lead (same org, same database) may still wait in the column: the count is read before and must grow by this lead only
  const antes = ((await bff("gerencia", "GET", `${PV}/?aba=todos`)).json.contagens.situacoes.credito ?? 0) as number;

  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Quer fazer proposta" }).click();
  await ger.page.getByRole("button", { name: "Financiado" }).click();
  await ger.page.getByRole("button", { name: "Ainda não" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("credito");
  expect(await tipos(casoId)).toContain("credito_pedido");

  // the server refuses a financed proposal while the credit is not approved (the screen never offers it)
  const sem = await comando("gerencia", casoId, "registrar_proposta", { processo_id: "00000000-0000-4000-8000-0000000000c9", forma_pagamento: "financiado" });
  expect(sem.status).toBe(409);
  expect(sem.text).toContain("credito_nao_aprovado");

  // the board shows the column, and the lead is in it
  await ger.page.goto("/leads/todos");
  await ger.page.getByRole("button", { name: "Kanban" }).click();
  await expect(ger.page.getByTestId("quadro-contagem-credito")).toHaveText(String(antes + 1), { timeout: 20_000 });

  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
  await expect(ger.page.getByText("O crédito foi aprovado?").first()).toBeVisible({ timeout: 20_000 });
  await ger.page.getByRole("button", { name: "Crédito aprovado" }).click();
  await expect.poll(async () => (await caso(casoId)).credito_aprovado_origem, { timeout: 20_000 }).toBe("conosco");
  const aprov = (await eventosDo(casoId)).find((e) => e.event_type === "credito_aprovado");
  expect(JSON.stringify(aprov!.data)).toContain(hojeSP());
  await ger.page.reload();
  await expect(ger.page.getByRole("button", { name: "Fazer a proposta" })).toBeVisible({ timeout: 20_000 });
  await ger.ctx.close();
});

test("credito recusado: o cliente vai pagar a vista e o lead volta para Ja visitou", async ({ browser }, info) => {
  test.setTimeout(480_000);
  await configurar(ligado());
  await darPapeis("gerencia", ["gerencia"]);
  const casoId = await leadVisitado(`Lead credito recusado ${info.project.name}`, "CP0017");
  expect((await comando("gerencia", casoId, "pedir_credito", {})).status).toBe(200);

  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Já tenho notícia" }).click();
  await ger.page.getByRole("button", { name: "Crédito recusado" }).click();
  await ger.page.getByRole("radio", { name: "O cliente vai pagar à vista" }).click();
  await ger.page.getByRole("button", { name: "Salvar" }).click();
  await expect.poll(async () => (await caso(casoId)).situacao, { timeout: 20_000 }).toBe("visitou");
  expect(await tipos(casoId)).toContain("credito_recusado");
  await ger.ctx.close();
});

test("credito ja aprovado no app do banco: registra a origem e segue para a proposta", async ({ browser }, info) => {
  test.setTimeout(480_000);
  await configurar(ligado());
  await darPapeis("gerencia", ["gerencia"]);
  const casoId = await leadVisitado(`Lead credito banco ${info.project.name}`, "CP0018");

  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Quer fazer proposta" }).click();
  await ger.page.getByRole("button", { name: "Financiado" }).click();
  await ger.page.getByRole("button", { name: "Já está aprovado no app do banco" }).click();
  await ger.page.waitForURL(/\/processos\/novo/);
  expect((await caso(casoId)).credito_aprovado_origem).toBe("banco");
  expect((await caso(casoId)).situacao, "a etapa nao muda: a proposta e o proximo passo").toBe("visitou");
  await ger.ctx.close();
});

test("a vista: vai direto para a proposta, sem pergunta de credito", async ({ browser }, info) => {
  test.setTimeout(480_000);
  await configurar(ligado());
  await darPapeis("gerencia", ["gerencia"]);
  const casoId = await leadVisitado(`Lead a vista ${info.project.name}`, "CP0019");

  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto(`/leads/${casoId}`);
  await ger.page.getByRole("button", { name: "Quer fazer proposta" }).click();
  await ger.page.getByRole("button", { name: "À vista" }).click();
  await ger.page.waitForURL(/\/processos\/novo/);
  expect((await caso(casoId)).credito_aprovado_origem).toBeNull();
  await ger.ctx.close();
});
