import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { Page } from "@playwright/test";

export interface Persona { id: string; email: string; password: string; nome: string; org: string; org_role: string }
export interface World {
  supabase_url: string; anon_key: string; service_key: string;
  orgs: Record<string, string>; people: Record<string, Persona>; roster: Record<string, string[]>;
  sw_env: Record<string, string>;
  sw_direct: { token_a: string; token_b: string; kid: string; private_pem: string; url: string };
}

/** The run's world (personas with run-time passwords) written by stack/seed_world.py. */
export const world: World = JSON.parse(
  readFileSync(process.env.CAMPO_WORLD ?? resolve(__dirname, "../../.run/world.json"), "utf8"),
);

/**
 * The real chain a person goes through: GoTrue password sign-in -> core mints the SSO token (and the browser-bind cookie, kept in this
 * browser context) -> the assistant's /sso route redeems it at core. NOT exercised: typing the password in core's own login page
 * (core's frontend is not built in this ground).
 */
export async function entrar(page: Page, role: string): Promise<Persona> {
  const p = world.people[role];
  const si = await fetch(`${world.supabase_url}/auth/v1/token?grant_type=password`, {
    method: "POST", headers: { apikey: world.anon_key, "Content-Type": "application/json" },
    body: JSON.stringify({ email: p.email, password: p.password }),
  });
  if (!si.ok) throw new Error(`sign-in ${role}: ${si.status}`);
  const { access_token } = (await si.json()) as { access_token: string };
  const tk = await page.context().request.post("http://localhost:8000/api/sso/token", {
    headers: { Authorization: `Bearer ${access_token}` }, data: { product_slug: "assistant" },
  });
  if (!tk.ok()) throw new Error(`sso token ${role}: ${tk.status()} ${await tk.text()}`);
  const { sso_token } = (await tk.json()) as { sso_token: string };
  await page.goto(`/sso#token=${sso_token}`);
  await page.waitForURL((u) => !u.pathname.startsWith("/sso"), { timeout: 30_000 });
  return p;
}

/** Read-only look at what the database recorded (PostgREST, service role: this is the test harness, not the product). */
export async function db<T = any>(path: string, schema = "social_wiring"): Promise<T[]> {
  const r = await fetch(`${world.supabase_url}/rest/v1/${path}`, {
    headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Accept-Profile": schema },
  });
  if (!r.ok) throw new Error(`db ${path} -> ${r.status} ${await r.text()}`);
  return r.json();
}

const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g;
export const uuidsIn = (body: unknown): Set<string> => new Set(JSON.stringify(body).match(UUID) ?? []);

/** A person's GoTrue session token (what the browser holds), for driving the BFF API the way the SPA does. */
export async function tokenOf(role: string): Promise<string> {
  const p = world.people[role];
  const r = await fetch(`${world.supabase_url}/auth/v1/token?grant_type=password`, {
    method: "POST", headers: { apikey: world.anon_key, "Content-Type": "application/json" },
    body: JSON.stringify({ email: p.email, password: p.password }),
  });
  if (!r.ok) throw new Error(`sign-in ${role}: ${r.status}`);
  return ((await r.json()) as { access_token: string }).access_token;
}

export const BFF = process.env.CAMPO_BASE_URL ?? "http://localhost:8021";

/** One BFF call as `role` (no role = no credentials at all). Returns status + parsed body + elapsed ms. */
export async function bff(role: string | null, method: string, path: string, body?: unknown, headers: Record<string, string> = {}) {
  const h: Record<string, string> = { "Content-Type": "application/json", ...headers };
  if (role) h.Authorization = `Bearer ${await tokenOf(role)}`;
  const t0 = performance.now();
  const r = await fetch(`${BFF}${path}`, { method, headers: h, body: body === undefined ? undefined : JSON.stringify(body) });
  const ms = performance.now() - t0;
  const text = await r.text();
  let json: any = null;
  try { json = JSON.parse(text); } catch { /* not json */ }
  return { status: r.status, json, text, ms };
}
