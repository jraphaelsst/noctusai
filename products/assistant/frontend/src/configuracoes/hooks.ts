/**
 * Data hooks of the owner's "Configurações" tabs. Reads carry the two loading signals (`showSkeleton` / `isRefreshing`, never `isLoading`);
 * each save puts the SERVER's answer into the cache entry the rest of the product reads (the Leads configuration feeds the closing
 * reasons of every lead; the Processos configuration names who has each case), and a refusal is KEPT in `falha` so the screen draws it
 * next to the button (409 = somebody saved first: the fresh version is read again at once).
 */
import { useRef, useState, type Dispatch, type SetStateAction } from "react";
import { useQuery, useQueryClient, type UseQueryOptions } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { leadKeys } from "@/leads/hooks";
import type { ConfiguracaoLead } from "@/leads/types";
import { falhaDoUsuario, type Falha } from "@/processos/errors";
import { processoKeys, useKeyFor, withSignals, type WithSignals } from "@/processos/hooks";
import { getConfiguracoesApi, type ConfiguracaoProcessos, type ConfiguracaoProcessosIn, type ConteudoLeads, type MembroLead, type PapelLead } from "./api";

/** What a 409 says on these screens (the server's own text speaks of a lead or a case, not of the settings). */
export const MENSAGEM_DESATUALIZADO = "Outra pessoa salvou estas configurações enquanto você editava. Suas mudanças continuam na tela: confira e toque em Salvar de novo.";

export const configKeys = {
  equipeLeads: () => [...leadKeys.all, "equipe"] as const,
  processos: () => [...processoKeys.all, "configuracao"] as const,
};

const QUIET = { meta: { suppressErrorToast: true }, refetchOnWindowFocus: false } as const;
function useRead<T>(queryKey: readonly unknown[], queryFn: () => Promise<T>, enabled: boolean): WithSignals<T> {
  const options: UseQueryOptions<T, Error> = { queryKey, queryFn, enabled, staleTime: 60_000, ...QUIET };
  return withSignals<T>(useQuery<T, Error>(options));
}

export const useEquipeLeads = (enabled = true) => useRead<MembroLead[]>(configKeys.equipeLeads(), () => getConfiguracoesApi().equipeLeads(), enabled);
export const useConfiguracaoProcessos = (enabled = true) =>
  useRead<ConfiguracaoProcessos>(configKeys.processos(), () => getConfiguracoesApi().configuracaoProcessos(), enabled);

/** The common shape of a save: a stable key per (action + body), the failure kept for the screen, and a re-read of `releitura` on a 409. */
function useSalvar<TVars>(releitura: readonly unknown[], mutate: (vars: TVars, key: string, opts: { onSuccess: () => void; onError: (e: unknown) => void }) => void) {
  const qc = useQueryClient();
  const keyFor = useKeyFor();
  const [falha, setFalha] = useState<Falha | null>(null);
  return {
    falha,
    limpar: () => setFalha(null),
    salvar(nome: string, vars: TVars, onSuccess?: () => void) {
      setFalha(null);
      mutate(vars, keyFor({ nome, vars }), {
        onSuccess: () => onSuccess?.(),
        onError: (e) => {
          const f = falhaDoUsuario(e);
          setFalha(f);
          if (f?.desatualizado) void qc.invalidateQueries({ queryKey: releitura });
        },
      });
    },
  };
}

/** "Coordenação" / "Gerência" of one person: the answer (that person's row) replaces the row in the team list. */
export function useSalvarPapeis() {
  const m = useCacheWriteMutation<MembroLead, { userId: string; papeis: PapelLead[]; key: string }>({
    mutationFn: ({ userId, papeis, key }) => getConfiguracoesApi().definirPapeis(userId, papeis, key),
    targets: [{
      queryKey: configKeys.equipeLeads(),
      commit: (old: MembroLead[] | undefined, r: MembroLead) => old?.map((x) => (x.user_id === r.user_id ? r : x)),
    }],
    // whether the module has a coordination and a management (`validos`) and the viewer's own roles can change with it
    invalidate: [leadKeys.config(), leadKeys.eu()],
  });
  const s = useSalvar<{ userId: string; papeis: PapelLead[] }>(configKeys.equipeLeads(), (v, key, o) => m.mutate({ ...v, key }, o));
  return { ...s, isPending: m.isPending, pendente: m.isPending ? m.variables?.userId : undefined };
}

/** The Leads configuration: the answer IS the configuration every lead screen reads (`leadKeys.config()`). */
export function useSalvarConfiguracaoLeads() {
  const m = useCacheWriteMutation<ConfiguracaoLead, { versao_base: number; conteudo: ConteudoLeads; key: string }>({
    mutationFn: ({ key, ...body }) => getConfiguracoesApi().salvarConfiguracaoLeads(body, key),
    targets: [{ queryKey: leadKeys.config(), commit: (_old: ConfiguracaoLead | undefined, r: ConfiguracaoLead) => r }],
    invalidate: [leadKeys.eu()],
  });
  const s = useSalvar<{ versao_base: number; conteudo: ConteudoLeads }>(leadKeys.config(), (v, key, o) => m.mutate({ ...v, key }, o));
  return { ...s, isPending: m.isPending };
}

/** The Processos configuration: the answer replaces it; the cases (who has each one) are read again in the background. */
export function useSalvarConfiguracaoProcessos() {
  const m = useCacheWriteMutation<ConfiguracaoProcessos, ConfiguracaoProcessosIn & { key: string }>({
    mutationFn: ({ key, ...body }) => getConfiguracoesApi().salvarConfiguracaoProcessos(body, key),
    targets: [{ queryKey: configKeys.processos(), commit: (_old: ConfiguracaoProcessos | undefined, r: ConfiguracaoProcessos) => r }],
    invalidate: [processoKeys.lists(), processoKeys.details(), processoKeys.eu()],
  });
  const s = useSalvar<ConfiguracaoProcessosIn>(configKeys.processos(), (v, key, o) => m.mutate({ ...v, key }, o));
  return { ...s, isPending: m.isPending };
}

/**
 * A draft seeded from the saved value. When a NEWER saved value arrives (our own save, or the re-read after a 409) the draft follows it
 * only if the person had not changed anything; typed changes stay on screen (the next "Salvar" carries the fresh version).
 */
export function useRascunho<T>(salvo: T): [T, Dispatch<SetStateAction<T>>] {
  const [rascunho, setRascunho] = useState<T>(salvo);
  const base = useRef(salvo);
  if (base.current !== salvo) {
    const intacto = JSON.stringify(rascunho) === JSON.stringify(base.current);
    base.current = salvo;
    if (intacto) {
      setRascunho(salvo);
      return [salvo, setRascunho];
    }
  }
  return [rascunho, setRascunho];
}
