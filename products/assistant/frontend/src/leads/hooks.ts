/**
 * Data hooks of "Leads": ONE key factory, reads with the two loading signals (`showSkeleton` / `isRefreshing`), and a command that puts
 * the SERVER's answer (the whole case body) into the case and into every cached list row it touches; the lists' counts are refreshed in
 * the background. A refusal is KEPT in `falha` so the screen draws it next to the button (never silent, never a far-away toast).
 */
import { useState } from "react";
import { useQuery, useQueryClient, type QueryClient, type UseQueryOptions } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { falhaDoUsuario, type Falha } from "../processos/errors";
import { newKey } from "../processos/api";
import { useKeyFor, withSignals, type WithSignals } from "../processos/hooks";
import { getPreVendaApi } from "./api";
import type { CasoLead, ConfiguracaoLead, Corretor, EuLead, ItemLead, ListaLeads, NumerosLead, ParamsLista } from "./types";

export const leadKeys = {
  all: ["leads"] as const,
  eu: () => [...leadKeys.all, "eu"] as const,
  config: () => [...leadKeys.all, "configuracao"] as const,
  corretores: () => [...leadKeys.all, "corretores"] as const,
  lists: () => [...leadKeys.all, "list"] as const,
  list: (p: ParamsLista) => [...leadKeys.lists(), p] as const,
  numeros: () => [...leadKeys.all, "numeros"] as const,
  caso: (id: string) => [...leadKeys.all, "caso", id] as const,
};

const QUIET = { meta: { suppressErrorToast: true }, refetchOnWindowFocus: false } as const;
function useRead<T>(queryKey: readonly unknown[], queryFn: () => Promise<T>, o: { enabled?: boolean; staleTime?: number; keepPrevious?: boolean } = {}): WithSignals<T> {
  const options: UseQueryOptions<T, Error> = {
    queryKey, queryFn, enabled: o.enabled, staleTime: o.staleTime, ...QUIET,
    ...(o.keepPrevious ? { placeholderData: ((prev: T | undefined) => prev) as UseQueryOptions<T, Error>["placeholderData"] } : {}),
  };
  return withSignals<T>(useQuery<T, Error>(options));
}

/** The read behind "Minhas tarefas": the tab, its count and "Ver o próximo" all use this one cache entry. */
export const PARAMS_TAREFAS: ParamsLista = { aba: "tarefas", q: "", situacao: "", corretor: "", limite: 30 };

const STAFF = new Set(["dono", "admin", "coordenacao", "gerencia"]);
/** Who works in this module (`papeis` from GET /eu). UX only: the server answers 404 to anyone else. */
export const ehEquipe = (eu: EuLead | undefined): boolean => !!eu && eu.papeis.some((p) => STAFF.has(p));

export const useEuLead = () => useRead<EuLead>(leadKeys.eu(), () => getPreVendaApi().eu(), { staleTime: 5 * 60_000 });
export const useConfiguracaoLead = (enabled = true) => useRead<ConfiguracaoLead>(leadKeys.config(), () => getPreVendaApi().configuracao(), { enabled, staleTime: 10 * 60_000 });
export const useCorretores = (enabled = true) => useRead<Corretor[]>(leadKeys.corretores(), () => getPreVendaApi().corretores(), { enabled, staleTime: 10 * 60_000 });
export const useListaLeads = (p: ParamsLista, enabled = true) =>
  useRead<ListaLeads>(leadKeys.list(p), () => getPreVendaApi().lista(p), { staleTime: 15_000, keepPrevious: true, enabled });
export const useNumerosLead = (enabled = true) => useRead<NumerosLead>(leadKeys.numeros(), () => getPreVendaApi().numeros(), { enabled, staleTime: 60_000, keepPrevious: true });
export const useCasoLead = (id: string, enabled = true) => useRead<CasoLead>(leadKeys.caso(id), () => getPreVendaApi().caso(id), { enabled });

export const versaoDoCaso = (qc: QueryClient, id: string): number | undefined => qc.getQueryData<CasoLead>(leadKeys.caso(id))?.versao;

/** The row fields of a list a command answer can refresh (the settle refetch converges the counts and the order). */
const linhaDoCaso = (row: ItemLead, c: CasoLead): ItemLead => ({
  ...row, situacao: c.situacao, rotulo: c.rotulo, tarefa: c.tarefa, corretor: c.corretor, volta_em: c.volta_em, atrasado_dias: c.atrasado_dias, visitas: c.visitas, encerramento: c.encerramento,
});

interface ComandoVars { comando: string; payload: Record<string, unknown>; key: string }

export function useComandoLead(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<CasoLead, ComandoVars>({
    mutationFn: async ({ comando, payload, key }) => {
      // The version the person SAW (the case in the cache); when the screen has not read the case (the proposal form), read it now.
      const versao = versaoDoCaso(qc, id) ?? (await qc.fetchQuery({ queryKey: leadKeys.caso(id), queryFn: () => getPreVendaApi().caso(id) })).versao;
      return getPreVendaApi().comando(id, comando, { expected_version: versao, ...payload }, key);
    },
    targets: [
      { queryKey: leadKeys.caso(id), commit: (old: CasoLead | undefined, r: CasoLead) => r ?? old },
      {
        queryKey: leadKeys.lists(), match: "prefix" as const,
        commit: (old: ListaLeads | undefined, r: CasoLead) => (old ? { ...old, itens: listOps.update(old.itens, id, (row) => linhaDoCaso(row, r)) } : old),
      },
    ],
    invalidate: [leadKeys.lists(), leadKeys.numeros()],
  });
}

export interface RodarOpts { onSuccess?: (c: CasoLead) => void; onError?: (e: unknown) => void }

/**
 * The one way a screen sends a command: a stable idempotency key per (command + body + version), the cache writes above, and a
 * failure KEPT in `falha`. A stale version (409) reads the case again at once, so the screen shows fresh data while the typed answers stay.
 */
export function useRodarLead(id: string) {
  const qc = useQueryClient();
  const comando = useComandoLead(id);
  const keyFor = useKeyFor();
  const [falha, setFalha] = useState<Falha | null>(null);
  return {
    isPending: comando.isPending,
    falha,
    limpar: () => setFalha(null),
    run(nome: string, payload: Record<string, unknown> = {}, opts: RodarOpts = {}) {
      const versao = versaoDoCaso(qc, id);
      setFalha(null);
      comando.mutate({ comando: nome, payload, key: keyFor({ nome, payload, versao }) ?? newKey() }, {
        onSuccess: (c) => opts.onSuccess?.(c),
        onError: (e) => {
          const f = falhaDoUsuario(e);
          setFalha(f);
          if (f?.desatualizado) void qc.invalidateQueries({ queryKey: leadKeys.caso(id) });
          opts.onError?.(e);
        },
      });
    },
  };
}
