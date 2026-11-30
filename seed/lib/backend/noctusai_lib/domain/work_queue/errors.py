"""Work-queue errors -- `AppException` subclasses (stable pt-BR `code`s, rendered by the seed handlers).

The RPC refusal codes (raised inside Postgres, answered as data) are the same constants the Fake ledger refuses with: the
service maps `{"status": "refused", "code": ...}` straight onto `WorkQueueError(code, ...)` via :func:`from_refusal`.
"""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories, not_found

DEMANDA_INEXISTENTE = "demanda_inexistente"
TRANSICAO_INVALIDA = "transicao_invalida"
RESPONSAVEL_INVALIDO = "responsavel_invalido"
JA_ATRIBUIDA = "ja_atribuida"
SEM_RESPONSAVEL = "sem_responsavel"
TEXTO_OBRIGATORIO = "texto_obrigatorio"
DESCRICAO_INVALIDA = "descricao_invalida"
NIVEL_INVALIDO = "nivel_invalido"
FRENTE_INVALIDA = "frente_invalida"
ASSUNTO_INVALIDO = "assunto_invalido"
ORIGEM_INVALIDA = "origem_invalida"
SOLICITANTE_INVALIDO = "solicitante_invalido"
ATOR_INVALIDO = "ator_invalido"
APROVACAO_OBRIGATORIA = "aprovacao_obrigatoria"
FILTRO_INVALIDO = "filtro_invalido"
FRENTE_NEGADA = "frente_negada"

#: Codes the RPCs (and the Fake ledger) may answer with; anything else is a bug and surfaces loudly.
RPC_REFUSAL_CODES = frozenset({
    DEMANDA_INEXISTENTE, TRANSICAO_INVALIDA, RESPONSAVEL_INVALIDO, JA_ATRIBUIDA, SEM_RESPONSAVEL, TEXTO_OBRIGATORIO,
    DESCRICAO_INVALIDA, NIVEL_INVALIDO, FRENTE_INVALIDA, ASSUNTO_INVALIDO, ORIGEM_INVALIDA, SOLICITANTE_INVALIDO, ATOR_INVALIDO,
    APROVACAO_OBRIGATORIA,
})

_MESSAGES = {
    TRANSICAO_INVALIDA: "A demanda não está numa situação que permita esta ação.",
    RESPONSAVEL_INVALIDO: "Responsável inválido: informe um usuário ativo da organização ou um agente habilitado.",
    JA_ATRIBUIDA: "A demanda já tem responsável: use reatribuir.",
    SEM_RESPONSAVEL: "A demanda ainda não tem responsável: use atribuir.",
    TEXTO_OBRIGATORIO: "Informe o texto.",
    DESCRICAO_INVALIDA: "Informe a descrição da demanda.",
    NIVEL_INVALIDO: "Nível inválido (1 a 4).",
    FRENTE_INVALIDA: "Frente inválida.",
    ASSUNTO_INVALIDO: "Tipo de assunto inválido.",
    ORIGEM_INVALIDA: "Origem inválida.",
    SOLICITANTE_INVALIDO: "Tipo de solicitante inválido.",
    ATOR_INVALIDO: "Autor da ação inválido (propor só cabe a um agente).",
    APROVACAO_OBRIGATORIA: "Uma proposta de agente precisa da referência da aprovação.",
    FILTRO_INVALIDO: "Filtro inválido.",
    FRENTE_NEGADA: "Sem acesso a esta frente.",
}
_CONFLICTS = frozenset({TRANSICAO_INVALIDA, JA_ATRIBUIDA, SEM_RESPONSAVEL})


class WorkQueueError(OrganError):
    """A work-queue refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(WorkQueueError)


def from_refusal(payload: dict) -> Exception:
    """Map an RPC `{"status": "refused", "code"}` onto the right HTTP error (404 missing, 409 state, 422 input)."""
    code = str(payload.get("code") or "")
    if code not in RPC_REFUSAL_CODES:
        raise RuntimeError(f"work_queue RPC answered an unknown refusal code {code!r}: {payload!r}")
    if code == DEMANDA_INEXISTENTE:
        return not_found("Demanda")
    return WorkQueueError(code, _MESSAGES[code], 409 if code in _CONFLICTS else 422)


def front_denied() -> WorkQueueError:
    """The strict 403 of the per-frente gate (an authenticated principal without the frente)."""
    return WorkQueueError(FRENTE_NEGADA, _MESSAGES[FRENTE_NEGADA], 403)


__all__ = [
    "APROVACAO_OBRIGATORIA", "ASSUNTO_INVALIDO", "ATOR_INVALIDO", "DEMANDA_INEXISTENTE", "DESCRICAO_INVALIDA", "FILTRO_INVALIDO",
    "FRENTE_INVALIDA", "FRENTE_NEGADA", "JA_ATRIBUIDA", "NIVEL_INVALIDO", "ORIGEM_INVALIDA", "SOLICITANTE_INVALIDO", "RESPONSAVEL_INVALIDO", "RPC_REFUSAL_CODES",
    "SEM_RESPONSAVEL", "TEXTO_OBRIGATORIO", "TRANSICAO_INVALIDA", "WorkQueueError", "conflict", "from_refusal", "front_denied",
    "invalid", "not_found",
]
