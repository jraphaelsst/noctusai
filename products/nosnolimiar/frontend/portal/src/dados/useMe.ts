import { useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { useApi } from "../infra/dependencias";
import { codigoDe } from "../infra/api";
import { CHAVE_ME } from "../infra/consultas";
import type { Me, MeAtiva, MeInput } from "./tipos";

export const meChaves = { all: CHAVE_ME } as const;

export function useMe(opcoes: { ativo?: boolean; vigiar?: boolean } = {}) {
  const api = useApi();
  return useQuery<Me>({
    queryKey: meChaves.all,
    // "Which door is she at" is an answer, not a failure: as an error it would vanish on every new attempt and the
    // screen that asks again would remount and ask forever.
    queryFn: () =>
      api.get<Me>("/me").catch((erro: unknown): Me => {
        const codigo = codigoDe(erro);
        if (codigo === "SEM_VINCULO") return { status: "sem_vinculo" };
        if (codigo === "CONTA_SUSPENSA") return { status: "suspensa" };
        if (codigo === "AGUARDANDO_CONFIRMACAO") return { status: "aguardando_confirmacao" };
        throw erro;
      }),
    enabled: opcoes.ativo ?? true,
    // The waiting screen asks again every time she comes back to it.
    refetchOnWindowFocus: opcoes.vigiar ? "always" : true,
  });
}

export const ehAtiva = (me: Me | undefined): me is MeAtiva => me !== undefined && "name" in me;

/** For screens behind the door, where `/me` is already the full one. */
export function useMeAtiva(): MeAtiva | null {
  const { data } = useMe();
  return ehAtiva(data) ? data : null;
}

export function useSalvarMe() {
  const api = useApi();
  return useCacheWriteMutation<Me, MeInput>({
    mutationFn: (campos) => api.patch<Me>("/me", campos),
    targets: [{ queryKey: meChaves.all, commit: (_antes, me) => me }],
  });
}

/** Idempotent on the server while the request is open; it answers 204, so the instant is ours until `/me` is read again. */
export function usePedirEncerramento() {
  const api = useApi();
  return useCacheWriteMutation<void, void>({
    mutationFn: () => api.post<void>("/me/closure-request", {}),
    targets: [
      {
        queryKey: meChaves.all,
        commit: (antes: Me | undefined) => (ehAtiva(antes) ? { ...antes, closure_requested_at: antes.closure_requested_at ?? new Date().toISOString() } : antes),
      },
    ],
  });
}

/** `null` removes the photo. */
export function useSalvarFoto() {
  const api = useApi();
  return useCacheWriteMutation<Me, File | null>({
    mutationFn: (arquivo) => (arquivo ? api.enviarArquivo<Me>("/me/photo", arquivo) : api.apagar<Me>("/me/photo")),
    targets: [{ queryKey: meChaves.all, commit: (_antes, me) => me }],
  });
}
