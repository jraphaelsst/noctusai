import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { createRefreshOwnershipGuard } from "@noctusai/lib/session-guard";

export const CHAVE_SESSAO = "entre-sessoes.auth";

/**
 * The patients' auth client. Its own `createClient` (not the seed's `createProductSupabase`) because this door needs
 * PKCE, and because the code in the address is exchanged by hand (`sessao.tsx`): a failed exchange must be explained.
 * It is used for sign-in only. Data always goes through `/api/portal`.
 */
export function criarSupabase(url: string, chave: string): SupabaseClient {
  const guarda = createRefreshOwnershipGuard((entrada, init) => fetch(entrada, init), window.localStorage);
  return createClient(url, chave, {
    auth: {
      flowType: "pkce",
      storageKey: CHAVE_SESSAO,
      storage: guarda.storage,
      detectSessionInUrl: false,
      persistSession: true,
      autoRefreshToken: true,
    },
    global: { fetch: guarda.fetch as typeof fetch },
  });
}

/** Removes the session from this device even when the auth server cannot be reached. */
export function apagarSessaoLocal(): void {
  const chaves = Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i));
  for (const chave of chaves) if (chave?.startsWith(CHAVE_SESSAO)) localStorage.removeItem(chave);
}

/** A password or Google opened this session. Anything else in the token's `amr` is an e-mail link. */
const COM_PROVA = ["password", "oauth"];

/** Was this session opened by a link from an e-mail (confirmation, recovery)? Only picks the screen: the server decides. */
export function abertaPorLink(token: string): boolean {
  try {
    const corpo = (token.split(".")[1] ?? "").replace(/-/g, "+").replace(/_/g, "/");
    const { amr } = JSON.parse(atob(corpo)) as { amr?: Array<{ method?: string }> };
    return Array.isArray(amr) && amr.length > 0 && !amr.some((a) => COM_PROVA.includes(a.method ?? ""));
  } catch {
    return false; // unreadable: the server answers ENTRE_COM_SENHA and she lands on the same step
  }
}

/** Is Google really on at the auth server? Unknown counts as off: a dead button would strand her on an error page. */
export async function googleLigado(url: string, chave: string): Promise<boolean> {
  const resposta = await fetch(`${url}/auth/v1/settings`, { headers: { apikey: chave } });
  if (!resposta.ok) return false;
  const corpo = (await resposta.json()) as { external?: { google?: boolean } };
  return corpo.external?.google === true;
}
