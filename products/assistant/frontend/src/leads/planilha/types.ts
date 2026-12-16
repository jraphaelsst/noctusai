/** Wire types of the leads table and its reports (`products/social-wiring/projects/leads-relatorios-CONTRACT.md`), as the BFF `/api/leads/*` hands them over. */
export type Transacao = "venda" | "locacao";
export type Temperatura = "frio" | "morno" | "quente";
export type TipoLead = "novo" | "retorno" | "desconhecido";
export type Plano = "simples" | "destaque" | "super_destaque" | "triplo_destaque";

/** One line of the table: one lead that arrived. */
export interface LinhaLead {
  id: string;
  data_entrada: string;
  codigo_imovel: string | null;
  cliente_nome: string | null;
  contato: string | null;
  origem: { id: string; label: string } | null;
  /** The canal as it was typed in the old spreadsheet, when it is not one of ours yet. */
  origem_raw: string | null;
  atendente: { id: string; nome: string } | null;
  atendente_raw: string | null;
  corretor: { id: string; nome: string } | null;
  corretor_raw: string | null;
  transacao: Transacao | null;
  tipo_lead: TipoLead;
  temperatura: Temperatura | null;
  anuncio_tier: Plano | null;
  observacoes: string | null;
  needs_review: boolean;
}

export type Visao = "mes" | "semana" | "livre";
export interface ParamsTabela {
  visao: Visao;
  /** Any day of the month / week shown. */
  ref: string;
  de: string;
  ate: string;
  canal: string;
  atendente: string;
  corretor: string;
  transacao: string;
  temperatura: string;
  imovel: string;
  q: string;
  page: number;
}
export interface PaginaTabela { data: LinhaLead[]; total: number; page: number; page_size: number; periodo: { de: string; ate: string } }

/** What the forms send. Only the keys that changed go in an edit; `null` clears one. */
export interface CorpoLinha {
  data_entrada?: string;
  codigo_imovel?: string | null;
  cliente_nome?: string | null;
  contato?: string | null;
  origem_id?: string | null;
  atendente_id?: string | null;
  corretor_id?: string | null;
  transacao?: Transacao | null;
  tipo_lead?: TipoLead;
  temperatura?: Temperatura | null;
  anuncio_tier?: Plano | null;
  observacoes?: string | null;
}

export interface Opcao { id: string; label: string; ativo: boolean }
export interface Opcoes { canais: Opcao[]; atendentes: Opcao[]; corretores: Opcao[] }

export type TipoRelatorio = "semanal" | "mensal" | "personalizado";
export interface FiltrosRelatorio {
  canal_id?: string[]; atendente_id?: string[]; corretor_id?: string[]; imovel?: string[];
  transacao?: Transacao; tipo_lead?: "novo" | "retorno"; temperatura?: Temperatura; plano?: Plano;
}
export interface ItemRelatorio {
  id: string;
  kind: TipoRelatorio;
  periodo_inicio: string;
  periodo_fim: string;
  filtros: FiltrosRelatorio;
  origem: "agendado" | "manual";
  gerado_em: string;
}
export interface ListaRelatorios { data: ItemRelatorio[]; total: number; limit: number; offset: number }

export interface EventoRelatorio {
  id: string;
  event_type: string;
  canal: "whatsapp" | "email" | null;
  resultado: string | null;
  occurred_at: string;
  data: { destinatarios?: number; implantacao?: boolean } | null;
}

export interface GrupoLeads { id: string | null; label: string; total: number; share_pct: number | null; anterior: number; var_anterior_pct: number | null }
export interface GrupoFunil { id: string | null; label: string; leads: number; visitas: number; propostas: number; vendas: number }
export interface GrupoVendas { id: string | null; label: string; vendas: number; valor_centavos: number }
export interface VendaLead { encerrado_em: string; imovel_codigo: string | null; valor_centavos: number | null; canal: string | null; corretor: string | null; dias_ate_venda: number | null; fonte: string }
export interface PayloadRelatorio {
  comparativos: { anterior: { de: string; ate: string }; ano_anterior: { de: string; ate: string } };
  leads: {
    total: number; novos: number; retornos: number; sem_tipo: number;
    anterior: number; ano_anterior: number; var_anterior_pct: number | null; var_ano_pct: number | null;
    por_canal: GrupoLeads[]; por_corretor: GrupoLeads[]; por_atendente: GrupoLeads[];
    temperatura: Record<Temperatura | "sem_informacao", number>;
    transacao: Record<Transacao | "sem_informacao", number>;
    plano: Record<Plano | "sem_informacao", number>;
    top_imoveis: { codigo: string; total: number }[];
  };
  funil: { total: { leads: number; visitas: number; propostas: number; vendas: number }; por_canal: GrupoFunil[]; por_corretor: GrupoFunil[] };
  vendas: {
    vendas: number; valor_centavos: number; dias_ate_venda: { n: number; media: number | null; mediana: number | null };
    por_canal: GrupoVendas[]; por_corretor: GrupoVendas[]; lista: VendaLead[]; lista_truncada: boolean;
  };
  /** `nota` is the server's note to developers: never shown. */
  campanhas: { disponivel: boolean; por_canal: { label: string; investimento_centavos: number; leads: number; cpl_centavos: number | null }[] };
  qualidade: { sem_canal: number; sem_corretor: number; sem_atendente: number; vendas_sem_canal: number };
}
export interface Relatorio extends ItemRelatorio { payload: PayloadRelatorio; eventos?: EventoRelatorio[] }
export interface PedidoRelatorio { de: string; ate: string; filtros: FiltrosRelatorio }
export type Formato = "xlsx" | "pdf";

export interface ConfigRelatorios { semanal_ativo: boolean; mensal_ativo: boolean; entregar_whatsapp: boolean; entregar_email: boolean; emails: string[] }
/** What each channel would REALLY do today: the server says it, the screen never guesses. */
export interface EntregaRelatorios {
  whatsapp: { estado: "real" | "simulado"; implantacao: boolean | null; destinatarios: number | null; sem_telefone: number | null };
  email: { estado: "configurado" | "nao_configurado" };
}
export interface ConfiguracaoRelatorios { data: ConfigRelatorios; entrega: EntregaRelatorios }

export type Cadastro = "canais" | "atendentes";
export interface ItemCadastro { id: string; nome: string; ativo: boolean; apelidos: { id: string; texto: string }[] }
export interface ListaCadastro { data: ItemCadastro[]; nao_reconhecidos: { texto: string; leads: number }[] }
