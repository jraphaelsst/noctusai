import { createHmac, randomUUID } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { BFF, db, tokenOf, world } from "./world";

// The sale in Processos driven the way the screens drive it: read the ficha's `passos_possiveis` (what THIS caller may do now), build the
// body from each item's `pede` (key, type, where it goes, options, default) and send it through the assistant BFF. No knowledge of the pack
// beyond the happy-path order, which the product itself ships (passos.py CAMINHO_FELIZ). Port of social-wiring's tests/.../jornada.py.

export const PR = "/api/processos";
const FELIZ: Record<string, string[]> = {
  documentos: ["documentos_solicitados", "documentos_completos", "certidoes_emitidas", "documentos_aprovados_pelo_juridico"],
  contrato: ["minuta_enviada_para_aprovacao", "minuta_aprovada", "minuta_enviada_as_partes", "ccv_enviado_para_assinatura", "ccv_assinado"],
  sinal: ["sinal_pago"],
  financiamento: ["simulacao_realizada", "analise_de_credito_iniciada", "credito_aprovado", "vistoria_agendada", "laudo_emitido", "analise_juridica_iniciada",
    "analise_juridica_concluida", "contrato_banco_enviado_ao_banco", "contrato_banco_em_analise_pelo_banco", "contrato_banco_aprovado", "itbi_guia_emitida",
    "itbi_pagamento_aguardado", "itbi_pago", "assinatura_banco_agendada", "contrato_banco_assinado"],
  escritura: ["minuta_da_escritura_recebida", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "escritura_agendada", "escritura_assinada"],
  registro: ["registro_protocolado", "registro_emolumentos_pagos", "registro_concluido"],
  encerramento: ["vendedor_pago", "chaves_agendadas", "chaves_entregues", "nota_fiscal_solicitada", "nota_fiscal_emitida"],
};
const SEM_VERSAO = "Envie primeiro o arquivo do contrato.";

export const dia = (n = 0): string => new Date(Date.now() + n * 86_400_000).toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" });

export const composicaoFinanciada = (valor = 100_000_000) => ({
  valor_proposto_centavos: valor, sinal: { valor_centavos: 5_000_000, vencimento: "ate_48h" }, entradas: [{ valor_centavos: 15_000_000, marco: "na_assinatura" }],
  fgts_centavos: 5_000_000, saldo: { valor_centavos: valor - 25_000_000, via: "financiamento_bancario" }, banco: "caixa",
});
export const composicaoAVista = (valor = 100_000_000) => ({
  valor_proposto_centavos: valor, sinal: { valor_centavos: 10_000_000, vencimento: "na_assinatura" }, entradas: [], fgts_centavos: 0,
  saldo: { valor_centavos: valor - 10_000_000, via: "escritura" },
});

// ---- AAL2: a real TOTP factor on the persona's GoTrue account; the code is computed from its secret (RFC 6238), nothing is bypassed
function base32(s: string): Buffer {
  const A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const c of s.replace(/=+$/, "").toUpperCase()) bits += A.indexOf(c).toString(2).padStart(5, "0");
  const out: number[] = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2));
  return Buffer.from(out);
}
export function totpCode(secret: string, at = Date.now()): string {
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 1000 / 30)));
  const h = createHmac("sha1", base32(secret)).update(counter).digest();
  const o = h[h.length - 1] & 0xf;
  const n = ((h[o] & 0x7f) << 24) | (h[o + 1] << 16) | (h[o + 2] << 8) | h[o + 3];
  return String(n % 1_000_000).padStart(6, "0");
}
const aal2Cache = new Map<string, { token: string; at: number }>();
const fatores = new Map<string, string>();
const gotrue = async (path: string, token: string, body: object, method = "POST") => {
  const r = await fetch(`${world.supabase_url}/auth/v1${path}`, { method, headers: { apikey: world.anon_key, Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return { status: r.status, json: (await r.json().catch(() => null)) as any };
};
/** A fresh access token of `role` that has passed the TOTP challenge (aal2). Enrols the factor on first use. */
export async function tokenAal2(role: string): Promise<string> {
  const hit = aal2Cache.get(role);
  if (hit && Date.now() - hit.at < 4 * 60_000) return hit.token;
  const t1 = await tokenOf(role);
  // once a user has a verified factor GoTrue refuses to enrol another without aal2, and each device project is its own process: the factor
  // (secret + id) is shared between them through a file of this run's machine
  const arq = join(tmpdir(), `campo-totp-${world.supabase_url.replace(/\W+/g, "_")}-${role}.json`);
  if (!fatores.has(role) && existsSync(arq)) { const f = JSON.parse(readFileSync(arq, "utf8")); fatores.set(role, f.secret); fatores.set(role + ":id", f.id); }
  let secret = fatores.get(role);
  let factorId = fatores.get(role + ":id");
  if (!secret || !factorId) {
    const e = await gotrue("/factors", t1, { factor_type: "totp", friendly_name: `campo-${role}-${randomUUID().slice(0, 8)}` });
    if (e.status !== 200) throw new Error(`totp enroll ${role}: ${e.status} ${JSON.stringify(e.json).slice(0, 200)}`);
    secret = e.json.totp.secret as string; factorId = e.json.id as string;
    fatores.set(role, secret); fatores.set(role + ":id", factorId);
    writeFileSync(arq, JSON.stringify({ secret, id: factorId }));
  }
  const c = await gotrue(`/factors/${factorId}/challenge`, t1, {});
  if (c.status !== 200) throw new Error(`totp challenge ${role}: ${c.status} ${JSON.stringify(c.json).slice(0, 200)}`);
  const v = await gotrue(`/factors/${factorId}/verify`, t1, { challenge_id: c.json.id, code: totpCode(secret) });
  if (v.status !== 200) throw new Error(`totp verify ${role}: ${v.status} ${JSON.stringify(v.json).slice(0, 200)}`);
  aal2Cache.set(role, { token: v.json.access_token, at: Date.now() });
  return v.json.access_token as string;
}

export interface Resp { status: number; json: any; text: string }
async function chamar(token: string | null, method: string, path: string, body?: unknown, extra: Record<string, string> = {}, raw?: Buffer): Promise<Resp> {
  const h: Record<string, string> = { ...extra };
  if (token) h.Authorization = `Bearer ${token}`;
  if (raw === undefined && body !== undefined) h["Content-Type"] = "application/json";
  if (method !== "GET" && !h["Idempotency-Key"]) h["Idempotency-Key"] = randomUUID();
  const r = await fetch(`${BFF}${path}`, { method, headers: h, body: raw ?? (body === undefined ? undefined : JSON.stringify(body)) });
  const text = await r.text();
  let json: any = null;
  try { json = JSON.parse(text); } catch { /* not json */ }
  return { status: r.status, json, text };
}
export const como = async (role: string | null, method: string, path: string, body?: unknown, extra: Record<string, string> = {}, raw?: Buffer): Promise<Resp> =>
  chamar(role ? await tokenOf(role) : null, method, path, body, extra, raw);
export const comoAal2 = async (role: string, method: string, path: string, body?: unknown): Promise<Resp> => chamar(await tokenAal2(role), method, path, body);

function valorPara(e: any, forma: string): unknown {
  if ("padrao" in e && e.padrao !== undefined && e.padrao !== null) return e.padrao;
  if (e.chave === "forma") return forma;
  switch (e.tipo) {
    case "composicao": return forma === "financiado" || forma === "fgts" ? composicaoFinanciada() : composicaoAVista();
    case "enum": return e.opcoes[0].valor;
    case "valor": return 1_500_000;
    case "data": return e.chave === "nova_validade" || e.chave === "prazo_legal_override" ? dia(10) : dia(0);
    case "inteiro": return 1;
    case "booleano": return true;
    case "texto": return e.chave === "itbi_municipio" ? "sao_paulo" : `Texto de ${e.chave}`;
    default: throw new Error(`tipo desconhecido no pede: ${e.tipo}`);
  }
}
export function corpoDo(item: any, versao: number, forma: string): Record<string, any> {
  const corpo: Record<string, any> = { expected_version: versao };
  if (item.trilha !== null && item.trilha !== undefined) corpo.trilha = item.trilha;
  for (const e of item.pede) {
    const v = valorPara(e, forma);
    if (e.onde === "data") (corpo.data ??= {})[e.chave] = v; else corpo[e.chave] = v;
  }
  return corpo;
}

export async function registrar(role: string, o: { codigo: string; forma?: "financiado" | "a_vista"; comprador?: string; corretor?: string; valor?: number }): Promise<string> {
  const forma = o.forma ?? "a_vista";
  const r = await como(role, "POST", `${PR}/`, {
    imovel_codigo: o.codigo, comprador_nome: o.comprador ?? "Comprador Campo", forma, validade: dia(10), condicoes: "Condicoes invent",
    composicao: forma === "financiado" ? composicaoFinanciada(o.valor) : composicaoAVista(o.valor),
    ...(o.corretor ? { corretor_user_id: world.people[o.corretor].id } : {}),
  });
  if (r.status !== 201 && r.status !== 200) throw new Error(`registrar ${o.codigo}: ${r.status} ${r.text.slice(0, 300)}`);
  return r.json.data.processo_id as string;
}

export class Venda {
  arquivos: { documento_id: string; bytes: Buffer }[] = [];
  constructor(public pid: string, public forma: "financiado" | "a_vista" = "a_vista") {}
  async ficha(role = "dono"): Promise<any> {
    const r = await como(role, "GET", `${PR}/${this.pid}`);
    if (r.status !== 200) throw new Error(`ficha ${this.pid} as ${role}: ${r.status} ${r.text.slice(0, 200)}`);
    return r.json.data;
  }
  async passos(role = "dono"): Promise<any[]> { return (await this.ficha(role)).passos_possiveis; }
  async item(cmd: string, role = "dono", trilha?: string): Promise<any> {
    const a = (await this.passos(role)).find((i) => i.comando === cmd && (trilha === undefined || i.trilha === trilha));
    if (!a) throw new Error(`${cmd} nao esta em passos_possiveis de ${role}: ${(await this.passos(role)).map((i) => i.comando).join(",")}`);
    return a;
  }
  /** Sends one step exactly as its item asks. Returns the raw response (callers assert the status they expect). */
  async enviar(cmd: string, role = "dono", o: { trilha?: string; extra?: Record<string, unknown> } = {}): Promise<Resp> {
    const it = await this.item(cmd, role, o.trilha);
    if (it.bloqueado) throw new Error(`${cmd} bloqueado: ${it.bloqueado}`);
    const versao = (await this.ficha(role)).versao;
    const corpo = { ...corpoDo(it, versao, this.forma), ...(o.extra ?? {}) };
    const path = `${PR}/${this.pid}/comandos/${cmd}`;
    return it.aal2 ? comoAal2(role, "POST", path, corpo) : como(role, "POST", path, corpo);
  }
  async ok(cmd: string, role = "dono", o: { trilha?: string; extra?: Record<string, unknown> } = {}): Promise<any> {
    const r = await this.enviar(cmd, role, o);
    if (r.status !== 200) throw new Error(`${cmd}: ${r.status} ${r.text.slice(0, 400)}`);
    return r.json.data;
  }
  /** Raw command with an explicit body (for refusals). */
  async cru(cmd: string, corpo: Record<string, unknown>, role = "dono", aal2 = false): Promise<Resp> {
    const path = `${PR}/${this.pid}/comandos/${cmd}`;
    const versao = corpo.expected_version ?? (await this.ficha("dono")).versao;
    const b = { expected_version: versao, ...corpo };
    return aal2 ? comoAal2(role, "POST", path, b) : como(role, "POST", path, b);
  }

  /** The contract is FILES: upload a pdf, confirm it, make it the next minuta version. */
  async arquivoDoContrato(role = "dono", nome = "contrato.pdf"): Promise<{ documento_id: string; bytes: Buffer }> {
    const bytes = Buffer.from(`%PDF-1.4 contrato campo ${nome} ${randomUUID()}`);
    const u = await como(role, "POST", `${PR}/${this.pid}/documentos/uploads`, { parte: "venda", tipo: "contrato", nome, mime: "application/pdf", tamanho_bytes: bytes.length, trilha: "contrato" });
    if (u.status !== 201) throw new Error(`upload: ${u.status} ${u.text.slice(0, 300)}`);
    const doc = u.json.data.documento_id as string;
    const put = await como(role, "PUT", `${PR}/${this.pid}/documentos/${doc}/conteudo`, undefined, { "Content-Type": "application/pdf" }, bytes);
    if (put.status !== 200) throw new Error(`conteudo: ${put.status} ${put.text.slice(0, 300)}`);
    const c = await como(role, "POST", `${PR}/${this.pid}/documentos/${doc}/confirmar`, {});
    if (c.status !== 200) throw new Error(`confirmar: ${c.status} ${c.text.slice(0, 300)}`);
    const v = await como(role, "POST", `${PR}/${this.pid}/minuta/versoes`, { documento_id: doc, expected_version: (await this.ficha(role)).versao });
    if (v.status !== 201) throw new Error(`minuta/versoes: ${v.status} ${v.text.slice(0, 300)}`);
    this.arquivos.push({ documento_id: doc, bytes });
    return { documento_id: doc, bytes };
  }

  /** One likeliest unblocked step; returns its command, null when nothing is left. */
  async umPasso(role = "dono", sobre?: (cmd: string) => void): Promise<string | null> {
    const itens = await this.passos(role);
    for (const it of itens) if (it.comando === "processo_encerrado" && !it.bloqueado) { await this.ok("processo_encerrado", role); sobre?.("processo_encerrado"); return "processo_encerrado"; }
    for (const it of itens) {
      if (it.trilha && (FELIZ[it.trilha] ?? []).includes(it.comando)) {
        if (it.bloqueado === SEM_VERSAO) { await this.arquivoDoContrato(role); sobre?.("contrato_versao_gerada"); return "contrato_versao_gerada"; }
        if (!it.bloqueado) { await this.ok(it.comando, role, { trilha: it.trilha }); sobre?.(it.comando); return it.comando; }
      }
    }
    return null;
  }
  async ateEncerrar(role = "dono", limite = 120): Promise<string[]> {
    const feitos: string[] = [];
    for (let i = 0; i < limite; i++) {
      const f = await this.umPasso(role);
      if (f === null) break;
      feitos.push(f);
      if (f === "processo_encerrado") return feitos;
    }
    throw new Error(`a venda nao chegou a encerrado: ${feitos.slice(-6).join(",")}`);
  }
}

export const indice = async (pid: string) => (await db(`processo_indice?processo_id=eq.${pid}&select=*`))[0];
export const eventosDoProcesso = async (pid: string) => await db(`es_events?stream_id=eq.${pid}&select=*&order=version.asc`);

/** One property per sale, per device (a property accepted on the first device stays taken for the second): CP0021..30 desktop, CP0031..40 celular. */
export const codigo = (info: { project: { name: string } }, n: number) => {
  const d = info.project.name === "desktop";
  return `CP${String(n < 10 ? (d ? 21 : 31) + n : (d ? 11 : 16) + (n - 10)).padStart(4, "0")}`; // n>=10: CP0011..15 desktop, CP0016..20 celular
};

// The code a person reads from the authenticator app: the persona's real factor (enrolled once), the 30 s step not used yet (a code is
// one-time: the same step is never sent twice; the neighbour step is inside the server's accepted skew).
const passosUsados = new Set<string>();
export async function totpDe(role: string): Promise<string> {
  await tokenAal2(role);                                  // enrols the factor on first use and shares it between device processes
  passosUsados.add(`${role}:${Math.floor(Date.now() / 30_000)}`);  // the enrolment above may have used this step
  const secret = fatores.get(role)!;
  for (const delta of [0, 1, -1]) {
    const t = Date.now() + delta * 30_000;
    const chave = `${role}:${Math.floor(t / 30_000)}`;
    if (!passosUsados.has(chave)) { passosUsados.add(chave); return totpCode(secret, t); }
  }
  throw new Error("sem passo de TOTP livre");
}
