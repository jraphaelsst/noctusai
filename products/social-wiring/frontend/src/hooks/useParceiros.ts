/**
 * Parceiros — partner corretores as their own SW object (backend `app/modules/parceiros`, migration 432).
 * Registered once (page Parceiros, or inline from the chaveiro) and referenced by id everywhere.
 *
 *   GET   /api/parceiros?arquivados=          → {parceiros}  (CPF / RG masked)
 *   POST  /api/parceiros ParceiroNovo         → CorretorParceiro  (409 PESSOA_JA_CADASTRADA: CPF already someone's)
 *   PATCH /api/parceiros/{id} ParceiroPatch   → CorretorParceiro  (a blank CPF / RG keeps the stored one)
 *   POST  /api/parceiros/{id}/arquivar | /reativar (admin) → CorretorParceiro
 *
 * The agency is typed by name: the server reuses the partner agency with the same folded name
 * ("Casa & Cia" = "CASA E CIA") or registers a new one. Loading = two signals off `data` (never `isLoading`).
 */
import { useQuery } from "@tanstack/react-query";

import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { api } from "@/lib/api";

export interface CorretorParceiro {
  id: string;
  nome: string;
  cpf_mascarado: string | null;
  rg_mascarado: string | null;
  email: string | null;
  telefone: string | null;
  creci: string | null;
  imobiliaria: { id: string; nome: string | null } | null;
  imobiliaria_cnpj: string | null;
  arquivado_em: string | null;
  created_at?: string | null;
}

/** The owner's minimum to register a partner corretor. */
export interface ParceiroNovo {
  nome: string;
  cpf: string;
  rg: string;
  email: string;
  telefone: string;
  imobiliaria: string;
  imobiliaria_cnpj?: string;
  creci?: string;
}

export type ParceiroPatch = Partial<ParceiroNovo>;

/** The person a typed CPF already belongs to (409 `PESSOA_JA_CADASTRADA`). */
export interface PessoaExistente {
  tipo: "corretor_parceiro" | "cliente";
  id: string;
  nome: string;
  cpf_mascarado: string | null;
  arquivado?: boolean;
}

/** The existing person of a `PESSOA_JA_CADASTRADA` refusal, or null for any other error. */
export function pessoaJaCadastrada(err: unknown): PessoaExistente | null {
  const erro = (err as { body?: { error?: { code?: unknown; details?: { pessoa?: unknown } } } } | null)?.body?.error;
  if (erro?.code !== "PESSOA_JA_CADASTRADA") return null;
  const p = erro.details?.pessoa as PessoaExistente | undefined;
  return p && typeof p.id === "string" ? p : null;
}

/** An empty partner form (every required field present, so a missing one is visible, never undefined). */
export const PARCEIRO_VAZIO: ParceiroNovo = {
  nome: "", cpf: "", rg: "", email: "", telefone: "", imobiliaria: "", imobiliaria_cnpj: "", creci: "",
};

/** True when every required field of the minimum is filled (the server still validates CPF / e-mail / CNPJ). */
export function parceiroCompleto(p: ParceiroNovo): boolean {
  return p.nome.trim().length >= 2 && p.cpf.replace(/\D/g, "").length === 11 && p.rg.trim().length >= 3
    && p.email.includes("@") && p.telefone.replace(/\D/g, "").length >= 8 && p.imobiliaria.trim().length > 0;
}

/** The body to send: optional fields only when typed. */
export function corpoParceiro(p: ParceiroNovo): ParceiroNovo {
  const corpo: ParceiroNovo = {
    nome: p.nome.trim(), cpf: p.cpf.trim(), rg: p.rg.trim(), email: p.email.trim(), telefone: p.telefone.trim(),
    imobiliaria: p.imobiliaria.trim(),
  };
  if (p.imobiliaria_cnpj?.trim()) corpo.imobiliaria_cnpj = p.imobiliaria_cnpj.trim();
  if (p.creci?.trim()) corpo.creci = p.creci.trim();
  return corpo;
}

export const PARCEIROS_KEY = ["sw", "parceiros"] as const;
const BASE = "/api/parceiros";
const listaKey = (arquivados: boolean) => [...PARCEIROS_KEY, "lista", { arquivados }] as const;

export function useParceiros(opcoes: { arquivados?: boolean; enabled?: boolean } = {}) {
  const arquivados = !!opcoes.arquivados;
  const q = useQuery({
    enabled: opcoes.enabled ?? true,
    queryKey: listaKey(arquivados),
    queryFn: async () =>
      (await api.get<{ parceiros: CorretorParceiro[] }>(`${BASE}${arquivados ? "?arquivados=true" : ""}`)).parceiros,
  });
  return { ...q, showSkeleton: q.isPending && !q.data, isRefreshing: q.isFetching && !!q.data };
}

/** A partner-changing write: its answer replaces / adds the row in every cached list. */
function alvos() {
  return [{
    queryKey: [...PARCEIROS_KEY, "lista"],
    match: "prefix" as const,
    commit: (old: CorretorParceiro[] | undefined, r: CorretorParceiro, _v: unknown, _c: unknown, key?: readonly unknown[]) => {
      if (!old) return old;
      const comArquivados = !!(key?.[3] as { arquivados?: boolean } | undefined)?.arquivados;
      const fica = comArquivados || !r.arquivado_em;
      if (!fica) return old.filter((p) => p.id !== r.id);
      return (listOps.replace(old, r.id, r) ?? old).slice().sort((a, b) => a.nome.localeCompare(b.nome));
    },
  }];
}

export function useCriarParceiro() {
  return useCacheWriteMutation<CorretorParceiro, ParceiroNovo>({
    mutationFn: (body) => api.post<CorretorParceiro>(BASE, corpoParceiro(body)),
    targets: alvos(),
  });
}

export function useEditarParceiro() {
  return useCacheWriteMutation<CorretorParceiro, { id: string; patch: ParceiroPatch }>({
    mutationFn: ({ id, patch }) => api.patch<CorretorParceiro>(`${BASE}/${encodeURIComponent(id)}`, patch),
    targets: alvos(),
  });
}

export function useArquivarParceiro() {
  return useCacheWriteMutation<CorretorParceiro, { id: string; acao: "arquivar" | "reativar" }>({
    mutationFn: ({ id, acao }) => api.post<CorretorParceiro>(`${BASE}/${encodeURIComponent(id)}/${acao}`, {}),
    targets: alvos(),
  });
}
