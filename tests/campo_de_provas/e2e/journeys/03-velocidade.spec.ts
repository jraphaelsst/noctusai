import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test } from "@playwright/test";
import { BFF, bff, tokenOf, world } from "../support/world";

// Speed. CI timing is NOT production timing: a shared 2-core runner, one Postgres, cold JIT. So:
//  * DB round trips (deterministic) are the strict gate -- growth with page size is an N+1, and N+1 is a bug on any hardware.
//  * wall-clock is compared with deploy/fleet/latency-budgets.json x TOLERANCE (default 4): it catches clear breaches, not noise.
// The production verdict still comes only from noctus.dev.latency_report on live traffic.

const BUDGETS = JSON.parse(readFileSync(resolve(__dirname, "../../../../deploy/fleet/latency-budgets.json"), "utf8"));
const TOLERANCE = Number(process.env.CAMPO_TIMING_TOLERANCE ?? 1.5);

function xacts(): number {
  const out = execFileSync("psql", ["-h", "127.0.0.1", "-p", "54322", "-U", "postgres", "-d", "postgres", "-Atc",
    "select xact_commit + xact_rollback from pg_stat_database where datname = 'postgres'"], { env: { ...process.env, PGPASSWORD: "postgres" } });
  return Number(out.toString().trim());
}

/** Round trips of ONE call, as the minimum over several (background ticks of the stack only ever ADD to a sample). */
async function roundTrips(path: string, role: string): Promise<number> {
  const token = await tokenOf(role);
  const call = () => fetch(`${BFF}${path}`, { headers: { Authorization: `Bearer ${token}` } });
  expect((await call()).status).toBe(200); // warm
  const amostras: number[] = [];
  for (let i = 0; i < 6; i++) {
    const before = xacts() + 1; // +1: the measuring transaction itself
    const r = await call();
    await r.text();
    amostras.push(xacts() - before);
  }
  return Math.min(...amostras);
}

test.describe("velocidade (volume real)", () => {
  test("a lista nao faz uma ida ao banco por caso (N+1)", async () => {
    const pequena = await roundTrips("/api/processos/?limit=3", "dono");
    const grande = await roundTrips("/api/processos/?limit=60", "dono");
    console.log(`idas ao banco: limit=3 -> ${pequena}, limit=60 -> ${grande}`);
    // 57 more rows must not cost 57 more round trips; a small constant slack absorbs background ticks of the stack
    expect(grande - pequena, "crescimento das idas ao banco com o tamanho da pagina").toBeLessThanOrEqual(8);
  });

  test("lista: p95 dentro do orcamento de leitura (com tolerancia de CI)", async () => {
    const tempos: number[] = [];
    await bff("dono", "GET", "/api/processos/?limit=30");
    for (let i = 0; i < 15; i++) tempos.push((await bff("dono", "GET", "/api/processos/?limit=30")).ms);
    tempos.sort((a, b) => a - b);
    const p95 = tempos[Math.ceil(tempos.length * 0.95) - 1];
    const orcamento = BUDGETS.budgets_p95_ms.read * TOLERANCE;
    console.log(`lista p95=${p95.toFixed(0)}ms (CI) vs orcamento de producao ${BUDGETS.budgets_p95_ms.read}ms x ${TOLERANCE} = ${orcamento}ms`);
    expect(p95, "p95 da lista (tempo de CI, nao de producao)").toBeLessThan(orcamento);
  });

  test("pagina do app: carrega a lista com volume sem estourar o tempo (tempo de CI)", async ({ page }) => {
    const { entrar } = await import("../support/world");
    await entrar(page, "dono");
    const t0 = Date.now();
    await page.goto("/processos/todos"); // the module opens on "Para fazer" (own tasks) now; "Todos" is the full list (limit 30)
    await expect(page.locator('a[href^="/processos/"]').first()).toBeVisible({ timeout: 20_000 });
    await expect.poll(() => page.locator('a[href^="/processos/"]').count(), { message: "linhas da lista com volume", timeout: 15_000 }).toBeGreaterThan(20);
    const ms = Date.now() - t0;
    console.log(`/processos pronto em ${ms}ms (CI)`);
    expect(ms).toBeLessThan(15_000);
    expect(world.orgs.a).toBeTruthy();
  });
});
