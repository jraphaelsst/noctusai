/**
 * Human labels for document types — one map per surface, one definition each.
 *
 * WHY THIS FILE EXISTS
 * --------------------
 * `useFinanciamento.ts` already carried `TIPO_LABEL` for the deal's paperwork.
 * The retention screen (Configurações → Retenção) needs the same labels plus
 * the cliente surface's, and a second copy of the first map is how the two
 * silently drift apart — one gets a new type, the other keeps showing the raw
 * slug. So both live here and `useFinanciamento` re-exports its half.
 *
 * 🔴 THE KEYS ARE THE SERVER'S CONTRACT, THE VALUES ARE FOR PEOPLE. A type
 * missing from a map falls back to its slug, which is ugly but readable —
 * never blank. Blank would look like a rendering bug; a slug looks like a
 * label nobody has written yet, which is exactly what it is.
 */

/** `atendimento_documentos` — the deal's closing paperwork (migration 078,
 *  extended by migration 171 with the negociação/financiamento extraction
 *  set — `sw-negociacao-extracao-contract.md` §A). `guia_itbi` and
 *  `comprovante_itbi` join the EXISTING "Escritura" group (the server adds
 *  them to `tipos_escritura`); `proposta_financiamento` and
 *  `contrato_financiamento` are the new "Financiamento" group's two types. */
export const TIPO_LABEL: Record<string, string> = {
  certidao_casamento: "Certidão de casamento",
  escritura_pacto: "Escritura do pacto",
  registro_pacto: "Registro do pacto",
  comprovante_residencia: "Comprovante de residência",
  imposto_renda_com_recibo: "Imposto de renda (com recibo de entrega)",
  carteira_trabalho: "Carteira de trabalho",
  extratos_fgts: "Extratos do FGTS",
  comprovante_residencia_1ano: "Comprovante de residência (há 1 ano)",
  guia_itbi: "Guia de ITBI",
  comprovante_itbi: "Comprovante de pagamento do ITBI",
  proposta_financiamento: "Proposta de financiamento",
  contrato_financiamento: "Contrato de financiamento",
};

/** `cliente_documentos` — the client's own file (migration 057). */
export const TIPO_LABEL_CLIENTE: Record<string, string> = {
  contrato: "Contrato",
  proposta: "Proposta comercial",
  comprovante_pagamento: "Comprovante de pagamento",
  comprovante_endereco: "Comprovante de endereço",
  ficha_cadastral: "Ficha cadastral / formulário do banco",
  planta_imovel: "Planta do imóvel",
  foto_imovel: "Foto do imóvel",
  outro: "Outro documento",
  rg: "RG",
  cpf: "CPF",
  certidao_casamento: "Certidão de casamento",
  certidao_nascimento: "Certidão de nascimento",
  pacto_antenupcial: "Pacto antenupcial",
  // P0c contract §F — the identity item's own two upload slots
  // (`IdentidadeChecklistRow`) and the Serasa Crednet checklist item (§H8).
  cnh: "CNH",
  cin: "CIN — Carteira de Identidade Nacional",
  serasa_crednet: "Serasa Crednet",
  // Migration 438 — what the sale checklist files in the person's box.
  documento_identidade: "Documento de identidade",
  certidao_estado_civil: "Certidão de estado civil",
  comprovante_renda: "Comprovante de renda",
  cnd_federal: "Certidão da Receita Federal",
  trf3_sp: "Certidão da Justiça Federal (1ª instância)",
  trf3: "Certidão da Justiça Federal (2ª instância)",
  trt2_digital: "Certidão trabalhista digital",
  trt2_fisico: "Certidão trabalhista física",
  cnd_trabalhista_tst: "Certidão de débitos trabalhistas (CNDT)",
  tjsp_esaj: "Certidão TJSP e-SAJ",
  tjsp_eproc: "Certidão TJSP e-Proc",
  cenprot: "Certidão CENPROT",
  certidao_unica_sp: "Certidão Única de Débitos (SP)",
};

/** `empresa_documentos` — a company's own file (P0c contract migration
 *  167, §A.3). Today only `cartao_cnpj`, the CHECK constraint's sole
 *  accepted value. */
export const TIPO_LABEL_EMPRESA: Record<string, string> = {
  cartao_cnpj: "Cartão CNPJ",
};

/** `imovel_documentos` — the property's own file (migration 075, retention
 *  joined in 111). Keys mirror `documento_retencao_politicas`' seeded
 *  platform rows for `superficie = 'imovel'`. */
export const TIPO_LABEL_IMOVEL: Record<string, string> = {
  matricula: "Matrícula do imóvel",
  guia_iptu: "Guia de IPTU",
  texto_extraido: "Texto transcrito da matrícula",
  // Migration 118 — the contract's imóvel CND group.
  cnd_iptu: "CND de IPTU",
  cnd_condominio: "CND de condomínio",
};

/**
 * The label for one type on one surface, falling back to the slug.
 *
 * `superficie` is the same value the retention API uses, so a caller never has
 * to know which of the three maps to reach for.
 */
export function rotuloTipo(superficie: string, tipo: string): string {
  const map =
    superficie === "cliente"
      ? TIPO_LABEL_CLIENTE
      : superficie === "imovel"
        ? TIPO_LABEL_IMOVEL
        : superficie === "empresa"
          ? TIPO_LABEL_EMPRESA
          : TIPO_LABEL;
  return map[tipo] ?? tipo;
}

/**
 * The label a person reads for a `tipo_documento` key -- NEVER the raw
 * snake_case key (`certidao_casamento`). One resolver for every surface that
 * names a document type from a server payload: the server's own label
 * (`rotulo`, `proveniencia.fontes.ROTULOS_TIPO_DOCUMENTO`) wins, then the
 * maps above, then a humanized slug as a last resort. A value that is
 * already prose (not a slug) is returned as is.
 */
export function rotuloTipoDocumento(
  tipo: string | null | undefined,
  rotuloServidor?: string | null,
): string {
  const bruto = (tipo ?? "").trim();
  const ehSlug = /^[a-z0-9]+(_[a-z0-9]+)+$|^[a-z0-9]+$/.test(bruto);
  if (bruto && !ehSlug) return bruto;
  const doServidor = (rotuloServidor ?? "").trim();
  if (doServidor && doServidor !== bruto) return doServidor;
  const mapa = TIPO_LABEL_CLIENTE[bruto] ?? TIPO_LABEL[bruto];
  if (mapa) return mapa;
  const humano = bruto.replace(/_/g, " ");
  return humano ? humano.charAt(0).toUpperCase() + humano.slice(1) : "documento";
}
