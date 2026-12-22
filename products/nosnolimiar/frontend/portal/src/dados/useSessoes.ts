import { useQuery } from "@tanstack/react-query";
import { useApi } from "../infra/dependencias";
import type { Financeiro, Sessoes } from "./tipos";

export const sessoesChaves = { all: ["portal", "sessoes"] as const };
export const financeiroChaves = { all: ["portal", "financeiro"] as const };

export function useSessoes() {
  const api = useApi();
  return useQuery({ queryKey: sessoesChaves.all, queryFn: () => api.get<Sessoes>("/sessions") });
}

export function useFinanceiro() {
  const api = useApi();
  return useQuery({ queryKey: financeiroChaves.all, queryFn: () => api.get<Financeiro>("/finance") });
}
