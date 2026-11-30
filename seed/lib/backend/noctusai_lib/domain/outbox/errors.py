"""Outbox errors. `OutboxError` is an `AppException` (pt-BR, stable `code`); the ledger exceptions are what the atomic writes raise."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories

DESTINO_DESCONHECIDO = "destino_desconhecido"
MOTIVO_OBRIGATORIO = "motivo_obrigatorio"
AUTOR_OBRIGATORIO = "autor_obrigatorio"
IDEM_KEY_OBRIGATORIA = "idem_key_obrigatoria"
IDEM_KEY_DIVERGENTE = "idem_key_divergente"
TRANSICAO_INVALIDA = "transicao_invalida"
STATUS_DIVERGENTE = "status_divergente"


class OutboxError(OrganError):
    """An outbox refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(OutboxError)


class StatusMismatch(Exception):
    """The message is no longer in the status (or attempt) the caller read: someone else moved it first."""


class IllegalTransition(Exception):
    """`de -> para` is not in `TRANSITIONS`."""


class MessageNotFound(Exception):
    """No such message in this org."""


__all__ = [
    "AUTOR_OBRIGATORIO", "DESTINO_DESCONHECIDO", "IDEM_KEY_DIVERGENTE", "IDEM_KEY_OBRIGATORIA", "IllegalTransition",
    "MOTIVO_OBRIGATORIO", "MessageNotFound", "OutboxError", "STATUS_DIVERGENTE", "StatusMismatch", "TRANSICAO_INVALIDA",
    "conflict", "invalid",
]
