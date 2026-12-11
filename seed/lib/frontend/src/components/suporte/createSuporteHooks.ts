/**
 * `createSuporteHooks(api)` -- the Suporte routers as TanStack Query v5 hooks.
 *
 *   member (mounted in Core, Assistant, Social Wiring):  /api/suporte/chamados...
 *   team   (Core only, platform admin):                  the product passes `equipePath` (privileged chunk only)
 *
 * Contract: `project-history/plans/suporte/CONTRACT-suporte-chamados.md`. Envelope `{ data }` / `{ data, total }`.
 *
 * Loading follows the two-signal rule (never `isLoading`): `showSkeleton` = first load only, `isRefreshing` = refetch over data.
 * Every write COMMITS the server's row into the list + detail entries it touches (`useCacheWriteMutation`), never only invalidates.
 */
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { listOps, useCacheWriteMutation } from '../../cache-writes';
import type { ApiClient } from '../../api';
import type { ChamadoCategoria, ChamadoEstado, ChamadoPrioridade, MotivoResolucao } from './labels';

export interface Chamado {
  id: string;
  numero: number;
  org_id: string;
  autor_id: string;
  autor_nome?: string | null;
  autor_email?: string | null; // team view only
  produto: string;
  pagina_atual?: string | null;
  titulo: string;
  descricao: string;
  estado: ChamadoEstado;
  origem: 'escalado_pelo_bot' | 'pedido_na_conversa' | 'botao_direto';
  categoria: ChamadoCategoria;
  prioridade: ChamadoPrioridade;
  conversa_id?: string | null;
  atribuido_a?: string | null;
  motivo_resolucao?: MotivoResolucao | null;
  motivo_fechamento?: string | null;
  resolvido_em?: string | null;
  nota?: number | null;
  comentario_avaliacao?: string | null;
  created_at: string;
  updated_at: string;
}
export interface ChamadoMensagem {
  id: number | string;
  chamado_id: string;
  autor_tipo: 'membro' | 'equipe';
  autor_nome?: string | null;
  conteudo: string;
  interna?: boolean;
  created_at: string;
}
export interface ChamadoEvento {
  id?: number | string;
  event_type: string;
  actor_kind?: string | null;
  created_at: string;
  data?: Record<string, unknown>;
}
export interface ChamadoDetalhe extends Chamado {
  mensagens: ChamadoMensagem[];
  eventos: ChamadoEvento[];
  conversa?: { papel: string; conteudo: string; created_at: string }[];
}
export interface ChamadoLista { data: Chamado[]; total: number }

export interface AbrirChamadoBody {
  titulo: string;
  descricao: string;
  categoria?: ChamadoCategoria;
  pagina_atual?: string;
  conversa_id?: string | null;
}
export interface FiltrosEquipe {
  estado?: ChamadoEstado | '';
  produto?: string;
  categoria?: ChamadoCategoria | '';
  prioridade?: ChamadoPrioridade | '';
}

export type SuporteApi = Pick<ApiClient, 'get' | 'post' | 'patch'>;

export const SUPORTE_KEYS = {
  meus: ['suporte', 'meus'] as const,
  org: ['suporte', 'org'] as const,
  detalhe: (id: string) => ['suporte', 'detalhe', id] as const,
  fila: (f: FiltrosEquipe) => ['suporte', 'fila', f.estado ?? '', f.produto ?? '', f.categoria ?? '', f.prioridade ?? ''] as const,
  filaTodas: ['suporte', 'fila'] as const,
  detalheEquipe: (id: string) => ['suporte', 'detalhe-equipe', id] as const,
};

function loadingSignals<T extends { isPending: boolean; isFetching: boolean; data: unknown }>(q: T) {
  const hasData = q.data !== undefined && q.data !== null;
  return { ...q, showSkeleton: q.isPending && !hasData, isRefreshing: q.isFetching && hasData };
}
function msg(err: unknown, fallback: string): string {
  const m = (err as { message?: unknown } | null)?.message;
  return typeof m === 'string' && m ? m : fallback;
}
const MEMBRO = '/api/suporte/chamados';

/** Replace a row inside a `{data,total}` list entry (the server's row wins). */
function patchLista(old: ChamadoLista | undefined, row: Chamado): ChamadoLista | undefined {
  if (!old) return old;
  return { ...old, data: (listOps.replace(old.data, row.id, row) as Chamado[]) ?? old.data };
}
function patchDetalhe(old: ChamadoDetalhe | undefined, row: Chamado): ChamadoDetalhe | undefined {
  return old ? { ...old, ...row } : old;
}

export interface SuporteHooksOptions {
  /** Base path of the platform-admin triage router. Supplied by the product's privileged (admin) chunk, never baked into
   *  this shared module, so the public bundle carries no admin route string. */
  equipePath?: string;
}

export function createSuporteHooks(api: SuporteApi, { equipePath }: SuporteHooksOptions = {}) {
  const EQUIPE = equipePath ?? '';
  const exigeEquipe = () => {
    if (!EQUIPE) throw new Error('createSuporteHooks: equipePath e obrigatorio para as acoes da equipe.');
  };
  // ---- member -----------------------------------------------------------------------------------------------
  function useMeusChamados(escopo: 'meus' | 'org' = 'meus', enabled = true) {
    const q = useQuery<ChamadoLista>({
      queryKey: escopo === 'org' ? SUPORTE_KEYS.org : SUPORTE_KEYS.meus,
      queryFn: () => api.get<ChamadoLista>(MEMBRO, { escopo, limit: 200 }),
      enabled,
    });
    return loadingSignals(q);
  }
  function useChamado(id: string | null) {
    const q = useQuery<ChamadoDetalhe>({
      queryKey: SUPORTE_KEYS.detalhe(id ?? ''),
      queryFn: async () => (await api.get<{ data: ChamadoDetalhe }>(`${MEMBRO}/${encodeURIComponent(id!)}`)).data,
      enabled: !!id,
    });
    return loadingSignals(q);
  }

  function useAbrirChamado() {
    return useCacheWriteMutation<{ data: Chamado }, AbrirChamadoBody>({
      mutationFn: (body) => api.post<{ data: Chamado }>(MEMBRO, body),
      targets: [{
        queryKey: SUPORTE_KEYS.meus,
        commit: (old: ChamadoLista | undefined, res) =>
          old ? { data: [res.data, ...old.data.filter((c) => c.id !== res.data.id)], total: old.total + 1 } : old,
      }],
      invalidate: [SUPORTE_KEYS.org],
      onError: (err) => toast.error('Não foi possível abrir o chamado', { description: msg(err, 'Tente novamente.') }),
    });
  }

  /** Writes a chamado row result into every cache entry that shows it. */
  function memberRowTargets(id: string) {
    return [
      { queryKey: SUPORTE_KEYS.meus, commit: (old: ChamadoLista | undefined, r: { data: Chamado }) => patchLista(old, r.data) },
      { queryKey: SUPORTE_KEYS.org, commit: (old: ChamadoLista | undefined, r: { data: Chamado }) => patchLista(old, r.data) },
      { queryKey: SUPORTE_KEYS.detalhe(id), commit: (old: ChamadoDetalhe | undefined, r: { data: Chamado }) => patchDetalhe(old, r.data) },
    ];
  }

  function useResponder(id: string) {
    return useCacheWriteMutation<{ data: ChamadoMensagem }, string>({
      mutationFn: (conteudo) => api.post<{ data: ChamadoMensagem }>(`${MEMBRO}/${encodeURIComponent(id)}/mensagens`, { conteudo }),
      targets: [{
        queryKey: SUPORTE_KEYS.detalhe(id),
        commit: (old: ChamadoDetalhe | undefined, r) => old ? { ...old, mensagens: [...old.mensagens.filter((m) => m.id !== r.data.id), r.data] } : old,
      }],
      // A reply while "aguardando" moves the state: refetch the row (the server owns the transition).
      invalidate: [SUPORTE_KEYS.meus, SUPORTE_KEYS.org, SUPORTE_KEYS.detalhe(id)],
      onError: (err) => toast.error('Não foi possível enviar a mensagem', { description: msg(err, 'Tente novamente.') }),
    });
  }
  function useCancelar(id: string) {
    return useCacheWriteMutation<{ data: Chamado }, void>({
      mutationFn: () => api.post<{ data: Chamado }>(`${MEMBRO}/${encodeURIComponent(id)}/cancelar`),
      targets: memberRowTargets(id),
      invalidate: [SUPORTE_KEYS.detalhe(id)],
      onSuccess: () => toast.success('Chamado cancelado.'),
      onError: (err) => toast.error('Não foi possível cancelar', { description: msg(err, 'Tente novamente.') }),
    });
  }
  function useReabrir(id: string) {
    return useCacheWriteMutation<{ data: Chamado }, void>({
      mutationFn: () => api.post<{ data: Chamado }>(`${MEMBRO}/${encodeURIComponent(id)}/reabrir`),
      targets: memberRowTargets(id),
      invalidate: [SUPORTE_KEYS.detalhe(id)],
      onSuccess: () => toast.success('Chamado reaberto.'),
      onError: (err) => toast.error('Não foi possível reabrir', { description: msg(err, 'Tente novamente.') }),
    });
  }
  function useAvaliar(id: string) {
    return useCacheWriteMutation<{ data: Chamado }, { nota: number; comentario?: string }>({
      mutationFn: (body) => api.post<{ data: Chamado }>(`${MEMBRO}/${encodeURIComponent(id)}/avaliacao`, body),
      targets: memberRowTargets(id),
      invalidate: [SUPORTE_KEYS.detalhe(id)],
      onSuccess: () => toast.success('Obrigado pela avaliação.'),
      onError: (err) => toast.error('Não foi possível enviar a avaliação', { description: msg(err, 'Tente novamente.') }),
    });
  }

  // ---- team (platform admin) ------------------------------------------------------------------------------
  function useFilaEquipe(filtros: FiltrosEquipe) {
    const q = useQuery<ChamadoLista>({
      queryKey: SUPORTE_KEYS.fila(filtros),
      queryFn: () => { exigeEquipe(); return api.get<ChamadoLista>(EQUIPE, {
        limit: 200,
        ...(filtros.estado ? { estado: filtros.estado } : {}),
        ...(filtros.produto ? { produto: filtros.produto } : {}),
        ...(filtros.categoria ? { categoria: filtros.categoria } : {}),
        ...(filtros.prioridade ? { prioridade: filtros.prioridade } : {}),
      }); },
    });
    return loadingSignals(q);
  }
  function useChamadoEquipe(id: string | null) {
    const q = useQuery<ChamadoDetalhe>({
      queryKey: SUPORTE_KEYS.detalheEquipe(id ?? ''),
      queryFn: async () => (await api.get<{ data: ChamadoDetalhe }>(`${EQUIPE}/${encodeURIComponent(id!)}`)).data,
      enabled: !!id,
    });
    return loadingSignals(q);
  }

  /** The row the team action returned goes into every queue entry (any filter) and the detail. */
  function equipeTargets(id: string) {
    return [
      {
        queryKey: SUPORTE_KEYS.filaTodas, match: 'prefix' as const,
        commit: (old: ChamadoLista | undefined, r: { data: Chamado }) => patchLista(old, r.data),
      },
      { queryKey: SUPORTE_KEYS.detalheEquipe(id), commit: (old: ChamadoDetalhe | undefined, r: { data: Chamado }) => patchDetalhe(old, r.data) },
    ];
  }
  function useEquipeAcao<V>(id: string, path: string, build: (v: V) => unknown, okMsg?: string) {
    return useCacheWriteMutation<{ data: Chamado }, V>({
      mutationFn: (v) => api.post<{ data: Chamado }>(`${EQUIPE}/${encodeURIComponent(id)}/${path}`, build(v)),
      targets: equipeTargets(id),
      // the event timeline + messages are server-derived: refetch the detail after the row is already on screen.
      invalidate: [SUPORTE_KEYS.detalheEquipe(id)],
      onSuccess: () => { if (okMsg) toast.success(okMsg); },
      onError: (err) => toast.error('A ação não foi concluída', { description: msg(err, 'Tente novamente.') }),
    });
  }
  const useAssumir = (id: string) => useEquipeAcao<void>(id, 'assumir', () => undefined, 'Chamado assumido.');
  const useAguardarCliente = (id: string) =>
    useEquipeAcao<{ conteudo?: string }>(id, 'aguardar-cliente', (v) => v, 'Marcado como aguardando o cliente.');
  const useResolver = (id: string) =>
    useEquipeAcao<{ motivo_resolucao: MotivoResolucao; conteudo?: string }>(id, 'resolver', (v) => v, 'Chamado resolvido.');
  const useFechar = (id: string) =>
    useEquipeAcao<{ motivo_resolucao?: MotivoResolucao }>(id, 'fechar', (v) => v, 'Chamado fechado.');

  function useResponderEquipe(id: string) {
    return useCacheWriteMutation<{ data: ChamadoMensagem }, { conteudo: string; interna: boolean }>({
      mutationFn: (v) => api.post<{ data: ChamadoMensagem }>(`${EQUIPE}/${encodeURIComponent(id)}/mensagens`, v),
      targets: [{
        queryKey: SUPORTE_KEYS.detalheEquipe(id),
        commit: (old: ChamadoDetalhe | undefined, r) => old ? { ...old, mensagens: [...old.mensagens.filter((m) => m.id !== r.data.id), r.data] } : old,
      }],
      invalidate: [SUPORTE_KEYS.detalheEquipe(id), SUPORTE_KEYS.filaTodas],
      onError: (err) => toast.error('Não foi possível enviar', { description: msg(err, 'Tente novamente.') }),
    });
  }
  function useTriar(id: string) {
    return useCacheWriteMutation<{ data: Chamado }, { categoria?: ChamadoCategoria; prioridade?: ChamadoPrioridade }>({
      mutationFn: (v) => api.patch<{ data: Chamado }>(`${EQUIPE}/${encodeURIComponent(id)}`, v),
      targets: equipeTargets(id),
      invalidate: [SUPORTE_KEYS.detalheEquipe(id)],
      onError: (err) => toast.error('Não foi possível alterar', { description: msg(err, 'Tente novamente.') }),
    });
  }

  return {
    useMeusChamados, useChamado, useAbrirChamado, useResponder, useCancelar, useReabrir, useAvaliar,
    useFilaEquipe, useChamadoEquipe, useAssumir, useAguardarCliente, useResolver, useFechar, useResponderEquipe, useTriar,
  };
}
export type SuporteHooks = ReturnType<typeof createSuporteHooks>;
