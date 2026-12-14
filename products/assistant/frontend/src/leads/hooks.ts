/**
 * Data hooks of "Leads": ONE key factory, reads with the two loading signals (`showSkeleton` / `isRefreshing`), and a command that puts
 * the SERVER's answer (the whole case body) into the case and into every cached list row it touches; the lists' counts are refreshed in
 * the background. A refusal is KEPT in `falha` so the screen draws it next to the button (never silent, never a far-away toast).
 */
import { useState } from "react";
import { useQuery, useQueryClient, type QueryClient, type UseQueryOptions } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { falhaDoUsuario, type Falha } from "../processos/errors";
import { newKey } from "../processos/api";
import { useKeyFor, withSignals, type WithSignals } from "../processos/hooks";
import { getPreVendaApi } from "./api";
import { aplicarNaListaLeads } from "./linhas";
import type { CasoLead, ConfiguracaoLead, Corretor, DocumentoLead, DocumentosLead, EnvioDocumentoLead, EuLead, ItemLead, ListaLeads, NumerosLead,
  ParamsLista } from "./types";

export const leadKeys = {
  all: ["leads"] as const,
  eu: () => [...leadKeys.all, "eu"] as const,
  config: () => [...leadKeys.all, "configuracao"] as const,
  corretores: () => [...leadKeys.all, "corretores"] as const,
  lists: () => [...leadKeys.all, "list"] as const,
  list: (p: ParamsLista) => [...leadKeys.lists(), p] as const,
  numeros: () => [...leadKeys.all, "numeros"] as const,
  caso: (id: string) => [...leadKeys.all, "caso", id] as const,
  documentos: (id: string) => [...leadKeys.all, "documentos", id] as const,
};

const QUIET = { meta: { suppressErrorToast: true }, refetchOnWindowFocus: false } as const;
function useRead<T>(queryKey: readonly unknown[], queryFn: () => Promise<T>, o: { enabled?: boolean; staleTime?: number; keepPrevious?: boolean; refetchOnFocus?: boolean } = {}): WithSignals<T> {
  const options: UseQueryOptions<T, Error> = {
    queryKey, queryFn, enabled: o.enabled, staleTime: o.staleTime, ...QUIET, ...(o.refetchOnFocus ? { refetchOnWindowFocus: true } : {}),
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
  useRead<ListaLeads>(leadKeys.list(p), () => getPreVendaApi().lista(p), { staleTime: 15_000, keepPrevious: true, enabled, refetchOnFocus: true });
export const useNumerosLead = (enabled = true) => useRead<NumerosLead>(leadKeys.numeros(), () => getPreVendaApi().numeros(), { enabled, staleTime: 60_000, keepPrevious: true });
export const useCasoLead = (id: string, enabled = true) => useRead<CasoLead>(leadKeys.caso(id), () => getPreVendaApi().caso(id), { enabled });

export const useDocumentosLead = (id: string, enabled = true) => useRead<DocumentosLead>(leadKeys.documentos(id), () => getPreVendaApi().documentos(id), { enabled });

/** One upload of a lead file. The server's answer is the truth: the checklist + the history are re-read (the counts change per stage). */
export function useEnviarDocumentoLead(id: string) {
  return useCacheWriteMutation<DocumentoLead, { file: File; envio: EnvioDocumentoLead }>({
    mutationFn: ({ file, envio }) => getPreVendaApi().enviarDocumento(id, file, envio, { iniciar: newKey(), confirmar: newKey() }),
    targets: [{ queryKey: leadKeys.documentos(id), commit: (old: DocumentosLead | undefined, r) => (old ? { ...old, documentos: [r, ...old.documentos.filter((d) => d.documento_id !== r.documento_id)] } : old) }],
    invalidate: [leadKeys.documentos(id), leadKeys.caso(id)],
  });
}

export const versaoDoCaso = (qc: QueryClient, id: string): number | undefined => qc.getQueryData<CasoLead>(leadKeys.caso(id))?.versao;

interface ComandoVars { comando: string; payload: Record<string, unknown>; key: string }

/** Where a new state of the case goes: the case itself and every cached list row (the board draws from the same rows). The counts settle in the background. */
const alvosDoCaso = (id: string) => [
  { queryKey: leadKeys.caso(id), commit: (old: CasoLead | undefined, r: CasoLead) => r ?? old },
  {
    queryKey: leadKeys.lists(), match: "prefix" as const,
    commit: (old: ListaLeads | undefined, r: CasoLead, _vars: unknown, _ctx: unknown, key?: readonly unknown[]) => aplicarNaListaLeads(old, key?.[2] as ParamsLista | undefined, r),
  },
];
const ASSENTA = [leadKeys.lists(), leadKeys.numeros()];

export function useComandoLead(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<CasoLead, ComandoVars>({
    mutationFn: async ({ comando, payload, key }) => {
      // The version the person SAW (the case in the cache); when the screen has not read the case (the proposal form), read it now.
      const versao = versaoDoCaso(qc, id) ?? (await qc.fetchQuery({ queryKey: leadKeys.caso(id), queryFn: () => getPreVendaApi().caso(id) })).versao;
      return getPreVendaApi().comando(id, comando, { expected_version: versao, ...payload }, key);
    },
    targets: alvosDoCaso(id),
    invalidate: ASSENTA,
  });
}

/**
 * A command of ANOTHER module changed this lead in the same server write (the proposal created from a lead links it and moves it to
 * "Proposta"), and its answer is about that other module only. Once it returns, the case is read ONCE (the server folds the lead's own stream,
 * so the read already carries the change) and that answer goes where a lead command's answer goes: the case and every cached list row, at once,
 * without waiting for a list read.
 */
export function useCasoMudouNoServidor(id: string) {
  return useCacheWriteMutation<CasoLead, void>({
    mutationFn: () => getPreVendaApi().caso(id),
    targets: alvosDoCaso(id),
    invalidate: ASSENTA,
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
