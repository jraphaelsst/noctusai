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
import { useRef, useState } from "react";
import { useQuery, useQueryClient, type QueryClient, type UseQueryOptions, type UseQueryResult } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation, optimisticId } from "@noctusai/lib/cache-writes";

import { falhaDoUsuario, type Falha } from "./errors";
import { aplicarNaLista } from "./linhas";
import { getProcessosApi, newKey, type ConfirmarDadosBody, type MarcaDocumentoBody, type UploadDocumentoBody, type VistoResposta } from "./api";
import type {
  Aliquota, ComandoResposta, Comentario, Documento, Eu, Financeiro, Imovel, ListaParams, Lista, Metricas, Papel, Parceira, CertidaoSolta, PartesLeads, PeriodoPainel, EnvolvidosDaVenda, LadoDaVenda, PapelNaVenda, RegimeDeBens, ProcessoFicha, ProcessoItem,
  ProcessoStatus,
} from "./types";

export const processoKeys = {
  all: ["processos"] as const,
  eu: () => [...processoKeys.all, "eu"] as const,
  catalogo: () => [...processoKeys.all, "catalogo"] as const,
  imoveis: (q: string) => [...processoKeys.all, "imoveis", q] as const,
  parceiras: () => [...processoKeys.all, "parceiras"] as const,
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
  extracao: (id: string, documentoId: string) => [...processoKeys.detail(id), "extracao", documentoId] as const,
  dadosPartes: (id: string) => [...processoKeys.detail(id), "partes-dados"] as const,
  coleta: (id: string) => [...processoKeys.detail(id), "documentos-coleta"] as const,
  prontidaoMinuta: (id: string) => [...processoKeys.detail(id), "minuta-prontidao"] as const,
  atendimentos: (id: string) => [...processoKeys.detail(id), "atendimentos"] as const,
  documentosDoAtendimento: (id: string) => [...processoKeys.detail(id), "documentos-do-atendimento"] as const,
  partesLeads: (id: string) => [...processoKeys.detail(id), "partes-leads"] as const,
  buscaLeads: (id: string, q: string) => [...processoKeys.detail(id), "partes-leads-busca", q] as const,
  documentosDosLeads: (id: string) => [...processoKeys.detail(id), "documentos-dos-leads"] as const,
  certidoesSoltas: (id: string) => [...processoKeys.detail(id), "certidoes-soltas"] as const,
  envolvidos: (id: string) => [...processoKeys.detail(id), "envolvidos"] as const,
  buscaEmpresas: (id: string, q: string) => [...processoKeys.detail(id), "busca-empresas", q] as const,
  financeiro: (id: string) => [...processoKeys.detail(id), "financeiro"] as const,
  aliquota: () => [...processoKeys.all, "aliquota"] as const,
  metricas: (periodo: string) => [...processoKeys.all, "metricas", periodo] as const,
};

export type WithSignals<T> = UseQueryResult<T, Error> & { showSkeleton: boolean; isRefreshing: boolean };
export function withSignals<T>(q: UseQueryResult<T, Error>): WithSignals<T> {
  return Object.assign(q, { showSkeleton: q.isPending && !q.data, isRefreshing: q.isFetching && !!q.data });
}

/**
 * Every read of this module: no global "Erro ao carregar dados" toast (the screen shows the failure itself, inline), and no
 * retry of a 4xx (the seed's default policy retries only transient failures).
 */
const QUIET = { meta: { suppressErrorToast: true }, refetchOnWindowFocus: false } as const;
function useRead<T>(queryKey: readonly unknown[], queryFn: () => Promise<T>, o: { enabled?: boolean; staleTime?: number; keepPrevious?: boolean; refetchOnFocus?: boolean } = {}): WithSignals<T> {
  const options: UseQueryOptions<T, Error> = {
    queryKey, queryFn, enabled: o.enabled, staleTime: o.staleTime, ...QUIET, ...(o.refetchOnFocus ? { refetchOnWindowFocus: true } : {}),
    ...(o.keepPrevious ? { placeholderData: ((prev: T | undefined) => prev) as UseQueryOptions<T, Error>["placeholderData"] } : {}),
  };
  return withSignals<T>(useQuery<T, Error>(options));
}

/** Who the viewer is IN THIS MODULE (role from `GET /eu` only). While pending the role is unknown: callers show a skeleton. */
export function useEu() {
  return useRead(processoKeys.eu(), () => getProcessosApi().eu(), { staleTime: 5 * 60_000 });
}
export function usePapel(): Papel | undefined {
  return useEu().data?.papel;
}

// ---- reads -----------------------------------------------------------------------------------------------------
export const useCatalogo = () => useRead(processoKeys.catalogo(), () => getProcessosApi().catalogo(), { staleTime: 10 * 60_000 });
export function useImoveis(q: string, enabled = true) {
  const termo = q.trim();
  return useRead(processoKeys.imoveis(termo), () => getProcessosApi().imoveis(termo), { staleTime: 60_000, enabled });
}
/** The partner agencies; read only when the person says the property is a partner's (`enabled`). */
export const useParceiras = (enabled = true) => useRead<Parceira[]>(processoKeys.parceiras(), () => getProcessosApi().parceiras(), { enabled, staleTime: 5 * 60_000 });
export const useEquipe = (enabled = true) => useRead(processoKeys.equipe(), () => getProcessosApi().equipe(), { enabled, staleTime: 5 * 60_000 });
export const useLista = (params: ListaParams, enabled = true) =>
  // A colleague moves a card while this board is open: coming back to the window re-reads the list (only once it is older than staleTime).
  useRead<Lista>(processoKeys.list(params), () => getProcessosApi().lista(params), { staleTime: 15_000, keepPrevious: true, enabled, refetchOnFocus: true });
export const useFicha = (id: string, enabled = true) => useRead<ProcessoFicha>(processoKeys.ficha(id), () => getProcessosApi().ficha(id), { enabled });
export const useStatus = (id: string, enabled = true) => useRead<ProcessoStatus>(processoKeys.status(id), () => getProcessosApi().status(id), { enabled });
export const useHistorico = (id: string, enabled = true) => useRead(processoKeys.historico(id), () => getProcessosApi().historico(id), { enabled });
export const useComentarios = (id: string, enabled = true) => useRead<Comentario[]>(processoKeys.comentarios(id), () => getProcessosApi().comentarios(id), { enabled });
export const useDocumentos = (id: string, enabled = true) => useRead<Documento[]>(processoKeys.documentos(id), () => getProcessosApi().documentos(id), { enabled });
export const useParticipantes = (id: string, enabled = true) => useRead(processoKeys.participantes(id), () => getProcessosApi().participantes(id), { enabled });
export const useMinuta = (id: string, enabled = true) => useRead(processoKeys.minuta(id), () => getProcessosApi().minuta(id), { enabled });
export const useExtracao = (id: string, documentoId: string, enabled = true) =>
  useRead(processoKeys.extracao(id, documentoId), () => getProcessosApi().extracaoDocumento(id, documentoId), { enabled });
export const useColetaDocumentos = (id: string, enabled = true) =>
  useRead(processoKeys.coleta(id), () => getProcessosApi().coletaDocumentos(id), { enabled, staleTime: 10 * 60_000 });
export const useDadosDasPartes = (id: string, enabled = true) => useRead(processoKeys.dadosPartes(id), () => getProcessosApi().dadosDasPartes(id), { enabled });
export const useProntidaoMinuta = (id: string, enabled = true) =>
  useRead(processoKeys.prontidaoMinuta(id), () => getProcessosApi().prontidaoMinuta(id), { enabled });
export const useAtendimentosDaVenda = (id: string, q = "", enabled = true) =>
  useRead([...processoKeys.atendimentos(id), q], () => getProcessosApi().atendimentosDaVenda(id, q), { enabled, keepPrevious: true });
export const useDocumentosDoAtendimento = (id: string, enabled = true) =>
  useRead(processoKeys.documentosDoAtendimento(id), () => getProcessosApi().documentosDoAtendimento(id), { enabled });
export const usePartesLeads = (id: string, enabled = true) => useRead(processoKeys.partesLeads(id), () => getProcessosApi().partesLeads(id), { enabled });
export const useBuscaLeads = (id: string, q: string, enabled = true) =>
  useRead(processoKeys.buscaLeads(id, q), () => getProcessosApi().buscarLeads(id, q), { enabled: enabled && q.length >= 3, keepPrevious: true });
export const useDocumentosDosLeads = (id: string, enabled = true) =>
  useRead(processoKeys.documentosDosLeads(id), () => getProcessosApi().documentosDosLeads(id), { enabled });
export const useEnvolvidos = (id: string, enabled = true) => useRead(processoKeys.envolvidos(id), () => getProcessosApi().envolvidos(id), { enabled });
export const useBuscaEmpresas = (id: string, q: string, enabled = true) =>
  useRead(processoKeys.buscaEmpresas(id, q), () => getProcessosApi().buscarEmpresas(id, q), { enabled: enabled && q.length >= 3, keepPrevious: true });
export const useCertidoesSoltas = (id: string, enabled = true) =>
  useRead(processoKeys.certidoesSoltas(id), () => getProcessosApi().certidoesSoltas(id), { enabled });
export const useFinanceiro = (id: string, enabled: boolean) => useRead(processoKeys.financeiro(id), () => getProcessosApi().financeiro(id), { enabled });
export const useMetricas = (periodo: PeriodoPainel, enabled = true) =>
  useRead<Metricas>(processoKeys.metricas(periodo), () => getProcessosApi().metricas(periodo), { enabled, staleTime: 60_000, keepPrevious: true });
export const useAliquota = (enabled: boolean) => useRead(processoKeys.aliquota(), () => getProcessosApi().aliquota(), { enabled, staleTime: 5 * 60_000 });

// ---- cache writes ----------------------------------------------------------------------------------------------
/** The stream version the next command must carry (`expected_version`): whatever the screen last learned. */
export function versaoAtual(qc: QueryClient, id: string): number | undefined {
  return qc.getQueryData<ProcessoFicha>(processoKeys.ficha(id))?.versao ?? qc.getQueryData<ProcessoStatus>(processoKeys.status(id))?.versao;
}

/** Targets every command shares: the answer refreshes the ficha / status of THAT process and its row in every cached list (stage, progress, who has it, deadline -- see `linhas.ts`). */
/** `daResposta` picks the command's answer out of a write whose result carries more (default: the result IS the answer). */
function respostaTargets<T = ComandoResposta>(id: string, qc: QueryClient, daResposta: (r: T) => ComandoResposta = (r) => r as unknown as ComandoResposta) {
  return [
    { queryKey: processoKeys.ficha(id), commit: (old: ProcessoFicha | undefined, r: T) => daResposta(r).ficha ?? old },
    { queryKey: processoKeys.status(id), commit: (old: ProcessoStatus | undefined, r: T) => daResposta(r).status ?? old },
    {
      queryKey: processoKeys.lists(), match: "prefix" as const,
      commit: (old: Lista | undefined, r: T, _vars: unknown, _ctx: unknown, key?: readonly unknown[]) =>
        aplicarNaLista(old, key?.[2] as ListaParams | undefined, daResposta(r), { euId: qc.getQueryData<Eu>(processoKeys.eu())?.user_id }),
    },
  ];
}
/** What the contract still needs, as the server sees it: moved by a document, a mark, the link to the atendimento and any step. */
const preparo = (id: string) => [processoKeys.prontidaoMinuta(id), processoKeys.atendimentos(id), processoKeys.documentosDoAtendimento(id),
  processoKeys.documentosDosLeads(id), processoKeys.partesLeads(id), processoKeys.certidoesSoltas(id), processoKeys.envolvidos(id)];
/** Derived views a command can change (history, counters): refreshed in the background, never awaited. */
const derivados = (id: string) => [processoKeys.historico(id), processoKeys.comentarios(id), processoKeys.documentos(id), processoKeys.participantes(id), processoKeys.minuta(id), ...preparo(id)];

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
    targets: respostaTargets(id, qc),
    invalidate: derivados(id),
  });
}

export interface ParteLeadVars {
  lado: "comprador" | "vendedor"; cliente_id: string; novo_cliente_id?: string | null; corrige: boolean;
  /** Nobody was found: create the person in Social Wiring first (then `cliente_id` / `novo_cliente_id` is ignored and theirs is used). */
  cadastro?: { nome: string; telefone?: string; email?: string };
}

/**
 * Links / swaps / takes off the SW person of one party (`parte_vinculada_ao_lead` / `vinculo_da_parte_corrigido`). The command's answer
 * fills the case like any command, and the parties' view is read again INSIDE the write and filled from it, so the row shows the person
 * the moment the drawer closes (never a stale "Vincular ao lead"); the checklist the person's files answer refreshes in the background.
 */
export function useVinculoDaParte(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<{ resposta: ComandoResposta; partes: PartesLeads }, ParteLeadVars>({
    mutationFn: async ({ lado, cliente_id, novo_cliente_id, corrige, cadastro }) => {
      if (cadastro) {
        const nova = (await getProcessosApi().cadastrarLead(id, cadastro, newKey())).cliente_id;
        if (corrige) novo_cliente_id = nova; else cliente_id = nova;
      }
      const payload = corrige ? { lado, cliente_id, novo_cliente_id: novo_cliente_id ?? null } : { lado, cliente_id };
      const resposta = await getProcessosApi().comando(id, corrige ? "vinculo_da_parte_corrigido" : "parte_vinculada_ao_lead",
        // the parties' view carries the stream version too: the Documentos tab may not hold the ficha
        { expected_version: versaoAtual(qc, id) ?? qc.getQueryData<PartesLeads>(processoKeys.partesLeads(id))?.versao
            ?? qc.getQueryData<EnvolvidosDaVenda>(processoKeys.envolvidos(id))?.versao, ...payload }, newKey());
      return { resposta, partes: await getProcessosApi().partesLeads(id) };
    },
    targets: [
      ...respostaTargets(id, qc, (r: { resposta: ComandoResposta }) => r.resposta),
      { queryKey: processoKeys.partesLeads(id), commit: (_old: PartesLeads | undefined, r: { partes: PartesLeads }) => r.partes },
    ],
    // the people of a side are also the parties of "everyone of the sale" (and its owner suggestions): read again in the background
    invalidate: [...derivados(id), processoKeys.envolvidos(id)],
  });
}

/** A spouse (per sale), a company party, a procurador, a representante legal, an anuente / interveniente: link, swap or take off. */
export type EnvolvidoVars =
  | { evento: "conjuge_vinculado" | "vinculo_do_conjuge_corrigido"; payload: { conjuge_de: string; cliente_id: string; novo_cliente_id?: string | null;
      regime_de_bens?: RegimeDeBens | null; data_casamento?: string | null } }
  | { evento: "participante_vinculado" | "vinculo_do_participante_corrigido"; payload: { papel: Exclude<PapelNaVenda, "conjuge">; tipo: "pessoa" | "empresa"; id: string;
      de_tipo?: "pessoa" | "empresa" | null; de_id?: string | null; lado?: LadoDaVenda | null; novo_id?: string | null } };

/**
 * Records one fact about who is in the sale. The tree is read again INSIDE the write and filled from it, so the row shows who was added the
 * moment the drawer closes; the checklist the spouse's files answer refreshes in the background.
 * `cadastro` = nobody found: the person is created in Social Wiring first and their id fills the payload's `cliente_id` / `id` (or the swap).
 */
export function useEnvolvidoDaVenda(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<{ resposta: ComandoResposta; envolvidos: EnvolvidosDaVenda }, EnvolvidoVars & { cadastro?: { nome: string; telefone?: string; email?: string } }>({
    mutationFn: async ({ evento, payload, cadastro }) => {
      const corpo: Record<string, unknown> = { ...payload };
      if (cadastro) {
        const nova = (await getProcessosApi().cadastrarLead(id, cadastro, newKey())).cliente_id;
        const troca = evento.startsWith("vinculo_");
        corpo[evento.includes("conjuge") ? (troca ? "novo_cliente_id" : "cliente_id") : (troca ? "novo_id" : "id")] = nova;
      }
      const resposta = await getProcessosApi().comando(id, evento,
        { expected_version: versaoAtual(qc, id) ?? qc.getQueryData<EnvolvidosDaVenda>(processoKeys.envolvidos(id))?.versao, ...corpo }, newKey());
      return { resposta, envolvidos: await getProcessosApi().envolvidos(id) };
    },
    targets: [
      ...respostaTargets(id, qc, (r: { resposta: ComandoResposta }) => r.resposta),
      { queryKey: processoKeys.envolvidos(id), commit: (_old: EnvolvidosDaVenda | undefined, r: { envolvidos: EnvolvidosDaVenda }) => r.envolvidos },
    ],
    invalidate: derivados(id),
  });
}

/**
 * Attaches a certidão consulta emitted for nobody to the linked person the team confirmed. The offer leaves the list in the same write;
 * the checklist those certidões answer refreshes in the background.
 */
export function useVincularCertidaoSolta(id: string) {
  return useCacheWriteMutation<{ consulta_id: string; cliente_id: string }, { consulta_id: string; cliente_id: string }>({
    mutationFn: ({ consulta_id, cliente_id }) => getProcessosApi().vincularCertidaoSolta(id, consulta_id, cliente_id, newKey()),
    targets: [{ queryKey: processoKeys.certidoesSoltas(id),
      commit: (old: { consultas: CertidaoSolta[] } | undefined, r: { consulta_id: string }) => old && { consultas: old.consultas.filter((c) => c.consulta_id !== r.consulta_id) } }],
    invalidate: [processoKeys.documentosDosLeads(id), processoKeys.prontidaoMinuta(id)],
  });
}

/**
 * Drag of a card on the sales board (`etapa_movida_manualmente`): ONE hook for every card (the id and the row's version travel in the vars). The answer carries the
 * ficha, so the card changes column and the counts change in the same write, in every cached list; the settle refetch only confirms.
 */
export function useMoverEtapa() {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, { id: string; versao?: number; etapa: string; motivo?: string }>({
    mutationFn: ({ id, versao, etapa, motivo }) =>
      // the board shows list rows, so the ficha is usually not in the cache: the row's own version is the one to send
      getProcessosApi().comando(id, "etapa_movida_manualmente", { expected_version: versaoAtual(qc, id) ?? versao, etapa, ...(motivo ? { motivo } : {}) }, newKey()),
    targets: ({ id }) => respostaTargets(id, qc),
    invalidate: ({ id }) => derivados(id),
  });
}

/** A new contract version from an uploaded file: the answer refreshes the case, the version list is re-read in the background. */
export function useNovaVersaoContrato(id: string) {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, { documentoId: string; key?: string }>({
    mutationFn: async ({ documentoId, key }) => {
      // Confirming an upload is itself an event (`documento_anexado`): the case moved, so the version in the cache is stale NOW.
      // Read the case again before registering the contract version, or the server answers 409 `versao_desatualizada`.
      await qc.fetchQuery({ queryKey: processoKeys.ficha(id), queryFn: () => getProcessosApi().ficha(id), staleTime: 0 });
      return getProcessosApi().novaVersaoContrato(id, { documento_id: documentoId, expected_version: versaoAtual(qc, id) }, key ?? newKey());
    },
    targets: respostaTargets(id, qc),
    invalidate: derivados(id),
  });
}

/**
 * The row a new case gets in the lists, from the answer of the registration itself (ficha for staff, status for a corretor). The
 * server derives the same row on the next read; this one only has to be right for the first seconds, and the settle refetch
 * converges the rest.
 */
function linhaDaNovaProposta(r: ComandoResposta, euId: string | undefined): ProcessoItem | null {
  const f = r.ficha;
  if (f) {
    return {
      visao: "completa", processo_id: r.processo_id, versao: f.versao, fase: f.fase, modalidade: f.modalidade, imovel: { codigo: f.imovel.codigo, titulo: f.imovel.titulo },
      comprador_nome: f.comprador.nome, corretor: f.corretor, etapa_principal: f.etapa_principal,
      com_quem: f.agora?.com_quem ? { ...f.agora.com_quem, papel: f.agora.com_quem.user_id === euId ? "dono" : "admin" } : null,
      proxima_acao: null, agora: f.agora, prazo_situacao: "sem_prazo", nao_vistos: 0, ultima_atividade_em: r.eventos.at(-1)?.em ?? new Date().toISOString(),
    };
  }
  const s = r.status;
  if (s) return { visao: "status", processo_id: r.processo_id, imovel: { codigo: s.imovel.codigo, titulo: s.imovel.titulo }, etapa_didatica: { rotulo: s.etapa_didatica.rotulo }, agora: s.agora ?? null, nao_vistos: 0, atualizado_em: r.eventos.at(-1)?.em ?? new Date().toISOString() };
  return null;
}

/**
 * Register a proposal (creates the process). The answer seeds the ficha/status cache so the screen it opens is already full, and the
 * new case is put at the top of every cached list it belongs to NOW (the running ones: "Em andamento", and "Para eu fazer" when it
 * is waiting for me) -- the list read can take seconds, and a case that is not there reads as "it was lost" and gets registered twice.
 */
/** Registers a property by hand (a partner sale's property is not in the Vista list): the property lists are re-read so the new one is findable. */
export function useCadastrarImovel() {
  return useCacheWriteMutation<Imovel, { body: Record<string, unknown>; key?: string }>({
    mutationFn: ({ body, key }) => getProcessosApi().cadastrarImovel(body, key ?? newKey()),
    targets: [],
    invalidate: [[...processoKeys.all, "imoveis"]],
  });
}

/**
 * Adds a partner agency right where the property is being registered. The answer goes INTO the cached list (in name order, never
 * twice), so the select shows it at once; an existing name comes back as itself (`criada: false`) and is just as selectable.
 */
export function useCadastrarParceira() {
  return useCacheWriteMutation<Parceira & { criada: boolean }, { nome: string; key?: string }>({
    mutationFn: ({ nome, key }) => getProcessosApi().cadastrarParceira(nome, key ?? newKey()),
    targets: [{
      queryKey: processoKeys.parceiras(),
      commit: (old: Parceira[] | undefined, r) => listOps.insertSorted(old, { id: r.id, nome: r.nome }, (a, b) => a.nome.localeCompare(b.nome, "pt-BR")),
    }],
  });
}

export function useRegistrarProposta() {
  const qc = useQueryClient();
  return useCacheWriteMutation<ComandoResposta, { body: Record<string, unknown>; key?: string }>({
    mutationFn: ({ body, key }) => getProcessosApi().registrar(body, key ?? newKey()),
    targets: [
      {
        queryKey: processoKeys.lists(), match: "prefix",
        // Only unfiltered lists of running cases: a search is answered by the server (the settle refetch).
        predicate: (key) => {
          const p = key[2] as ListaParams | undefined;
          return !!p && !p.q && (p.filtro === "todos" || p.filtro === "abertos" || p.filtro === "comigo");
        },
        commit: (old: Lista | undefined, r, _vars, _ctx, key) => {
          if (!old) return old;
          const euId = qc.getQueryData<Eu>(processoKeys.eu())?.user_id;
          const filtro = (key?.[2] as ListaParams | undefined)?.filtro;
          const linha = linhaDaNovaProposta(r, euId);
          if (!linha) return old;
          if (filtro === "comigo" && !(linha.agora?.com_quem && linha.agora.com_quem.user_id === euId)) return old;
          if (old.data.some((x) => x.processo_id === r.processo_id)) return old;
          const c = old.meta.contadores;
          return {
            ...old, data: [linha, ...old.data], total: old.total + 1,
            meta: { ...old.meta, contadores: { ...c, todos: c.todos + 1, ...(filtro === "comigo" && c.comigo !== undefined ? { comigo: c.comigo + 1 } : {}) } },
          };
        },
      },
    ],
    // Derived views (counters of the OTHER filters, searches) are refreshed in the background by the settle of the target above.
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
      // the golden request carries `expected_version`, and `trilha` only when there is one
      const { trilha, ...resto } = vars;
      comando.mutate({ evento: "comentario_adicionado", payload: { ...resto, ...(trilha ? { trilha } : {}) } }, {
        ...opts,
        onError: (e, v, c, ctx) => { qc.setQueryData(key, antes); opts?.onError?.(e, v, c, ctx); },
      });
    },
  };
}

/** Mark a row of the stage checklist received / not applicable / missing again: the ficha is re-read (its `documentos_por_etapa` is the answer). */
export function useMarcarDocumento(id: string) {
  return useCacheWriteMutation<MarcaDocumentoBody, MarcaDocumentoBody>({
    mutationFn: (body) => getProcessosApi().marcarDocumento(id, body, newKey()),
    targets: [],
    invalidate: [processoKeys.ficha(id), processoKeys.historico(id), processoKeys.prontidaoMinuta(id)],
  });
}

export function useAnexarDocumento(id: string) {
  return useCacheWriteMutation<Documento, { file: File; meta: Omit<UploadDocumentoBody, "nome" | "mime" | "tamanho_bytes"> }>({
    mutationFn: async ({ file, meta }) => {
      const api = getProcessosApi();
      const init = await api.uploadIniciar(id, { ...meta, nome: file.name, mime: file.type || "application/octet-stream", tamanho_bytes: file.size }, newKey());
      await api.uploadEnviar(id, init, file);
      return api.uploadConfirmar(id, init.documento_id, newKey());
    },
    targets: [{ queryKey: processoKeys.documentos(id), commit: (old: Documento[] | undefined, r) => (old ? listOps.replace(old, r.documento_id, r, "prepend", "documento_id") : old) }],
    invalidate: [processoKeys.historico(id), processoKeys.ficha(id), processoKeys.prontidaoMinuta(id), processoKeys.lists()],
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
  onSuccess?: (r: ComandoResposta) => void;
  onError?: (e: unknown) => void;
  semVersao?: boolean;
}

/**
 * The one way a screen sends a command: stable idempotency key per (event + payload + version), the cache writes of
 * `useComando`, and a failure that is KEPT in `falha` (the screen draws it next to the button until the user fixes it).
 */
export function useRodar(id: string) {
  const qc = useQueryClient();
  const comando = useComando(id);
  const keyFor = useKeyFor();
  const [falha, setFalha] = useState<Falha | null>(null);
  return {
    isPending: comando.isPending,
    falha,
    limpar: () => setFalha(null),
    atualizar: () => {
      setFalha(null);
      void qc.invalidateQueries({ queryKey: processoKeys.detail(id) });
    },
    run(evento: string, payload: Record<string, unknown> = {}, opts: RunOpts = {}) {
      const versao = opts.semVersao ? null : versaoAtual(qc, id);
      setFalha(null);
      comando.mutate({ evento, payload, semVersao: opts.semVersao, key: keyFor({ evento, payload, versao }) }, {
        onSuccess: (r) => opts.onSuccess?.(r),
        onError: (e) => {
          setFalha(falhaDoUsuario(e));
          opts.onError?.(e);
        },
      });
    },
  };
}

/** The team vouches for what was read off a party's documents: re-read the readings, the party data and the contract's readiness. */
export function useConfirmarDadosParte(id: string) {
  return useCacheWriteMutation<{ confirmacao_id: string }, { parte: "comprador" | "vendedor"; body: ConfirmarDadosBody; key: string }>({
    mutationFn: ({ parte, body, key }) => getProcessosApi().confirmarDadosParte(id, parte, body, key),
    targets: [],
    invalidate: [processoKeys.detail(id)],
  });
}

/** Asks for a new reading; the screen shows "lendo" until the next read answers. */
export function useLerDeNovo(id: string) {
  return useCacheWriteMutation<{ documento_id: string; extracao_id: string; situacao: string }, { documentoId: string; key: string }>({
    mutationFn: ({ documentoId, key }) => getProcessosApi().lerDocumentoDeNovo(id, documentoId, key),
    targets: [],
    invalidate: [processoKeys.detail(id)],
  });
}

/** 'Gerar minuta': a new contract version on success; a 422 `documentos_faltando` / `dados_faltando` carries the lists the screen shows. */
export function useGerarMinuta(id: string) {
  return useCacheWriteMutation<ComandoResposta, { expectedVersion: number; key: string }>({
    mutationFn: ({ expectedVersion, key }) => getProcessosApi().gerarMinuta(id, { expected_version: expectedVersion }, key),
    targets: [],
    invalidate: [processoKeys.minuta(id), processoKeys.ficha(id), processoKeys.historico(id), processoKeys.prontidaoMinuta(id)],
  });
}
