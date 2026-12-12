/**
 * Negociação estruturada — the itemised deal terms a contract is drafted
 * from: parcelas, quem recebe cada uma, intermediários, posse and permuta.
 *
 * 🔴 EVERY MONEY VALUE IS A STRING, END TO END.
 * Same rule as `@/hooks/useNegociacao` — the backend computes and serialises
 * in `Decimal` so the parts add up to the whole. Parsing these to `Number`
 * for anything but display would reintroduce the float error the backend
 * went to trouble to avoid, and the place it would surface is a payout.
 *
 * 🔴 NULLABILITY — every `*_at` and optional field is nullable.
 * F0 lesson: a fresh row returned `updated_at: null` while the FE typed it
 * `string`. Every timestamp here is `string | null`.
 */

export type ParcelaTipo =
  | "sinal"
  | "intermediaria"
  | "financiamento"
  /** The FGTS part of the financed payment as its OWN parcela, with no
   *  vencimento/evento of its own (contrato-pagamentos-CONTRACT §3, migration
   *  192: allowed again — printed inside the financing paragraph, never
   *  numbered). The other way to enter the same split is `valor_fgts` on the
   *  `financiamento` parcela; using both is `FGTS_EM_DUPLICIDADE`. */
  | "fgts"
  | "saldo"
  | "direta"
  /** A payment made by handing over a `permuta_ativos` (natureza
   *  `permuta_imovel`) instead of money — see `permuta_ativo_ids`. */
  | "permuta";

/** Selectable on a NEW parcela. Several `sinal` tranches (consecutive in
 *  `ordem`) and several `permuta` parcelas are valid shapes since migration
 *  192 — nothing here limits them to one. */
export const PARCELA_TIPOS_CRIAVEIS: ParcelaTipo[] = [
  "sinal",
  "intermediaria",
  "financiamento",
  "fgts",
  "saldo",
  "direta",
  "permuta",
];

/**
 * Where a provenance-tracked negociação value came from —
 * `sw-negociacao-extracao-contract.md` §C.4/§C.6. `"extraido"` is a machine
 * reading awaiting confirmation (`confirmado_em == null`) or already
 * confirmed (`confirmado_em` set); `"derivado"` is the H4 intermediária
 * suggestion, accepted by an explicit click, never applied silently;
 * `"manual"` is a human typing it in — every manual writer stamps this on
 * write (contract §C, "Manual writers must stamp provenance"). `null` means
 * the row predates migration 171 and has no provenance recorded.
 */
export type NegociacaoOrigem = "manual" | "extraido" | "derivado";

export const NEGOCIACAO_ORIGEM_LABEL: Record<NegociacaoOrigem, string> = {
  manual: "Digitado manualmente",
  extraido: "Extraído de documento",
  derivado: "Sugestão calculada",
};

export function rotuloNegociacaoOrigem(origem: string | null | undefined): string {
  if (!origem) return "—";
  return NEGOCIACAO_ORIGEM_LABEL[origem as NegociacaoOrigem] ?? origem;
}

/** Who confirmed a machine-read value — the same `{id, nome}` shape the rest
 *  of this product uses for an actor reference (`AtorRef`). */
export interface NegociacaoAtorRef {
  id: string;
  nome: string | null;
}

export interface NegociacaoParcela {
  id: string;
  tipo: ParcelaTipo;
  /** BRL as a decimal string, e.g. "6750.00". `null` since migration 171 —
   *  a D2 rejection empties an extracted parcela's valor rather than
   *  deleting the row (contract §C.4); the manual create API still requires
   *  a value. Render `null` as "—, falta", never as "—" alone. */
  valor: string | null;
  vencimento: string | null;
  /** Migration 294. `"mes"` = only the month of `vencimento` counts ("até
   *  maio de 2027"). Optional for a pre-294 backend ⇒ read as `"dia"`. */
  vencimento_precisao?: "dia" | "mes";
  /** Migration vencimento_marcos — WHEN the parcela falls due: `"data"` (the
   *  `vencimento` date) or an event marco (`MarcoPrazo`), optionally plus
   *  `vencimento_prazo_dias` dias corridos. `null` = not defined yet.
   *  Optional for an older backend (read a set `vencimento` as `"data"`). */
  vencimento_marco?: MarcoPrazo | null;
  vencimento_prazo_dias?: number | null;
  evento: string | null;
  forma_pagamento: string | null;
  favorecido_id: string | null;
  confissao_divida: boolean;
  /** Migration 114. Paying this parcela triggers the brokerage payment. */
  dispara_corretagem: boolean;
  /** Migration 114. `tipo === "permuta"` only — the `permuta_ativos`
   *  (natureza `permuta_imovel`) this parcela is paid with. */
  permuta_ativo_ids: string[];
  /** Migration 192. `tipo === "financiamento"` only — the FGTS part of the
   *  financed payment (`< valor`; the financed part is `valor − valor_fgts`).
   *  Optional for a pre-192 backend. */
  valor_fgts?: string | null;
  /** Migration 192. The parcela paid to SEVERAL favorecidos (2+), by value
   *  or by percentage — exclusive with `favorecido_id`. Sums are checked by
   *  the contract gate, not on save. Optional for a pre-192 backend. */
  favorecidos_divisao?: ParcelaDivisao[];
  ordem: number;
  /** Migration 171 provenance (contract §C.4) — `null` on a legacy row. */
  origem: NegociacaoOrigem | null;
  documento_id: string | null;
  extraido_em: string | null;
  confirmado_por: NegociacaoAtorRef | null;
  confirmado_em: string | null;
  created_at: string | null;
  updated_at: string | null;
}

/** One share of a split parcela. `favorecido_id` is `null` only when the
 *  favorecido was deleted after the split was made. `valor` XOR
 *  `percentual` (both blank while drafting). */
export interface ParcelaDivisao {
  id: string;
  favorecido_id: string | null;
  valor: string | null;
  percentual: string | null;
  ordem: number;
}

/** The write shape of one share (`favorecidos_divisao[]` on POST/PATCH). */
export interface ParcelaDivisaoIn {
  favorecido_id: string;
  valor?: string | null;
  percentual?: string | null;
}

/** The tipos paid INTO an account — the only ones a split applies to. */
export const PARCELA_TIPOS_DIVISIVEIS: ParcelaTipo[] = ["sinal", "intermediaria", "direta", "saldo"];

export interface NegociacaoFavorecido {
  id: string;
  nome: string;
  cpf_cnpj: string | null;
  banco: string | null;
  agencia: string | null;
  conta: string | null;
  pix: string | null;
  /** H5 (owner, 2026-09-25) — filled from the Quadro Resumo's seller-credit
   *  account, matched to a vendedor by CPF. `null` on a hand-typed row (the
   *  ordinary case today — favorecidos otherwise stay `MANUAL_APENAS`). */
  origem: NegociacaoOrigem | null;
  documento_id: string | null;
  confirmado_em: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export type IntermediarioTipo = "percentual" | "valor_fixo";

/**
 * Migration 162. `"intermediario"` (default): a contracted party the
 * generated contract's commission-clause header QUALIFIES (CRECI required)
 * — the only meaning this table had before 162. `"parceiro_split"`: a
 * commission-split beneficiary that is never qualified in the header and
 * never requires a CRECI (a company or person sharing a cut of the
 * commission, not a licensed broker) — matches reference contract 08's own
 * shape, where a 3rd beneficiary appears only in the split-payment
 * paragraph, never in "as empresas a seguir qualificadas".
 */
export type IntermediarioNatureza = "intermediario" | "parceiro_split";

export const INTERMEDIARIO_NATUREZA_LABELS: Record<IntermediarioNatureza, string> = {
  intermediario: "Corretor / intermediário (com CRECI)",
  parceiro_split: "Parceiro sem CRECI (recebe parte da comissão)",
};

export type PessoaTipo = "pf" | "pj";

/** Migration 114 — PF/PJ qualification shared by create/patch/read. Every
 *  field nullable: an intermediário may be registered with only nome/CRECI
 *  for a long time before the qualification is filled in. */
export interface IntermediarioQualificacao {
  favorecido_id: string | null;
  pessoa_tipo: PessoaTipo | null;
  documento: string | null;
  email: string | null;
  endereco_cep: string | null;
  endereco_logradouro: string | null;
  endereco_numero: string | null;
  endereco_complemento: string | null;
  endereco_bairro: string | null;
  endereco_cidade: string | null;
  endereco_uf: string | null;
  representante_nome: string | null;
  representante_cpf: string | null;
  /** Migration 285 — the representative's own CRECI-F + printed region. */
  representante_creci: string | null;
  representante_creci_regiao: string | null;
}

export interface NegociacaoIntermediario extends IntermediarioQualificacao {
  id: string;
  corretor_id: string | null;
  nome: string;
  creci: string | null;
  tipo: IntermediarioTipo;
  /** Percentage (0-100) as a string when `tipo === "percentual"`, BRL
   *  decimal string when `tipo === "valor_fixo"`. Never parsed to float. */
  valor: string | null;
  /** Migration 162 — see `IntermediarioNatureza`. */
  natureza: IntermediarioNatureza;
  /** Free-text CRM metadata (why a 'parceiro_split' shares the commission)
   *  — never rendered into the generated contract. */
  papel: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface NegociacaoCompletude {
  completo: boolean;
  faltando: string[];
}

/**
 * Every key `negociacao_estruturada_service._completude`'s `faltando` can
 * name (backend `negociacao_estruturada_service.py::_completude`) — same
 * label-map-with-fallback treatment `qualificacaoCompletude.ts`'s
 * `FALTANDO_LABELS`/`rotuloFaltando` already established for the (unrelated)
 * qualificação-civil completude, so a raw backend key never reaches the
 * operator as literal text.
 */
export const NEGOCIACAO_FALTANDO_LABELS: Record<string, string> = {
  valor_negociado: "Valor negociado não informado",
  parcelas: "Nenhuma parcela cadastrada",
  parcelas_nao_cobrem_valor_negociado: "As parcelas não cobrem o valor negociado",
  posse: "Termos de posse não preenchidos",
  parcela_permuta_sem_imoveis: "Parcela de permuta sem imóveis de permuta vinculados",
};

/** pt-BR label for one `faltando` entry, falling back to the raw key so an
 *  unrecognised (future) key is still visible rather than silently dropped. */
export function rotuloNegociacaoFaltando(chave: string): string {
  return NEGOCIACAO_FALTANDO_LABELS[chave] ?? chave;
}

// ─── Termos do negócio (migration 114) — the contract clauses no document
// carries. `TermosNegocioPutBody` on the backend: PUT replaces this WHOLE
// object, an absent key is stored as null — every field here is nullable and
// a write always sends the complete shape. ─────────────────────────────────

export type PosseMarco = "assinatura" | "parcela" | "protocolo_registro";
/** The imóvel's posse may also fall on a fixed calendar date (migration 201). */
export type PosseMarcoImovel = PosseMarco | "data_fixa";

export type OnusQuitacao =
  | "compradores_prazo"
  | "interveniente_quitante"
  | "parcela"
  | "ja_quitado"
  /** Migration 192 — the seller pays the lien off by bank slip, within
   *  `onus_prazo_dias` (required, like `compradores_prazo`). */
  | "vendedores_boleto";

export type CorretagemContratantes = "vendedores" | "compradores" | "partes";

export interface NegociacaoTermos {
  posse_prazo_dias: number | null;
  posse_marco: PosseMarcoImovel | null;
  posse_marco_parcela_id: string | null;
  /** ISO date; set exactly when `posse_marco` is "data_fixa". */
  posse_data: string | null;

  permuta_posse_prazo_dias: number | null;
  permuta_posse_marco: PosseMarco | null;
  permuta_posse_marco_parcela_id: string | null;
  permuta_obrigacoes_entrega: string | null;

  itens_integrantes: string | null;
  /** Migration 163 — `true` = a human confirmed this deal has NO itens
   *  integrantes. With `itens_integrantes` null and this `false`, the
   *  question is UNANSWERED and contract generation blocks. */
  itens_integrantes_ausente_confirmado: boolean;
  /** `null` = unanswered (blocks generation); `false` is a real "não". */
  ad_corpus: boolean | null;
  /** Migration 206 — `true` (default): the sinal prints as Parcela 01 even
   *  when ordered later. `false`: the contract follows the parcela order
   *  exactly. Optional for a pre-206 backend (read as `true`). */
  sinal_primeira_parcela?: boolean;
  obrigacoes_vendedor: string | null;
  /** Migration 299 — where the contract prints `obrigacoes_vendedor`:
   *  `"onus"` (default — a paragraph of the ÔNUS clause) or `"certidoes"`
   *  (lettered "a) …; b) …" inside DAS CERTIDÕES E DOCUMENTOS, after the
   *  certidão groups). Optional for a pre-299 backend (read as `"onus"`). */
  obrigacoes_vendedor_local?: ObrigacoesVendedorLocal;

  onus_quitacao: OnusQuitacao | null;
  onus_prazo_dias: number | null;
  /** Migration 193 — `YYYY-MM-DD`: the day the baixa request was filed at
   *  the Registro de Imóveis. Required when `onus_quitacao = 'ja_quitado'`.
   *  Optional for a pre-193 backend. */
  onus_baixa_protocolo_em?: string | null;

  /** % ao mês, e.g. "1.5". Never parsed to float. */
  confissao_juros_am: string | null;
  confissao_garantia: string | null;

  corretagem_contratantes: CorretagemContratantes | null;
  corretagem_num_parcelas: number | null;

  /** Migration 207 — per-clause special conditions, keyed by the contract
   *  generator's own clause ids (`termos_opcoes.clausulas[].chave`). Only
   *  clauses with text are present. Optional for a pre-207 backend (read as
   *  none). */
  clausulas_extras?: ClausulasExtras;
  /** Migration 207 — per-deal override of the office's daily posse fine, a
   *  decimal string ("150.50"); `null` = the office default
   *  (`termos_opcoes.posse_multa_diaria_padrao`). Optional for a pre-207
   *  backend. */
  posse_multa_diaria?: string | null;
  /** Migration vencimento_marcos — when the financing contract must be signed
   *  and when the escritura must be signed: a marco (same vocabulary as the
   *  parcelas, `termos_opcoes.marcos_prazo`) + dias corridos, or `"data"` + a
   *  date. Optional for an older backend. */
  financiamento_prazo_marco?: MarcoPrazo | null;
  financiamento_prazo_dias?: number | null;
  financiamento_prazo_data?: string | null;
  escritura_prazo_marco?: MarcoPrazo | null;
  escritura_prazo_dias?: number | null;
  escritura_prazo_data?: string | null;
}

/** Migration vencimento_marcos — the ONE vocabulary of "when" (backend
 *  `card_hub/marcos_prazo.py`): a fixed date or an event of the deal. */
export type MarcoPrazo =
  | "data"
  | "assinatura_contrato_particular"
  | "apresentacao_boleto_financiamento"
  | "assinatura_contrato_financiamento"
  | "assinatura_escritura";

/** The marcos that are events of the financing (need a financed deal). */
export const MARCOS_DO_FINANCIAMENTO: MarcoPrazo[] = [
  "apresentacao_boleto_financiamento",
  "assinatura_contrato_financiamento",
];

/** Server-served option (`termos_opcoes.marcos_prazo`): the label is the
 *  backend's, never re-typed here. */
export interface MarcoPrazoOpcao {
  chave: MarcoPrazo;
  rotulo: string;
  aceita_prazo_dias: boolean;
}

/** "acrescentar" prints the typed paragraphs after the clause's standard ones;
 *  "substituir" replaces the clause body (heading and number are kept). */
export type ClausulaExtraModo = "acrescentar" | "substituir";

export interface ClausulaExtra {
  /** One paragraph per non-blank line. */
  texto: string;
  modo: ClausulaExtraModo;
}

export type ClausulasExtras = Record<string, ClausulaExtra>;

/** Read-only, server-derived: what the termos editor needs to render its
 *  migration-207 controls. NEVER part of a PUT. */
export interface TermosOpcoes {
  /** The generator's clauses that accept special conditions, in contract
   *  order (`numeracao.ORDEM_CLAUSULAS`). */
  clausulas: {
    chave: string;
    rotulo: string;
    /** The clause only exists in some contracts (confissão, intermediação…). */
    condicional: boolean;
  }[];
  /** The office's daily posse fine (decimal string) — the per-deal
   *  override's placeholder; `null` when the office has none registered. */
  posse_multa_diaria_padrao: string | null;
  /** Migration vencimento_marcos — the "when" vocabulary, in display order.
   *  Optional for an older backend (then no marco selector is offered). */
  marcos_prazo?: MarcoPrazoOpcao[];
}

/** PUT body — same shape as `NegociacaoTermos` minus the read-only parts
 *  (there are none; every field here IS the write surface). Kept as a
 *  distinct alias so a future read-only addition to `NegociacaoTermos` does
 *  not silently widen what a PUT is allowed to send. */
export type TermosNegocioPut = NegociacaoTermos;

/** Migration 299 — `atendimento_negociacao_termos.obrigacoes_vendedor_local`. */
export type ObrigacoesVendedorLocal = "onus" | "certidoes";

export const POSSE_MARCOS: PosseMarco[] = ["assinatura", "parcela", "protocolo_registro"];
export const POSSE_MARCOS_IMOVEL: PosseMarcoImovel[] = [...POSSE_MARCOS, "data_fixa"];
export const ONUS_QUITACOES: OnusQuitacao[] = [
  "compradores_prazo",
  "interveniente_quitante",
  "parcela",
  "ja_quitado",
  "vendedores_boleto",
];

/** The quitação forms whose clause REQUIRES a deadline — `onus_prazo_dias`.
 *  `vendedores_boleto` is optional (deal 857 signed without one). */
export const ONUS_QUITACOES_COM_PRAZO: OnusQuitacao[] = ["compradores_prazo"];
export const CORRETAGEM_CONTRATANTES: CorretagemContratantes[] = [
  "vendedores",
  "compradores",
  "partes",
];

export const POSSE_MARCO_LABELS: Record<PosseMarcoImovel, string> = {
  assinatura: "Na assinatura",
  parcela: "No pagamento de uma parcela",
  protocolo_registro: "No protocolo do registro",
  data_fixa: "Em data fixa",
};

export const ONUS_QUITACAO_LABELS: Record<OnusQuitacao, string> = {
  compradores_prazo: "Compradores quitam, em prazo",
  interveniente_quitante: "Interveniente quitante",
  parcela: "Quitado com uma parcela",
  ja_quitado: "Já quitado",
  vendedores_boleto: "Vendedores quitam por boleto, em prazo",
};

export const CORRETAGEM_CONTRATANTES_LABELS: Record<CorretagemContratantes, string> = {
  vendedores: "Vendedores",
  compradores: "Compradores",
  partes: "Ambas as partes",
};

export interface NegociacaoEstruturada {
  atendimento_id: string;
  valor_negociado: string | null;
  /** Migration 171 quintet on `atendimento_negociacao.valor_negociado`
   *  (contract §C.3). H2 (owner): no document is authoritative — ANY
   *  disagreement between a document and the current value, or between two
   *  documents, opens a conflict for a human (`NegociacaoConflito`) rather
   *  than overwriting silently. `origem` is `null` until a document or a
   *  person has ever written this field. */
  valor_negociado_origem: NegociacaoOrigem | null;
  valor_negociado_documento_id: string | null;
  valor_negociado_em: string | null;
  valor_negociado_confirmado_por: NegociacaoAtorRef | null;
  valor_negociado_confirmado_em: string | null;
  /** `valor_negociado − Σ(parcelas financiamento+fgts)`, computed
   *  server-side, never stored (contract §B "Recursos próprios"). `null`
   *  while `valor_negociado` is unset. Shown read-only as "a distribuir". */
  a_distribuir: string | null;
  saldo_nao_alocado: string | null;
  posse_data: string | null;
  posse_condicoes: string | null;
  permuta_ativo_id: string | null;
  parcelas: NegociacaoParcela[];
  favorecidos: NegociacaoFavorecido[];
  intermediarios: NegociacaoIntermediario[];
  termos: NegociacaoTermos;
  /** Migration 207; optional for a pre-207 backend. */
  termos_opcoes?: TermosOpcoes;
  completude: NegociacaoCompletude;
}

// ─── Write payloads ─────────────────────────────────────────────────────────

export interface ParcelaCreate {
  tipo: ParcelaTipo;
  valor: string;
  vencimento?: string | null;
  /** Migration 294. Only sent when the caller offers month precision. */
  vencimento_precisao?: "dia" | "mes";
  /** Migration vencimento_marcos. Only sent by the negociação (not aditivos). */
  vencimento_marco?: MarcoPrazo | null;
  vencimento_prazo_dias?: number | null;
  evento?: string | null;
  forma_pagamento?: string | null;
  favorecido_id?: string | null;
  confissao_divida?: boolean;
  /** Migration 114. */
  dispara_corretagem?: boolean;
  /** Migration 114. `tipo === "permuta"` only. */
  permuta_ativo_ids?: string[];
  /** Migration 192. `financiamento` only; PATCH `null` clears it. */
  valor_fgts?: string | null;
  /** Migration 192. Divisible tipos only, 2+ entries; on PATCH a present
   *  list REPLACES the split and `[]` removes it; exclusive with
   *  `favorecido_id` (send `favorecido_id: null` in the same PATCH). */
  favorecidos_divisao?: ParcelaDivisaoIn[];
  ordem?: number;
}

export type ParcelaPatch = Partial<ParcelaCreate>;

export interface DividirSaldoPayload {
  /** 1-360. */
  num_parcelas: number;
  /** Defaults server-side to "direta". */
  tipo?: ParcelaTipo;
  forma_pagamento?: string | null;
  favorecido_id?: string | null;
  vencimento_inicial?: string | null;
}

export interface FavorecidoCreate {
  nome: string;
  cpf_cnpj?: string | null;
  banco?: string | null;
  agencia?: string | null;
  conta?: string | null;
  pix?: string | null;
}

export type FavorecidoPatch = Partial<FavorecidoCreate>;

/** `pessoa_tipo`/`documento`/... are OPTIONAL, and omitting a key is not the
 *  same as sending it `null`: the service infers `pessoa_tipo` from
 *  `documento` only when the `pessoa_tipo` KEY IS ABSENT from the JSON body
 *  (`"pessoa_tipo" not in valores` — see `negociacao_estruturada_service
 *  ._normalizar_qualificacao`). Sending `pessoa_tipo: null` explicitly BLOCKS
 *  that inference. The form builds this payload accordingly — see
 *  `NegociacaoEstruturadaPanel.IntermediarioFormDialog`. */
export interface IntermediarioCreate extends Partial<IntermediarioQualificacao> {
  corretor_id?: string | null;
  nome: string;
  creci?: string | null;
  /** Defaults server-side to "percentual". */
  tipo?: IntermediarioTipo;
  valor?: string | null;
  /** Defaults server-side to "intermediario". See `IntermediarioNatureza`. */
  natureza?: IntermediarioNatureza;
  papel?: string | null;
}

export type IntermediarioPatch = Partial<IntermediarioCreate>;

/** The subset of the existing `.../negociacao` PATCH this panel writes to —
 *  posse and permuta only. See `useNegociacaoPosseMutation`. */
export interface NegociacaoPossePatch {
  posse_data?: string | null;
  posse_condicoes?: string | null;
  permuta_ativo_id?: string | null;
}

export const PARCELA_TIPO_LABELS: Record<ParcelaTipo, string> = {
  sinal: "Sinal",
  intermediaria: "Intermediária",
  financiamento: "Financiamento",
  fgts: "FGTS",
  saldo: "Saldo",
  direta: "Direta",
  permuta: "Permuta",
};

export const INTERMEDIARIO_TIPO_LABELS: Record<IntermediarioTipo, string> = {
  percentual: "Percentual",
  valor_fixo: "Valor fixo",
};
