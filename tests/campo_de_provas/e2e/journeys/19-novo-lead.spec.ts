import { expect, test } from "@playwright/test";
import { casoDoLead, configurar, darPapeis, dbInsert, eventosDo, hojeSP, telefoneNovo } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { db, world } from "../support/world";

// Lead module, journey 19 -- "NOVO LEAD" THROUGH THE SCREEN: the drawer of the Leads screen -> the assistant BFF (signed assertion) -> social-wiring
// -> the real leads service + the event store. A hand-made lead with name, cell phone, source, property code and the property's captador as the
// broker is created and its case opens at once; a refusal of the server (a property code nobody knows) is WRITTEN in the drawer, on the field,
// and what was typed stays; a number the screen can see is not Brazilian is refused before anything is sent.
// Found 2026-12-09: the drawer's save "did nothing" in production (a 422 with `campos[]` nobody showed) and no journey ever opened this drawer.
// Contract: products/social-wiring/projects/pre-venda-CONTRACT.md § 5a. Invented data only.

const ligado = () => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }],
});

// one property per device (the two projects share one database; (org, codigo, chave) of imovel_corretores is unique). Inside journey 18's block,
// away from the codes it claims (CP0141 desktop, CP0151 phone).
const codigoDe = (projeto: string): string => (projeto === "celular" ? "CP0153" : "CP0143");

/** The national digits a person types (the screen masks them): the invented number of the helper, without the country code. */
const digitosNacionais = (): string => telefoneNovo().replace(/\D/g, "").slice(2);

test.describe.configure({ mode: "serial" });

test("novo lead pela tela: recusa escrita no campo, celular invalido barrado, e o lead com o captador do imovel como corretor", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const org = world.orgs.a;
  const CODIGO = codigoDe(info.project.name);
  const [captador] = world.roster.a;
  const nome = `Lead manual ${info.project.name}`;

  await dbInsert("imovel_corretores", {
    org_id: org, codigo_canonical: CODIGO, chave: "10", vista_corretor_codigo: "10", nome: "Corretor Roster Um", ordem: 0,
    corretor_id: captador, papel: "principal", principal: true, principal_origem: "vista", ativo: true,
  });
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);

  const coord = await comoPessoa(browser, info, "coordenacao");
  const posts: string[] = [];
  coord.page.on("request", (r) => { if (r.method() === "POST" && r.url().includes("/api/pre-venda/leads")) posts.push(r.url()); });
  await coord.page.goto("/leads/todos");
  await coord.page.getByRole("button", { name: "Novo lead" }).click();
  const gaveta = coord.page.getByRole("dialog");
  await expect(gaveta).toBeVisible();

  // 1. a number that is not Brazilian (a mobile without the 9) is refused on the field, nothing is sent
  await gaveta.getByLabel("Nome do cliente").fill(nome);
  await gaveta.getByLabel(/Celular com DDD/).fill("11111111111");
  await gaveta.getByRole("radio", { name: /Meta/ }).click();
  await gaveta.getByRole("button", { name: "Salvar lead" }).click();
  await expect(gaveta.getByText("Digite o celular com DDD.")).toBeVisible();
  expect(posts, "nada foi enviado com um celular que nao existe").toHaveLength(0);

  // 2. a property code nobody knows: the server refuses, and the drawer SAYS so on the field; what was typed stays
  await gaveta.getByLabel(/Celular com DDD/).fill(digitosNacionais());
  await gaveta.getByLabel(/Código do imóvel/).fill("ZZ9999");
  await gaveta.getByRole("button", { name: "Salvar lead" }).click();
  await expect(gaveta.getByText("Não encontrei esse imóvel pelo código.").first()).toBeVisible({ timeout: 20_000 });
  await expect(gaveta.getByLabel(/Código do imóvel/)).toHaveAttribute("aria-invalid", "true");
  await expect(gaveta.getByLabel("Nome do cliente")).toHaveValue(nome);
  expect(posts.length, "a recusa veio do servidor").toBeGreaterThan(0);

  // 3. the real code: its captador is suggested as the broker, and saving opens the case at once
  await gaveta.getByLabel(/Código do imóvel/).fill(CODIGO);
  await expect(gaveta.getByText(/Sugerido: Corretor Roster Um/)).toBeVisible({ timeout: 20_000 });
  await gaveta.getByRole("button", { name: "Salvar lead" }).click();
  await expect(coord.page.getByText(`Lead de ${nome} cadastrado.`)).toBeVisible({ timeout: 20_000 });

  // what the database recorded: the lead, its case (with the captador as broker), the manual event
  const [lead] = await db(`leads?org_id=eq.${org}&cliente_nome=eq.${encodeURIComponent(nome)}&select=id,corretor_id,codigo_imovel`);
  expect(lead, "o lead foi gravado").toBeTruthy();
  expect(lead.codigo_imovel).toBe(CODIGO);
  expect(lead.corretor_id, "o captador do imovel ficou como corretor").toBe(captador);
  const casoId = await casoDoLead(org, lead.id, 20_000, true);
  expect(casoId, "o caso abriu na hora").toBeTruthy();
  const recebido = (await eventosDo(casoId!)).find((e: any) => e.event_type === "lead_recebido");
  expect(recebido?.data.cadastro).toBe("manual");
  expect(recebido?.data.corretor_id).toBe(captador);
  await coord.ctx.close();
});
