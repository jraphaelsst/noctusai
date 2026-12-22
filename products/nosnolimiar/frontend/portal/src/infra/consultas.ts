import { QueryCache, QueryClient } from "@tanstack/react-query";
import { autoRetryDelayMs, shouldAutoRetry } from "@noctusai/lib/retry";
import { codigoDe } from "./api";

/** The account changed on the clinic's side: `/me` decides which screen she sees now. */
const MUDA_DE_PORTA = new Set(["SEM_VINCULO", "CONTA_SUSPENSA", "TERMO_PENDENTE", "AGUARDANDO_CONFIRMACAO"]);
export const CHAVE_ME = ["portal", "me"] as const;

/**
 * Own client instead of the seed's `createQueryClient`: that one announces failures through `sonner`, which writes a
 * `<style>` tag at load, and this site's CSP allows none. Every screen here shows its own failure in place.
 */
export function criarConsultas(opcoes: { retentativaMs?: number } = {}): QueryClient {
  const consultas: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (erro, consulta) => {
        const codigo = codigoDe(erro);
        if (codigo && MUDA_DE_PORTA.has(codigo) && consulta.queryKey[1] !== CHAVE_ME[1]) {
          void consultas.invalidateQueries({ queryKey: CHAVE_ME });
        }
      },
    }),
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        gcTime: 10 * 60_000,
        refetchOnWindowFocus: true,
        retry: (vezes, erro) => shouldAutoRetry(vezes, erro),
        retryDelay: (vezes, erro) => opcoes.retentativaMs ?? autoRetryDelayMs(vezes, erro),
      },
      mutations: { retry: false },
    },
  });
  return consultas;
}
