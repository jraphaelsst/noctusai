import { expect, test } from "@playwright/test";
import { caso, casoDoLead, comando, configurar, darPapeis, eventosDo, hojeSP, inserirLead } from "../support/leads";
import { irParaAba, vista } from "../support/kanban";
import { comoPessoa } from "../support/pessoas";
import { world } from "../support/world";

// Lead module, journey 20 -- "ENCERRAR PELO CARTAO": the coordination (who may now close a lead) opens the "⋯" menu of a card on the Leads
// board, chooses a ready-made reason and writes an observation; "Outro" makes the observation mandatory (on the screen AND at the server);
// the lead leaves the board at once and shows in "Encerrados" with the reason. Owner request 2026-12-09. Invented data only.

const MOTIVOS = [
  { chave: "comprou_outra_imobiliaria", rotulo: "Comprou com outra imobiliária" },
  { chave: "comprou_direto_proprietario", rotulo: "Comprou direto com o proprietário" },
  { chave: "sem_credito", rotulo: "Sem crédito aprovado" },
  { chave: "desistiu", rotulo: "Desistiu de comprar" },
  { chave: "fora_do_perfil", rotulo: "Fora do perfil (preço/região)" },
  { chave: "nunca_respondeu", rotulo: "Nunca respondeu" },
  { chave: "contato_invalido", rotulo: "Contato inválido" },
  { chave: "duplicado", rotulo: "Duplicado" },
  { chave: "outro", rotulo: "Outro" },
];

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: MOTIVOS,
});

test.describe.configure({ mode: "serial" });

test("a coordenacao encerra um lead pelo menu do cartao: motivo + observacao, 'Outro' exige a observacao, e o lead vai para Encerrados com o motivo", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const org = world.orgs.a;
  const nome = `Lead encerrar ${info.project.name}`;
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  const lead = await inserirLead({ nome, codigo: "CP0007", diasAtras: 1 });
  const casoId = (await casoDoLead(org, lead.id))!;
  expect(casoId, "o caso abriu").toBeTruthy();

  const coord = await comoPessoa(browser, info, "coordenacao");
  const { page } = coord;
  await page.goto("/leads/todos");
  await vista(page, "Kanban");
  // the list shows the newest 30 leads and other journeys leave many: find ours by its name
  await page.getByRole("searchbox", { name: /Procurar cliente/ }).fill(nome);
  const cartao = page.locator(`[data-kanban-card-id="${casoId}"]`);
  await expect(cartao).toBeVisible({ timeout: 30_000 });

  // the menu opens the drawer and never the lead page
  await cartao.getByTestId("menu-cartao").click();
  await expect(page).toHaveURL(/\/leads\/todos/);
  await page.getByTestId("menu-cartao-encerrar").click();
  const gaveta = page.getByRole("dialog");
  await expect(gaveta).toBeVisible();
  await expect(page).toHaveURL(/\/leads\/todos/);
  await expect(gaveta.getByText("Por que está encerrando?")).toBeVisible();
  for (const m of MOTIVOS) await expect(gaveta.getByRole("radio", { name: m.rotulo })).toBeVisible();
  await expect(gaveta.getByLabel("Observação (opcional)")).toBeVisible();

  // "Outro" -> the observation becomes mandatory and Encerrar stays blocked until it is written
  await gaveta.getByRole("radio", { name: "Outro" }).click();
  await expect(gaveta.getByLabel("Observação (obrigatória)")).toBeVisible();
  await expect(gaveta.getByRole("button", { name: "Encerrar", exact: true })).toBeDisabled();
  expect((await caso(casoId)).situacao, "nada foi encerrado ainda").not.toBe("encerrado");

  // the server refuses it too (the screen is not the only guard)
  const crua = await comando("coordenacao", casoId, "encerrar", { motivo_chave: "outro" });
  expect(crua.status).toBe(422);
  expect(crua.json?.code).toBe("observacao_obrigatoria");

  // a ready-made reason + the optional observation
  await gaveta.getByRole("radio", { name: "Desistiu de comprar" }).click();
  await expect(gaveta.getByLabel("Observação (opcional)")).toBeVisible();
  await gaveta.getByLabel("Observação (opcional)").fill("Mudou de cidade");
  await gaveta.getByRole("button", { name: "Encerrar", exact: true }).click();

  // the lead leaves the open board at once
  await expect(page.getByText("Atendimento encerrado.")).toBeVisible({ timeout: 20_000 });
  await expect(page.locator(`[data-kanban-card-id="${casoId}"]`)).toHaveCount(0);

  // what the database recorded
  expect((await caso(casoId)).situacao).toBe("encerrado");
  const ev = (await eventosDo(casoId)).find((e: any) => e.event_type === "caso_encerrado");
  expect(ev?.data.motivo_chave).toBe("desistiu");

  // and Encerrados shows it with the reason
  await irParaAba(page, "encerrados");
  await page.getByRole("searchbox", { name: /Procurar cliente/ }).fill(nome);
  const noEncerrados = page.locator(`[data-kanban-card-id="${casoId}"]`);
  await expect(noEncerrados).toBeVisible({ timeout: 20_000 });
  await expect(noEncerrados).toContainText("Desistiu de comprar");
  await coord.ctx.close();
});
