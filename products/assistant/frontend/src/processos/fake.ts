/**
 * `FakeProcessosApi` -- an in-memory implementation of the contract (rev5) for tests and for `VITE_PROCESSOS_FAKE=1` demos.
 * It honours the rules the UI depends on: `expected_version` (409), idempotency replay, the composition sum (422), the
 * corretor's restricted views, and "a command answers with the refreshed view the caller is allowed". It is NOT a copy of the
 * SW logic: only what screens need to be exercised end to end.
 */
import { ProcessoError } from "./errors";
import type { ProcessosApi, UploadBody, VistoResposta } from "./api";
import type {
  ApontamentosResposta, Catalogo, ComandoResposta, Comentario, Composicao, Documento, EstadoTrilha, Aliquota, Financeiro, HistoricoItem, Imovel,
  Lista, ListaParams, Membro, Minuta, MinutaComparacao, MinutaVersao, Papel, Participante, ProcessoFicha, ProcessoItem, ProcessoStatus,
  ReguaItem, ResumoDiario, Rodada, TipoAviso, TrilhaCatalogo, TrilhaFicha, UploadInit,
} from "./types";

const ORDEM = ["sinal", "docs", "ccv", "fin", "registro", "encerramento"] as const;
const ROTULO: Record<string, string> = {
  proposta: "Proposta", sinal: "Sinal", docs: "Documentos e certidões", ccv: "Contrato", fin: "Financiamento", esc: "Escritura",
  registro: "Registro", encerramento: "Encerramento",
};
const LEIGO: Record<string, string> = {
  proposta: "A proposta", sinal: "O sinal", docs: "Os documentos", ccv: "O contrato", fin: "O financiamento", esc: "A escritura",
  registro: "O registro no cartório", encerramento: "O encerramento",
};
const SUBS: Record<string, [string, boolean][]> = {
  sinal: [["aguardando_pagamento", false], ["pago", true]],
  docs: [["solicitados", false], ["recebidos_parcialmente", false], ["completos", false], ["aprovado_pelo_juridico", true]],
  ccv: [["em_redacao", false], ["aguardando_aprovacao", false], ["aprovado_vigente", false], ["enviado_as_partes", false], ["aguardando_assinatura", false], ["assinado", true]],
  fin: [["documentacao_comprador", false], ["credito_aprovado", false], ["contrato_banco_aprovado", false], ["assinado", true]],
  esc: [["documentos_da_escritura", false], ["data_agendada", false], ["escritura_assinada", true]],
  registro: [["registro_protocolado", false], ["registro_em_exigencia", false], ["registro_concluido", true]],
  encerramento: [["pagamento_vendedor_pago", false], ["chaves_entregues", false], ["nf_emitida", true]],
};
const rot = (c: string) => c.replace(/_/g, " ").replace(/^./, (m) => m.toUpperCase());

export const FAKE_CATALOGO: Catalogo = {
  versao_catalogo: "fake-1",
  trilhas: Object.keys(SUBS).map((chave, i): TrilhaCatalogo => ({
    chave, rotulo: ROTULO[chave], rotulo_leigo: LEIGO[chave], ordem: i + 1,
    condicao: chave === "fin" ? "financiado" : chave === "esc" ? "a_vista" : "sempre",
    subetapas: SUBS[chave].map(([codigo, terminal]) => ({ codigo, rotulo: rot(codigo), evento: codigo, terminal })),
    campos: chave === "sinal" ? [{ chave: "valor", rotulo: "Valor do sinal", tipo: "money" }, { chave: "pago_em", rotulo: "Pago em", tipo: "date" }] : [],
  })),
};

interface Proc {
  ficha: ProcessoFicha;
  comentarios: Comentario[];
  historico: HistoricoItem[];
  participantes: Participante[];
  lidoAte: number;
  keys: Map<string, ComandoResposta>;
}

const comp = (valor: number, sinal: number, saldo: number, via: "financiamento_bancario" | "escritura" = "financiamento_bancario"): Composicao => ({
  valor_tabela_centavos: 129_000_000, valor_proposto_centavos: valor, sinal: { valor_centavos: sinal, vencimento: "ate_24h" }, entradas: [],
  fgts_centavos: 0, saldo: { valor_centavos: saldo, via }, banco: via === "financiamento_bancario" ? "itau" : null,
  origem_financiamento: via === "financiamento_bancario" ? "ja_aprovado_fora" : null,
});

function regua(f: Pick<ProcessoFicha, "fase" | "modalidade" | "trilhas">): ReguaItem[] {
  const ks = ORDEM.map((k) => (k === "fin" && f.modalidade === "a_vista" ? "esc" : k)) as string[];
  return ks.map((k) => {
    const t = f.trilhas[k];
    return { trilha: k, rotulo: ROTULO[k], estado: (t?.estado ?? "nao_iniciada") as EstadoTrilha, subetapa: t?.subetapa ?? null };
  });
}
function etapaPrincipal(f: Pick<ProcessoFicha, "fase" | "modalidade" | "trilhas">) {
  if (f.fase === "proposta") return { trilha: "proposta", rotulo: "Proposta", subetapa: { codigo: "recebida", rotulo: "Recebida" } };
  if (f.fase === "encerrado") return { trilha: "encerrado", rotulo: "Encerrado", subetapa: null };
  if (f.fase === "cancelado") return { trilha: "cancelado", rotulo: "Cancelado", subetapa: null };
  const first = regua(f).find((r) => r.estado !== "concluida") ?? regua(f)[0];
  return { trilha: first.trilha, rotulo: first.rotulo, subetapa: first.subetapa ?? null };
}
const trilhaVazia = (): TrilhaFicha => ({ estado: "nao_iniciada", subetapa: null, campos: {}, proxima_acao: null, prazo_situacao: "sem_prazo", bloqueios: [], acoes_permitidas: ["definir_subetapa", "campos_da_trilha_atualizados", "proxima_acao_definida"] });

function novaFicha(id: string, o: Omit<Partial<ProcessoFicha>, "comprador" | "corretor"> & { codigo: string; titulo: string; comprador: string; corretor: { user_id: string; nome: string }; rodadas: Rodada[] }): ProcessoFicha {
  const f: ProcessoFicha = {
    processo_id: id, versao: o.rodadas.length, versao_minuta: null, fase: o.fase ?? "proposta", modalidade: o.modalidade ?? null, cancelamento: null,
    imovel: { codigo: o.codigo, titulo: o.titulo, valor_tabela_centavos: 129_000_000 }, comprador: { nome: o.comprador }, vendedor: { nome: "Vendedor (amostra)" },
    corretor: o.corretor, valor_proposto_centavos: o.rodadas.at(-1)?.composicao.valor_proposto_centavos ?? null,
    etapa_principal: { trilha: "proposta", rotulo: "Proposta", subetapa: null }, regua: [], trilhas: o.trilhas ?? {},
    proposta: { rodada_atual: o.rodadas.length, ultima: o.rodadas.at(-1) ?? null, rodadas: o.rodadas }, concorrentes: [], participantes_total: 1,
    nao_vistos: 1, pode: { aprovar_minuta: false, exportar_pasta: false, conceder_acesso: true, encerrar: false },
  };
  f.etapa_principal = etapaPrincipal(f);
  f.regua = regua(f);
  return f;
}

const rodada = (n: number, lado: Rodada["lado"], c: Composicao, resposta: Rodada["resposta"] = null): Rodada => ({
  rodada_n: n, lado, composicao: c, criado_em: `2026-12-0${Math.min(n, 5)}T14:03:00Z`, criado_por: { nome: "Corretor A" }, resposta,
  respondida_em: resposta ? "2026-12-05T10:00:00Z" : null,
});

export class FakeProcessosApi implements ProcessosApi {
  readonly fake = true;
  private procs = new Map<string, Proc>();
  private silenciados = new Set<string>();
  private resumo: ResumoDiario = { horario: "07:30", ativo: true, previa: "Bom dia! Hoje: 1 decisão esperando você. Abrir: link do app." };
  private fin = new Map<string, Financeiro>();
  private seq = 100;

  constructor(private opts: { papel: Papel; userId?: string; nome?: string } = { papel: "dono" }) {
    const corA = { user_id: "u-cor-a", nome: "Corretor A" };
    const p1 = novaFicha("11111111-1111-4111-8111-111111111111", {
      codigo: "ONE-0340", titulo: "Casa 5 — Granja Viana", comprador: "Comprador A (amostra)", corretor: corA,
      rodadas: [rodada(1, "comprador", comp(110_000_000, 2_000_000, 108_000_000)), rodada(2, "vendedor", comp(125_000_000, 5_000_000, 120_000_000), "contraproposta")],
    });
    const trilhas: Record<string, TrilhaFicha> = {};
    for (const k of ["sinal", "docs", "ccv", "fin", "registro", "encerramento"]) trilhas[k] = trilhaVazia();
    trilhas.sinal = { ...trilhaVazia(), estado: "concluida", subetapa: { codigo: "pago", rotulo: "Pago" } };
    trilhas.docs = { ...trilhaVazia(), estado: "em_andamento", subetapa: { codigo: "recebidos_parcialmente", rotulo: "Recebidos parcialmente" },
      proxima_acao: { texto: "Cobrar a certidão do vendedor", responsavel: { user_id: "u-tami", nome: "Tami" }, prazo: "2026-12-08" }, prazo_situacao: "no_prazo" };
    const p2 = novaFicha("22222222-2222-4222-8222-222222222222", {
      codigo: "ONE-0309", titulo: "Apto 9 — Morumbi", comprador: "Comprador B (amostra)", corretor: corA, fase: "em_andamento", modalidade: "financiado", trilhas,
      rodadas: [rodada(1, "comprador", comp(98_000_000, 4_500_000, 72_000_000), "aceita")],
    });
    for (const f of [p1, p2]) {
      this.procs.set(f.processo_id, {
        ficha: f, comentarios: [], keys: new Map(), lidoAte: 0,
        historico: [{ seq: 1, quando: "2026-12-01T14:03:00Z", ator: { user_id: corA.user_id, nome: corA.nome, papel: "corretor" }, evento: "proposta_registrada", trilha: "proposta", titulo: "Proposta registrada", antes: null, depois: "v1", motivo: null }],
        participantes: [{ user_id: corA.user_id, nome: corA.nome, papel: "corretor", registrou_proposta: true, desde: "2026-12-01T14:03:00Z", ativo: true }],
      });
    }
  }

  private get staff() { return this.opts.papel !== "corretor"; }
  private proc(id: string): Proc {
    const p = this.procs.get(id);
    if (!p) throw new ProcessoError(this.staff ? 404 : 403, this.staff ? "processo_nao_encontrado" : "sem_acesso", this.staff ? "Processo não encontrado." : "Você não tem acesso a este processo.");
    return p;
  }
  private need(staff: boolean) {
    if (staff && !this.staff) throw new ProcessoError(403, "papel_insuficiente", "Você não tem permissão para esta ação.", { exige: "staff" });
  }
  private statusOf(p: Proc): ProcessoStatus {
    const f = p.ficha;
    return {
      processo_id: f.processo_id, versao: f.versao, imovel: { codigo: f.imovel.codigo, titulo: f.imovel.titulo },
      etapa_didatica: { rotulo: f.etapa_principal.rotulo, explicacao: `Agora é a etapa de ${f.etapa_principal.rotulo.toLowerCase()}.` },
      passos: f.fase === "proposta" ? [{ trilha: "proposta", rotulo_leigo: LEIGO.proposta, estado: "em_andamento", subetapa_didatica: null, explicacao: "O Gilson avalia e leva ao vendedor." }]
        : f.regua.map((r) => ({ trilha: r.trilha, rotulo_leigo: LEIGO[r.trilha], estado: r.estado, subetapa_didatica: r.subetapa?.rotulo ?? null, explicacao: "" })),
      proximos_passos: Object.values(f.trilhas).filter((t) => t.proxima_acao).map((t) => ({ texto_publico: t.proxima_acao!.texto, responsavel_rotulo: t.proxima_acao!.responsavel.nome, prazo: t.proxima_acao!.prazo })),
      o_que_falta: [], previsao: { texto: "Ainda sem previsão", data: null },
      linha_do_tempo: p.historico.slice().reverse().map((h) => ({ seq: h.seq, quando: h.quando, quem: { nome: "ONE", papel: "equipe" }, texto_publico: h.titulo })),
      nao_vistos: f.nao_vistos,
    };
  }
  private view(p: Proc): ComandoResposta {
    const base = { processo_id: p.ficha.processo_id, versao: p.ficha.versao, eventos: [] as ComandoResposta["eventos"] };
    return this.staff ? { ...base, visao: "ficha", ficha: structuredClone(p.ficha) } : { ...base, visao: "status", status: this.statusOf(p) };
  }
  private touch(p: Proc, nome: string, titulo: string, trilha: string | null = null, antes: string | null = null, depois: string | null = null) {
    const f = p.ficha;
    f.versao += 1;
    f.etapa_principal = etapaPrincipal(f);
    f.regua = regua(f);
    p.historico.push({ seq: f.versao, quando: new Date().toISOString(), ator: { user_id: this.opts.userId ?? "u-me", nome: this.opts.nome ?? "Você", papel: this.opts.papel }, evento: nome, trilha, titulo, antes, depois, motivo: null });
    return { seq: f.versao, nome, em: new Date().toISOString() };
  }

  async catalogo() { return FAKE_CATALOGO; }
  async imoveis(q: string): Promise<Imovel[]> {
    const all: Imovel[] = [
      { codigo: "ONE-0340", titulo: "Casa 5 — Granja Viana", bairro: "Granja Viana", valor_tabela_centavos: 129_000_000 },
      { codigo: "ONE-0342", titulo: "Apto 33 — Butantã", bairro: "Butantã", valor_tabela_centavos: 69_000_000 },
      { codigo: "ONE-0347", titulo: "Apto 12 — Cotia", bairro: "Cotia", valor_tabela_centavos: 48_000_000 },
    ];
    const n = q.toLowerCase();
    return all.filter((i) => `${i.titulo} ${i.codigo}`.toLowerCase().includes(n));
  }
  async equipe(): Promise<Membro[]> {
    this.need(true);
    return [
      { user_id: "u-cor-a", nome: "Corretor A", papel: "corretor", ativo: true, corretor: true },
      { user_id: "u-cor-b", nome: "Corretor B", papel: "corretor", ativo: true, corretor: true },
      { user_id: "u-tami", nome: "Tami", papel: "admin", ativo: true, corretor: false },
      { user_id: "u-gilson", nome: "Gilson", papel: "dono", ativo: true, corretor: false },
    ];
  }
  async lista(p: ListaParams): Promise<Lista> {
    const all = [...this.procs.values()];
    const items = all.map((x): ProcessoItem => this.staff
      ? { visao: "completa", processo_id: x.ficha.processo_id, versao: x.ficha.versao, fase: x.ficha.fase, modalidade: x.ficha.modalidade, imovel: { codigo: x.ficha.imovel.codigo, titulo: x.ficha.imovel.titulo },
          comprador_nome: x.ficha.comprador.nome, corretor: x.ficha.corretor, etapa_principal: x.ficha.etapa_principal, com_quem: null,
          proxima_acao: Object.entries(x.ficha.trilhas).find(([, t]) => t.proxima_acao) ? { ...Object.entries(x.ficha.trilhas).find(([, t]) => t.proxima_acao)![1].proxima_acao!, trilha: Object.entries(x.ficha.trilhas).find(([, t]) => t.proxima_acao)![0] } : null,
          prazo_situacao: "no_prazo", nao_vistos: x.ficha.nao_vistos, ultima_atividade_em: "2026-12-05T10:00:00Z", regua: x.ficha.regua }
      : { visao: "status", processo_id: x.ficha.processo_id, imovel: { codigo: x.ficha.imovel.codigo, titulo: x.ficha.imovel.titulo }, etapa_didatica: { rotulo: x.ficha.etapa_principal.rotulo }, nao_vistos: x.ficha.nao_vistos, atualizado_em: "2026-12-05T10:00:00Z" });
    const q = p.q.trim().toLowerCase();
    const filtered = items.filter((i) => (!q || `${i.imovel.titulo} ${i.imovel.codigo} ${"comprador_nome" in i ? i.comprador_nome : ""}`.toLowerCase().includes(q))
      && (p.filtro !== "nao_vistos" || i.nao_vistos > 0)
      && (!p.corretor || ("corretor" in i && i.corretor.user_id === p.corretor))
      && (!p.etapa || ("etapa_principal" in i ? i.etapa_principal.trilha === p.etapa : i.etapa_didatica.rotulo.toLowerCase().includes(p.etapa))));
    const nv = items.filter((i) => i.nao_vistos > 0).length;
    const inicio = p.cursor ? Number(p.cursor) || 0 : 0;
    const pagina = filtered.slice(inicio, inicio + 30);
    return { data: pagina, total: filtered.length, meta: { proximo_cursor: inicio + 30 < filtered.length ? String(inicio + 30) : null, contadores: { ...(this.staff ? { decisao: 1, comigo: 1, atrasados: 0 } : {}), nao_vistos: nv, todos: items.length }, nao_vistos_total: nv,
      ...(this.opts.papel === "dono" ? { financeiro: { comissao_total_centavos: 4_500_000, imposto_nf_centavos: 270_000, liquido_centavos: 4_230_000, processos_com_financeiro: 1 } } : {}) } };
  }
  async ficha(id: string) {
    this.need(true);
    return structuredClone(this.proc(id).ficha);
  }
  async status(id: string) { return this.statusOf(this.proc(id)); }
  async historico(id: string) { this.need(true); return this.proc(id).historico.slice().reverse(); }
  async comentarios(id: string) { this.need(true); return this.proc(id).comentarios.slice().reverse(); }
  private docs = new Map<string, Documento[]>();
  async documentos(id: string): Promise<Documento[]> { this.need(true); this.proc(id); return [...(this.docs.get(id) ?? [])]; }
  async participantes(id: string): Promise<Participante[]> { this.need(true); return structuredClone(this.proc(id).participantes); }
  async minuta(): Promise<Minuta> { throw new ProcessoError(404, "minuta_versao_nao_encontrada", "Não encontrado."); }
  async minutaVersoes(): Promise<MinutaVersao[]> { return []; }
  async minutaComparar(): Promise<MinutaComparacao> { throw new ProcessoError(404, "minuta_versao_nao_encontrada", "Não encontrado."); }
  async apontamentos(): Promise<ApontamentosResposta> { return { data: [], meta: { abertos: 0, reincidentes: 0, total: 0 } }; }
  async financeiro(id: string): Promise<Financeiro> {
    if (this.opts.papel !== "dono") throw new ProcessoError(403, "papel_insuficiente", "Você não tem permissão para esta ação.", { exige: "dono" });
    this.proc(id);
    return this.fin.get(id) ?? this.calc(id, {}, 0, null);
  }
  private aliq: Aliquota = { aliquota_bps: 600, competencia: "2026-12-01" };
  async aliquota(): Promise<Aliquota> { this.donoOnly(); return this.aliq; }
  async putAliquota(aliquotaBps: number): Promise<Aliquota> { this.donoOnly(); this.aliq = { aliquota_bps: aliquotaBps, competencia: "2026-12-01" }; return this.aliq; }
  private donoOnly() {
    if (this.opts.papel !== "dono") throw new ProcessoError(403, "papel_insuficiente", "Você não tem permissão para esta ação.", { exige: "dono" });
  }
  /** Mirrors SW's derivation: liquido = venda + financiamento - imposto(NF at the month's rate) - outros. */
  private calc(id: string, b: Record<string, any>, versao: number, quando: string | null): Financeiro {
    const base = this.proc(id).ficha.valor_proposto_centavos ?? 0;
    const pct = typeof b.comissao_venda_pct_bps === "number" ? b.comissao_venda_pct_bps : null;
    const venda = typeof b.comissao_venda_centavos === "number" ? b.comissao_venda_centavos : pct != null ? Math.round((base * pct) / 10000) : 0;
    const fin = typeof b.comissao_financiamento_centavos === "number" ? b.comissao_financiamento_centavos : 0;
    const outros = typeof b.outros_custos_centavos === "number" ? b.outros_custos_centavos : typeof b.outros_custos === "number" ? b.outros_custos : null;
    const total = venda + fin;
    const bps = this.aliq.aliquota_bps;
    const imposto = bps != null ? Math.round((total * bps) / 10000) : 0;
    return { processo_id: id, comissao_venda: { valor_centavos: venda, pct_bps: pct }, comissao_financiamento: { valor_centavos: fin }, outros_custos_centavos: outros,
      aliquota_nf: { bps, fonte: bps != null ? "do_mes" : null }, imposto_nf_centavos: imposto, comissao_total_centavos: total, liquido_centavos: total - imposto - (outros ?? 0),
      atualizado_em: quando, atualizado_por: quando ? "u-dono" : null, versao_financeiro: versao };
  }
  async visto(id: string): Promise<VistoResposta> {
    const p = this.proc(id);
    p.ficha.nao_vistos = 0;
    return { processo_id: id, ultima_versao_vista: p.ficha.versao, nao_vistos: 0, nao_vistos_total: [...this.procs.values()].filter((x) => x.ficha.nao_vistos > 0).length };
  }

  private replay(p: Proc | null, key: string) { return p?.keys.get(key); }

  async registrar(body: Record<string, any>, key: string): Promise<ComandoResposta> {
    const c = body.composicao as Composicao;
    this.checkComposicao(c);
    const imovel = (await this.imoveis(String(body.imovel_codigo)))[0];
    if (!imovel) throw new ProcessoError(422, "imovel_nao_encontrado", "Imóvel não encontrado.");
    const id = `${String(++this.seq).padStart(8, "0")}-aaaa-4aaa-8aaa-aaaaaaaaaaaa`;
    const corretor = this.staff && body.corretor_user_id ? { user_id: String(body.corretor_user_id), nome: "Corretor escolhido" } : { user_id: this.opts.userId ?? "u-me", nome: this.opts.nome ?? "Você" };
    const f = novaFicha(id, { codigo: imovel.codigo, titulo: imovel.titulo, comprador: String(body.comprador_nome), corretor, rodadas: [{ ...rodada(1, "comprador", c), criado_por: { nome: corretor.nome } }] });
    const p: Proc = { ficha: f, comentarios: [], keys: new Map(), lidoAte: 0, historico: [], participantes: [{ user_id: corretor.user_id, nome: corretor.nome, papel: "corretor", registrou_proposta: true, ativo: true }] };
    this.procs.set(id, p);
    const ev = this.touch(p, "proposta_registrada", "Proposta registrada", "proposta", null, "v1");
    f.versao = 1;
    const out = { ...this.view(p), eventos: [ev] };
    p.keys.set(key, out);
    return out;
  }

  private checkComposicao(c: Composicao) {
    const soma = c.sinal.valor_centavos + c.entradas.reduce((a, e) => a + e.valor_centavos, 0) + c.fgts_centavos + c.saldo.valor_centavos;
    if (soma !== c.valor_proposto_centavos) throw new ProcessoError(422, "composicao_nao_confere", "A soma da composição não confere com o valor proposto.", { esperado: c.valor_proposto_centavos, soma, diferenca_centavos: c.valor_proposto_centavos - soma });
  }

  async comando(id: string, evento: string, body: Record<string, any>, key: string): Promise<ComandoResposta> {
    const p = this.proc(id);
    const hit = this.replay(p, key);
    if (hit) return hit;
    if (!this.staff && !["comentario_adicionado", "contraproposta_do_comprador_registrada", "contraproposta_do_vendedor_registrada"].includes(evento)) {
      throw new ProcessoError(403, "papel_insuficiente", "Você não tem permissão para esta ação.", { exige: "staff" });
    }
    const commutative = evento === "comentario_adicionado";
    if (!commutative && body.expected_version !== p.ficha.versao) throw new ProcessoError(409, "versao_desatualizada", "Este processo mudou enquanto você editava. Atualize e tente de novo.", { versao_atual: p.ficha.versao });
    const f = p.ficha;
    let titulo = rot(evento);
    switch (evento) {
      case "comentario_adicionado":
        p.comentarios.push({ comentario_id: `c-${++this.seq}`, trilha: body.trilha ?? null, texto: String(body.texto), autor: { user_id: this.opts.userId ?? "u-me", nome: this.opts.nome ?? "Você", papel: this.opts.papel }, em: new Date().toISOString(), visibilidade: body.visibilidade ?? "equipe" });
        titulo = "Comentário adicionado";
        break;
      case "contraproposta_do_vendedor_registrada":
      case "contraproposta_do_comprador_registrada": {
        this.checkComposicao(body.composicao);
        const n = f.proposta.rodadas.length + 1;
        f.proposta.rodadas.at(-1)!.resposta = "contraproposta";
        f.proposta.rodadas.push(rodada(n, evento.includes("vendedor") ? (body.lado ?? "vendedor") : "comprador", body.composicao));
        f.proposta.rodada_atual = n; f.proposta.ultima = f.proposta.rodadas.at(-1)!; f.valor_proposto_centavos = body.composicao.valor_proposto_centavos;
        titulo = `Contraproposta v${n}`;
        break;
      }
      case "proposta_aceita":
        f.fase = "em_andamento"; f.modalidade = body.modalidade; f.proposta.rodadas.at(-1)!.resposta = "aceita";
        for (const k of ["sinal", "docs", "ccv", body.modalidade === "a_vista" ? "esc" : "fin", "registro", "encerramento"]) f.trilhas[k] = trilhaVazia();
        titulo = "Proposta aceita";
        break;
      case "proposta_recusada":
      case "proposta_desistida":
      case "processo_cancelado":
        f.fase = "cancelado"; f.cancelamento = { motivo: String(body.motivo ?? ""), em: new Date().toISOString(), por: "Você" };
        break;
      case "processo_encerrado": f.fase = "encerrado"; break;
      case "proxima_acao_definida": {
        const t = f.trilhas[body.trilha] ?? (f.trilhas[body.trilha] = trilhaVazia());
        t.proxima_acao = { texto: String(body.texto), responsavel: { user_id: body.responsavel_user_id, nome: body.responsavel_user_id === "u-tami" ? "Tami" : "Responsável" }, prazo: body.prazo ?? null };
        break;
      }
      case "proxima_acao_removida": if (f.trilhas[body.trilha]) f.trilhas[body.trilha].proxima_acao = null; break;
      case "campos_da_trilha_atualizados": {
        const t = f.trilhas[body.trilha] ?? (f.trilhas[body.trilha] = trilhaVazia());
        t.campos = { ...t.campos, ...body.campos };
        break;
      }
      case "subetapa_corrigida":
      case "definir_subetapa": {
        const t = f.trilhas[body.trilha] ?? (f.trilhas[body.trilha] = trilhaVazia());
        const def = (SUBS[body.trilha] ?? []).find(([c]) => c === body.subetapa);
        t.subetapa = body.subetapa ? { codigo: body.subetapa, rotulo: rot(body.subetapa) } : null;
        t.estado = !body.subetapa ? "nao_iniciada" : def?.[1] ? "concluida" : "em_andamento";
        break;
      }
      case "acesso_concedido":
        p.participantes.push({ user_id: body.user_id, nome: body.user_id === "u-cor-b" ? "Corretor B" : "Corretor", papel: "corretor", ativo: true });
        f.participantes_total = p.participantes.length;
        break;
      case "acesso_revogado":
        p.participantes = p.participantes.filter((x) => x.user_id !== body.user_id);
        f.participantes_total = p.participantes.length;
        break;
      default:
        break;
    }
    const ev = this.touch(p, evento, titulo, body.trilha ?? null);
    const out = { ...this.view(p), eventos: [ev] };
    p.keys.set(key, out);
    return out;
  }
  async minutaComando(id: string): Promise<ComandoResposta> { return this.view(this.proc(id)); }
  async putFinanceiro(id: string, body: Record<string, any>): Promise<Financeiro> {
    await this.financeiro(id);
    const prev = this.fin.get(id);
    if (prev && body.expected_version !== prev.versao_financeiro) throw new ProcessoError(409, "versao_desatualizada", "Este processo mudou enquanto você editava. Atualize e tente de novo.", { versao_atual: prev.versao_financeiro });
    if (body.outros_custos != null && body.outros_custos_centavos != null) throw new ProcessoError(422, "campo_invalido", "Informe outros_custos ou outros_custos_centavos, não os dois.");
    const next = this.calc(id, body, (prev?.versao_financeiro ?? 0) + 1, new Date().toISOString());
    this.fin.set(id, next);
    return next;
  }
  private tipos(): TipoAviso[] {
    const mk = (chave: string, rotulo: string, canais: string[], aplica: boolean): TipoAviso => ({ chave, rotulo, canais, silenciado: this.silenciados.has(chave), aplica_ao_papel: aplica });
    return [mk("responsavel_mudou", "Próxima ação passou para você", ["WhatsApp", "e-mail"], this.staff), mk("prazo_vence", "Prazo vence hoje ou venceu", ["WhatsApp", "e-mail"], this.staff),
      mk("proposta_registrada", "Proposta ou contraproposta registrada", ["WhatsApp"], this.opts.papel === "dono"), mk("etapa_mudou", "Mudança de etapa da casa dele", ["WhatsApp"], !this.staff)];
  }
  async avisos() { return this.tipos(); }
  async putAvisos(silenciados: string[]) { this.silenciados = new Set(silenciados); return this.tipos(); }
  async resumoDiario() { return this.resumo; }
  async putResumoDiario(b: { horario: string; ativo: boolean }) { this.resumo = { ...this.resumo, ...b }; return this.resumo; }
  private pendentes = new Map<string, Documento>();
  async uploadIniciar(id: string, b: UploadBody): Promise<UploadInit> {
    this.need(true);
    this.proc(id);
    if (b.tamanho_bytes > 50 * 1024 * 1024) throw new ProcessoError(413, "arquivo_grande", "O arquivo passa de 50 MB.");
    const documento_id = `d-${++this.seq}`;
    this.pendentes.set(documento_id, { documento_id, parte: b.parte, categoria: b.categoria ?? null, trilha: b.trilha ?? null, subetapa: b.subetapa ?? null, evidencia: b.evidencia ?? null,
      nome: b.nome, tipo: b.tipo, tamanho_bytes: b.tamanho_bytes, mime: b.mime, estado: "pendente", enviado_por: this.opts.userId ?? "u-me", criado_em: new Date().toISOString(), confirmado_em: null });
    return { documento_id, estado: "pendente", upload: { method: "PUT", path: `/${id}/documentos/${documento_id}/conteudo`, content_type: b.mime, expires_at: "" } };
  }
  async uploadEnviar() { /* nothing leaves the device in the Fake */ }
  async uploadConfirmar(id: string, documentoId: string): Promise<Documento> {
    const d = this.pendentes.get(documentoId);
    if (!d) throw new ProcessoError(404, "documento_nao_encontrado", "Não encontrado.");
    const ok: Documento = { ...d, estado: "confirmado", confirmado_em: new Date().toISOString() };
    this.pendentes.delete(documentoId);
    this.docs.set(id, [ok, ...(this.docs.get(id) ?? [])]);
    return ok;
  }
  async documentoAcesso(_id: string, _d: string) { return { url: "about:blank", expires_at: "", nome: "arquivo" }; }
  async minutaPdf() { return { url: "about:blank", expires_at: "", nome_arquivo: "minuta.pdf" }; }
}
