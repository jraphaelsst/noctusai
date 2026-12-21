/**
 * What social-wiring sends to Vista (`modules/vista_saida`): the owner's switch, the queue and the decisions.
 *
 *   GET  /api/vista-saida                              → {data: VistaSaidaResumo}
 *   PUT  /api/vista-saida/modo {modo}                  → {data: VistaSaidaResumo}
 *   GET  /api/vista-saida/itens?situacao=&limit=       → {data: {itens}}
 *   POST /api/vista-saida/itens/{id}/tentar-de-novo    → {data: item}
 *   POST /api/vista-saida/itens/{id}/decidir {escolha} → {data: item}
 *
 *   POST /api/vista-saida/comparacao {dias, limite}    → {data: {comparados, restantes, …}} (reads Vista, writes nothing there)
 *
 * Owner only (403 `exclusivo_proprietario`). The worker runs every 5 minutes, so a queued item is re-read each minute while it waits.
 */
import { useQuery } from "@tanstack/react-query";

import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { api } from "@/lib/api";

export type VistaSaidaModo = "desligada" | "simulacao" | "ligada";
export type VistaSaidaSituacao =
  | "simulado"
  | "na_fila"
  | "tentando_de_novo"
  | "enviado"
  | "parado"
  | "esperando_pessoa"
  | "falhou";

export interface VistaSaidaResumo {
  modo: VistaSaidaModo;
  alterado_em: string | null;
  contagem: Record<VistaSaidaSituacao, number>;
  /** Why captured changes were not sent: `{reason: how many}` (the latest 1000). */
  nao_enviadas: Record<string, number>;
  /** Changes captured and not yet turned into a message. */
  aguardando_preparo: number;
  /** The counts cover only the latest 1000 items. */
  parcial: boolean;
  /** Vista code of the broker put on a client we create there. */
  corretor_padrao: string | null;
  corretor_existente: "manter";
  /** What was found in Vista after each delivery. */
  verificacoes: Record<
    "criado" | "ja_existia" | "duvidoso" | "falhou" | "corretor_confirmado" | "corretor_nao_confirmado" | "corretor_mantido" | "corretor_sem_padrao",
    number
  >;
  comparacao: VistaSaidaComparacao;
}

export type VistaSaidaOrigem = "nosso" | "senseys" | "lais" | "outro" | "sem_rotulo";

/** The leads that reached us against what Vista holds (the latest answer per lead, last `dias` days). */
export interface VistaSaidaComparacao {
  leads: number;
  dias: number;
  ultima_em: string | null;
  encontrados: number;
  nao_encontrados: number;
  duvidosos: number;
  por_origem: Partial<Record<VistaSaidaOrigem, number>>;
  por_corretor: Record<string, number>;
  imovel_igual: number;
  imovel_diferente: number;
  /** Median minutes between our arrival and Vista's; only the leads whose hour Vista keeps (`com_hora`). */
  minutos_mediana: number | null;
  com_hora: number;
}

export interface VistaSaidaCampo {
  campo: string;
  rotulo: string;
  valor: string | null;
  valor_vista: string | null;
  divergente: boolean;
}

export interface VistaSaidaItem {
  id: string;
  tipo: "cliente" | "lead";
  situacao: VistaSaidaSituacao;
  cliente_id: string | null;
  lead_id: string | null;
  nome: string;
  codigo_vista: string | null;
  campos: VistaSaidaCampo[];
  tentativas: number;
  criado_em: string | null;
  erro: string | null;
  /** What a person has to answer: which value wins, or whether the client Vista already had is this person. */
  decisao: "valor" | "cadastro" | null;
  /** What was read back in Vista after the delivery. */
  verificacao: { resultado: string; corretor: string | null; motivo: string | null; em: string } | null;
  /** What the read-only comparison found in Vista for this lead. */
  comparacao: {
    resultado: "encontrado" | "nao_encontrado" | "duvidoso";
    origem: VistaSaidaOrigem | null;
    veiculo: string | null;
    codigo_vista: string | null;
    corretores: string[];
    imovel: string | null;
    imovel_confere: boolean | null;
    minutos: number | null;
    vista_data: string | null;
    em: string;
  } | null;
}

export type VistaSaidaEscolha = "enviar_nosso" | "manter_vista" | "mesma_pessoa" | "outra_pessoa";

export type VistaSaidaAcao =
  | { id: string; acao: "tentar" }
  | { id: string; acao: "decidir"; escolha: VistaSaidaEscolha };

const URL = "/api/vista-saida";
export const VISTA_SAIDA_RESUMO_KEY = ["sw", "vista-saida", "resumo"] as const;
export const VISTA_SAIDA_ITENS_KEY = ["sw", "vista-saida", "itens"] as const;
const UM_MINUTO = 60_000;

function emAndamento(r: VistaSaidaResumo | undefined): boolean {
  return !!r && r.aguardando_preparo + r.contagem.na_fila + r.contagem.tentando_de_novo > 0;
}

export function useVistaSaida(enabled = true) {
  const query = useQuery({
    queryKey: VISTA_SAIDA_RESUMO_KEY,
    queryFn: async () => (await api.get<{ data: VistaSaidaResumo }>(URL)).data,
    enabled,
    // poll-budget: 60s only while something is queued or being prepared; 1 call/tick; worst 1440/day per open owner tab; idle=stops (no queued work); hidden=paused
    refetchInterval: (q) => (emAndamento(q.state.data) ? UM_MINUTO : false),
  });
  return { ...query, showSkeleton: query.isPending && !query.data, isRefreshing: query.isFetching && !!query.data };
}

export function useVistaSaidaItens(situacao: VistaSaidaSituacao | null, enabled = true) {
  const query = useQuery({
    queryKey: [...VISTA_SAIDA_ITENS_KEY, situacao],
    queryFn: async () =>
      (await api.get<{ data: { itens: VistaSaidaItem[] } }>(`${URL}/itens?limit=50${situacao ? `&situacao=${situacao}` : ""}`)).data.itens,
    enabled,
    // poll-budget: 60s only while a listed item is queued; 1 call/tick; worst 1440/day per open owner tab; idle=stops (nothing queued in the list); hidden=paused
    refetchInterval: (q) =>
      q.state.data?.some((i) => i.situacao === "na_fila" || i.situacao === "tentando_de_novo") ? UM_MINUTO : false,
  });
  return { ...query, showSkeleton: query.isPending && !query.data };
}

export function useMudarModoVistaSaida() {
  return useCacheWriteMutation<VistaSaidaResumo, VistaSaidaModo>({
    mutationFn: async (modo) => (await api.put<{ data: VistaSaidaResumo }>(`${URL}/modo`, { modo })).data,
    targets: [{ queryKey: VISTA_SAIDA_RESUMO_KEY, commit: (_old: VistaSaidaResumo | undefined, salvo) => salvo }],
    invalidate: [[...VISTA_SAIDA_ITENS_KEY]],
  });
}

/** One batch of the read-only comparison. The summary and the items carry the result, so both are re-read. */
export function useCompararVistaSaida() {
  return useCacheWriteMutation<{ comparados: number; restantes: number; erros: Record<string, number> }, void>({
    mutationFn: async () =>
      (await api.post<{ data: { comparados: number; restantes: number; erros: Record<string, number> } }>(`${URL}/comparacao`, { dias: 7, limite: 20 })).data,
    targets: [],
    invalidate: [[...VISTA_SAIDA_RESUMO_KEY], [...VISTA_SAIDA_ITENS_KEY]],
  });
}

/** The item as the server left it, in every cached list: replaced where it still belongs, gone from a list it no longer fits. */
export function aplicarItem(lista: VistaSaidaItem[] | undefined, item: VistaSaidaItem, filtro: unknown): VistaSaidaItem[] | undefined {
  if (!Array.isArray(lista)) return lista;
  if (filtro && filtro !== item.situacao) return lista.filter((i) => i.id !== item.id);
  return lista.map((i) => (i.id === item.id ? item : i));
}

export function useAgirNoItemVistaSaida() {
  return useCacheWriteMutation<VistaSaidaItem, VistaSaidaAcao>({
    mutationFn: async (v) =>
      v.acao === "tentar"
        ? (await api.post<{ data: VistaSaidaItem }>(`${URL}/itens/${v.id}/tentar-de-novo`)).data
        : (await api.post<{ data: VistaSaidaItem }>(`${URL}/itens/${v.id}/decidir`, { escolha: v.escolha })).data,
    targets: [
      {
        queryKey: VISTA_SAIDA_ITENS_KEY,
        match: "prefix",
        commit: (old: VistaSaidaItem[] | undefined, item, _v, _ctx, key) => aplicarItem(old, item, key?.[key.length - 1]),
      },
    ],
    invalidate: [[...VISTA_SAIDA_RESUMO_KEY]],
  });
}
