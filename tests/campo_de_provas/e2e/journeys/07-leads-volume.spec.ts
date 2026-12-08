import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test } from "@playwright/test";
import { PV, casoDoLead, configurar, darPapeis, hojeSP, inserirLead, rodarEntrada } from "../support/leads";
import { comoPessoa } from "../support/pessoas";
import { BFF, bff, db, tokenOf, world } from "../support/world";

// Lead module, journey 4 (volume): ~100 leads through intake -> list / kanban / search on the screen, and speed (CI timing, round trips).

const BUDGETS = JSON.parse(readFileSync(resolve(__dirname, "../../../../deploy/fleet/latency-budgets.json"), "utf8"));
const TOLERANCE = Number(process.env.CAMPO_TIMING_TOLERANCE ?? 1.5);
const xacts = () => Number(execFileSync("psql", ["-h", "127.0.0.1", "-p", "54322", "-U", "postgres", "-d", "postgres", "-Atc",
  "select xact_commit + xact_rollback from pg_stat_database where datname = 'postgres'"], { env: { ...process.env, PGPASSWORD: "postgres" } }).toString().trim());

test("100 leads: lista, kanban e busca na tela; sem N+1 e dentro do orcamento (tempo de CI)", async ({ browser }, info) => {
  test.setTimeout(900_000);
  const org = world.orgs.a;
  await configurar({
    ativo: true, entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
    motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }],
  });
  await darPapeis("gerencia", ["gerencia"]);
  const tag = `vol${Date.now() % 100000}${info.project.name[0]}`;
  const ultimos = [];
  for (let i = 0; i < 100; i++) ultimos.push(await inserirLead({ nome: `Volume ${tag} ${String(i).padStart(3, "0")}${i === 7 ? " Nome Muito Comprido De Cliente Para Quebrar Linha" : ""}`, codigo: `CP${String((i % 39) + 1).padStart(4, "0")}`, diasAtras: i % 9 === 0 ? 2 : 0 }));
  rodarEntrada(); rodarEntrada(); // 50 leads per tick: two ticks open all 100
  for (const l of [ultimos[0], ultimos[50], ultimos[99]]) expect(await casoDoLead(org, l.id, 20_000), "intake do volume").toBeTruthy();
  await expect.poll(async () => (await db(`pre_venda_leads?org_id=eq.${org}&select=lead_id&limit=1000`)).length, { timeout: 300_000 }).toBeGreaterThanOrEqual(100);

  // list through the real door: counts and paging
  const lista = await bff("gerencia", "GET", `${PV}/?aba=todos&limit=100`);
  expect(lista.status, lista.text.slice(0, 200)).toBe(200);
  expect(lista.json.contagens.abas.todos).toBeGreaterThanOrEqual(100);
  const pag = await bff("gerencia", "GET", `${PV}/?aba=todos&limit=30`);
  expect(pag.json.itens.length).toBe(30);
  expect(pag.json.cursor, "ha mais paginas").toBeTruthy();
  const q = await bff("gerencia", "GET", `${PV}/?aba=todos&q=${encodeURIComponent(`${tag} 042`)}`);
  expect(q.json.itens.length, "busca por nome").toBe(1);

  // the screen: list, search, kanban
  const ger = await comoPessoa(browser, info, "gerencia");
  await ger.page.goto("/leads/todos");
  await expect(ger.page.locator('a[href^="/leads/"]').first()).toBeVisible({ timeout: 30_000 });
  await ger.page.getByLabel("Procurar cliente, telefone ou imóvel").fill(`${tag} 042`);
  await expect(ger.page.getByText(`Volume ${tag} 042`).first()).toBeVisible({ timeout: 20_000 });
  await ger.page.getByLabel("Procurar cliente, telefone ou imóvel").fill("");
  await ger.page.getByRole("button", { name: "Kanban" }).click();
  await expect(ger.page.getByText("Novo", { exact: true }).first()).toBeVisible({ timeout: 20_000 });
  await ger.ctx.close();

  // speed: round trips do not grow with the page (N+1), wall clock against the production read budget x a tight tolerance
  const token = await tokenOf("gerencia");
  const chamar = (p: string) => fetch(`${BFF}${PV}/${p}`, { headers: { Authorization: `Bearer ${token}` } });
  const idas = async (p: string) => {
    expect((await chamar(p)).status).toBe(200);
    const a: number[] = [];
    for (let i = 0; i < 6; i++) { const antes = xacts() + 1; await (await chamar(p)).text(); a.push(xacts() - antes); }
    return Math.min(...a);
  };
  const pequena = await idas("?aba=todos&limit=3");
  const grande = await idas("?aba=todos&limit=100");
  console.log(`leads idas ao banco: limit=3 -> ${pequena}, limit=100 -> ${grande}`);
  expect(grande - pequena, "crescimento das idas ao banco com o tamanho da pagina (N+1)").toBeLessThanOrEqual(8);
  const t: number[] = [];
  for (let i = 0; i < 15; i++) { const t0 = performance.now(); await (await chamar("?aba=todos&limit=30")).text(); t.push(performance.now() - t0); }
  t.sort((a, b) => a - b);
  const p95 = t[Math.ceil(t.length * 0.95) - 1];
  console.log(`leads lista p95=${p95.toFixed(0)}ms (CI) vs orcamento ${BUDGETS.budgets_p95_ms.read}ms x ${TOLERANCE}`);
  expect(p95, "p95 da lista de leads (tempo de CI, nao de producao)").toBeLessThan(BUDGETS.budgets_p95_ms.read * TOLERANCE);
});
