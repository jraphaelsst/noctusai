import { useMutation, useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { useApi, useDependencias } from "../infra/dependencias";
import { convite } from "../infra/enderecoInicial";
import { googleLigado } from "../infra/supabase";
import { meChaves } from "./useMe";
import type { Me, Termo } from "./tipos";

/** The token is never part of a key: keys end up in tools and logs. */
export const acessoChaves = {
  convite: ["portal", "convite"] as const,
  google: ["portal", "google"] as const,
  termo: ["portal", "termo"] as const,
};

export function useConferirConvite(ativo: boolean) {
  const api = useApi();
  return useQuery({
    queryKey: acessoChaves.convite,
    queryFn: () => api.post<{ status: "valido" }>("/invites/inspect", { token: convite.ler() }),
    enabled: ativo,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });
}

export function useUsarConvite() {
  const api = useApi();
  return useCacheWriteMutation<Me, void>({
    mutationFn: () => api.post<Me>("/invites/claim", { token: convite.ler() }),
    targets: [{ queryKey: meChaves.all, commit: (_antes, me) => me }],
  });
}

/** Shown only when the build flag is on AND the auth server says Google is on. */
export function useGoogleDisponivel(): boolean {
  const { config } = useDependencias();
  const { data } = useQuery({
    queryKey: acessoChaves.google,
    queryFn: () => googleLigado(config.supabaseUrl, config.supabaseChave),
    enabled: config.google,
    staleTime: Infinity,
    retry: false,
  });
  return config.google && data === true;
}

export function useEntrarComGoogle(caminhoDeVolta: "/convite" | "/entrar") {
  const { supabase, navegador } = useDependencias();
  return useMutation({
    mutationFn: async () => {
      // Full-page trip, never a popup: a home-screen icon on the iPhone has no second window to come back from.
      const { data, error } = await supabase.auth.signInWithOAuth({
        provider: "google",
        options: { redirectTo: window.location.origin + caminhoDeVolta, skipBrowserRedirect: true },
      });
      if (error) throw error;
      navegador.ir(data.url);
    },
  });
}

export function useTermo() {
  const api = useApi();
  return useQuery({ queryKey: acessoChaves.termo, queryFn: () => api.get<Termo>("/consent") });
}

export function useAceitarTermo() {
  const api = useApi();
  return useCacheWriteMutation<Me, string>({
    mutationFn: (versao) => api.post<Me>("/consent", { version: versao }),
    targets: [
      { queryKey: meChaves.all, commit: (_antes, me) => me },
      {
        queryKey: acessoChaves.termo,
        commit: (antes: Termo | undefined) => antes && { ...antes, accepted_at: new Date().toISOString() },
      },
    ],
  });
}
