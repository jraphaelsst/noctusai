/**
 * Wire types of the `processo_venda` contract (rev5, `products/social-wiring/projects/processos-venda-CONTRACT.md`) as the
 * BFF serves them (`/api/processos/*`). Money = integer centavos, dates = ISO, ids = uuid. Responses are ADDITIVE: every
 * field this screen does not read is simply not declared here.
 */

export type Papel = "dono" | "admin" | "corretor";
export type Fase = "proposta" | "em_andamento" | "encerrado" | "cancelado";
export type Modalidade = "financiado" | "a_vista";
export type PrazoSituacao = "sem_prazo" | "no_prazo" | "vence_hoje" | "atrasado";
export type Visibilidade = "status" | "equipe";
export type EstadoTrilha = "nao_iniciada" | "em_andamento" | "concluida";

export interface Envelope<T> {
  data: T;
  total?: number;
  meta?: Record<string, any>;
}

export interface Subetapa {
  codigo: string;
  rotulo: string;
}
export interface PessoaRef {
  user_id: string;
  nome: string;
}
export interface EtapaPrincipal {
  trilha: string;
  rotulo: string;
  subetapa?: Subetapa | null;
}
export interface ReguaItem {
  trilha: string;
  rotulo: string;
  estado: EstadoTrilha;
  subetapa?: Subetapa | null;
}
export interface ProximaAcao {
  texto: string;
  responsavel: PessoaRef;
  prazo: string | null;
  trilha?: string;
}

// ---- catalogo --------------------------------------------------------------------------------------------------
export interface CampoCatalogo {
  chave: string;
  rotulo: string;
  tipo: "money" | "date" | "datetime" | "text" | "select" | "number" | "boolean" | "checklist" | "phone" | "cpf" | "cnpj";
  opcoes?: string[];
}
export interface TrilhaCatalogo {
  chave: string;
  rotulo: string;
  rotulo_leigo?: string;
  explicacao?: string;
  ordem: number;
  condicao: "sempre" | "financiado" | "a_vista";
  subetapas: { codigo: string; rotulo: string; rotulo_leigo?: string; evento: string; terminal: boolean }[];
  campos: CampoCatalogo[];
}
export interface Catalogo {
  versao_catalogo: string;
  trilhas: TrilhaCatalogo[];
  formas_pagamento?: { chave: string; rotulo: string }[];
  quem_pediu?: { chave: string; rotulo: string }[];
  tipos_aviso?: { chave: string; rotulo: string; canais: string[]; quem_pode_silenciar?: string[] }[];
}

// ---- lista -----------------------------------------------------------------------------------------------------
export type FiltroLista = "decisao" | "comigo" | "atrasados" | "nao_vistos" | "todos";

export interface ProcessoItemCompleto {
  visao: "completa";
  processo_id: string;
  versao: number;
  fase: Fase;
  modalidade: Modalidade | null;
  imovel: { codigo: string; titulo: string };
  comprador_nome: string;
  corretor: PessoaRef;
  etapa_principal: EtapaPrincipal;
  com_quem: (PessoaRef & { papel: Papel }) | null;
  proxima_acao: ProximaAcao | null;
  prazo_situacao: PrazoSituacao;
  nao_vistos: number;
  ultima_atividade_em: string;
  /** The six fronts of the progress indicator (staff items; same shape as the ficha's). */
  regua: ReguaItem[];
}
export interface ProcessoItemStatus {
  visao: "status";
  processo_id: string;
  imovel: { codigo: string; titulo: string };
  etapa_didatica: { rotulo: string };
  nao_vistos: number;
  atualizado_em: string;
}
export type ProcessoItem = ProcessoItemCompleto | ProcessoItemStatus;

export interface ListaMeta {
  contadores: { decisao?: number; comigo?: number; atrasados?: number; nao_vistos: number; todos: number };
  nao_vistos_total: number;
  proximo_cursor: string | null;
  /** Dono only (additive): totals for the Financeiro line. */
  financeiro?: { comissao_total_centavos: number; imposto_nf_centavos: number; liquido_centavos: number; processos_com_financeiro: number };
}
export interface Lista {
  data: ProcessoItem[];
  total: number;
  meta: ListaMeta;
}
export interface ListaParams {
  filtro: FiltroLista;
  etapa: string;
  /** staff only: filter by the corretor user id ("" = all). Sent to the API, never filtered client-side. */
  corretor?: string;
  /** Opaque cursor of the page to load (`meta.proximo_cursor` of the previous one); absent = first page. */
  cursor?: string;
  q: string;
}

// ---- composicao / proposta -------------------------------------------------------------------------------------
export type SinalVencimento = "na_assinatura" | "ate_24h" | "ate_48h" | "data";
export type EntradaMarco = "na_assinatura" | "entrega_certidoes_vendedores" | "assinatura_contrato_financiamento" | "data";
export interface Composicao {
  valor_tabela_centavos?: number | null;
  valor_proposto_centavos: number;
  sinal: { valor_centavos: number; vencimento: SinalVencimento; data?: string | null };
  entradas: { valor_centavos: number; marco: EntradaMarco; data?: string | null }[];
  fgts_centavos: number;
  saldo: { valor_centavos: number; via: "financiamento_bancario" | "escritura" };
  banco?: string | null;
  banco_texto?: string | null;
  origem_financiamento?: "ja_aprovado_fora" | "vai_fazer_com_a_one" | null;
}
export type RespostaRodada = "aceita" | "recusada" | "contraproposta" | "expirada" | "desistiu" | null;
export interface Rodada {
  rodada_n: number;
  lado: "comprador" | "vendedor" | "gilson";
  composicao: Composicao;
  criado_em: string;
  criado_por: { nome: string };
  resposta: RespostaRodada;
  respondida_em: string | null;
  validade?: string | null;
  condicoes?: string | null;
}

// ---- ficha (staff) ---------------------------------------------------------------------------------------------
export interface TrilhaFicha {
  estado: EstadoTrilha;
  subetapa: Subetapa | null;
  campos: Record<string, unknown>;
  proxima_acao: Omit<ProximaAcao, "trilha"> | null;
  prazo_situacao: PrazoSituacao;
  bloqueios: { guarda: string; faltando: string[] }[];
  acoes_permitidas: string[];
  documentos?: { documento_id: string; evidencia: string | null; nome: string }[];
}
export interface ProcessoFicha {
  processo_id: string;
  versao: number;
  versao_minuta: number | null;
  fase: Fase;
  modalidade: Modalidade | null;
  cancelamento: { motivo: string; em: string; por: string } | null;
  imovel: { codigo: string; titulo: string; valor_tabela_centavos: number | null };
  comprador: { nome: string };
  vendedor: { nome: string } | null;
  corretor: PessoaRef;
  valor_proposto_centavos: number | null;
  etapa_principal: EtapaPrincipal;
  regua: ReguaItem[];
  trilhas: Record<string, TrilhaFicha>;
  proposta: { rodada_atual: number; ultima: Rodada | null; rodadas: Rodada[]; forma?: string; validade?: string | null; condicoes?: string | null };
  concorrentes: { processo_id: string; lado_atual: string; valor_proposto_centavos: number }[];
  participantes_total: number;
  nao_vistos: number;
  pode: { aprovar_minuta: boolean; exportar_pasta: boolean; conceder_acesso: boolean; encerrar: boolean };
}

// ---- status didatico (corretor + staff) ------------------------------------------------------------------------
export interface LinhaTempoPublica {
  seq: number;
  quando: string;
  quem: { nome: string; papel: string };
  texto_publico: string;
}
export interface ProcessoStatus {
  processo_id: string;
  versao: number;
  imovel: { codigo: string; titulo: string };
  etapa_didatica: { rotulo: string; explicacao: string };
  passos: { trilha: string; rotulo_leigo: string; estado: EstadoTrilha | string; subetapa_didatica: string | null; explicacao: string }[];
  proximos_passos: { texto_publico: string; responsavel_rotulo: string; prazo: string | null }[];
  o_que_falta: string[];
  previsao: { texto: string; data: string | null };
  linha_do_tempo: LinhaTempoPublica[];
  nao_vistos: number;
  /** Additive (D35): what the corretor sees of the negotiation; values/dates are "previsão" when future. */
  propostas?: { rodada_n: number; lado: string; criado_em: string; resposta: RespostaRodada; valor_centavos: number | null }[];
}

// ---- historico / comentarios -----------------------------------------------------------------------------------
export interface HistoricoItem {
  seq: number;
  quando: string;
  ator: { user_id: string | null; nome: string; papel: string } | { sistema: string };
  evento: string;
  trilha: string | null;
  titulo: string;
  antes: string | null;
  depois: string | null;
  motivo: string | null;
}
export interface Comentario {
  comentario_id: string;
  trilha: string | null;
  texto: string;
  autor: { user_id: string; nome: string; papel: string };
  em: string;
  visibilidade: Visibilidade;
}

// ---- documentos ------------------------------------------------------------------------------------------------
export interface Documento {
  documento_id: string;
  parte: "comprador" | "vendedor" | "imovel" | "venda";
  categoria: string | null;
  trilha: string | null;
  subetapa?: string | null;
  evidencia: string | null;
  nome: string;
  tipo: "pessoal" | "certidao";
  tamanho_bytes: number;
  mime: string;
  estado: "pendente" | "confirmado";
  /** user id of whoever sent it (resolve the name with the team list). */
  enviado_por: string;
  criado_em: string;
  confirmado_em: string | null;
}
export interface UploadInit {
  documento_id: string;
  estado: "pendente";
  /** SW's own path/mime echo; the browser PUTs the bytes to the BFF path of this document (never to SW). */
  upload: { method: "PUT"; path: string; content_type: string; expires_at: string };
}

// ---- minuta ----------------------------------------------------------------------------------------------------
export interface Clausula {
  numero: number;
  titulo: string;
  texto: string;
  alterada: boolean;
}
export interface Minuta {
  minuta_id: string;
  versao_minuta: number;
  estado: "em_redacao" | "aguardando_aprovacao" | "devolvida";
  vigente: { versao_n: number; aprovada_por: PessoaRef; aprovada_em: string; redigida_por: PessoaRef } | null;
  copia_de_trabalho: { versao_n: number; estado: string; clausulas_alteradas: number[]; redigida_por: PessoaRef | string; atualizada_em: string };
  rodada: number;
  assinada: boolean;
  d4sign: { estado: string; link?: string } | null;
  clausulas: Clausula[];
  apontamentos_abertos: number;
  apontamentos_reincidentes: number;
  pode: {
    redigir: boolean;
    enviar_para_aprovacao: boolean;
    aprovar: boolean;
    devolver: boolean;
    enviar_as_partes: boolean;
    enviar_para_assinatura: boolean;
    marcar_assinada: boolean;
  };
}
export interface MinutaVersao {
  versao_n: number;
  estado: "vigente" | "substituida" | "devolvida";
  assinada: boolean;
  redigida_por: PessoaRef;
  redigida_em: string;
  criada_em: string;
  aprovada_por: PessoaRef | null;
  aprovada_em: string | null;
  devolvida_por: PessoaRef | null;
  devolvida_em: string | null;
  pdf_disponivel: boolean;
}
export interface MinutaComparacao {
  de: number;
  para: number;
  clausulas: {
    numero: number;
    titulo: string;
    alterada: boolean;
    texto_de: string;
    texto_para: string;
    diff: { op: "igual" | "inserido" | "removido"; texto: string }[];
  }[];
  resumo: { clausulas_alteradas: number; adicionadas: number[]; removidas: number[] };
}
export type QuemPediu = "comprador" | "vendedor" | "advogado_comprador" | "advogado_vendedor" | "interno";
export interface Apontamento {
  apontamento_id: string;
  clausula: { numero: number; titulo: string };
  quem_pediu: QuemPediu;
  pedido: string;
  decide: PessoaRef;
  decisao: null | "aceito" | "recusado" | "ajustado";
  justificativa: string | null;
  decidido_por: string | null;
  decidido_em: string | null;
  versao_n_entrada: number;
  reincidente: boolean;
  criado_em: string;
}
export interface ApontamentosResposta {
  data: Apontamento[];
  meta: { abertos: number; reincidentes: number; total: number };
}

// ---- acessos / avisos / financeiro -----------------------------------------------------------------------------
export interface Participante {
  user_id: string;
  nome: string;
  papel: Papel;
  registrou_proposta?: boolean;
  desde?: string;
  ativo: boolean;
  implicito?: boolean;
}
export interface Membro {
  user_id: string;
  nome: string;
  papel: Papel;
  ativo: boolean;
  corretor: boolean;
}
export interface Imovel {
  codigo: string;
  titulo: string;
  bairro?: string | null;
  valor_tabela_centavos: number | null;
  corretor_principal?: { nome: string } | null;
}
export interface TipoAviso {
  chave: string;
  rotulo: string;
  canais: string[];
  silenciado: boolean;
  aplica_ao_papel: boolean;
}
export interface ResumoDiario {
  horario: string;
  ativo: boolean;
  previa: string;
}
export interface Financeiro {
  processo_id: string;
  comissao_venda: { valor_centavos: number; pct_bps: number | null };
  comissao_financiamento: { valor_centavos: number };
  outros_custos_centavos: number | null;
  /** The monthly rate in force for this deal: `congelada` once the NF was emitted, else `do_mes`; null before any rate is set. */
  aliquota_nf: { bps: number | null; fonte: "congelada" | "do_mes" | null };
  imposto_nf_centavos: number;
  comissao_total_centavos: number;
  /** Derived server-side (venda + financiamento - imposto - outros); never sent. */
  liquido_centavos: number;
  atualizado_em: string | null;
  atualizado_por: string | null;
  versao_financeiro: number;
}
export interface Aliquota { aliquota_bps: number | null; competencia: string | null }

// ---- commands --------------------------------------------------------------------------------------------------
export interface ComandoResposta {
  processo_id: string;
  versao: number;
  eventos: { seq: number; nome: string; em: string }[];
  visao: "ficha" | "status";
  ficha?: ProcessoFicha;
  status?: ProcessoStatus;
  minuta?: Minuta;
  documento?: Documento;
  recusadas_automaticamente?: string[];
}
