/**
 * Typed errors of the processos BFF (contract § 7): `{detail, code, ...extra}`. The UI branches on `code`, never on the text.
 * `mensagemDoErro` is what the user reads (plain pt-BR: what happened + what to do); `falhaDoUsuario` turns a failed write into text
 * that stays NEXT TO the button (a refusal is never silent, never a toast far away).
 */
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
  versao_desatualizada: "Este processo mudou enquanto você mexia nele. Toque em “Atualizar” e tente de novo.",
  org_sem_processos: "Esta organização não usa Processos de venda.",
  campo_invalido: "Confira os campos marcados.",
  minuta_versao_desatualizada: "Chegou uma versão nova do contrato. Toque em “Atualizar” e confira antes de aprovar.",
  sem_acesso: "Você não tem acesso a este processo.",
  papel_insuficiente: "Você não tem permissão para esta ação.",
  usuario_inativo: "Seu usuário está sem acesso. Fale com a equipe.",
  guarda_nao_satisfeita: "Falta concluir uma etapa anterior.",
  composicao_nao_confere: "A soma da composição não confere com o valor proposto.",
  entrada_apos_financiamento: "Nenhuma entrada pode ficar para depois da assinatura do financiamento.",
  imovel_nao_encontrado: "Imóvel não encontrado.",
  imovel_ja_vinculado: "Esta venda já tem um imóvel vinculado. Atualize a página.",  telefone_invalido: "Telefone inválido.",
  documento_invalido: "CPF ou CNPJ inválido.",
  limite_de_taxa: "Muitas tentativas. Tente em instantes.",
  servico_indisponivel: "Serviço indisponível. Tente novamente.",
  bff_credencial_invalida: "Não foi possível falar com o serviço de processos. Avise o suporte.",
  arquivo_grande: "Arquivo grande demais (máximo 50 MB).",
  tipo_nao_permitido: "Este tipo de arquivo não pode ser enviado. Use PDF, foto (JPG, PNG, HEIC) ou Word (DOCX).",
  tipo_arquivo_nao_aceito: "Este tipo de arquivo não é aceito. Envie PDF, foto (JPG, PNG) ou Word.",
  versao_ja_registrada: "Este arquivo já é a última versão do contrato. Escolha outro arquivo.",
  minuta_travada: "O contrato não aceita um arquivo novo agora.",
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
    // a 422 detail that names a wire field ("... composicao.valor_tabela_centavos") is for developers: the screen says it plainly
    const tecnico = code === "campo_invalido" && /[a-z]+_[a-z]+/.test(detail);
    const message = (!tecnico && detail) || FALLBACK[code] || (Array.isArray(body.detail) ? "Confira os campos destacados." : "");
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

/** The org is not served by this module (`403 org_sem_processos`): a calm screen, never an error toast. */
export const semProcessos = (e: unknown): boolean => toProcessoError(e).code === "org_sem_processos";

export interface Falha {
  mensagem: string;
  /** `chave -> message` of the fields the server named (422 `campo_invalido`), so the screen can mark and focus them. */
  campos: Record<string, string>;
  /** The case changed under the user: the screen offers "Atualizar". */
  desatualizado: boolean;
}

/** What a failed user-triggered write says, and where. `mfa_required` (the seed dialog was cancelled) becomes one plain sentence. */
export function falhaDoUsuario(e: unknown): Falha | null {
  const err = toProcessoError(e);
  // The seed dialog asked for the phone code and the user closed it (or it failed): say it plainly, nothing was sent.
  if (err.code === "mfa_required")
    return { mensagem: "Sem o código do celular não dá para confirmar este passo. Nada foi enviado. Toque no botão para tentar de novo.", campos: {}, desatualizado: false };
  const lista = Array.isArray(err.extra.campos) ? (err.extra.campos as { chave?: unknown; mensagem?: unknown }[]) : [];
  const campos: Record<string, string> = {};
  for (const c of lista) if (typeof c.chave === "string" && typeof c.mensagem === "string") campos[c.chave] = c.mensagem;
  if (typeof err.extra.chave === "string" && !(err.extra.chave in campos)) campos[err.extra.chave] = err.message;
  return { mensagem: mensagemDoErro(e), campos, desatualizado: err.code === "versao_desatualizada" || err.code === "minuta_versao_desatualizada" };
}
