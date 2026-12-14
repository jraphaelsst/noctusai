/**
 * Monthly document-reading budget -- GET/PUT /api/card-hub/extracao/orcamento (platform owner only).
 *
 * Both answers are the whole state of the budget, so a save writes the answer straight into the cache (the screen never
 * waits on a refetch to agree with the server).
 *
 * 🔴 `loading` = `isPending && !data` (the skeleton signal), never `isLoading`; `isRefreshing` is indicator-only.
 * → KB § PATTERNS/frontend/lying-loading-state.md
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

export interface OrcamentoExtracao {
  /** The org's limit in BRL (the platform default until the owner changes it). */
  orcamento_mensal_brl: number;
  /** True while no own limit was set. */
  padrao: boolean;
  gasto_mes_brl: number;
  /** Percent of the limit used, `null` when it cannot be computed. */
  uso_percentual: number | null;
  /** Highest threshold reached (80/90/95/100), `null` below the first. */
  limiar_atual: number | null;
  /** False only while the month's spend cannot be read. Passing the limit never stops the reading. */
  leitura_paga_permitida: boolean;
  limiares: number[];
}

export const ORCAMENTO_EXTRACAO_KEY = ["settings", "orcamento-extracao"] as const;
const URL = "/api/card-hub/extracao/orcamento";

export function useOrcamentoExtracao(enabled = true) {
  const query = useQuery({
    queryKey: ORCAMENTO_EXTRACAO_KEY,
    queryFn: () => api.get<OrcamentoExtracao>(URL),
    enabled,
  });
  return {
    ...query,
    loading: query.isPending && !query.data,
    isRefreshing: query.isFetching && !!query.data,
  };
}

export function useSalvarOrcamentoExtracao() {
  return useCacheWriteMutation<OrcamentoExtracao, number>({
    mutationFn: (valor) => api.put<OrcamentoExtracao>(URL, { orcamento_mensal_brl: valor }),
    targets: [{ queryKey: ORCAMENTO_EXTRACAO_KEY, commit: (_old: OrcamentoExtracao | undefined, saved) => saved }],
  });
}
