/**
 * Data hooks of "Processos de venda": ONE key factory, reads with the two loading signals, and writes that put the SERVER's
 * answer into every cache entry they touch (the command response already carries the refreshed view the caller may see --
 * contract § 1 -- so no write is invalidate-only).
 *
 *   showSkeleton = isPending && !data      (nothing to show yet)
 *   isRefreshing = isFetching && !!data    (indicator only, never an early return)
 *
 * The screens never call the API directly; they go through `getProcessosApi()` here (Fake in tests / demos).
 */
import { useRef } from "react";
import { toast } from "sonner";
import { useQuery, useQueryClient, type QueryClient, type UseQueryResult } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation, optimisticId } from "@noctusai/lib/cache-writes";
import { useEffectiveSSOContext } from "@noctusai/lib/design-system";
import { isOrgAdmin } from "@noctusai/lib";

import { toastErro } from "./errors";
import { getProcessosApi, newKey, type UploadBody, type VistoResposta } from "./api";
import type {
  Aliquota, ApontamentosResposta, ComandoResposta, Comentario, Documento, Financeiro, ListaParams, Lista, Papel, ProcessoFicha, ProcessoItem,
  ProcessoStatus, TipoAviso,
} from "./types";

export const processoKeys = {
  all: ["processos"] as const,
  catalogo: () => [...processoKeys.all, "catalogo"] as const,
  imoveis: (q: string) => [...processoKeys.all, "imoveis", q] as const,
  equipe: () => [...processoKeys.all, "equipe"] as const,
  lists: () => [...processoKeys.all, "list"] as const,
  list: (p: ListaParams) => [...processoKeys.lists(), p] as const,
  details: () => [...processoKeys.all, "detail"] as const,
  detail: (id: string) => [...processoKeys.details(), id] as const,
  ficha: (id: string) => [...processoKeys.detail(id), "ficha"] as const,
  status: (id: string) => [...processoKeys.detail(id), "status"] as const,
  historico: (id: string) => [...processoKeys.detail(id), "historico"] as const,
  comentarios: (id: string) => [...processoKeys.detail(id), "comentarios"] as const,
  documentos: (id: string) => [...processoKeys.detail(id), "documentos"] as const,
  participantes: (id: string) => [...processoKeys.detail(id), "participantes"] as const,
  minuta: (id: string) => [...processoKeys.detail(id), "minuta"] as const,
  versoes: (id: string) => [...processoKeys.detail(id), "minuta", "versoes"] as const,
  comparar: (id: string, de: number, para: number) => [...processoKeys.detail(id), "minuta", "comparar", de, para] as const,
  apontamentos: (id: string) => [...processoKeys.detail(id), "minuta", "apontamentos"] as const,
  financeiro: (id: string) => [...processoKeys.detail(id), "financeiro"] as const,
  aliquota: () => [...processoKeys.all, "aliquota"] as const,
  avisos: () => [...processoKeys.all, "avisos"] as const,
  resumo: () => [...processoKeys.all, "resumo-diario"] as const,
};

export type WithSignals<T> = UseQueryResult<T, Error> & { showSkeleton: boolean; isRefreshing: boolean };
export function withSignals<T>(q: UseQueryResult<T, Error>): WithSignals<T> {
  return Object.assign(q, { showSkeleton: q.isPending && !q.data, isRefreshing: q.isFetching && !!q.data });
}

const NO_FOCUS = { refetchOnWindowFocus: false } as const;

/** The viewer's role, for UX only (the server decides what is served and allowed). */
export function usePapel(): Papel {
  const ctx = useEffectiveSSOContext();
  if (ctx.org.role === "owner") return "dono";
  return isOrgAdmin(ctx) ? "admin" : "corretor";
}

// ---- reads -----------------------------------------------------------------------------------------------------
export function useCatalogo() {
  return withSignals(useQuery({ queryKey: processoKeys.catalogo(), queryFn: () => getProcessosApi().catalogo(), staleTime: 10 * 60_000 }));
}
export function useImoveis(q: string) {
  const termo = q.trim();
  return withSignals(useQuery({ queryKey: processoKeys.imoveis(termo), queryFn: () => getProcessosApi().imoveis(termo), enabled: termo.length >= 2, staleTime: 60_000 }));
}
export function useEquipe(enabled = true) {
  return withSignals(useQuery({ queryKey: processoKeys.equipe(), queryFn: () => getProcessosApi().equipe(), enabled, staleTime: 5 * 60_000 }));
}
export function useLista(params: ListaParams) {
  return withSignals(useQuery<Lista, Error>({
    queryKey: processoKeys.list(params),
    queryFn: () => getProcessosApi().lista(params),
    placeholderData: (prev) => prev,
    staleTime: 15_000,
  }));
}
export function useFicha(id: string, enabled = true) {
  return withSignals(useQuery<ProcessoFicha, Error>({ queryKey: processoKeys.ficha(id), queryFn: () => getProcessosApi().ficha(id), enabled, ...NO_FOCUS }));
}
export function useStatus(id: string, enabled = true) {
  return withSignals(useQuery<ProcessoStatus, Error>({ queryKey: processoKeys.status(id), queryFn: () => getProcessosApi().status(id), enabled, ...NO_FOCUS }));
}
export function useHistorico(id: string, enabled = true) {
  return withSignals(useQuery({ queryKey: processoKeys.historico(id), queryFn: () => getProcessosApi().historico(id), enabled }));
}
export function useComentarios(id: string, enabled = true) {
  return withSignals(useQuery<Comentario[], Error>({ queryKey: processoKeys.comentarios(id), queryFn: () => getProcessosApi().comentarios(id), enabled }));
}
export function useDocumentos(id: string, enabled = true) {
  return withSignals(useQuery<Documento[], Error>({ queryKey: processoKeys.documentos(id), queryFn: () => getProcessosApi().documentos(id), enabled }));
}
export function useParticipantes(id: string | null) {
  return withSignals(useQuery({ queryKey: processoKeys.participantes(id ?? "-"), queryFn: () => getProcessosApi().participantes(id!), enabled: !!id }));
}
export function useMinuta(id: string, enabled = true) {
  return withSignals(useQuery({ queryKey: processoKeys.minuta(id), queryFn: () => getProcessosApi().minuta(id), enabled, retry: false }));
}
export function useMinutaVersoes(id: string, enabled = true) {
  return withSignals(useQuery({ queryKey: processoKeys.versoes(id), queryFn: () => getProcessosApi().minutaVersoes(id), enabled }));
}
export function useMinutaComparacao(id: string, de: number | null, para: number | null) {
  return withSignals(useQuery({
    queryKey: processoKeys.comparar(id, de ?? 0, para ?? 0),
    queryFn: () => getProcessosApi().minutaComparar(id, de!, para!),
    enabled: de != null && para != null && de !== para,
    staleTime: Infinity, // versions are immutable
  }));
}
export function useApontamentos(id: string, enabled = true) {
  return withSignals(useQuery<ApontamentosResposta, Error>({ queryKey: processoKeys.apontamentos(id), queryFn: () => getProcessosApi().apontamentos(id), enabled }));
}
export function useFinanceiro(id: string, enabled: boolean) {
  return withSignals(useQuery({ queryKey: processoKeys.financeiro(id), queryFn: () => getProcessosApi().financeiro(id), enabled, retry: false }));
}
export function useAliquota(enabled: boolean) {
  return withSignals(useQuery({ queryKey: processoKeys.aliquota(), queryFn: () => getProcessosApi().aliquota(), enabled, retry: false, staleTime: 5 * 60_000 }));
}
export function useAvisos() {
  return withSignals(useQuery({ queryKey: processoKeys.avisos(), queryFn: () => getProcessosApi().avisos() }));
}
export function useResumoDiario(enabled: boolean) {
  return withSignals(useQuery({ queryKey: processoKeys.resumo(), queryFn: () => getProcessosApi().resumoDiario(), enabled, retry: false }));
}

// ---- cache writes ----------------------------------------------------------------------------------------------
/** The stream version the next command must carry (`expected_version`): whatever the screen last learned. */
export function versaoAtual(qc: QueryClient, id: string): number | undefined {
  return qc.getQueryData<ProcessoFicha>(processoKeys.ficha(id))?.versao ?? qc.getQueryData<ProcessoStatus>(processoKeys.status(id))?.versao;
}

/** The list-row fields a command response can refresh (derived server-side; the settle refetch converges the rest). */
function patchRow(row: ProcessoItem, r: ComandoResposta): ProcessoItem {
  if (row.visao === "completa" && r.ficha) {
    return { ...row, versao: r.ficha.versao, fase: r.ficha.fase, modalidade: r.ficha.modalidade, etapa_principal: r.ficha.etapa_principal, regua: r.ficha.regua, nao_vistos: r.ficha.nao_vistos };
  }
  if (row.visao === "status" && r.status) return { ...row, etapa_didatica: { rotulo: r.status.etapa_didatica.rotulo }, nao_vistos: r.status.nao_vistos };
  return row;
}

/** Targets every command shares: the answer refreshes the ficha / status of THAT process and its row in every cached list. */
function respostaTargets(id: string) {
  return [
    { queryKey: processoKeys.ficha(id), commit: (old: ProcessoFicha | undefined, r: ComandoResposta) => r.ficha ?? old },
    { queryKey: processoKeys.status(id), commit: (old: ProcessoStatus | undefined, r: ComandoResposta) => r.status ?? old },
    {
      queryKey: processoKeys.lists(), match: "prefix" as const,
      commit: (old: Lista | undefined, r: ComandoResposta) => listOps.within(old as any, "data", (rows) => listOps.update(rows, r.processo_id, (row) => patchRow(row, r), "processo_id")) as Lista | undefined,
    },
  ];
}
/** Derived views a command can change (history, counters): refreshed in the background, never awaited. */
const derivados = (id: string) => [processoKeys.historico(id), processoKeys.comentarios(id), processoKeys.documentos(id), processoKeys.participantes(id), processoKeys.minuta(id), processoKeys.versoes(id), processoKeys.apontamentos(id)];

export interface ComandoVars {
  evento: string;
  payload?: Record<string, unknown>;
  /** One key per user action: a retry of the same action replays, never duplicates. */
  key?: string;
  /** `ev=opt` commands (comments, attachments) run without `expected_version`. */
  semVersao?: boolean;
}

export function useComando(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, ComandoVars>({
    mutationFn: ({ evento, payload = {}, key, semVersao }) => {
      const expected = semVersao ? {} : { expected_version: versaoAtual(qc, id) };
      return getProcessosApi().comando(id, evento, { ...expected, ...payload }, key ?? newKey());
    },
    targets: respostaTargets(id),
    invalidate: derivados(id),
  });
}

export interface MinutaComandoVars {
  evento: string;
  payload?: Record<string, unknown>;
  key?: string;
}
export function useMinutaComando(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, MinutaComandoVars>({
    mutationFn: ({ evento, payload = {}, key }) => {
      const versaoMinuta = qc.getQueryData<{ versao_minuta: number }>(processoKeys.minuta(id))?.versao_minuta;
      return getProcessosApi().minutaComando(id, evento, { expected_version: versaoMinuta, ...payload }, key ?? newKey());
    },
    targets: [...respostaTargets(id), { queryKey: processoKeys.minuta(id), commit: (old: unknown, r: ComandoResposta) => r.minuta ?? old }],
    invalidate: derivados(id),
  });
}

/** Register a proposal (creates the process). The answer seeds the ficha/status cache so the screen it opens is already full. */
export function useRegistrarProposta() {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, { body: Record<string, unknown>; key?: string }>({
    mutationFn: ({ body, key }) => getProcessosApi().registrar(body, key ?? newKey()),
    targets: [],
    invalidate: [processoKeys.lists()],
    onSuccess: (r) => {
      if (r.ficha) qc.setQueryData(processoKeys.ficha(r.processo_id), r.ficha);
      if (r.status) qc.setQueryData(processoKeys.status(r.processo_id), r.status);
    },
  });
}

/** The reading cursor moves the instant the process opens (optimistic: the dot disappears now), the server confirms. */
export function useVisto(id: string) {
  const zero = (row: ProcessoItem) => (row.nao_vistos ? { ...row, nao_vistos: 0 } : row);
  return useCacheWriteMutation<VistoResposta, void>({
    mutationFn: () => getProcessosApi().visto(id),
    targets: [
      { queryKey: processoKeys.ficha(id), optimistic: (old: ProcessoFicha | undefined) => (old && old.nao_vistos ? { ...old, nao_vistos: 0 } : old) },
      { queryKey: processoKeys.status(id), optimistic: (old: ProcessoStatus | undefined) => (old && old.nao_vistos ? { ...old, nao_vistos: 0 } : old) },
      {
        queryKey: processoKeys.lists(), match: "prefix",
        optimistic: (old: Lista | undefined) => {
          const row = old?.data.find((r) => r.processo_id === id);
          if (!old || !row || !row.nao_vistos) return old;
          const meta = { ...old.meta, nao_vistos_total: Math.max(0, old.meta.nao_vistos_total - 1), contadores: { ...old.meta.contadores, nao_vistos: Math.max(0, old.meta.contadores.nao_vistos - 1) } };
          return { ...old, data: old.data.map((r) => (r.processo_id === id ? zero(r) : r)), meta };
        },
        commit: (old: Lista | undefined, r: VistoResposta) => (old ? { ...old, meta: { ...old.meta, nao_vistos_total: r.nao_vistos_total } } : old),
      },
    ],
  });
}

/** Comment: drawn at once (optimistic stand-in), replaced by the server's row, history refreshed. */
export function useComentar(id: string, autor: { nome: string; papel: string }) {
  const comando = useComando(id);
  const qc = useQueryClient();
  return {
    ...comando,
    comentar: (vars: { texto: string; trilha: string | null; visibilidade: "status" | "equipe" }, opts?: Parameters<typeof comando.mutate>[1]) => {
      const key = processoKeys.comentarios(id);
      const antes = qc.getQueryData<Comentario[]>(key);
      qc.setQueryData<Comentario[]>(key, (old) => [{ comentario_id: optimisticId(), trilha: vars.trilha, texto: vars.texto, autor: { user_id: "eu", nome: autor.nome, papel: autor.papel }, em: new Date().toISOString(), visibilidade: vars.visibilidade }, ...(old ?? [])]);
      comando.mutate({ evento: "comentario_adicionado", payload: vars, semVersao: true }, {
        ...opts,
        onError: (e, v, c, ctx) => { qc.setQueryData(key, antes); opts?.onError?.(e, v, c, ctx); },
      });
    },
  };
}

export function useAnexarDocumento(id: string) {
  return useCacheWriteMutation<Documento, { file: File; meta: Omit<UploadBody, "nome" | "mime" | "tamanho_bytes"> }>({
    mutationFn: async ({ file, meta }) => {
      const api = getProcessosApi();
      const init = await api.uploadIniciar(id, { ...meta, nome: file.name, mime: file.type || "application/octet-stream", tamanho_bytes: file.size }, newKey());
      await api.uploadEnviar(id, init, file);
      return api.uploadConfirmar(id, init.documento_id, newKey());
    },
    targets: [{ queryKey: processoKeys.documentos(id), commit: (old: Documento[] | undefined, r) => (old ? listOps.replace(old, r.documento_id, r, "prepend", "documento_id") : old) }],
    invalidate: [processoKeys.historico(id), processoKeys.ficha(id)],
  });
}

/** The monthly rate (Dono, org-level): commit the server's answer, then re-read the nets it re-prices (every financeiro + the list totals). */
export function usePutAliquota() {
  return useCacheWriteMutation<Aliquota, { bps: number; key?: string }>({
    mutationFn: ({ bps, key }) => getProcessosApi().putAliquota(bps, key ?? newKey()),
    targets: [{ queryKey: processoKeys.aliquota(), commit: (_old, r) => r }],
    invalidate: [processoKeys.lists(), processoKeys.details()],
  });
}

export function usePutFinanceiro(id: string) {
  return useCacheWriteMutation<Financeiro, { body: Record<string, unknown>; key?: string }>({
    mutationFn: ({ body, key }) => getProcessosApi().putFinanceiro(id, body, key ?? newKey()),
    targets: [{ queryKey: processoKeys.financeiro(id), commit: (_old, r) => r }],
    invalidate: [processoKeys.lists(), processoKeys.historico(id)],
  });
}

export function usePutAvisos() {
  return useCacheWriteMutation<TipoAviso[], string[]>({
    mutationFn: (silenciados) => getProcessosApi().putAvisos(silenciados),
    targets: [{
      queryKey: processoKeys.avisos(),
      optimistic: (old: TipoAviso[] | undefined, silenciados: string[]) => old?.map((t) => ({ ...t, silenciado: silenciados.includes(t.chave) })),
      commit: (_old, r) => r,
    }],
  });
}
export function usePutResumoDiario() {
  return useCacheWriteMutation({
    mutationFn: (b: { horario: string; ativo: boolean }) => getProcessosApi().putResumoDiario(b),
    targets: [{ queryKey: processoKeys.resumo(), commit: (_old: unknown, r: unknown) => r }],
  });
}

/** One Idempotency-Key per distinct (action + payload): a retry of the SAME action replays it, a changed payload gets a new key. */
export function useKeyFor(): (payload: unknown) => string {
  const keys = useRef(new Map<string, string>());
  return (payload) => {
    const h = JSON.stringify(payload);
    let k = keys.current.get(h);
    if (!k) {
      k = newKey();
      keys.current.set(h, k);
    }
    return k;
  };
}

export interface RunOpts {
  /** Toast shown on success (user-triggered result => toast.success). */
  sucesso?: string;
  onSuccess?: (r: ComandoResposta) => void;
  onError?: (e: unknown) => void;
  semVersao?: boolean;
}

/**
 * The one way a screen sends a command: stable idempotency key per (event + payload + version), a typed error toast on
 * failure (stale version => "Atualizar" action that refetches), and the cache writes of `useComando`.
 */
export function useRodar(id: string) {
  const qc = useQueryClient();
  const comando = useComando(id);
  const keyFor = useKeyFor();
  const refresh = () => { void qc.invalidateQueries({ queryKey: processoKeys.detail(id) }); };
  return {
    isPending: comando.isPending,
    run(evento: string, payload: Record<string, unknown> = {}, opts: RunOpts = {}) {
      const versao = opts.semVersao ? null : versaoAtual(qc, id);
      comando.mutate({ evento, payload, semVersao: opts.semVersao, key: keyFor({ evento, payload, versao }) }, {
        onSuccess: (r) => {
          if (opts.sucesso) toast.success(opts.sucesso);
          opts.onSuccess?.(r);
        },
        onError: (e) => {
          toastErro(e, refresh);
          opts.onError?.(e);
        },
      });
    },
  };
}
