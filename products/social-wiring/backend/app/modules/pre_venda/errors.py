"""Error taxonomy of the pre_venda API: the house flat body `{"detail": <pt-BR>, "code": <machine code>, ...extra}` (same class as processos)."""
from __future__ import annotations

from typing import Any

from app.modules.processos.errors import DomainError, lista_422  # noqa: F401  (re-exported: one error shape for both modules)

MENSAGENS: dict[str, str] = {
    "nao_encontrado": "Atendimento não encontrado.",
    "comando_desconhecido": "Não encontrado.",
    "modulo_desligado": "Este módulo está desligado.",
    "papel_insuficiente": "Você não tem permissão para esta ação.",
    "usuario_inativo": "Usuário sem acesso.",
    "versao_desatualizada": "Este atendimento mudou enquanto você editava. Atualize e tente de novo.",
    "transicao_invalida": "Esta ação não é possível neste momento.",
    "campo_invalido": "Valor inválido.",
    "credito_nao_aprovado": "O crédito ainda não foi aprovado. Uma proposta financiada só é feita depois dele.",
    "corretor_invalido": "Escolha um corretor ativo da lista.",
    "motivo_obrigatorio": "Informe o motivo.",
    "observacao_obrigatoria": "Escolheu \"Outro\": conte o motivo na observação.",
    "participante_invalido": "Esta pessoa não pode receber o atendimento.",
    "expected_version_obrigatorio": "Informe expected_version.",
    "idempotency_key_obrigatoria": "Informe o cabeçalho Idempotency-Key.",
    "idempotency_key_reuse": "Esta Idempotency-Key já foi usada com outro conteúdo.",
    "lead_sem_imovel": "Este lead não tem um imóvel do nosso cadastro.",
    "vendedor_nao_encontrado": "Este vendedor não está mais neste imóvel.",
    "vendedor_em_conflito": "Não foi possível salvar este vendedor.",
    "vista_nao_configurado": "O Vista não está configurado para esta empresa.",
    "servico_indisponivel": "Serviço indisponível. Tente novamente.",
}


def erro(status: int, code: str, detail: str | None = None, **extra: Any) -> DomainError:
    return DomainError(status, code, detail or MENSAGENS.get(code, "Não foi possível concluir."), **extra)


def invalido(code: str = "campo_invalido", detail: str | None = None, **extra: Any) -> DomainError:
    return erro(422, code, detail, **extra)


def conflito(code: str, **extra: Any) -> DomainError:
    return erro(409, code, None, **extra)


def proibido(code: str = "papel_insuficiente", **extra: Any) -> DomainError:
    return erro(403, code, None, **extra)


def nao_encontrado(code: str = "nao_encontrado") -> DomainError:
    return erro(404, code)
