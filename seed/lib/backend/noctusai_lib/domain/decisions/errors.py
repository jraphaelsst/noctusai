"""Decisions errors. `DecisionError` is an `AppException` (pt-BR, stable `code`); the ledger exceptions are what the atomic write raises."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories

NAO_ENCONTRADA = "decisao_nao_encontrada"
JA_RESOLVIDA = "decisao_ja_resolvida"
NAO_EXECUTADA = "decisao_nao_executada"
JA_AVALIADA = "decisao_ja_avaliada"
VOCABULARIO = "vocabulario_invalido"


class DecisionError(OrganError):
    """A decisions refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(DecisionError)


class DecisionNotFound(Exception):
    """No such decision (or session) in this org."""


class NotOpen(Exception):
    """The decision already has its outcome (done / not done / cancelled)."""


class NotDone(Exception):
    """Only a decision marked done can be graded."""


class AlreadyGraded(Exception):
    """The decision already has its grade."""


__all__ = [
    "AlreadyGraded", "DecisionError", "DecisionNotFound", "JA_AVALIADA", "JA_RESOLVIDA", "NAO_ENCONTRADA", "NAO_EXECUTADA", "NotDone",
    "NotOpen", "VOCABULARIO", "conflict", "invalid",
]
