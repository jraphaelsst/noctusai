"""Access-fronts vocabulary: modes, levels, principal kinds, the closed event set, the decision motives, `FrontSpec`.

A FRONT (frente) is a unit of work a principal may see/act on (`permutas`, `juridico`, ...). A PROFILE (perfil) bundles fronts at
a level (`read` | `write`; write implies read). A PRINCIPAL is a `user` (a person, by user id) or an `agent` (by agent_key) and
holds at most ONE profile in an org. The org's MODE decides how a missing grant is treated for USERS:

    desligado (default)  everyone passes -- today's behaviour
    observar             everyone passes; a missing grant is recorded as a would-deny (`negacao_observada`)
    aplicar              a user needs the grant

Owner/admin users always pass. AGENTS are deny-by-default in EVERY mode: an agent with no profile gets nothing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

MODO_DESLIGADO = "desligado"
MODO_OBSERVAR = "observar"
MODO_APLICAR = "aplicar"
MODOS = (MODO_DESLIGADO, MODO_OBSERVAR, MODO_APLICAR)
MODO_PADRAO = MODO_DESLIGADO

NIVEL_READ = "read"
NIVEL_WRITE = "write"
NIVEIS = (NIVEL_READ, NIVEL_WRITE)
NIVEL_RANK = {NIVEL_READ: 1, NIVEL_WRITE: 2}

PRINCIPAL_USER = "user"
PRINCIPAL_AGENT = "agent"
PRINCIPAL_KINDS = (PRINCIPAL_USER, PRINCIPAL_AGENT)

EV_FRENTE_CADASTRADA = "frente_cadastrada"
EV_FRENTE_ATUALIZADA = "frente_atualizada"
EV_PERFIL_CRIADO = "perfil_criado"
EV_PERFIL_ATUALIZADO = "perfil_atualizado"
EV_FRENTE_CONCEDIDA = "frente_concedida"
EV_FRENTE_REVOGADA = "frente_revogada"
EV_PRINCIPAL_VINCULADO = "principal_vinculado"
EV_PRINCIPAL_DESVINCULADO = "principal_desvinculado"
EV_MODO_ALTERADO = "modo_alterado"
EV_NEGACAO_OBSERVADA = "negacao_observada"
EVENT_KINDS = (
    EV_FRENTE_CADASTRADA, EV_FRENTE_ATUALIZADA, EV_PERFIL_CRIADO, EV_PERFIL_ATUALIZADO, EV_FRENTE_CONCEDIDA, EV_FRENTE_REVOGADA,
    EV_PRINCIPAL_VINCULADO, EV_PRINCIPAL_DESVINCULADO, EV_MODO_ALTERADO, EV_NEGACAO_OBSERVADA,
)

MOTIVO_ADMIN = "admin"
MOTIVO_CONCEDIDO = "concedido"
MOTIVO_MODO_DESLIGADO = "modo_desligado"
MOTIVO_OBSERVADO = "observado"
MOTIVO_NEGADO = "negado"
MOTIVO_SEM_PRINCIPAL = "sem_principal"
MOTIVOS = (MOTIVO_ADMIN, MOTIVO_CONCEDIDO, MOTIVO_MODO_DESLIGADO, MOTIVO_OBSERVADO, MOTIVO_NEGADO, MOTIVO_SEM_PRINCIPAL)

KEY_PATTERN = r"^[a-z][a-z0-9_]{0,39}$"
_KEY = re.compile(KEY_PATTERN)
LABEL_MAX = 80
PRINCIPAL_ID_MAX = 120


def is_key(value: object) -> bool:
    return isinstance(value, str) and bool(_KEY.match(value))


@dataclass(frozen=True)
class FrontSpec:
    """One front of a product's catalog preset (`FrontSpec("permutas", "Permutas")`). The host passes its tuple to the mount;
    `seed_catalog` writes the missing ones into the org (idempotent) so a grant can name them."""

    key: str
    label: str

    def __post_init__(self) -> None:
        if not is_key(self.key):
            raise ValueError(f"FrontSpec.key must match {KEY_PATTERN}, got {self.key!r}")
        if not isinstance(self.label, str) or not self.label.strip() or len(self.label) > LABEL_MAX:
            raise ValueError(f"FrontSpec({self.key!r}).label must be 1..{LABEL_MAX} non-blank characters")


def validate_catalog(specs) -> tuple[FrontSpec, ...]:
    """The catalog as a tuple; a duplicate key is a loud error (two labels for one front would be ambiguous)."""
    out = tuple(specs or ())
    seen: set[str] = set()
    for spec in out:
        if not isinstance(spec, FrontSpec):
            raise ValueError(f"catalog entries must be FrontSpec, got {spec!r}")
        if spec.key in seen:
            raise ValueError(f"duplicate front key {spec.key!r} in the catalog")
        seen.add(spec.key)
    return out


@dataclass(frozen=True)
class Principal:
    """Who is asking: `user` (user id) or `agent` (agent_key). `is_admin` = owner/admin of the SELECTED org (users only)."""

    kind: str
    id: str
    is_admin: bool = False


__all__ = [
    "EVENT_KINDS", "FrontSpec", "KEY_PATTERN", "MODOS", "MODO_APLICAR", "MODO_DESLIGADO", "MODO_OBSERVAR", "MODO_PADRAO",
    "MOTIVOS", "NIVEIS", "NIVEL_RANK", "NIVEL_READ", "NIVEL_WRITE", "PRINCIPAL_AGENT", "PRINCIPAL_KINDS", "PRINCIPAL_USER",
    "Principal", "is_key", "validate_catalog",
]
