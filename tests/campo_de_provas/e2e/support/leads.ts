import { spawnSync } from "node:child_process";
import { createHash, createPrivateKey, randomUUID, sign } from "node:crypto";
import { resolve } from "node:path";
import { bff, db, world } from "./world";

// ---- writes to the database, for SEEDING INPUTS only (a lead arriving, a due day moved). Outcomes are always read back, never written.
export async function dbInsert<T = any>(table: string, rows: object | object[], schema = "social_wiring"): Promise<T[]> {
  const r = await fetch(`${world.supabase_url}/rest/v1/${table}`, {
    method: "POST",
    headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Content-Profile": schema, "Content-Type": "application/json", Prefer: "return=representation" },
    body: JSON.stringify(rows),
  });
  if (!r.ok) throw new Error(`insert ${table} -> ${r.status} ${await r.text()}`);
  return r.json();
}

/**
 * THE CLOCK SEAM. The running app has no injectable clock, so "the next day" is reached by moving the DUE DAY of a case in the read
 * model (`pre_venda_casos.volta_em`); the lists/tabs compute the task from it. The FICHA does NOT use it (it replays the case's events with the app's own clock), so the screen of one case cannot be time-travelled this way. Left unproven by this: that the event-sourced due day and
 * the read model agree after a rebuild, and any behaviour keyed on the app's own clock (the day roll itself).
 */
export async function vencerHoje(casoId: string): Promise<void> {
  const hoje = new Date().toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" });
  const r = await fetch(`${world.supabase_url}/rest/v1/pre_venda_casos?caso_id=eq.${casoId}`, {
    method: "PATCH",
    headers: { apikey: world.service_key, Authorization: `Bearer ${world.service_key}`, "Content-Profile": "social_wiring", "Content-Type": "application/json" },
    body: JSON.stringify({ volta_em: hoje }),
  });
  if (!r.ok) throw new Error(`vencerHoje ${casoId} -> ${r.status} ${await r.text()}`);
}

export const hojeSP = (plusDays = 0): string => {
  const d = new Date(Date.now() + plusDays * 86_400_000);
  return d.toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" });
};

const b64u = (b: Buffer | string) => Buffer.from(b).toString("base64url");

/**
 * A call straight to social-wiring's door with ANOTHER org's platform token + a signed user assertion (what the BFF does), so row
 * isolation is proven at social-wiring itself with both orgs licensed. `path` is the full path with query.
 */
export async function swDirect(org: "a" | "b", userId: string, orgId: string, method: string, path: string, body?: unknown) {
  const d = world.sw_direct;
  const raw = body === undefined ? "" : JSON.stringify(body);
  const iat = Math.floor(Date.now() / 1000);
  const claims = {
    iss: "assistant-bff", aud: "social-wiring", sub: userId, org: orgId, iat, exp: iat + 30, jti: randomUUID(), aal: 1,
    req: createHash("sha256").update(`${method.toUpperCase()}\n${path}\n${createHash("sha256").update(Buffer.from(raw)).digest("hex")}`).digest("hex"),
  };
  const signingInput = `${b64u(JSON.stringify({ alg: "EdDSA", typ: "JWT", kid: d.kid }))}.${b64u(JSON.stringify(claims))}`;
  const sig = sign(null, Buffer.from(signingInput), createPrivateKey(d.private_pem));
  const r = await fetch(`${d.url}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${org === "a" ? d.token_a : d.token_b}`, "X-Noctus-User-Assertion": `${signingInput}.${b64u(sig)}`,
      "Content-Type": "application/json", ...(method !== "GET" ? { "Idempotency-Key": randomUUID() } : {}),
    },
    body: raw || undefined,
  });
  const text = await r.text();
  let json: any = null;
  try { json = JSON.parse(text); } catch { /* not json */ }
  return { status: r.status, json, text };
}

// ---- the lead module through the REAL door (browser-equivalent BFF calls, one persona at a time)
export const PV = "/api/pre-venda";
const key = () => ({ "Idempotency-Key": randomUUID() });

export async function configurar(conteudo: object): Promise<void> {
  const g = await bff("dono", "GET", `${PV}/configuracao`);
  if (g.status !== 200) throw new Error(`config read: ${g.status} ${g.text.slice(0, 200)}`);
  const p = await bff("dono", "PUT", `${PV}/configuracao`, { versao_base: g.json.data.versao ?? 0, conteudo }, key());
  if (p.status !== 200) throw new Error(`config write: ${p.status} ${p.text.slice(0, 300)}`);
}

export async function darPapeis(role: string, papeis: string[]): Promise<void> {
  const r = await bff("dono", "PUT", `${PV}/equipe/${world.people[role].id}`, { papeis }, key());
  if (r.status !== 200) throw new Error(`equipe ${role}: ${r.status} ${r.text.slice(0, 200)}`);
}

/** One command as `role` (reads the current version first, the way the screen does). */
export async function comando(role: string, casoId: string, cmd: string, campos: object = {}, version?: number) {
  const cur = version ?? (await bff(role, "GET", `${PV}/${casoId}`)).json?.data?.versao;
  return bff(role, "POST", `${PV}/${casoId}/comandos/${cmd}`, { expected_version: cur, ...campos }, key());
}

let seq = 0;
export function telefoneNovo(): string {
  seq += 1;
  const n = (Date.now() % 90_000_000) + 10_000_000 + seq * 7;
  return `+5511 9${String(n).slice(0, 4)}-${String(n).slice(4, 8)}`;
}

export async function origemId(org: string): Promise<string> {
  return (await db(`lead_sources?org_id=eq.${org}&slug=eq.meta&select=id`))[0].id;
}

/** A lead as the Meta form delivers it (a row in `leads`), `diasAtras` days old. */
export async function inserirLead(o: { org?: string; nome: string; telefone?: string; codigo?: string; diasAtras?: number; corretorRoster?: string }) {
  const org = o.org ?? world.orgs.a;
  const quando = new Date(Date.now() - (o.diasAtras ?? 0) * 86_400_000);
  const [lead] = await dbInsert("leads", {
    org_id: org, origem_id: await origemId(org), cliente_nome: o.nome, contato: o.telefone ?? telefoneNovo(), codigo_imovel: o.codigo ?? "CP0005",
    data_entrada: quando.toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" }), created_at: quando.toISOString(), tipo_lead: "novo",
    ...(o.corretorRoster ? { corretor_id: o.corretorRoster } : {}),
  });
  return lead as { id: string; cliente_nome: string; contato_norm: string };
}

/**
 * ONE tick of the intake, through the real entrypoint (the coroutine the `pre_venda_entrada` cron job runs; stack/run_intake.py), in the
 * app's own environment. Journeys use it to avoid waiting a minute per step; the journey `entrada agendada` waits on the real schedule.
 */
export function rodarEntrada(): void {
  const script = resolve(__dirname, "../../stack/run_intake.py");
  const out = spawnSync(process.env.PYTHON ?? "python3", [script], { env: { ...process.env, ...world.sw_env, NOCTUS_SETTINGS_NO_ENV_FILE: "1" }, encoding: "utf8", timeout: 120_000 });
  if (out.status !== 0) throw new Error(`intake tick failed (${out.status}): ${(out.stderr || out.stdout).slice(-1500)}`);
}

/** Opens the case of a lead: runs an intake tick, then waits up to `ms` (default 30 s) for the case. `agendado` = wait on the real cron instead. */
export async function casoDoLead(org: string, leadId: string, ms = 30_000, agendado = false): Promise<string | null> {
  if (!agendado) rodarEntrada();
  const fim = Date.now() + ms;
  while (Date.now() < fim) {
    const r = await db(`pre_venda_leads?org_id=eq.${org}&lead_id=eq.${leadId}&select=caso_id`);
    if (r.length) return r[0].caso_id;
    await new Promise((res) => setTimeout(res, 4000));
  }
  return null;
}

/**
 * Every proposal is born from a lead (social-wiring processos, owner 2026-12-11: `POST /api/processos` without `caso_id` is 422
 * `lead_obrigatorio`). This builds that lead through the lead module's own door, the way the office does it, as `role` (staff):
 * the module switched on if it is off (the rest of its configuration kept), a lead added by hand (`POST /leads`), the broker chosen,
 * a visit held -- the lead stands at "Já visitou", where the screen offers "Quer fazer proposta". `credito` = the client's credit already
 * approved in the bank's app (a financed proposal needs it, `credito_nao_aprovado` otherwise). Returns the lead's case id.
 */
export async function leadParaProposta(o: { nome: string; telefone?: string; credito?: boolean; role?: string }): Promise<string> {
  const role = o.role ?? "dono";
  const g = await bff("dono", "GET", `${PV}/configuracao`);
  if (g.status !== 200) throw new Error(`config read: ${g.status} ${g.text.slice(0, 200)}`);
  if (!g.json.data.ativo) {
    const d = g.json.data;
    const p = await bff("dono", "PUT", `${PV}/configuracao`, { versao_base: d.versao ?? 0, conteudo: { ativo: true, entrada: d.entrada, motivos: d.motivos } }, key());
    if (p.status !== 200) throw new Error(`config write: ${p.status} ${p.text.slice(0, 300)}`);
  }
  const novo = await bff(role, "POST", `${PV}/leads`, { nome: o.nome, telefone: o.telefone ?? telefoneNovo(), origem: "meta" }, key());
  if (novo.status !== 201) throw new Error(`lead novo ${o.nome}: ${novo.status} ${novo.text.slice(0, 300)}`);
  const casoId = novo.json.data.caso_id as string;
  const passos: [string, object][] = [["designar", { corretor_id: world.roster.a[0] }], ["marcar_visita", { data: hojeSP() }], ["visita_resultado", { aconteceu: true }]];
  if (o.credito) passos.push(["credito_ja_aprovado", {}]);
  for (const [cmd, campos] of passos) {
    const r = await comando(role, casoId, cmd, campos);
    if (r.status !== 200) throw new Error(`lead ${o.nome} ${cmd}: ${r.status} ${r.text.slice(0, 300)}`);
  }
  return casoId;
}

/** The proposals a lead's case lists (its `proposta_vinculada` events, the mirror the server writes in the same create). */
export async function propostasDoLead(casoId: string): Promise<string[]> {
  return (await db(`es_events?stream_id=eq.${casoId}&event_type=eq.proposta_vinculada&select=data&order=version.asc`)).map((e) => e.data.processo_id as string);
}

export const caso = async (id: string) => (await db(`pre_venda_casos?caso_id=eq.${id}&select=*`))[0];
export const eventosDo = async (id: string) => await db(`es_events?stream_id=eq.${id}&select=event_type,org_id,version,data&order=version.asc`);
