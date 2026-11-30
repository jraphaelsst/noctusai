/**
 * `createAgendaHooks(api)` -- TanStack Query hooks for the calendar organ.
 *
 * 🔴 Loading (`KB § PATTERNS/frontend/lying-loading-state.md`): reads return `showSkeleton = isPending && !data` and
 * `isRefreshing = isFetching && !!data`; the event-range query keeps the previous range on screen while the next
 * loads (`placeholderData`).
 *
 * 🔴 Writes (`KB § PATTERNS/frontend/mutation-cache-writes.md`): every mutation is a `useCacheWriteMutation` --
 * optimistic when predictable (create / move / resize / delete / complete), the server's row committed, background
 * settle. An event goes into every cached range it overlaps and out of every range it left; a completion cascades
 * through the cached subtree; a delete removes the subtree. Never invalidate-only.
 */
import { keepPreviousData, useQuery, type QueryKey } from '@tanstack/react-query';

import { listOps, useCacheWriteMutation } from '../cache-writes';
import { signals } from '../organ-kit/query';
import type { AgendaApi } from './api';
import { applyCompletion, completionPatches, subtree, type CompletionPatch } from './items';
import type {
  Agenda,
  AgendaConfig,
  Contato,
  EnvioConvidados,
  Evento,
  EventoInput,
  ListaTarefas,
  OrigemTarefa,
  Tarefa,
  TarefaInput,
} from './types';

export const agendaKeys = {
  all: ['agenda'] as const,
  config: ['agenda', 'config'] as const,
  agendas: ['agenda', 'agendas'] as const,
  /** Every cached event range. */
  eventos: ['agenda', 'eventos'] as const,
  eventosRange: (from: string, to: string) => ['agenda', 'eventos', from, to] as const,
  contatos: (q: string) => ['agenda', 'contatos', q] as const,
};

export const tarefasKeys = {
  all: ['tarefas'] as const,
  listas: ['tarefas', 'listas'] as const,
  todas: ['tarefas', 'todas'] as const,
};

/** Does event `e` overlap the cached range `key` (`['agenda','eventos',from,to]`, `to` exclusive)? */
export function eventoBelongs(key: QueryKey, e: Pick<Evento, 'inicio' | 'fim'>): boolean {
  const from = String(key[2]);
  const to = String(key[3]);
  return e.inicio.slice(0, 10) < to && e.fim.slice(0, 10) >= from;
}

const byStart = (a: Evento, b: Evento) => a.inicio.localeCompare(b.inicio);

/** Put `e` where it belongs in a cached range (replacing `matchId` -- a stand-in or itself), out of where it doesn't. */
export function placeEvento(old: Evento[] | undefined, e: Evento, key: QueryKey, matchId: string = e.id): Evento[] | undefined {
  if (!Array.isArray(old)) return old;
  const rest = old.filter((x) => x.id !== matchId && x.id !== e.id);
  return eventoBelongs(key, e) ? listOps.insertSorted(rest, e, byStart) : rest;
}

export interface CreateEventoVars {
  input: EventoInput;
  envio?: EnvioConvidados;
}
export interface UpdateEventoVars {
  id: string;
  patch: Partial<EventoInput>;
  /** The event as cached before the write (for re-placing it across ranges). */
  before: Evento;
  envio?: EnvioConvidados;
  acao?: 'movido' | 'redimensionado' | 'editado';
}

export function createAgendaHooks(api: AgendaApi) {
  // ---- reads -------------------------------------------------------------------------------------
  function useAgendaConfig() {
    return signals(useQuery<AgendaConfig>({ queryKey: agendaKeys.config, queryFn: () => api.getConfig(), staleTime: 5 * 60_000 }));
  }
  function useAgendas() {
    return signals(useQuery<Agenda[]>({ queryKey: agendaKeys.agendas, queryFn: () => api.listAgendas() }));
  }
  function useEventos(from: string, to: string) {
    return signals(
      useQuery<Evento[]>({ queryKey: agendaKeys.eventosRange(from, to), queryFn: () => api.listEventos(from, to), placeholderData: keepPreviousData }),
    );
  }
  function useListas() {
    return signals(useQuery<ListaTarefas[]>({ queryKey: tarefasKeys.listas, queryFn: () => api.listListas() }));
  }
  function useTarefas() {
    return signals(useQuery<Tarefa[]>({ queryKey: tarefasKeys.todas, queryFn: () => api.listTarefas() }));
  }
  function useContatos(q: string) {
    return signals(
      useQuery<Contato[]>({ queryKey: agendaKeys.contatos(q), queryFn: () => api.searchContatos(q), enabled: q.trim().length > 0, placeholderData: keepPreviousData }),
    );
  }

  // ---- agendas / listas --------------------------------------------------------------------------
  function useUpdateAgenda() {
    return useCacheWriteMutation<Agenda, { id: string; patch: Partial<Pick<Agenda, 'visivel' | 'cor' | 'nome'>> }>({
      mutationFn: ({ id, patch }) => api.updateAgenda(id, patch),
      targets: [
        {
          queryKey: agendaKeys.agendas,
          optimistic: (old: Agenda[] | undefined, v) => listOps.patch(old, v.id, v.patch),
          commit: (old: Agenda[] | undefined, a) => listOps.replace(old, a.id, a),
        },
      ],
    });
  }
  function useCreateLista() {
    return useCacheWriteMutation<ListaTarefas, { nome: string }>({
      mutationFn: ({ nome }) => api.createLista(nome),
      targets: [
        {
          queryKey: tarefasKeys.listas,
          optimistic: (old: ListaTarefas[] | undefined, v, ctx) => listOps.append(old, { id: ctx.tempId, nome: v.nome, padrao: false, ordem: 'minha' }),
          commit: (old: ListaTarefas[] | undefined, l, _v, ctx) => listOps.replace(old, ctx.tempId, l),
        },
      ],
    });
  }
  function useUpdateLista() {
    return useCacheWriteMutation<ListaTarefas, { id: string; patch: Partial<Pick<ListaTarefas, 'nome' | 'ordem'>> }>({
      mutationFn: ({ id, patch }) => api.updateLista(id, patch),
      targets: [
        {
          queryKey: tarefasKeys.listas,
          optimistic: (old: ListaTarefas[] | undefined, v) => listOps.patch(old, v.id, v.patch),
          commit: (old: ListaTarefas[] | undefined, l) => listOps.replace(old, l.id, l),
        },
      ],
    });
  }

  // ---- eventos -----------------------------------------------------------------------------------
  const rangeTarget = {
    queryKey: agendaKeys.eventos,
    match: 'prefix' as const,
    predicate: (k: QueryKey) => k.length === 4,
  };

  function useCreateEvento() {
    return useCacheWriteMutation<Evento, CreateEventoVars>({
      mutationFn: ({ input, envio }) => api.createEvento(input, { envio }),
      targets: [
        {
          ...rangeTarget,
          optimistic: (old: Evento[] | undefined, v, ctx, key) => placeEvento(old, { ...v.input, id: ctx.tempId }, key!),
          commit: (old: Evento[] | undefined, e, _v, ctx, key) => placeEvento(old, e, key!, ctx.tempId),
        },
      ],
    });
  }
  function useUpdateEvento() {
    return useCacheWriteMutation<Evento, UpdateEventoVars>({
      mutationFn: ({ id, patch, envio, acao }) => api.updateEvento(id, patch, { envio, acao }),
      targets: [
        {
          ...rangeTarget,
          optimistic: (old: Evento[] | undefined, v, _c, key) => placeEvento(old, { ...v.before, ...v.patch, id: v.id }, key!),
          commit: (old: Evento[] | undefined, e, _v, _c, key) => placeEvento(old, e, key!),
        },
      ],
    });
  }
  function useDeleteEvento() {
    return useCacheWriteMutation<void, { id: string; envio?: EnvioConvidados }>({
      mutationFn: ({ id, envio }) => api.deleteEvento(id, { envio }),
      targets: [{ ...rangeTarget, optimistic: (old: Evento[] | undefined, v) => listOps.remove(old, v.id) }],
    });
  }
  function useRestoreEvento() {
    return useCacheWriteMutation<Evento, { id: string; snapshot: Evento }>({
      mutationFn: ({ id }) => api.restoreEvento(id),
      targets: [
        {
          ...rangeTarget,
          optimistic: (old: Evento[] | undefined, v, _c, key) => placeEvento(old, v.snapshot, key!),
          commit: (old: Evento[] | undefined, e, _v, _c, key) => placeEvento(old, e, key!),
        },
      ],
    });
  }

  // ---- tarefas -----------------------------------------------------------------------------------
  const mergeRows = (old: Tarefa[] | undefined, rows: Tarefa[]) => {
    if (!Array.isArray(old)) return old;
    const by = new Map(rows.map((r) => [r.id, r]));
    return old.map((t) => by.get(t.id) ?? t);
  };

  function useCreateTarefa() {
    return useCacheWriteMutation<Tarefa, { input: TarefaInput; origem?: OrigemTarefa }>({
      mutationFn: ({ input, origem }) => api.createTarefa(input, { origem }),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v, ctx) =>
            listOps.append(old, { estrela_em: null, ...v.input, id: ctx.tempId, concluida: false, concluida_em: null }),
          commit: (old: Tarefa[] | undefined, t, _v, ctx) => listOps.replace(old, ctx.tempId, t),
        },
      ],
    });
  }
  function useUpdateTarefa() {
    return useCacheWriteMutation<Tarefa, { id: string; patch: Partial<TarefaInput> }>({
      mutationFn: ({ id, patch }) => api.updateTarefa(id, patch),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v) => listOps.patch(old, v.id, v.patch as Partial<Tarefa>),
          commit: (old: Tarefa[] | undefined, t) => listOps.replace(old, t.id, t),
        },
      ],
    });
  }
  function useSetConcluida() {
    return useCacheWriteMutation<Tarefa[], { id: string; concluida: boolean; origem?: OrigemTarefa; at?: string }>({
      mutationFn: ({ id, concluida, origem }) => api.setConcluida(id, concluida, { origem }),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v) =>
            Array.isArray(old) ? applyCompletion(old, completionPatches(old, v.id, v.concluida, v.at ?? new Date().toISOString())) : old,
          commit: (old: Tarefa[] | undefined, rows) => mergeRows(old, rows),
        },
      ],
    });
  }
  function useRestoreConclusao() {
    return useCacheWriteMutation<Tarefa[], { states: CompletionPatch[] }>({
      mutationFn: ({ states }) => api.restoreConclusao(states),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v) => (Array.isArray(old) ? applyCompletion(old, v.states) : old),
          commit: (old: Tarefa[] | undefined, rows) => mergeRows(old, rows),
        },
      ],
    });
  }
  function useDeleteTarefa() {
    return useCacheWriteMutation<{ ids: string[] }, { id: string }>({
      mutationFn: ({ id }) => api.deleteTarefa(id),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v) => {
            if (!Array.isArray(old)) return old;
            const ids = new Set(subtree(old, v.id).map((t) => t.id));
            return old.filter((t) => !ids.has(t.id));
          },
          commit: (old: Tarefa[] | undefined, r) => (Array.isArray(old) ? old.filter((t) => !r.ids.includes(t.id)) : old),
        },
      ],
    });
  }
  function useRestoreTarefas() {
    return useCacheWriteMutation<Tarefa[], { ids: string[]; snapshot: Tarefa[] }>({
      mutationFn: ({ ids }) => api.restoreTarefas(ids),
      targets: [
        {
          queryKey: tarefasKeys.todas,
          optimistic: (old: Tarefa[] | undefined, v) => (Array.isArray(old) ? [...old.filter((t) => !v.ids.includes(t.id)), ...v.snapshot] : old),
          commit: (old: Tarefa[] | undefined, rows) =>
            Array.isArray(old) ? [...old.filter((t) => !rows.some((r) => r.id === t.id)), ...rows] : old,
        },
      ],
    });
  }

  return {
    useAgendaConfig,
    useAgendas,
    useEventos,
    useListas,
    useTarefas,
    useContatos,
    useUpdateAgenda,
    useCreateLista,
    useUpdateLista,
    useCreateEvento,
    useUpdateEvento,
    useDeleteEvento,
    useRestoreEvento,
    useCreateTarefa,
    useUpdateTarefa,
    useSetConcluida,
    useRestoreConclusao,
    useDeleteTarefa,
    useRestoreTarefas,
  };
}

export type AgendaHooks = ReturnType<typeof createAgendaHooks>;
