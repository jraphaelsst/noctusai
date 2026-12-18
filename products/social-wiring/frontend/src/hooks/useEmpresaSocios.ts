/**
 * The EMPRESA box's people and sales (owner decisions 2026-12-16), and the person's side of it:
 * - `GET /api/empresas/{id}` (cadastro), `GET /{id}/socios` (people in force + the event history), `GET /{id}/negociacoes`;
 * - `DELETE /{id}/socios/{cliente_id}` ends a link (one `empresa_eventos` row server-side);
 * - `GET /api/empresas/pessoa/{cliente_id}/vinculos`: the person's companies and the spouse recorded IN EACH SALE.
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { pessoaKey } from "@/hooks/usePessoa";
import type { EmpresaCard } from "@/types/empresas";

export type PapelNaEmpresa = "socio" | "administrador" | "representante_legal";
export interface SocioDaEmpresa {
  cliente_id: string; nome: string | null; papeis: PapelNaEmpresa[]; participacao_pct: number | null; desde: string | null; ate: string | null; origem: string | null;
}
export interface EventoDaEmpresa { evento: "socio_vinculado" | "socio_alterado" | "socio_desvinculado"; cliente_id: string | null; nome?: string | null; por: string | null; quando: string }
export interface SociosDaEmpresa { items: SocioDaEmpresa[]; eventos: EventoDaEmpresa[] }
export interface NegociacaoDaEmpresa { processo_id: string; papel: string; lado: string | null; imovel_codigo: string | null; terminal: boolean | null; desde: string | null }
export interface VinculosDaPessoa {
  empresas: { empresa_id: string; razao_social: string | null; papeis: PapelNaEmpresa[]; participacao_pct: number | null; desde: string | null; ate: string | null }[];
  conjuges_por_venda: { processo_id: string; conjuge_id: string; conjuge_nome: string | null; lado: string | null; regime_de_bens: string | null;
    data_casamento: string | null; desde: string | null; imovel_codigo: string | null }[];
}

export const empresaKey = (id: string) => ["sw", "empresas", id] as const;
const base = (id: string) => `/api/empresas/${encodeURIComponent(id)}`;

export const useEmpresa = (id: string | undefined) =>
  useQuery({ queryKey: [...empresaKey(id ?? "__none__"), "cadastro"], queryFn: () => api.get<EmpresaCard>(base(id as string)), enabled: !!id });
export const useSociosDaEmpresa = (id: string | undefined) =>
  useQuery({ queryKey: [...empresaKey(id ?? "__none__"), "socios"], queryFn: () => api.get<SociosDaEmpresa>(`${base(id as string)}/socios`), enabled: !!id });
export const useNegociacoesDaEmpresa = (id: string | undefined) =>
  useQuery({ queryKey: [...empresaKey(id ?? "__none__"), "negociacoes"], queryFn: () => api.get<{ items: NegociacaoDaEmpresa[] }>(`${base(id as string)}/negociacoes`), enabled: !!id });
export const useVinculosDaPessoa = (clienteId: string | undefined) =>
  useQuery({ queryKey: [...pessoaKey(clienteId ?? "__none__"), "vinculos"],
    queryFn: () => api.get<VinculosDaPessoa>(`/api/empresas/pessoa/${encodeURIComponent(clienteId as string)}/vinculos`), enabled: !!clienteId });

/** Ends a person's link to the company: the row leaves the list in the same write; the history refreshes from the server. */
export function useDesvincularSocio(empresaId: string) {
  return useCacheWriteMutation<{ id: string | null; evento: string | null }, string>({
    mutationFn: (clienteId) => api.delete(`${base(empresaId)}/socios/${encodeURIComponent(clienteId)}`),
    targets: (clienteId) => [{
      queryKey: [...empresaKey(empresaId), "socios"],
      optimistic: (old: SociosDaEmpresa | undefined) => listOps.within(old, "items", (l) => listOps.remove(l, clienteId, "cliente_id")),
    }],
  });
}
