import { randomUUID } from "node:crypto";
import { leadParaProposta } from "./leads";
import { BFF, db, tokenOf, world } from "./world";

// The sale in Processos driven the way the screens drive it: read the ficha's `passos_possiveis` (what THIS caller may do now), build the
// body from each item's `pede` (key, type, where it goes, options, default) and send it through the assistant BFF. No knowledge of the pack
// beyond the happy-path order, which the product itself ships (passos.py CAMINHO_FELIZ). Port of social-wiring's tests/.../jornada.py.

export const PR = "/api/processos";
const FELIZ: Record<string, string[]> = {
  documentos: ["documentos_solicitados", "documentos_completos", "documentos_conferidos"],
  contrato: ["certidoes_do_contrato_emitidas", "certidoes_do_contrato_aprovadas", "minuta_enviada_para_aprovacao", "minuta_aprovada", "minuta_enviada_as_partes", "partes_de_acordo", "ccv_enviado_para_assinatura", "ccv_assinado", "certificado_de_assinatura_enviado"],
  sinal: ["sinal_pago"],
  financiamento: ["vistoria_agendada", "laudo_emitido", "analise_juridica_iniciada",
    "analise_juridica_concluida", "contrato_banco_enviado_ao_banco", "contrato_banco_em_analise_pelo_banco", "contrato_banco_aprovado", "assinatura_banco_agendada",
    "contrato_banco_assinado", "itbi_e_registro_com_o_banco", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "financiamento_concluido"],
  escritura: ["minuta_da_escritura_recebida", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "escritura_agendada", "escritura_assinada", "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura"],
  registro: ["registro_feito_pelo_banco", "registro_protocolado", "registro_emolumentos_pagos", "registro_concluido", "registro_retirado_do_cartorio", "compradores_avisados_do_registro"],
  encerramento: ["contrato_devolvido_ao_banco", "vendedor_pago", "chaves_agendadas", "chaves_entregues", "notas_fiscais_concluidas", "nota_fiscal_solicitada", "nota_fiscal_emitida"],
};
const SEM_VERSAO = "Envie primeiro o arquivo do contrato.";

export const dia = (n = 0): string => new Date(Date.now() + n * 86_400_000).toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" });

/** rev10: a financed proposal is never registered without the credit already approved (`credito_aprovado_origem`). `banco: "outro"` carries a typed name. */
export const composicaoFinanciada = (valor = 100_000_000, banco = "caixa") => ({
  valor_proposto_centavos: valor, sinal: { valor_centavos: 5_000_000, vencimento: "ate_48h" }, entradas: [{ valor_centavos: 15_000_000, marco: "na_assinatura" }],
  fgts_centavos: 5_000_000, saldo: { valor_centavos: valor - 25_000_000, via: "financiamento_bancario" }, banco, ...(banco === "outro" ? { banco_texto: "Banco Campo de Provas" } : {}),
  credito_aprovado_origem: "app_do_banco",
});
export const composicaoAVista = (valor = 100_000_000) => ({
  valor_proposto_centavos: valor, sinal: { valor_centavos: 10_000_000, vencimento: "na_assinatura" }, entradas: [], fgts_centavos: 0,
  saldo: { valor_centavos: valor - 10_000_000, via: "escritura" },
});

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
export function corpoDo(item: any, versao: number, forma: string, fixos: Record<string, unknown> = {}): Record<string, any> {
  const corpo: Record<string, any> = { expected_version: versao };
  if (item.trilha !== null && item.trilha !== undefined) corpo.trilha = item.trilha;
  for (const e of item.pede) {
    const v = e.chave in fixos ? fixos[e.chave] : valorPara(e, forma);
    if (e.onde === "data") (corpo.data ??= {})[e.chave] = v; else corpo[e.chave] = v;
  }
  return corpo;
}

/** A proposal made from a lead ("Fazer proposta"), the only way one is born: the lead first (`leadParaProposta`), then the create naming it. */
export async function registrar(role: string, o: { codigo: string; forma?: "financiado" | "a_vista"; comprador?: string; corretor?: string; valor?: number; banco?: string }): Promise<string> {
  const forma = o.forma ?? "a_vista";
  const casoId = await leadParaProposta({ nome: o.comprador ?? "Comprador Campo", credito: forma === "financiado" });
  const r = await como(role, "POST", `${PR}/`, {
    caso_id: casoId, imovel_codigo: o.codigo, comprador_nome: o.comprador ?? "Comprador Campo", forma, validade: dia(10), condicoes: "Condicoes invent",
    composicao: forma === "financiado" ? composicaoFinanciada(o.valor, o.banco) : composicaoAVista(o.valor),
    ...(o.corretor ? { corretor_user_id: world.people[o.corretor].id } : {}),
  });
  if (r.status !== 201 && r.status !== 200) throw new Error(`registrar ${o.codigo}: ${r.status} ${r.text.slice(0, 300)}`);
  return r.json.data.processo_id as string;
}

export class Venda {
  arquivos: { documento_id: string; bytes: Buffer }[] = [];
  /** Answers fixed by the scenario (e.g. `registro_via: "digital"`, `chaves_prazo_dias: 30`): they win over the walker's default answer. */
  constructor(public pid: string, public forma: "financiado" | "a_vista" = "a_vista", public fixos: Record<string, unknown> = {}) {}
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
    const corpo = { ...corpoDo(it, versao, this.forma, this.fixos), ...(o.extra ?? {}) };
    const path = `${PR}/${this.pid}/comandos/${cmd}`;
    return como(role, "POST", path, corpo);
  }
  async ok(cmd: string, role = "dono", o: { trilha?: string; extra?: Record<string, unknown> } = {}): Promise<any> {
    const r = await this.enviar(cmd, role, o);
    if (r.status !== 200) throw new Error(`${cmd}: ${r.status} ${r.text.slice(0, 400)}`);
    return r.json.data;
  }
  /** Raw command with an explicit body (for refusals). */
  async cru(cmd: string, corpo: Record<string, unknown>, role = "dono"): Promise<Resp> {
    const path = `${PR}/${this.pid}/comandos/${cmd}`;
    const versao = corpo.expected_version ?? (await this.ficha("dono")).versao;
    const b = { expected_version: versao, ...corpo };
    return como(role, "POST", path, b);
  }

  /** The contract is FILES: upload a pdf, confirm it, make it the next minuta version. */
  async arquivoDoContrato(role = "dono", nome = "contrato.pdf"): Promise<{ documento_id: string; bytes: Buffer }> {
    // rev10: a new sale opens on the certidoes; the contract file only goes in once they are approved.
    let sub = (await this.ficha("dono")).trilhas?.contrato?.subetapa?.codigo as string | undefined;
    if (sub === "certidoes_a_emitir") { await this.ok("certidoes_do_contrato_emitidas", "dono", { trilha: "contrato" }); sub = "certidoes_do_contrato_emitidas"; }
    if (sub === "certidoes_do_contrato_emitidas") await this.ok("certidoes_do_contrato_aprovadas", "dono", { trilha: "contrato" });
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
    for (const it of itens) if (it.comando === "notas_fiscais_concluidas" && !it.bloqueado) { await this.ok("notas_fiscais_concluidas", role, { trilha: "encerramento" }); sobre?.("notas_fiscais_concluidas"); return "notas_fiscais_concluidas"; }   // the sale may close without it; the full walk says the invoices are done
    // the property's ad notice ("tirar do anúncio" once the sale holds it, "reativar" when the deal falls): the person answers "Feito"
    for (const it of itens) if ((it.comando === "anuncio_retirado" || it.comando === "anuncio_reativado") && !it.bloqueado) { await this.ok(it.comando, role); sobre?.(it.comando); return it.comando; }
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
