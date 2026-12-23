import { execFileSync } from "node:child_process";
/** What every journey needs: the world, people at a screen of a given size, dates of the clinic, and the ears for what goes wrong. */
import { readFileSync } from "node:fs";
import path from "node:path";

import { expect, type Browser, type BrowserContext, type Page } from "@playwright/test";

interface Pessoa { id: string; email: string; senha: string; nome: string; org: string }
interface Mundo {
  url: { supabase: string; core: string; clinica: string; paciente: string };
  publishable: string;
  dsn: string;
  /** Every GET route of the clinic's app. */
  leituras_clinica: string[];
  equipe: Record<"dona" | "admin" | "terapeuta" | "outra" | "suporte", Pessoa>;
}
export const mundo: Mundo = JSON.parse(readFileSync(process.env.MUNDO ?? "", "utf-8"));
export const { clinica: CLINICA, paciente: PACIENTE, supabase: SUPABASE } = mundo.url;

export const TELA = { celular: { width: 360, height: 640 }, computador: { width: 1366, height: 768 }, clinicaCelular: { width: 390, height: 844 } } as const;
const FOTOS = path.join(path.dirname(process.env.MUNDO ?? ""), "fotos");
export const foto = (page: Page, nome: string, inteira = false) => page.screenshot({ path: path.join(FOTOS, `${nome}.png`), fullPage: inteira });

// ---- dates of the clinic ------------------------------------------------------------------------------
const FUSO = "America/Sao_Paulo";
/** `YYYY-MM-DD`, `n` days from today in the clinic's zone. */
export function dia(n: number): string {
  const hoje = new Intl.DateTimeFormat("en-CA", { timeZone: FUSO }).format(new Date());
  return new Date(Date.parse(`${hoje}T12:00:00Z`) + n * 86_400_000).toISOString().slice(0, 10);
}
/** "sexta-feira, 25 de dezembro" */
export const porExtenso = (ymd: string) => new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC", weekday: "long", day: "numeric", month: "long" }).format(new Date(`${ymd}T12:00:00Z`));

// ---- what must never happen on a screen ----------------------------------------------------------------
export class Ouvidos {
  /** Refused by an enforced policy. */
  readonly csp: string[] = [];
  /** Only reported: the clinic's app runs its policy in report mode. */
  readonly cspRelatada: string[] = [];
  readonly erros: string[] = [];
  readonly respostas: string[] = [];
  async escutar(contexto: BrowserContext, quem: string): Promise<void> {
    await contexto.exposeBinding("__violacao", (_f, texto: string) => void (texto.startsWith("enforce ") ? this.csp : this.cspRelatada).push(`${quem}: ${texto}`));
    await contexto.addInitScript(() => {
      document.addEventListener("securitypolicyviolation", (e) => (window as unknown as { __violacao(t: string): void }).__violacao(`${e.disposition} ${e.effectiveDirective} ${e.blockedURI} ${e.sourceFile}`));
    });
    contexto.on("weberror", (e) => this.erros.push(`${quem}: ${e.error().message}`));
    contexto.on("response", (r) => {
      if (r.status() >= 500 || (r.status() === 404 && r.url().includes("/api/"))) this.respostas.push(`${quem}: ${r.status()} ${r.request().method()} ${r.url()}`);
    });
  }
}

export async function abrir(browser: Browser, ouvidos: Ouvidos, quem: string, tela: { width: number; height: number }): Promise<Page> {
  const celular = tela.width < 600;
  const contexto = await browser.newContext({ viewport: tela, hasTouch: celular, isMobile: celular, permissions: ["clipboard-read", "clipboard-write"] });
  await ouvidos.escutar(contexto, quem);
  return contexto.newPage();
}

/**
 * A member of the team, through the chain production uses: password at the auth service -> core mints the one-use pass (and the
 * cookie that binds it to this browser) -> the clinic's app redeems it at core. Only typing in core's own page is left out.
 */
export async function entrarNaClinica(browser: Browser, ouvidos: Ouvidos, quem: keyof Mundo["equipe"], tela: { width: number; height: number } = TELA.computador): Promise<Page> {
  const page = await abrir(browser, ouvidos, quem, tela);
  const { email, senha } = mundo.equipe[quem];
  const { access_token } = await entrarNoServidor(email, senha);
  const passe = await page.context().request.post(`${mundo.url.core}/api/sso/token`, { headers: { Authorization: `Bearer ${access_token}` }, data: { product_slug: "nosnolimiar" } });
  if (!passe.ok()) throw new Error(`core refused the pass of ${quem}: ${passe.status()} ${await passe.text()}`);
  await page.goto(`${CLINICA}/sso#token=${(await passe.json()).sso_token}`);
  await page.waitForURL((u) => !u.pathname.startsWith("/sso"));
  return page;
}

/** A session straight from the auth service, for the direct API calls. */
export async function entrarNoServidor(email: string, senha: string): Promise<{ access_token: string }> {
  const r = await fetch(`${SUPABASE}/auth/v1/token?grant_type=password`, {
    method: "POST", headers: { "Content-Type": "application/json", apikey: mundo.publishable }, body: JSON.stringify({ email, password: senha }),
  });
  if (!r.ok) throw new Error(`sign-in of ${email}: ${r.status} ${await r.text()}`);
  return r.json();
}

/** The last message the local auth server "sent" to this address. */
export async function linkDoEmail(email: string, tipo: "signup" | "recovery"): Promise<string> {
  const caixa = (await (await fetch(`${SUPABASE}/_caixa`)).json()) as { para: string; tipo: string; link: string }[];
  const achado = caixa.filter((m) => m.para === email && m.tipo === tipo).at(-1);
  if (!achado) throw new Error(`no ${tipo} e-mail for ${email}`);
  return achado.link;
}

/** The access token of the session this patient's browser holds right now. */
export const tokenDoNavegador = (page: Page): Promise<string> => page.evaluate(() => JSON.parse(localStorage.getItem("entre-sessoes.auth")!).access_token);

/** What the database really stores, read as its superuser: one JSON text per row. */
export const guardadoNoBanco = (sql: string): string => execFileSync("psql", [mundo.dsn, "-X", "-A", "-t", "-c", sql], { encoding: "utf8" }).trim();

/** No sideways scroll and nothing wider than the screen. */
export async function semRolagemLateral(page: Page): Promise<void> {
  const [largura, tela] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  expect(largura, `horizontal scroll at ${page.url()}`).toBeLessThanOrEqual(tela);
}

/** A direct call to an API with a given bearer (or none). */
export async function chamar(base: string, metodo: string, rota: string, token?: string, corpo?: unknown): Promise<{ status: number; corpo: any }> {
  const r = await fetch(`${base}${rota}`, {
    method: metodo,
    headers: { ...(token && { Authorization: `Bearer ${token}` }), ...(corpo !== undefined && { "Content-Type": "application/json" }) },
    body: corpo === undefined ? undefined : JSON.stringify(corpo),
  });
  const texto = await r.text();
  return { status: r.status, corpo: texto.startsWith("{") || texto.startsWith("[") ? JSON.parse(texto) : texto };
}

/** Every single-word label keeps its word whole: one line each, even in the bold of a ticked choice. */
export async function palavrasInteiras(page: Page): Promise<void> {
  const partidas = await page.locator(".opcao span").evaluateAll((os) => os.filter((o) => {
    const r = document.createRange();
    r.selectNodeContents(o);
    return !o.textContent!.trim().includes(" ") && new Set([...r.getClientRects()].map((c) => Math.round(c.top))).size > 1;
  }).map((o) => o.textContent));
  expect(partidas, "words broken in the middle").toEqual([]);
}
