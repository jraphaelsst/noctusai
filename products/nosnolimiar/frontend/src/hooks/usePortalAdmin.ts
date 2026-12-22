/** Staff hooks over `/api/portal-admin` (access, entries, requests, calendar, who may read). */
import { apiErrorStatus, clientsKeys } from "@noctusai/lib";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { keepPreviousData, useQuery, type QueryKey, type UseQueryResult } from "@tanstack/react-query";

import { comHorario, comHorarioMudado, comPaciente, semHorario, type NovoHorario } from "@/lib/agenda";
import { api } from "@/lib/api";
import {
  BASE, portalKeys, ROTAS_PROVISORIAS, type Acesso, type Alcance, type Convite, type Diario, type EventoDaAgenda, type Leitora, type Pedido,
  type Repeticao,
} from "@/lib/portalAdmin";

const dados = async <T,>(p: Promise<unknown>): Promise<T> => ((await p) as { data: T }).data;

/** The two loading signals (KB § PATTERNS/frontend/lying-loading-state.md). */
const sinais = <T,>(q: UseQueryResult<T>) => ({
  data: q.data,
  error: q.error,
  isError: q.isError,
  refetch: q.refetch,
  showSkeleton: q.isPending && !q.data && q.fetchStatus !== "idle",
  isRefreshing: q.isFetching && !!q.data,
});

// ---- access ----------------------------------------------------------------------------------------

export function useAcesso(clientId: string) {
  return sinais(useQuery<Acesso>({ queryKey: portalKeys.acesso(clientId), queryFn: () => dados(api.get(`${BASE}/clients/${clientId}/access`)) }));
}

/** `gcTime: 0`: the link lives in the component that asked for it and nowhere else. */
export function useCriarConvite(clientId: string) {
  return useCacheWriteMutation<Convite, void>({
    mutationFn: () => dados(api.post(`${BASE}/clients/${clientId}/invite`, {})),
    gcTime: 0,
    targets: [
      {
        queryKey: portalKeys.acesso(clientId),
        commit: (old: Acesso | undefined, c: Convite) => listOps.merge(old, { state: "convidada", invite_expires_at: c.expires_at }),
      },
    ],
  });
}

export function useCancelarConvite(clientId: string) {
  return useCacheWriteMutation<unknown, void>({
    mutationFn: () => api.delete(`${BASE}/clients/${clientId}/invite`),
    targets: [
      { queryKey: portalKeys.acesso(clientId), commit: (old: Acesso | undefined) => listOps.merge(old, { state: "sem_acesso", invite_expires_at: null }) },
    ],
  });
}

export type AcaoDoAcesso = "access/confirm" | "access/reject" | "suspend" | "reactivate";
const DEPOIS_DA_ACAO: Record<AcaoDoAcesso, Partial<Acesso>> = {
  "access/confirm": { state: "ativa" },
  "access/reject": { state: "sem_acesso", claimed_email: null, claimed_at: null, email: null, linked_at: null, invite_expires_at: null },
  suspend: { state: "suspensa" },
  reactivate: { state: "ativa" },
};

/** Confirm / reject who used the invite, suspend, reactivate. The server's answer wins when it carries the access. */
export function useAcaoDoAcesso(clientId: string) {
  return useCacheWriteMutation<Partial<Acesso> | null, AcaoDoAcesso>({
    mutationFn: async (acao) => ((await api.post(`${BASE}/clients/${clientId}/${acao}`, {})) as { data?: Acesso } | null)?.data ?? null,
    targets: [
      {
        queryKey: portalKeys.acesso(clientId),
        commit: (old: Acesso | undefined, r, acao) => listOps.merge(old, r?.state ? r : DEPOIS_DA_ACAO[acao]),
      },
    ],
  });
}

/** Erases the entries, the photo and the access; the patient's record and money stay. */
export function useApagarTudo(clientId: string) {
  return useCacheWriteMutation<unknown, void>({
    mutationFn: () => api.delete(ROTAS_PROVISORIAS.apagar(clientId)),
    targets: [
      {
        queryKey: portalKeys.acesso(clientId),
        commit: (old: Acesso | undefined) =>
          listOps.merge(old, { state: "sem_acesso", invite_expires_at: null, linked_at: null, email: null, last_seen_at: null, claimed_email: null, claimed_at: null }),
      },
      { queryKey: portalKeys.diario(clientId), commit: (old: Diario | undefined) => (old ? { entries: [], changes: [] } : old) },
    ],
    invalidate: [portalKeys.pedidos],
  });
}

// ---- entries ---------------------------------------------------------------------------------------

/**
 * The patient's concluded entries. Intimate data: every read is audited on the server, so nothing here reads on its own
 * (no refetch on focus, no retry after a refusal), and the text leaves the cache with the tab (`gcTime: 0`).
 */
export function useDiario(clientId: string) {
  const q = useQuery<Diario>({
    queryKey: portalKeys.diario(clientId),
    queryFn: () => dados(api.get(`${BASE}/clients/${clientId}/diary`)),
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
  return { ...sinais(q), semPermissao: apiErrorStatus(q.error) === 403 };
}

// ---- reschedule requests ----------------------------------------------------------------------------

export function usePedidos() {
  return sinais(useQuery<Pedido[]>({ queryKey: portalKeys.pedidos, queryFn: () => dados(api.get(`${BASE}/reschedule`, { status: "all" })) }));
}

/** What a session write moves besides its own list. */
const visoesDaPaciente = (clientId: string | null): QueryKey[] => [
  clientsKeys.sessions, clientsKeys.lists, clientsKeys.monthSummaries, ...(clientId ? [clientsKeys.detail(clientId), clientsKeys.schedules(clientId), clientsKeys.finance(clientId)] : []),
];

export interface RespostaAoPedido {
  pedido: Pedido;
  acao: "confirm" | "propose" | "decline";
  starts_at?: string;
  reply_text?: string;
}

/** The answer replaces the row (the server's Request may come without the patient's name: the row keeps it). */
export function useResponderPedido() {
  return useCacheWriteMutation<Partial<Pedido>, RespostaAoPedido>({
    mutationFn: ({ pedido, acao, ...body }) => dados(api.post(`${BASE}/reschedule/${pedido.id}/${acao}`, body)),
    targets: [
      { queryKey: portalKeys.pedidos, commit: (old: Pedido[] | undefined, r, { pedido }) => listOps.update(old, pedido.id, (row: Pedido) => ({ ...row, ...r })) },
    ],
    invalidate: ({ pedido, acao }) => [portalKeys.agendas, ...(acao === "confirm" ? visoesDaPaciente(pedido.client_id) : [])],
  });
}

// ---- calendar --------------------------------------------------------------------------------------

/** Every hour of `[from, to]` (dates, inclusive): taken, forecast and free. The last range stays while the next loads. */
export function useAgenda(from: string, to: string) {
  return sinais(
    useQuery<EventoDaAgenda[]>({
      queryKey: portalKeys.agenda(from, to),
      queryFn: () => dados(api.get(`${BASE}/calendar`, { from, to })),
      placeholderData: keepPreviousData,
    }),
  );
}

type Agendas = EventoDaAgenda[] | undefined;
const faixa = (key: QueryKey | undefined): [string, string] => [String(key![2]), String(key![3])];
const naAgenda = { queryKey: portalKeys.agendas, match: "prefix" as const };

export function useCriarLivre(tz: string) {
  return useCacheWriteMutation<{ id: string }, NovoHorario>({
    mutationFn: (h) => dados(api.post(`${BASE}/calendar/slots`, h)),
    targets: [{ ...naAgenda, commit: (old: Agendas, slot, h, _c, key) => comHorario(old, faixa(key), h, { kind: "livre", slot_id: slot.id }, tz) }],
  });
}

export function useCriarSessao(tz: string) {
  return useCacheWriteMutation<{ schedule_id: string | null; session_id: string | null }, NovoHorario & { client_id: string; client_name: string }>({
    mutationFn: ({ client_name: _n, ends_on: _e, ...body }) => dados(api.post(`${BASE}/calendar/events`, body)),
    targets: [
      {
        ...naAgenda,
        commit: (old: Agendas, r, v, _c, key) =>
          comHorario(
            old, faixa(key), v,
            { kind: v.recurrence === "unica" ? "sessao" : "previsto", client_id: v.client_id, client_name: v.client_name, schedule_id: r?.schedule_id ?? null, session_id: v.recurrence === "unica" ? r?.session_id ?? null : null },
            tz,
          ),
      },
    ],
    invalidate: ({ client_id }) => visoesDaPaciente(client_id),
  });
}

export function useColocarPaciente(tz: string) {
  return useCacheWriteMutation<
    { schedule_id: string | null; session_id: string | null },
    { slotId: string; client_id: string; client_name: string; mode: Repeticao; date: string }
  >({
    mutationFn: ({ slotId, client_name: _n, ...body }) => dados(api.post(`${BASE}/calendar/slots/${slotId}/fill`, body)),
    targets: [{ ...naAgenda, commit: (old: Agendas, r, v) => comPaciente(old, v.slotId, v, r, tz) }],
    invalidate: ({ client_id }) => visoesDaPaciente(client_id),
  });
}

/** `date` is the day being changed; for an hour that happens once it is the NEW day. */
export function useMudarHorario(tz: string) {
  return useCacheWriteMutation<unknown, { slotId: string; recorrente: boolean; start_time: string; duration_min: number; date: string; scope: Alcance }>({
    mutationFn: ({ slotId, recorrente: _r, ...body }) => api.patch(`${BASE}/calendar/slots/${slotId}`, body),
    targets: [{ ...naAgenda, commit: (old: Agendas, _r, v) => comHorarioMudado(old, v.slotId, v, v.recorrente, tz) }],
  });
}

export function useRetirarHorario(tz: string) {
  return useCacheWriteMutation<unknown, { slotId: string; scope: Alcance; date: string }>({
    mutationFn: ({ slotId, scope, date }) => api.delete(`${BASE}/calendar/slots/${slotId}?scope=${scope}&date=${date}`),
    targets: [{ ...naAgenda, commit: (old: Agendas, _r, v) => semHorario(old, v.slotId, v.scope, v.date, tz) }],
  });
}

// ---- who may read the entries -----------------------------------------------------------------------

export function useLeitoras(enabled: boolean) {
  return sinais(useQuery<Leitora[]>({ queryKey: portalKeys.leitoras, queryFn: () => dados(api.get(ROTAS_PROVISORIAS.leitoras)), enabled }));
}

export function useAutorizarLeitura() {
  return useCacheWriteMutation<unknown, { userId: string; autorizar: boolean }>({
    mutationFn: ({ userId, autorizar }) => (autorizar ? api.post(ROTAS_PROVISORIAS.leitoras, { user_id: userId }) : api.delete(ROTAS_PROVISORIAS.leitora(userId))),
    targets: [
      {
        queryKey: portalKeys.leitoras,
        commit: (old: Leitora[] | undefined, _r, { userId, autorizar }) => {
          const outras = listOps.remove(old, userId, "user_id");
          return autorizar ? listOps.append(outras, { user_id: userId, granted_at: new Date().toISOString() }) : outras;
        },
      },
    ],
  });
}
