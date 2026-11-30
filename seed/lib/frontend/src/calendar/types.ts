/**
 * Calendar organ -- domain types (Agenda = eventos, Tarefas = tarefas).
 *
 * The wire is pt-BR snake_case (the backend's `/api/agenda/*` + `/api/tarefas/*`). Instants are ISO-8601 with
 * offset; dates are `YYYY-MM-DD`; times `HH:MM` (24 h). Colours are CSS colour strings (a seed token such as
 * `hsl(var(--chart-1))` or a hex the user picked).
 *
 * Spec: products/social-wiring/docs/agenda-tarefas-ux-spec.md
 */

export type AgendaView = 'dia' | 'semana' | '4dias' | 'mes' | 'programacao' | 'ano';
export type AgendaMode = 'agenda' | 'tarefas';

export type Disponibilidade = 'ocupado' | 'livre';
export type Visibilidade = 'padrao' | 'publico' | 'particular';
export type RespostaConvite = 'pendente' | 'sim' | 'nao' | 'talvez';

export type RecurrenceFreq = 'diaria' | 'semanal' | 'mensal' | 'anual';
export type RecurrenceEnd =
  | { tipo: 'nunca' }
  | { tipo: 'em'; data: string }
  | { tipo: 'apos'; ocorrencias: number };

export interface Recurrence {
  freq: RecurrenceFreq;
  /** Every N units (>= 1). */
  intervalo: number;
  /** Weekdays (0 = domingo ... 6 = sábado) for weekly rules. */
  dias_semana?: number[];
  /** Monthly by weekday ordinal: 1..4, or -1 = last. Absent on a monthly rule = same day of the month. */
  ordinal_mes?: number;
  termina: RecurrenceEnd;
}

export interface Convidado {
  email: string;
  nome?: string | null;
  resposta: RespostaConvite;
  organizador?: boolean;
  opcional?: boolean;
  /** The guest's free/busy cannot be shown (footnote asterisk). */
  sem_disponibilidade?: boolean;
}

export interface PermissoesConvidados {
  modificar: boolean;
  convidar: boolean;
  ver_lista: boolean;
}

export const PERMISSOES_PADRAO: PermissoesConvidados = { modificar: false, convidar: true, ver_lista: true };

export type NotificacaoTipo = 'notificacao' | 'email';
export type NotificacaoUnidade = 'minutos' | 'horas' | 'dias' | 'semanas';
export interface Notificacao {
  tipo: NotificacaoTipo;
  quantidade: number;
  unidade: NotificacaoUnidade;
}

export const NOTIFICACOES_PADRAO: Notificacao[] = [
  { tipo: 'notificacao', quantidade: 30, unidade: 'minutos' },
  { tipo: 'notificacao', quantidade: 1, unidade: 'horas' },
  { tipo: 'notificacao', quantidade: 1, unidade: 'dias' },
];

export interface Agenda {
  id: string;
  nome: string;
  cor: string;
  /** `tarefas` = the calendar that carries tasks on the grid. */
  tipo: 'eventos' | 'tarefas';
  visivel: boolean;
  /** Mine (Minhas agendas) vs others (Outras agendas). */
  propria: boolean;
}

export interface Evento {
  id: string;
  agenda_id: string;
  titulo: string;
  inicio: string;
  fim: string;
  dia_inteiro: boolean;
  fuso_horario: string;
  fuso_horario_fim?: string | null;
  recorrencia: Recurrence | null;
  convidados: Convidado[];
  permissoes: PermissoesConvidados;
  local: string | null;
  descricao: string | null;
  /** null = the calendar's colour ("Padrão"). */
  cor: string | null;
  disponibilidade: Disponibilidade;
  visibilidade: Visibilidade;
  notificacoes: Notificacao[];
  link_video: string | null;
  /** The current user declined it (hidden unless "Mostrar eventos recusados"). */
  recusado?: boolean;
}

export type EventoInput = Omit<Evento, 'id'>;

export type TarefasOrdem = 'minha' | 'data' | 'prazo' | 'estrela' | 'titulo';

export interface ListaTarefas {
  id: string;
  nome: string;
  padrao: boolean;
  ordem: TarefasOrdem;
}

export interface Tarefa {
  id: string;
  lista_id: string;
  parent_id: string | null;
  titulo: string;
  detalhes: string | null;
  /** Scheduled date (`YYYY-MM-DD`); null = undated. */
  data: string | null;
  /** Scheduled time (`HH:MM`); null = all-day on `data`. */
  hora: string | null;
  /** Deadline date ("Data de conclusão"). */
  prazo: string | null;
  concluida: boolean;
  concluida_em: string | null;
  estrela: boolean;
  estrela_em: string | null;
  posicao: number;
  recorrencia: Recurrence | null;
  criada_em?: string;
}

export type TarefaInput = Omit<Tarefa, 'id' | 'concluida' | 'concluida_em' | 'estrela_em'> & {
  estrela_em?: string | null;
};

/** Where an action came from (the backend records it on the §12 event row). */
export type OrigemTarefa = 'grade' | 'painel' | 'editor' | 'circulo' | 'popover';

export interface Contato {
  id: string;
  nome: string;
  email: string;
  telefone?: string | null;
  avatar_url?: string | null;
}

export interface AgendaConfig {
  /** Auto-add a video link on the first guest (org setting, default off). */
  video_automatico: boolean;
  fuso_horario: string;
  /** Dim past events (default on). */
  escurecer_passados: boolean;
}

export const AGENDA_CONFIG_PADRAO: AgendaConfig = {
  video_automatico: false,
  fuso_horario: 'America/Sao_Paulo',
  escurecer_passados: true,
};

/** The answer to "send e-mails to the guests?" (recorded as convite_enviado|nao_enviado). */
export type EnvioConvidados = 'enviar' | 'nao_enviar';
