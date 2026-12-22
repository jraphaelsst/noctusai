import { useQuery, type QueryKey } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { useApi } from "../infra/dependencias";
import { sessoesChaves } from "./useSessoes";
import type { Horario, Pedido, PreferenciaHorario, Sessoes } from "./tipos";

export const remarcacaoChaves = {
  all: ["portal", "remarcacao"] as const,
  pedidos: () => [...remarcacaoChaves.all, "pedidos"] as const,
  horarios: (sessaoId: string) => [...remarcacaoChaves.all, "horarios", sessaoId] as const,
};

export const estaAberto = (p: Pedido) => p.status === "aguardando_clinica" || p.status === "aguardando_paciente";

export function usePedidos() {
  const api = useApi();
  return useQuery({ queryKey: remarcacaoChaves.pedidos(), queryFn: () => api.get<Pedido[]>("/reschedule") });
}

export function useHorarios(sessaoId: string, ativo: boolean) {
  const api = useApi();
  return useQuery({
    queryKey: remarcacaoChaves.horarios(sessaoId),
    queryFn: () => api.get<Horario[]>("/reschedule/slots", { session_id: sessaoId }),
    enabled: ativo,
    staleTime: 0, // hours are taken by other people: never offer an old list
  });
}

const naLista = {
  queryKey: remarcacaoChaves.pedidos() as QueryKey,
  commit: (lista: Pedido[] | undefined, p: Pedido) => listOps.replace(lista, p.id, p, "prepend"),
};
const naProximaSessao = {
  queryKey: sessoesChaves.all as QueryKey,
  commit: (antes: Sessoes | undefined, p: Pedido) =>
    antes?.next?.id === p.session_id
      ? { ...antes, next: { ...antes.next, open_request_id: estaAberto(p) ? p.id : null } }
      : antes,
};

export function usePedirRemarcacao() {
  const api = useApi();
  return useCacheWriteMutation<Pedido, { sessaoId: string; preferencia: PreferenciaHorario }>({
    mutationFn: ({ sessaoId, preferencia }) => api.post<Pedido>("/reschedule", { session_id: sessaoId, ...preferencia }),
    targets: [naLista, naProximaSessao],
  });
}

export type RespostaPedido = { id: string } & ({ acao: "accept" | "cancel" } | { acao: "reply"; preferencia: PreferenciaHorario });

export function useResponderPedido() {
  const api = useApi();
  return useCacheWriteMutation<Pedido, RespostaPedido>({
    mutationFn: (r) =>
      api.post<Pedido>(`/reschedule/${encodeURIComponent(r.id)}/${r.acao}`, r.acao === "reply" ? r.preferencia : {}),
    targets: [naLista, naProximaSessao],
  });
}
