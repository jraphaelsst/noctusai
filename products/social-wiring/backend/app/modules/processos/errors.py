"""The error taxonomy of the processo_venda API (contract § 7): `{"detail": <pt-BR message>, "code": <machine code>, ...extra}`."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError

#: code -> default pt-BR message (user-presentable); the `code` is what the BFF/FE branch on.
MENSAGENS: dict[str, str] = {
    "token_invalido": "Credencial inválida.",
    "assertion_ausente": "Identidade do usuário não informada.",
    "assertion_invalida": "Identidade do usuário inválida.",
    "assertion_expirada": "Identidade do usuário expirada.",
    "assertion_replay": "Identidade já utilizada.",
    "usuario_inativo": "Usuário sem acesso.",
    "papel_insuficiente": "Você não tem permissão para esta ação.",
    "sem_acesso": "Você não tem acesso a este processo.",
    "aal2_obrigatorio": "Confirme com o código do celular para continuar.",
    "processo_nao_encontrado": "Processo não encontrado.",
    "comando_desconhecido": "Não encontrado.",
    "versao_desatualizada": "Este processo mudou enquanto você editava. Atualize e tente de novo.",
    "transicao_invalida": "Esta ação não é possível neste momento.",
    "guarda_nao_satisfeita": "Falta concluir uma etapa anterior.",
    "processo_encerrado": "Este processo está encerrado.",
    "processo_cancelado": "Este processo está cancelado.",
    "participante_ja_existe": "Esta pessoa já acompanha o processo.",
    "imovel_ja_com_proposta_aceita": "Já existe proposta aceita para este imóvel.",
    "idempotency_key_obrigatoria": "Informe o cabeçalho Idempotency-Key.",
    "idempotency_key_reuse": "Esta Idempotency-Key já foi usada com outro conteúdo.",
    "expected_version_obrigatorio": "Informe expected_version.",
    "imovel_nao_encontrado": "Imóvel não encontrado.",
    "campo_invalido": "Valor inválido.",
    "entrada_apos_financiamento": "Nenhuma entrada pode ficar para depois da assinatura do financiamento.",
    "composicao_nao_confere": "A soma da composição não confere com o valor proposto.",
    "telefone_invalido": "Telefone inválido.",
    "documento_invalido": "Documento inválido.",
    "filtro_invalido": "Filtro inválido.",
    "tipo_aviso_invalido": "Tipo de aviso inválido.",
    "participante_invalido": "Esta pessoa não pode ser adicionada ao processo.",
    "motivo_obrigatorio": "Informe o motivo.",
    "prazo_no_passado": "O prazo não pode ficar no passado.",
    "nao_implementado": "Recurso ainda não disponível.",
    "servico_indisponivel": "Serviço indisponível. Tente novamente.",
}


class DomainError(HTTPException):
    """An HTTPException whose body is the house flat dict (`http_exception_handler` passes it through verbatim)."""

    def __init__(self, status: int, code: str, detail: str | None = None, **extra: Any) -> None:
        body = {"detail": detail or MENSAGENS.get(code, "Não foi possível concluir."), "code": code, **extra}
        super().__init__(status_code=status, detail=body)
        self.code = code


def forbidden(code: str = "papel_insuficiente", **extra: Any) -> DomainError:
    return DomainError(403, code, **extra)


def conflict(code: str, **extra: Any) -> DomainError:
    return DomainError(409, code, **extra)


def invalid(code: str = "campo_invalido", detail: str | None = None, **extra: Any) -> DomainError:
    return DomainError(422, code, detail, **extra)


def lista_422(erros: list[dict[str, Any]]) -> RequestValidationError:
    """FastAPI's own 422 shape (`{"detail": [{loc, msg, type}]}`) for a body that failed schema validation."""
    return RequestValidationError(erros)
