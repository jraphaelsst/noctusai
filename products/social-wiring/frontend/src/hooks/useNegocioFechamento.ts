/**
 * Deal closing, sinal payment confirmation/estorno and distrato — TanStack
 * hooks for `/api/clientes/{id}/negocio` (migration negocio_fechamento).
 *
 * Every write answers with the deal's whole derived state: it IS the cache
 * entry (seeded, never re-read), so the screen shows exactly what the server
 * just derived in the write's own transaction.
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import type { DistratoBody, NegocioEstado, SinalConfirmacaoBody } from "@/types/negocioFechamento";

export const NEGOCIO_KEY = (clienteId: string) => ["sw", "clientes", clienteId, "negocio"] as const;

const base = (clienteId: string) => `/api/clientes/${encodeURIComponent(clienteId)}/negocio`;

const seedTarget = (clienteId: string) => ({
  queryKey: NEGOCIO_KEY(clienteId),
  commit: (_old: NegocioEstado | undefined, saved: NegocioEstado) => saved,
});

export function useNegocioEstado(clienteId: string | null) {
  return useQuery({
    queryKey: NEGOCIO_KEY(clienteId ?? "__none__"),
    queryFn: () => api.get<NegocioEstado>(base(clienteId as string)),
    enabled: !!clienteId,
  });
}

export function useConfirmarSinal(clienteId: string) {
  return useCacheWriteMutation<NegocioEstado, SinalConfirmacaoBody>({
    mutationFn: (body) => api.post<NegocioEstado>(`${base(clienteId)}/sinal-confirmacoes`, body),
    targets: [seedTarget(clienteId)],
  });
}

export function useEstornarSinal(clienteId: string) {
  return useCacheWriteMutation<NegocioEstado, { eventoId: string; motivo: string }>({
    mutationFn: ({ eventoId, motivo }) =>
      api.post<NegocioEstado>(
        `${base(clienteId)}/sinal-confirmacoes/${encodeURIComponent(eventoId)}/estorno`,
        { motivo },
      ),
    targets: [seedTarget(clienteId)],
  });
}

export function useDistratar(clienteId: string) {
  return useCacheWriteMutation<NegocioEstado, DistratoBody>({
    mutationFn: (body) => api.post<NegocioEstado>(`${base(clienteId)}/distrato`, body),
    targets: [seedTarget(clienteId)],
  });
}
