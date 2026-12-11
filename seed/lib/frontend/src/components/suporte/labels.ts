/** pt-BR vocabulary of the Suporte organ (mirrors `noctusai_lib.domain.suporte.lifecycle`; the backend is the source of truth). */
export type ChamadoEstado = 'aberto' | 'em_atendimento' | 'aguardando_cliente' | 'resolvido' | 'fechado';
export type ChamadoCategoria = 'duvida_de_uso' | 'defeito' | 'pedido_de_melhoria' | 'cobranca_e_creditos' | 'acesso_e_login' | 'outro';
export type ChamadoPrioridade = 'normal' | 'alta';
export type MotivoResolucao =
  | 'orientacao_dada' | 'defeito_corrigido' | 'pedido_registrado_no_roadmap' | 'sem_resposta_do_cliente'
  | 'duplicado' | 'fora_de_escopo' | 'cancelado_pelo_autor';

export const ESTADO_LABEL: Record<ChamadoEstado, string> = {
  aberto: 'Aberto',
  em_atendimento: 'Em atendimento',
  aguardando_cliente: 'Aguardando você',
  resolvido: 'Resolvido',
  fechado: 'Fechado',
};
/** The team's view of "aguardando_cliente" (the customer's label above reads "Aguardando você"). */
export const ESTADO_LABEL_EQUIPE: Record<ChamadoEstado, string> = { ...ESTADO_LABEL, aguardando_cliente: 'Aguardando cliente' };

export const CATEGORIA_LABEL: Record<ChamadoCategoria, string> = {
  duvida_de_uso: 'Dúvida de uso',
  defeito: 'Defeito',
  pedido_de_melhoria: 'Pedido de melhoria',
  cobranca_e_creditos: 'Cobrança e créditos',
  acesso_e_login: 'Acesso e login',
  outro: 'Outro',
};
export const CATEGORIAS = Object.keys(CATEGORIA_LABEL) as ChamadoCategoria[];

export const MOTIVO_RESOLUCAO_LABEL: Record<MotivoResolucao, string> = {
  orientacao_dada: 'Orientação dada',
  defeito_corrigido: 'Defeito corrigido',
  pedido_registrado_no_roadmap: 'Pedido registrado no roadmap',
  sem_resposta_do_cliente: 'Sem resposta do cliente',
  duplicado: 'Duplicado',
  fora_de_escopo: 'Fora de escopo',
  cancelado_pelo_autor: 'Cancelado pelo autor',
};
/** The reasons a resolve may carry (the other two are written by close/cancel). */
export const MOTIVOS_AO_RESOLVER: MotivoResolucao[] = [
  'orientacao_dada', 'defeito_corrigido', 'pedido_registrado_no_roadmap', 'sem_resposta_do_cliente',
];

export const EVENTO_LABEL: Record<string, string> = {
  created: 'Chamado aberto',
  chamado_assumido: 'Equipe assumiu o chamado',
  chamado_respondido_pela_equipe: 'Equipe respondeu',
  cliente_respondeu: 'Cliente respondeu',
  aguardando_cliente_marcado: 'Aguardando resposta do cliente',
  chamado_resolvido: 'Chamado resolvido',
  chamado_reaberto: 'Chamado reaberto',
  chamado_fechado: 'Chamado fechado',
  chamado_recategorizado: 'Categoria alterada',
  prioridade_alterada: 'Prioridade alterada',
  chamado_avaliado: 'Avaliação registrada',
};
