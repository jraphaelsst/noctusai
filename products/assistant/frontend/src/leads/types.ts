/**
 * Wire types of "Leads" (the `pre_venda` module): what the BFF (`/api/pre-venda/*`) sends, exactly as the contract and its goldens
 * say (`products/social-wiring/projects/pre-venda-CONTRACT.md`). Identifiers and enum values are the server's; every word the person
 * reads is made on the screen.
 */
import type { CanalDocumento, ResponsavelColeta } from "@/processos/types";
export type Situacao = "novo" | "com_corretor" | "conversando" | "visita_marcada" | "visitou" | "credito" | "sem_resposta" | "conferir" | "proposta" | "encerrado";
export type PapelLead = "coordenacao" | "gerencia" | "dono" | "admin";
export type AbaLead = "tarefas" | "todos" | "encerrados";

export interface EuLead {
  user_id: string;
  nome: string;
  papeis: string[];
  /** The module is switched on for this organisation. */
  ativo: boolean;
}

export interface Corretor { id: string; nome: string }
/** `referencia` is Vista's reference (e.g. ONE0000), apart from the ad title; null for a launch name that has no Vista record (then `titulo` is the name). */
export interface Imovel { codigo: string; titulo: string; valor_centavos: number | null; referencia?: string | null }
/** Who attends a property first: the main broker Vista named (`vista`); `padrao` = Vista did not inform, the org's stand-in (never shown as a captador). */
export interface Captador { id: string; nome: string; origem: "vista" | "padrao" }

export interface ItemLead {
  id: string;
  cliente: { nome: string };
  imovel: Imovel | null;
  situacao: Situacao;
  rotulo: string;
  tarefa: string | null;
  corretor: Corretor | null;
  volta_em: string | null;
  atrasado_dias: number;
  visitas: number;
  entrou_em: string;
  encerramento: Encerramento | null;
  /** The commands the viewer may run on this lead from the list (the server's answer, e.g. `["encerrar"]`): the card menu offers only these. */
  acoes: string[];
}
export interface Contagens {
  abas: Record<AbaLead, number>;
  situacoes: Record<Situacao, number>;
}
export interface ListaLeads { itens: ItemLead[]; contagens: Contagens; cursor: string | null }
export interface ParamsLista { aba: AbaLead; q: string; situacao: string; corretor: string; limite: number }

export interface Opcao { valor: string; rotulo: string }
export interface CampoAcao {
  chave: string;
  tipo: "corretor" | "data" | "booleano" | "texto" | "texto_longo" | "enum" | "uuid" | "objeto";
  obrigatorio: boolean;
  opcoes?: Opcao[];
}
export interface Acao { comando: string; rotulo: string; campos: CampoAcao[]; principal?: boolean }

export interface Encerramento { tipo: string; motivo_chave: string | null; motivo: string | null; motivo_texto: string | null }
/** `quando` = when it HAPPENED; `registrado_em` = when it was RECORDED, only when different (a back-filled visit / lead), else null. */
export interface LinhaHistorico { quando: string; registrado_em?: string | null; autor: string; texto: string }
export interface PropostaSugerida {
  cliente_id: string;
  imovel_codigo: string | null;
  corretor_id: string | null;
  /** Not in the contract's § 6, but in every golden: the words the Nova proposta form is pre-filled with. */
  cliente_nome?: string;
  corretor_nome?: string | null;
  imovel_titulo?: string | null;
  valor_centavos?: number | null;
}

export type FormaPagamento = "financiado" | "a_vista";
export type OrigemCredito = "banco" | "conosco";
export interface CreditoLead { aprovado: boolean; origem: OrigemCredito | null; aprovado_em: string | null; recusas: number;
  /** What decides the documents of the financing, as far as somebody said (null = not asked): carried into the proposal form. */
  banco?: string | null; usa_fgts?: boolean | null; clt?: boolean | null }

/** The property a proposal starts with: a visited property, or `perguntar` = the form asks which one. */
export type ImovelDaProposta = Imovel | "perguntar";

export interface CasoLead {
  id: string;
  versao: number;
  cliente: { nome: string; telefone: string | null };
  origem: { fonte: string; rotulo: string };
  imovel: Imovel | null;
  situacao: Situacao;
  rotulo: string;
  tarefa: string | null;
  corretor: Corretor | null;
  volta_em: string | null;
  atrasado_dias: number;
  visitas: number;
  visita_em: string | null;
  /** The booked hour of that visit ("HH:MM", org calendar) when it was said. */
  visita_hora?: string | null;
  /** The property of the booked visit (none named = null), and the properties whose visit HAPPENED: each one can become a proposal. */
  visita_imovel?: Imovel | null;
  visitados?: Imovel[];
  proximo_passo: string | null;
  entrou_em: string;
  situacao_desde: string | null;
  reentradas: number;
  reentrada_em: string | null;
  terminal: boolean;
  encerramento: Encerramento | null;
  caso_anterior_id: string | null;
  perfil: Record<string, string>;
  /** What the campaign already tells (labelled "da campanha"); a key the person answered is not here. */
  perfil_campanha?: Record<string, string>;
  /** The free next step written for THIS lead, and the standard wording behind it. */
  passo_livre?: string | null;
  passo_padrao?: string | null;
  captador?: Captador | null;
  /** Who a lead waits under until it is distributed (derived; no broker yet). */
  responsavel?: Corretor | null;
  /** How the person pays as far as the lead knows; null = never said. */
  forma_pagamento?: FormaPagamento | null;
  /** The credit: `aprovado` with where it was approved (`banco` = the client's own bank app, `conosco` = through the agency) and the day. */
  credito?: CreditoLead;
  historico: LinhaHistorico[];
  acoes: Acao[];
  processos: string[];
  proposta_sugerida: PropostaSugerida | null;
}

export interface CriterioPerfil { chave: string; rotulo: string; tipo: string; opcoes?: Opcao[] }
export interface ConfiguracaoLead {
  versao: number;
  ativo: boolean;
  validos: boolean;
  motivos: { chave: string; rotulo: string }[];
  criterios: CriterioPerfil[];
  situacoes: { chave: Situacao; rotulo: string }[];
  /** The stored intake settings, verbatim: the owner's "Configurações" screen sends them back untouched (only `responsavel_id` is edited there). */
  entrada?: { responsavel_id: string | null } & Record<string, unknown>;
  /** The stored label overrides, verbatim (round-tripped by the "Configurações" screen). */
  rotulos?: Record<string, unknown>;
}

export interface NumerosLead {
  totais: { chegaram: number; em_andamento: number; visitas_feitas: number; propostas: number };
  por_situacao: { situacao: Situacao; rotulo: string; total: number; mais_antigo_dias: number | null }[];
  por_corretor: { corretor_id: string; nome: string; leads: number; visitas: number; propostas: number }[];
  encerramentos: { motivo_chave: string | null; rotulo: string; total: number }[];
  silencio: { ficaram_sem_resposta: number; responderam_depois: number };
}

// ----------------------------------------------------------------------------- documents of a lead (stage map 2026-12-11)

/** The lead stages of the ONE catalog (SW `documentos_etapas.ETAPAS_LEAD`); the rows themselves come from the server. */
export type EtapaLead = "primeiro_contato" | "antes_da_visita" | "credito" | "proposta";
export type { CanalDocumento, ResponsavelColeta } from "@/processos/types";

export interface DocumentoLead {
  documento_id: string;
  categoria: string;
  parte: string;
  tipo: string;
  etapa: EtapaLead;
  nome: string;
  mime: string;
  tamanho_bytes: number;
  estado: "pendente" | "confirmado";
  enviado_por: string;
  responsavel_coleta_tipo: ResponsavelColeta;
  responsavel_coleta_corretor_id: string | null;
  recebido_de_corretor_id: string | null;
  canal: CanalDocumento | null;
  criado_em: string;
  confirmado_em: string | null;
}

/** GET /{id}/documentos: the minimum documentation template per lead stage, what is missing, the files, whether the caller may upload now. */
export interface DocumentosLead {
  caso_id: string;
  etapa_atual: EtapaLead | null;
  etapas: import("../processos/types").EtapaDocumentos[];
  /** command -> labels of what is missing for it (advisory, never a block). */
  avisos: Record<string, string[]>;
  documentos: DocumentoLead[];
  pode_enviar: boolean;
  corretor_id: string | null;
  canais: CanalDocumento[];
}

/** The metadata of ONE upload: who SHOULD have collected it (required on a staff upload) and who handed it over / how (optional). */
export interface EnvioDocumentoLead {
  categoria: string;
  responsavel_coleta_tipo: ResponsavelColeta;
  responsavel_coleta_corretor_id: string | null;
  recebido_de_corretor_id: string | null;
  canal: CanalDocumento | null;
}

export interface UploadInitLead { documento_id: string; estado: "pendente"; upload: { method: "PUT"; path: string; content_type: string; expires_at: string } }
