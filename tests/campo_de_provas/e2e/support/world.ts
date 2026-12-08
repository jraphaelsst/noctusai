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

/** Sign in through the real login form (GoTrue underneath), the way a person does. */
export async function entrar(page: Page, role: string): Promise<Persona> {
  const p = world.people[role];
  await page.goto("/login");
  await page.getByLabel(/e-?mail/i).fill(p.email);
  await page.getByLabel(/senha/i).first().fill(p.password);
  await page.getByRole("button", { name: /entrar|acessar|login/i }).click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"), { timeout: 30_000 });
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
