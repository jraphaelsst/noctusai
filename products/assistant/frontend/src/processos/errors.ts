/**
 * Typed errors of the processos BFF (contract § 7): `{detail, code, ...extra}`. The UI branches on `code`, never on the text.
 * `mensagemDoErro` is what the user reads (plain pt-BR: what happened + what to do); `toastErro` is the one place a failed
 * write becomes a toast (user-triggered result => toast, KB notification-classes).
 */
import { toast } from "sonner";
import { ApiError } from "@noctusai/lib";

export class ProcessoError extends Error {
  readonly status: number | null;
  readonly code: string;
  readonly extra: Record<string, unknown>;
  constructor(status: number | null, code: string, message: string, extra: Record<string, unknown> = {}) {
    super(message);
    this.name = "ProcessoError";
    this.status = status;
    this.code = code;
    this.extra = extra;
    Object.setPrototypeOf(this, ProcessoError.prototype);
  }
}

const FALLBACK: Record<string, string> = {
  versao_desatualizada: "Este processo mudou enquanto você editava. Atualize e tente de novo.",
  minuta_versao_desatualizada: "Há uma nova versão disponível do contrato. Atualize e confira antes de aprovar.",
  sem_acesso: "Você não tem acesso a este processo.",
  papel_insuficiente: "Você não tem permissão para esta ação.",
  usuario_inativo: "Seu usuário está sem acesso. Fale com a equipe.",
  guarda_nao_satisfeita: "Falta concluir uma etapa anterior.",
  composicao_nao_confere: "A soma da composição não confere com o valor proposto.",
  entrada_apos_financiamento: "Nenhuma entrada pode ficar para depois da assinatura do financiamento.",
  imovel_nao_encontrado: "Imóvel não encontrado.",
  telefone_invalido: "Telefone inválido.",
  documento_invalido: "CPF ou CNPJ inválido.",
  limite_de_taxa: "Muitas tentativas. Tente em instantes.",
  servico_indisponivel: "Serviço indisponível. Tente novamente.",
  bff_credencial_invalida: "Não foi possível falar com o serviço de processos. Avise o suporte.",
  arquivo_grande: "Arquivo grande demais (máximo 50 MB).",
  tipo_nao_permitido: "Tipo de arquivo não permitido. Envie PDF, JPG, PNG, HEIC ou DOCX.",
  processo_encerrado: "Este processo está encerrado.",
  processo_cancelado: "Este processo está cancelado.",
  imovel_ja_com_proposta_aceita: "Já existe proposta aceita para este imóvel.",
};

export function toProcessoError(e: unknown): ProcessoError {
  if (e instanceof ProcessoError) return e;
  if (e instanceof ApiError) {
    const body = (e.body && typeof e.body === "object" ? e.body : {}) as Record<string, any>;
    const inner = body.detail && typeof body.detail === "object" && !Array.isArray(body.detail) ? body.detail : body;
    const code = typeof inner.code === "string" ? inner.code : e.status === null ? "sem_conexao" : `http_${e.status}`;
    const detail = typeof inner.detail === "string" ? inner.detail : typeof body.detail === "string" ? body.detail : "";
    const { detail: _d, code: _c, ...extra } = inner;
    const message = detail || FALLBACK[code] || (Array.isArray(body.detail) ? "Confira os campos destacados." : "");
    return new ProcessoError(e.status, code, message, extra);
  }
  return new ProcessoError(null, "desconhecido", e instanceof Error ? e.message : "");
}

export function mensagemDoErro(e: unknown): string {
  const err = toProcessoError(e);
  if (err.code === "minuta_versao_desatualizada") return FALLBACK.minuta_versao_desatualizada; // the screen-specific wording, not the server's generic one
  if (err.code === "sem_conexao") return "Sem conexão. Verifique a internet e tente de novo.";
  if (err.code === "composicao_nao_confere" && typeof err.extra.diferenca_centavos === "number") {
    return `${err.message} Diferença de ${(Math.abs(err.extra.diferenca_centavos as number) / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}.`;
  }
  if (err.code === "guarda_nao_satisfeita" && Array.isArray(err.extra.faltando) && err.extra.faltando.length) {
    return `${err.message} Falta: ${(err.extra.faltando as string[]).join(", ")}.`;
  }
  return err.message || FALLBACK[err.code] || "Não foi possível concluir. Tente de novo; se continuar, avise o suporte.";
}

/** A failed user-triggered write. A stale version also says what to do (the screen is already refreshing). */
export function toastErro(e: unknown, onRefresh?: () => void): void {
  const err = toProcessoError(e);
  if (err.code === "mfa_required") return; // the seed MFA dialog owns it (cancel = silence by choice)
  toast.error(mensagemDoErro(e), (err.code === "versao_desatualizada" || err.code === "minuta_versao_desatualizada") && onRefresh ? { action: { label: err.code === "minuta_versao_desatualizada" ? "Ver nova versão" : "Atualizar", onClick: onRefresh } } : undefined);
}

/** The field a 422 points at (`chave` on `campo_invalido`), for `setError`. */
export function campoDoErro(e: unknown): string | null {
  const err = toProcessoError(e);
  return typeof err.extra.chave === "string" ? err.extra.chave : null;
}
