"""Notification-dispatch errors. `NotificationError` is an `AppException` (pt-BR, stable `code`); the ledger exceptions are
what the atomic writes raise."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories

TIPO_DESCONHECIDO = "tipo_desconhecido"
CANAL_NAO_PERMITIDO = "canal_nao_permitido"
DESTINATARIO_NAO_INTERNO = "destinatario_nao_interno"
ESTADO_INVALIDO = "estado_invalido"
NAO_ENCONTRADA = "notificacao_nao_encontrada"


class NotificationError(OrganError):
    """A notification-dispatch refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(NotificationError)


class InvalidState(Exception):
    """The notification is not in any of the states the transition starts from (already sent / cancelled / claimed)."""


class NotificationNotFound(Exception):
    """No such notification in this org."""


class LeaseLost(Exception):
    """Another worker reclaimed this notification (our lease expired): abandon the result, never overwrite theirs."""


class ComposicaoFalhou(Exception):
    """A message could not be composed (missing template field, the agent composer refused)."""


class EnvioFalhou(Exception):
    """A channel could not deliver. `motivo` is a short machine reason (never a phone/email/text);
    `permanente=True` means retrying cannot help (invalid number, channel not configured)."""

    def __init__(self, motivo: str, *, permanente: bool = False) -> None:
        super().__init__(motivo)
        self.motivo = str(motivo)[:120]
        self.permanente = bool(permanente)


__all__ = [
    "CANAL_NAO_PERMITIDO", "ComposicaoFalhou", "DESTINATARIO_NAO_INTERNO", "ESTADO_INVALIDO", "EnvioFalhou", "InvalidState",
    "LeaseLost", "NAO_ENCONTRADA", "NotificationError", "NotificationNotFound", "TIPO_DESCONHECIDO", "conflict", "invalid",
]
