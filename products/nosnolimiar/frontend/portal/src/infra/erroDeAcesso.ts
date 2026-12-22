import { acesso, erros } from "../textos/pendentes";

/** Supabase Auth failure → what she can do about it. */
export function mensagemDeAcesso(erro: unknown): string {
  const { code, status, name } = (erro ?? {}) as { code?: string; status?: number; name?: string };
  const porCodigo = code ? acesso.erros[code] : undefined;
  if (porCodigo) return porCodigo;
  if (name === "AuthRetryableFetchError") return status && status >= 500 ? erros.servidor : erros.semConexao;
  if (status === 429) return erros.muitas;
  return erros.padrao;
}
