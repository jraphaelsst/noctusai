import { ApiError, createApiClient, type ApiClient } from "@noctusai/lib/api";
import { createSupabaseTokenRefresher } from "@noctusai/lib/auth";
import type { SupabaseClient } from "@supabase/supabase-js";
import { erros } from "../textos/pendentes";

const BASE = "/api/portal";

/** `/api/portal` with the `{ data }` envelope already opened. */
export interface PortalApi {
  get<T>(caminho: string, params?: Record<string, string>): Promise<T>;
  post<T>(caminho: string, corpo?: unknown): Promise<T>;
  patch<T>(caminho: string, corpo: unknown): Promise<T>;
  enviarArquivo<T>(caminho: string, arquivo: File): Promise<T>;
  apagar<T>(caminho: string): Promise<T>;
}

export function criarApi(supabase: SupabaseClient, aoPerderSessao: () => void, esperaRetentativaMs?: number): PortalApi {
  const cliente: ApiClient = createApiClient({
    getBaseUrl: () => window.location.origin,
    getAuthToken: async () => (await supabase.auth.getSession()).data.session?.access_token ?? null,
    onTokenExpired: createSupabaseTokenRefresher(supabase),
    onUnauthenticated: aoPerderSessao,
    // The patients' door has no license screen: the refusal reaches the screen that asked.
    onOrgSemLicenca: () => undefined,
    transientRetryDelayMs: esperaRetentativaMs,
  });
  const abrir = async <T,>(resposta: Promise<{ data: T } | undefined>): Promise<T> => (await resposta)?.data as T;
  return {
    get: (caminho, params) => abrir(cliente.get(BASE + caminho, params)),
    post: (caminho, corpo) => abrir(cliente.post(BASE + caminho, corpo ?? {})),
    patch: (caminho, corpo) => abrir(cliente.patch(BASE + caminho, corpo)),
    apagar: (caminho) => abrir(cliente.delete(BASE + caminho)),
    async enviarArquivo(caminho, arquivo) {
      // The contract's photo route is PUT + multipart and the seed's `upload()` is POST only; `putRaw` keeps the seed's
      // token refresh and error handling. The file goes under a fixed name: hers may say something about her.
      const limite = `----es${crypto.randomUUID()}`;
      const inicio = `--${limite}\r\nContent-Disposition: form-data; name="file"; filename="foto"\r\nContent-Type: ${arquivo.type}\r\n\r\n`;
      const corpo = new Blob([inicio, arquivo, `\r\n--${limite}--\r\n`]);
      return abrir(cliente.putRaw!(BASE + caminho, corpo, { contentType: `multipart/form-data; boundary=${limite}` }));
    },
  };
}

export const codigoDe = (erro: unknown): string | null => (erro instanceof ApiError ? erro.code : null);

/** The sentence she reads. Always ends in something she can do; never shows a server's raw text. */
export function mensagemDeErro(erro: unknown): string {
  if (!(erro instanceof ApiError)) return erros.padrao;
  const porCodigo = erro.code ? erros[erro.code] : undefined;
  if (porCodigo) return porCodigo;
  if (erro.status === null) return erro.transport === "timeout" ? erros.demorou : erros.semConexao;
  if (erro.status === 401) return erros.sessaoExpirada;
  if (erro.status === 404) return erros.naoEncontrado;
  if (erro.status === 429) return erros.muitas;
  if (erro.status >= 500) return erros.servidor;
  return erros.padrao;
}
