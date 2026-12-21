/**
 * Wire types of the `processo_venda` contract (rev6, `products/social-wiring/projects/processos-venda-REV6.md` section 1) as the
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
  /** `true` = the wording was written by a person for THIS sale (a standard step of the track takes it back). */
  livre?: boolean;
}

// ---- eu / catalogo / passos -------------------------------------------------------------------------------------
export interface Eu {
  user_id: string;
  nome: string;
  papel: Papel;
  capacidades: string[];
}
export interface Opcao {
  valor: string;
  rotulo: string;
}
/** A milestone an installment can be tied to. `so`: it exists in only one kind of sale; `apos`: the phrase a "dias corridos" installment counts from. */
export interface MarcoOpcao extends Opcao {
  so?: "financiamento" | "a_vista";
  apos?: string;
}
export interface Catalogo {
  versao_catalogo?: string;
  bancos: Opcao[];
  marcos_da_entrada: MarcoOpcao[];
  sinal_vencimentos: Opcao[];
  origens_financiamento: Opcao[];
  /** Where the credit was approved (`credito_aprovado_origem`): a financed proposal is never registered without it. */
  origens_credito?: Opcao[];
  /** The clerk of a cash sale (`escrevente`): dorival / antonio / do_cliente / outro, as the server serves them. */
  escreventes?: Opcao[];
  formas_pagamento: Opcao[];
  quem_pediu: Opcao[];
  /** Each track with its stage fields: the label and the wire type of every `trilhas[x].campos` entry come from here. */
  trilhas: CatalogoTrilha[];
}
export interface CampoCatalogo {
  chave: string;
  rotulo: string;
  tipo: TipoCampo;
  opcoes?: Opcao[];
}
export type TipoCampo = "texto" | "data" | "instante" | "inteiro" | "booleano" | "enum" | "valor";
export interface CatalogoTrilha {
  valor: string;
  chave: string;
  rotulo: string;
  rotulo_leigo?: string;
  explicacao?: string;
  campos: CampoCatalogo[];
}
export type TipoPede = "valor" | "data" | "instante" | "inteiro" | "booleano" | "enum" | "texto" | "composicao";
export interface Pede {
  chave: string;
  rotulo: string;
  tipo: TipoPede;
  onde: "data" | "motivo" | "raiz";
  opcoes?: Opcao[];
  obrigatorio: boolean;
  /** The value to send when the user has no reason to change it (today: the latest contract version). Never asked. */
  padrao?: string | number | boolean | null;
}
export type TipoPasso = "principal" | "secundario" | "perigo";
/** One thing the user may do now. The server lists them; the screen never invents a button. */
export interface Passo {
  comando: string;
  trilha: string | null;
  rotulo: string;
  tipo: TipoPasso;
  pede: Pede[];
  bloqueado: string | null;
  /** Additive: when another sale holds the property, the case that does (only for a caller who may open it); the screen links to it. */
  bloqueado_por?: { processo_id: string } | null;
  /** Additive: the sentence to show ("Sim, confirmar" / "Voltar") before sending. Absent => nothing extra for the usual steps. */
  confirmar?: string | null;
  /** rev10: labels of the documents of this step's stage that are still missing (advisory: the sentence above already says it). */
  documentos_faltando?: string[];
  /** rev10: the warning sentence for those documents (shown before the step; it never blocks it). */
  aviso_documentos?: string;
}
export interface Agora {
  frase: string;
  com_quem: PessoaRef | null;
  prazo: string | null;
}

// ---- lista -----------------------------------------------------------------------------------------------------
/** `abertos` = the running cases (the server default, no `situacao`); `todos` = running + closed together; `encerrados` = closed only. */
export type FiltroLista = "comigo" | "abertos" | "todos" | "encerrados";

/** rev8: where the case is, as one code the whole module colours the same way (see `status.tsx`). */
export interface StatusRef { codigo: string; rotulo: string }
/** rev8: the stages as a bar: how many are done of how many, and each one's state. */
export interface Progresso { feitas: number; total: number; etapas: { trilha: string; rotulo: string; estado: EstadoTrilha }[] }

export interface ProcessoItemCompleto {
  visao: "completa";
  status?: StatusRef;
  progresso?: Progresso | null;
  /** Optional: the value of the proposal, when the server lists it (the column is drawn only then). */
  valor_proposto_centavos?: number | null;
  /** Owner only: this deal's own commission; null until it was launched. Absent for everyone else. */
  comissao_total_centavos?: number | null;
  processo_id: string;
  versao: number;
  fase: Fase;
  modalidade: Modalidade | null;
  imovel: { codigo: string | null; titulo: string };
  comprador_nome: string;
  corretor: PessoaRef;
  etapa_principal: EtapaPrincipal;
  com_quem: (PessoaRef & { papel: Papel }) | null;
  proxima_acao: ProximaAcao | null;
  agora: Agora | null;
  prazo_situacao: PrazoSituacao;
  nao_vistos: number;
  ultima_atividade_em: string;
}
export interface ProcessoItemStatus {
  visao: "status";
  status?: StatusRef;
  progresso?: Progresso | null;
  processo_id: string;
  imovel: { codigo: string | null; titulo: string };
  etapa_didatica: { rotulo: string };
  agora?: Agora | null;
  nao_vistos: number;
  atualizado_em: string;
}
export type ProcessoItem = ProcessoItemCompleto | ProcessoItemStatus;

export interface ListaMeta {
  contadores: { decisao?: number; comigo?: number; atrasados?: number; nao_vistos: number; todos: number; encerrados?: number };
  nao_vistos_total: number;
  proximo_cursor: string | null;
  /** Owner only: totals of the open deals of the selection. */
  financeiro?: { comissao_total_centavos: number; imposto_nf_centavos: number; liquido_centavos: number; processos_com_financeiro: number };
}
/** rev8: counts for the filters (by stage and by person), over the whole selection, not only the page. A TOP-LEVEL key of the list body. */
export interface Facetas {
  status?: { codigo: string; rotulo: string; quantidade: number }[];
  pessoas?: { user_id: string; nome: string; quantidade: number }[];
}
export interface Lista {
  data: ProcessoItem[];
  total: number;
  meta: ListaMeta;
  facetas?: Facetas;
}
export interface ListaParams {
  filtro: FiltroLista;
  /** How many cases to ask for (the screen raises it with "Mostrar mais"). */
  limite: number;
  q: string;
}

// ---- composicao / proposta -------------------------------------------------------------------------------------
export interface Composicao {
  valor_proposto_centavos: number;
  sinal: { valor_centavos: number; vencimento: string; data?: string | null };
  entradas: { valor_centavos: number; marco: string; data?: string | null; dias?: number | null; apos?: string | null }[];
  fgts_centavos: number;
  /** "FGTS: Sim" without an amount yet. Absent on older proposals (then only `fgts_centavos` says it). */
  usa_fgts?: boolean;
  /** Financed only: does the buyer work under CLT? Decides payslips or bank statements. Absent = nobody said. */
  comprador_clt?: boolean;
  /** A property goes as part of the payment (each side is buyer and seller). With an amount only `permuta_centavos` travels. */
  tem_permuta?: boolean;
  permuta_centavos?: number;
  saldo: { valor_centavos: number; via: "financiamento_bancario" | "escritura" };
  banco?: string | null;
  banco_texto?: string | null;
  origem_financiamento?: string | null;
  credito_aprovado_origem?: string | null;
}
export type RespostaRodada = "aceita" | "recusada" | "contraproposta" | "expirada" | "desistiu" | null;
export interface Rodada {
  rodada_n: number;
  lado: "comprador" | "vendedor";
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
  bloqueios: { guarda: string; evento?: string; rotulo?: string; faltando: string[] }[];
  acoes_permitidas: string[];
  documentos?: { documento_id: string; evidencia: string | null; nome: string }[];
}
/** rev10: one row of the per-stage document checklist (the server decides what each stage asks). */
export type SituacaoDocumento = "recebido" | "falta" | "nao_se_aplica" | "vencida";
/** A certidão older than the house window (30 days from its issue, owner rule 2026-12-16): when it was issued and the first day it no longer counts. */
export interface CertidaoVencida { emitida_em: string; vencida_em: string }
export interface ItemDocumento {
  chave: string;
  rotulo: string;
  parte: "comprador" | "vendedor" | "imovel" | "venda";
  tipo: "pessoal" | "certidao" | "contrato";
  situacao: SituacaoDocumento;
  documento_ids: string[];
  /** "if any" (a prenuptial agreement): not counted as missing. */
  opcional: boolean;
  /** Data, not a file (an e-mail): marked received by a person. */
  dado: boolean;
  trilha: string | null;
  etapa: string;
  /** Only when `situacao` is "vencida": the newest expired file of the row (redo it). */
  vencida?: CertidaoVencida;
}
export interface EtapaDocumentos { etapa: string; rotulo: string; trilha: string | null; itens: ItemDocumento[]; faltando: number }

export interface ProcessoFicha {
  processo_id: string;
  /** rev10: what each stage collects and what is still missing (a missing document warns, it never blocks a step). */
  documentos_por_etapa?: EtapaDocumentos[];
  status?: StatusRef;
  progresso?: Progresso | null;
  versao: number;
  versao_minuta: number | null;
  /** The owner's archiving (server): the case is in no list and read-only; only `desarquivar` is accepted. */
  arquivado?: boolean;
  /** Staff: the property's ad action still owed (take it off / put it back on the ads, by hand in Vista); null when nothing is owed. */
  anuncio?: AnuncioPendente | null;
  fase: Fase;
  /** The state inside the phase: `cancelado` / `recusada` / `desistida` / `preterida` all sit in `fase: "cancelado"` (why it ended). */
  estado?: string;
  modalidade: Modalidade | null;
  /**
   * How a closed case ended (rev7 server): the whole sentence, the label of the reason (null = print no reason) and the reason itself.
   * `null` while the case is open. Older servers do not send it: the screen then falls back to `estado` / `agora` / `cancelamento`.
   */
  desfecho?: {
    codigo: string; rotulo: string; frase: string; motivo_rotulo: string | null; motivo: string | null; em: string;
    por: { user_id: string; nome: string; papel: string } | null;
  } | null;
  /** `motivo` is null when nobody typed one (an outbid proposal has none); `por` is null when the system ended it. */
  cancelamento: { motivo: string | null; em: string; por: PessoaRef | null } | null;
  imovel: { codigo: string | null; titulo: string; valor_tabela_centavos: number | null };
  comprador: { nome: string };
  vendedor: { nome: string } | null;
  corretor: PessoaRef;
  valor_proposto_centavos: number | null;
  /** The outside broker who shares the sale (a typed name). */
  corretor_parceiro?: string | null;
  /** The clerk of a CASH sale; `nome` is the typed name when `codigo` is "outro". `null` = none chosen (it is optional). */
  escrevente?: { codigo: string; rotulo: string; nome: string | null } | null;
  etapa_principal: EtapaPrincipal;
  regua: ReguaItem[];
  trilhas: Record<string, TrilhaFicha>;
  proposta: { rodada_atual: number; ultima: Rodada | null; rodadas: Rodada[]; composicao_aceita?: Composicao | null; forma?: string; validade?: string | null; condicoes?: string | null; proxima_acao?: (Omit<ProximaAcao, "trilha"> | null) };
  concorrentes: { processo_id: string; lado_atual: string; valor_proposto_centavos: number }[];
  participantes_total: number;
  nao_vistos: number;
  pode: { aprovar_minuta: boolean; exportar_pasta: boolean; conceder_acesso: boolean; encerrar: boolean; mover_etapa?: boolean; definir_escrevente?: boolean; vincular_imovel?: boolean; arquivar?: boolean; desarquivar?: boolean };
  /** Staff only: the card was put here by hand (the board shows `status`; the real work is at `derivada`). null when nobody moved it. */
  etapa_manual?: { etapa: string; rotulo: string; de: { codigo: string; rotulo: string }; derivada: { trilha: string; rotulo: string }; motivo: string | null; por: PessoaRef; em: string } | null;
  agora: Agora | null;
  passos_possiveis: Passo[];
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
  status?: StatusRef;
  progresso?: Progresso | null;
  versao: number;
  imovel: { codigo: string | null; titulo: string };
  etapa_didatica: { rotulo: string; explicacao: string };
  passos: { trilha: string; rotulo_leigo: string; estado: EstadoTrilha | string; subetapa_didatica: string | null; explicacao: string }[];
  proximos_passos: { texto_publico: string; responsavel_rotulo: string; prazo: string | null }[];
  o_que_falta: string[];
  previsao: { texto: string; data: string | null };
  linha_do_tempo: LinhaTempoPublica[];
  nao_vistos: number;
  agora?: Agora | null;
  passos_possiveis?: Passo[];
  /** Additive (D35): what the corretor sees of the negotiation; values/dates are "previsão" when future. */
  propostas?: { rodada_n: number; lado: string; criado_em: string; resposta: RespostaRodada; valor_centavos: number | null; banco?: string | null; banco_texto?: string | null; composicao?: { saldo?: { via?: string }; banco?: string | null; banco_texto?: string | null } }[];
  /** What the corretor sees of the agreed terms (once the proposal is accepted). The bank may sit here or inside `composicao`. */
  valores?: { banco?: string | null; banco_texto?: string | null; composicao?: { saldo?: { via?: string }; banco?: string | null; banco_texto?: string | null } } | null;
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
  tipo: "pessoal" | "certidao" | "contrato";
  tamanho_bytes: number;
  mime: string;
  estado: "pendente" | "confirmado";
  /** user id of whoever sent it (resolve the name with the team list). */
  enviado_por: string;
  /** Who should have collected it / who handed it over / how (the lead's vocabulary; null on a file that is no checklist document). */
  responsavel_coleta_tipo?: ResponsavelColeta | null;
  responsavel_coleta_corretor_id?: string | null;
  recebido_de_corretor_id?: string | null;
  canal?: CanalDocumento | null;
  criado_em: string;
  confirmado_em: string | null;
}

/** How a document reached the office, and who should have collected it: ONE vocabulary for the lead's and the sale's documents. */
export type CanalDocumento = "whatsapp" | "email" | "presencial" | "sistema" | "outro";
export type ResponsavelColeta = "corretor" | "escritorio";
/** A broker of the org's roster (not a user of the system). */
export interface CorretorRoster { id: string; nome: string; ativo?: boolean }
/** The four origin fields of ONE upload: who SHOULD have collected it (required on a checklist upload) and who handed it over / how. */
export interface OrigemDocumento {
  responsavel_coleta_tipo: ResponsavelColeta;
  responsavel_coleta_corretor_id: string | null;
  recebido_de_corretor_id: string | null;
  canal: CanalDocumento | null;
}
/** GET /{id}/documentos/coleta: the roster, this case's broker on it (the pre-filled choice; null = the office), the channels. */
export interface ColetaDocumentos { corretor_id: string | null; corretores: CorretorRoster[]; canais: CanalDocumento[] }
export interface UploadInit {
  documento_id: string;
  estado: "pendente";
  /** SW's own path/mime echo; the browser PUTs the bytes to the BFF path of this document (never to SW). */
  upload: { method: "PUT"; path: string; content_type: string; expires_at: string };
}

// ---- contrato = arquivos (rev6 1.10) -----------------------------------------------------------------------------
export interface ContratoVersao {
  versao_n: number;
  criada_em: string;
  redigida_por: PessoaRef | string | null;
  /** `null` on a version the platform generated or the team typed (it has no file). */
  documento_id: string | null;
  nome: string | null;
  estado: string;
  /** `arquivo` (an uploaded file), `redigida` (clauses typed by the team), `gerada` (the contract generator). */
  origem?: "arquivo" | "redigida" | "gerada" | null;
}

// ---- dados lidos dos documentos + minuta gerada (2026-12-11) ----------------------------------------------------
/** One field read off a document, beside what the team already confirmed for that party. */
export interface CampoLido {
  campo: string;
  rotulo: string;
  valor_lido: string | null;
  confianca: "alta" | "media" | "baixa" | string | null;
  valor_confirmado: string | null;
  origem: "extraido" | "corrigido" | "manual" | null;
}
export interface ExtracaoDocumento {
  documento_id: string;
  parte?: "comprador" | "vendedor";
  categoria?: string;
  /** `adiada` = the reading was parked (the month's spend could not be read, or an older one): nothing was read; the team asks for it again. */
  situacao: "nao_extraivel" | "nao_solicitada" | "em_andamento" | "concluida" | "falhou" | "adiada";
  extracao_id?: string | null;
  modelo?: string | null;
  motivo_falha?: "arquivo_ausente" | "ilegivel" | "erro_do_leitor" | "orcamento_esgotado" | null;
  lida_em?: string | null;
  tipo_provavel?: string | null;
  campos: CampoLido[];
}
export interface DadoConfirmado { campo: string; rotulo: string; valor: string; origem: string | null; em: string | null; por: string | null }
export interface DadosDasPartes { comprador: DadoConfirmado[]; vendedor: DadoConfirmado[] }
export interface FaltaMinuta { campo: string; rotulo: string; onde: string | null; parte_id: string | null }
export interface ProntidaoMinuta {
  pronto: boolean;
  faltando: FaltaMinuta[];
  bloqueios: { codigo: string | null; mensagem: string | null }[];
  confirmacoes_pendentes: { codigo: string | null; mensagem: string | null }[];
  /** Documents (up to the contract stage) that are in neither the sale nor the linked atendimento. While there is one, no contract is made. */
  documentos_faltando: DocumentoFaltando[];
  /** false while a document is missing: a warning only, never a stop (2026-12-16). */
  documentacao_completa?: boolean;
  /** Where the sale and the linked atendimento disagree: both values; the sale's is the one printed. */
  diferencas: DiferencaMinuta[];
  /** Read by the machine on the atendimento and not yet looked at by a person (labels only). */
  a_conferir: string[];
  atendimento: AtendimentoLido | null;
  /** Where each party's spouse in the contract came from (2026-12-17): `venda` = recorded in this sale; `atendimento` = the card's record,
   *  used only because the sale has no spouse yet (the screen warns). */
  conjuges?: ConjugeMinuta[];
}
export interface ConjugeMinuta {
  lado: "comprador" | "vendedor";
  cliente_id: string;
  nome: string | null;
  conjuge_cliente_id: string;
  conjuge_nome: string | null;
  origem: "venda" | "atendimento";
  regime_de_bens: string | null;
  data_casamento: string | null;
}
export interface DocumentoFaltando {
  chave: string;
  rotulo: string;
  parte: ItemDocumento["parte"];
  etapa: string;
  etapa_rotulo: string;
  motivo: "sem_arquivo" | "marcado_sem_arquivo" | "sem_informacao" | "vencida";
  /** The atendimento holds it for some of the people only: who still lacks it. */
  falta_de: string[];
  /** Only when `motivo` is "vencida": the newest expired certidão found (sale, atendimento or SW lead). */
  vencida?: CertidaoVencida;
}
export interface DiferencaMinuta { parte: "comprador" | "vendedor" | "venda"; campo: string; rotulo: string; venda: string | null; atendimento: string | null }
export interface AtendimentoLido { atendimento_id: string; cliente_nome: string | null; contrato_id: string | null }
/** The checklist rows the linked atendimento answers: shown as held there, never asked again. */
export interface DocumentosDoAtendimento {
  atendimento: AtendimentoLido | null;
  linhas: { chave: string; rotulo: string; parte: ItemDocumento["parte"]; completo: boolean; documento_ids: string[]; falta_de: string[];
            /** Certidões found but older than 30 days: they count for nobody (whose, and when they ran out). */
            vencidas?: (CertidaoVencida & { nome: string })[] }[];
}
/** A Social Wiring person (the lead's person), MASKED by SW: enough to tell homonyms apart, never a whole number (LGPD). */
export interface PessoaDoLead {
  cliente_id: string;
  nome: string | null;
  telefone?: string | null;
  email?: string | null;
  cpf?: string | null;
  rg?: string | null;
  lead_status?: string | null;
  corretor?: string | null;
  lead_em?: string | null;
  lead_id?: string | null;
  estado_civil?: string | null;
}
export type LadoDaVenda = "comprador" | "vendedor";
export interface ParteVinculada extends PessoaDoLead { encontrado: boolean; lead_vinculado_id?: string | null; como: string | null; em: string | null; por: string | null }
/** The ONE open atendimento of the linked people about the sale's property, while the sale has none: a suggestion the team confirms. */
export interface AtendimentoSugerido { atendimento_id: string; cliente_id: string; cliente_nome: string | null; imoveis: string[]; criado_em: string | null }
/** Each side of the sale and the SW people linked to it (owner decision 2026-12-16); the proposal's person is only a suggestion. */
export interface PartesLeads { comprador: ParteVinculada[]; vendedor: ParteVinculada[]; sugestao_comprador: PessoaDoLead | null; atendimento_sugerido?: AtendimentoSugerido | null; versao: number }
export interface CandidatoLead extends PessoaDoLead {
  lado_nesta_venda: LadoDaVenda | null;
  /** The person's open atendimentos (newest first, up to 3): what tells two homonyms apart. */
  atendimentos?: { atendimento_id: string; imoveis: string[]; criado_em: string | null; do_imovel: boolean }[];
  atendimento_do_imovel?: boolean;
}
export type PapelNaVenda = "comprador" | "vendedor" | "conjuge" | "procurador" | "representante_legal" | "anuente" | "interveniente";
export type RegimeDeBens = "comunhao_parcial" | "comunhao_universal" | "separacao_total" | "separacao_obrigatoria" | "participacao_final_aquestos";
/** A company of the org (its own box in SW); the CNPJ comes masked to its root. */
export interface EmpresaDaVenda { empresa_id: string; nome: string | null; razao_social: string | null; nome_fantasia: string | null; cnpj: string | null }
/** One person or company of the sale with their role (owner decision 2026-12-16): read from the sale's facts, masked. */
export interface Envolvido extends Partial<PessoaDoLead>, Partial<EmpresaDaVenda> {
  tipo: "pessoa" | "empresa"; id: string; papel: PapelNaVenda; encontrado: boolean; lado: LadoDaVenda | null;
  regime_de_bens: RegimeDeBens | null; data_casamento: string | null; em: string | null; por: string | null; estado_civil?: string | null;
}
/** A party of a side with whoever belongs to it IN THIS SALE: the spouse (one, per sale), procuradores, representantes of a company. */
export interface ParteDoLado extends Envolvido { conjuge: Envolvido | null; procuradores: Envolvido[]; representantes: Envolvido[] }
/** A qualification warning (track Documentos, after the accept): the estado civil first, then the missing spouse. Never a block. */
export interface PendenciaDeQualificacao { cliente_id: string; nome: string | null; lado: LadoDaVenda; trilha: string; codigo: "estado_civil_desconhecido" | "conjuge_faltando"; estado_civil?: string }
/** A spouse the person had in ANOTHER sale, or (`processo_id` null) the one on the person's own record: offered, never copied by itself. */
export interface SugestaoDeConjuge { cliente_id: string; nome: string | null; lado: LadoDaVenda; conjuge: PessoaDoLead; processo_id: string | null; regime_de_bens: RegimeDeBens | null; data_casamento: string | null }
/** An owner registered on the sale's imóvel (Social Wiring `imovel_proprietarios`) who is not a party yet: OFFERED as seller, never linked
 *  by itself (owner 2026-12-18). Masked like any party (`nome`, `cpf` / `cnpj` root). */
export interface SugestaoDeVendedor {
  tipo: "pessoa" | "empresa"; id: string; origem: "manual" | "matricula" | "atendimento" | "venda" | "vista" | null; nome: string | null;
  cpf?: string | null; cnpj?: string | null;
  /** The spouse on the owner's own record: named here, offered as soon as the owner is a seller of the sale. */
  conjuge?: PessoaDoLead | null;
}
export interface EnvolvidosDaVenda {
  lados: Record<LadoDaVenda, ParteDoLado[]>; outros: Envolvido[];
  qualificacao: { aberta: boolean; trilha: string; pendencias: PendenciaDeQualificacao[] };
  sugestoes_de_conjuge: SugestaoDeConjuge[]; sugestoes_de_vendedor?: SugestaoDeVendedor[]; versao: number;
}
export interface CandidatoEmpresa extends EmpresaDaVenda { lado_nesta_venda: LadoDaVenda | null }
/** A certidão consulta emitted for nobody whose CPF/CNPJ or name matches a linked person: offered, never attached by itself. */
export interface CertidaoSolta {
  consulta_id: string; nome: string | null; documento: string | null; tipo_documento: string | null; criado_em: string | null; certidoes: number;
  motivo: "documento" | "nome"; para: { cliente_id: string; nome: string | null; lado: LadoDaVenda };
}
export interface DocumentoDoLead { origem: "cliente" | "certidao" | "imovel"; documento_id: string; cliente_id: string | null; pessoa: string | null; tipo: string; nome: string | null; criado_em: string | null }
/** The checklist rows the files SW holds for the linked people and for the sale's property answer (they count, like the card's), each with its
 *  files. `sem_dono`: uploads of this sale whose owner is not known yet (they count; linking the party files them by itself). */
export interface DocumentosDosLeads { linhas: (DocumentosDoAtendimento["linhas"][number] & { documentos: DocumentoDoLead[] })[]; sem_dono?: string[] }
export interface AtendimentoCandidato {
  atendimento_id: string;
  cliente_nome: string | null;
  imovel_codigo: string | null;
  imoveis: string[];
  criado_em: string | null;
  arquivado: boolean;
  do_lead: boolean;
  do_imovel: boolean;
  pode_escolher: boolean;
  contratos: { contrato_id: string; titulo: string | null; criado_em: string | null }[];
}
export interface AtendimentosDaVenda {
  vinculo: { atendimento_id: string; contrato_id: string | null; como: "automatico" | "escolha_da_equipe"; em: string | null; por: string | null; cliente_nome: string | null } | null;
  total: number;
  candidatos: AtendimentoCandidato[];
}
export interface Minuta {
  estado: string;
  vigente: { versao_n: number; [k: string]: unknown } | null;
  /** Newest first. */
  versoes: ContratoVersao[];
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
  /** The partner agency the property belongs to (null/absent = ours). */
  parceira?: { id: string; nome: string } | null;
  /** An open proposal exists for it (internal screens only; absent on a freshly registered property). It blocks nothing. */
  em_negociacao?: boolean;
}
/** A partner agency of the org's list. */
export interface Parceira { id: string; nome: string }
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
  documento?: Documento;
  recusadas_automaticamente?: string[];
}

// ---- painel (rev8 GET /metricas) ---------------------------------------------------------------------------------
export type PeriodoPainel = "30d" | "90d" | "12m" | "tudo";
export interface Medida { valor: number | null; anterior: number | null }
export interface Metricas {
  periodo: { chave: PeriodoPainel; de: string | null; ate: string };
  anterior: { de: string; ate: string } | null;
  resumo: Record<
    | "propostas_recebidas" | "propostas_aceitas" | "taxa_aceite_bps" | "valor_em_negociacao_centavos" | "valor_em_vendas_centavos" | "vendas_concluidas"
    | "valor_vendido_centavos" | "dias_ate_aceite_mediana" | "dias_ate_conclusao_mediana" | "rodadas_mediana" | "desconto_sobre_tabela_bps_mediana",
    Medida
  >;
  funil: { codigo: string; rotulo: string; quantidade: number; valor_centavos: number | null }[];
  por_status: { codigo: string; rotulo: string; quantidade: number; valor_centavos: number | null }[];
  por_mes: { mes: string; recebidas: number; aceitas: number; concluidas: number; valor_aceito_centavos: number | null }[];
  etapas: { trilha: string; rotulo: string; dias_mediana: number | null; em_andamento: number }[];
  /** Each person's open deadlines, exclusive buckets (`hoje` + `proximos` = the next 7 days). */
  prazos_das_pessoas?: { user_id: string; nome: string; atrasados: number; hoje: number; proximos: number; depois: number; sem_prazo: number; total: number }[];
  corretores: { user_id: string; nome: string; propostas: number; aceitas: number; taxa_aceite_bps: number | null; valor_aceito_centavos: number | null }[];
  perdas: { codigo: string; rotulo: string; quantidade: number }[];
  parados: { processo_id: string; imovel_titulo: string; comprador_nome: string | null; status: StatusRef; dias_sem_movimento: number }[];
  meta?: { casos_analisados: number; teto: number; truncado: boolean; gerado_em: string };
}

/** The property's ad action owed (owner 2026-12-12, phase 1): the sentence to show and the "Feito" command that records who/when. */
export interface AnuncioPendente {
  acao: "retirar" | "reativar";
  texto: string;
  comando: string;
  fora: boolean;
}
