"""`decide(...)` -- THE decision table. The Fake ledger runs it; the SQL `af_decidir` mirrors it line for line (the PGlite test
replays every combination against both)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .types import (
    MODO_DESLIGADO, MODO_OBSERVAR, MODOS, MOTIVO_ADMIN, MOTIVO_CONCEDIDO, MOTIVO_MODO_DESLIGADO, MOTIVO_NEGADO, MOTIVO_OBSERVADO,
    MOTIVO_SEM_PRINCIPAL, NIVEIS, NIVEL_RANK, PRINCIPAL_AGENT, PRINCIPAL_KINDS,
)


@dataclass(frozen=True)
class Decision:
    """`permitido` is the answer; `negacao_observada` = let through by `observar` although the grant is missing."""

    permitido: bool
    motivo: str
    modo: str
    nivel_concedido: Optional[str] = None
    negacao_observada: bool = False


def decide(*, modo: str, kind: str, principal_id: Optional[str], is_admin: bool, concedido: Optional[str], nivel: str) -> Decision:
    """`concedido` = the level the principal's profile grants on the (active) front, None when none."""
    if modo not in MODOS:
        raise ValueError(f"unknown modo {modo!r}")
    if nivel not in NIVEIS:
        raise ValueError(f"unknown nivel {nivel!r}")
    if kind not in PRINCIPAL_KINDS or not principal_id or not str(principal_id).strip():
        return Decision(False, MOTIVO_SEM_PRINCIPAL, modo)
    granted = concedido in NIVEL_RANK and NIVEL_RANK[concedido] >= NIVEL_RANK[nivel]
    if kind == PRINCIPAL_AGENT:  # deny-by-default in every mode; an agent is never an admin
        return Decision(granted, MOTIVO_CONCEDIDO if granted else MOTIVO_NEGADO, modo, concedido)
    if is_admin:
        return Decision(True, MOTIVO_ADMIN, modo, concedido)
    if granted:
        return Decision(True, MOTIVO_CONCEDIDO, modo, concedido)
    if modo == MODO_DESLIGADO:
        return Decision(True, MOTIVO_MODO_DESLIGADO, modo, concedido)
    if modo == MODO_OBSERVAR:
        return Decision(True, MOTIVO_OBSERVADO, modo, concedido, negacao_observada=True)
    return Decision(False, MOTIVO_NEGADO, modo, concedido)


__all__ = ["Decision", "decide"]
