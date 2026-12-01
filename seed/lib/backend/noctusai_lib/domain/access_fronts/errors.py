"""Access-fronts errors. `AccessFrontsError` is an `AppException` (pt-BR, stable `code`); `LedgerRefusal` is what the atomic
write raises (its `code` is the RPC's own error text, translated by the service)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories

PERFIL_INEXISTENTE = "perfil_inexistente"
FRENTE_INEXISTENTE = "frente_inexistente"
FRENTE_NEGADA = "frente_negada"
SEM_PRINCIPAL = "sem_principal"

#: raised by the RPCs (SQLERRM), mirrored by the Fake ledger, translated by the Real one
ERR_PERFIL = "af_perfil_inexistente"
ERR_FRENTE = "af_frente_inexistente"
ERR_INVALIDO = "af_invalido"
LEDGER_ERRORS = (ERR_PERFIL, ERR_FRENTE, ERR_INVALIDO)


class AccessFrontsError(OrganError):
    """An access-fronts refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(AccessFrontsError)


class LedgerRefusal(Exception):
    """The atomic write refused: `code` is one of `LEDGER_ERRORS`."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


__all__ = [
    "AccessFrontsError", "ERR_FRENTE", "ERR_INVALIDO", "ERR_PERFIL", "FRENTE_INEXISTENTE", "FRENTE_NEGADA", "LEDGER_ERRORS",
    "LedgerRefusal", "PERFIL_INEXISTENTE", "SEM_PRINCIPAL", "conflict", "invalid",
]
