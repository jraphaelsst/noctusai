import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { Page } from "@playwright/test";

export interface Persona { id: string; email: string; password: string; nome: string; org: string; org_role: string }
export interface World {
  supabase_url: string; anon_key: string; service_key: string;
  orgs: Record<string, string>; people: Record<string, Persona>;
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
