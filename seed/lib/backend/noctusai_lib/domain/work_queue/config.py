"""`WorkQueueConfig` -- everything that differs between two work-queue hosts (schema, prefix, level defaults, diary timezone)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .types import NIVEIS, NIVEL_IMEDIATO, NIVEL_NO_DIA, NIVEL_PERIODICO, NIVEL_PROGRAMADO

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")


@dataclass(frozen=True)
class NivelSpec:
    """One urgency level: its number (1-4), the label the org sees, and the default deadline from `entrada_em`.

    `prazo_padrao=None` means "no default deadline" (the producer or a human sets one)."""

    nivel: int
    rotulo: str
    prazo_padrao: Optional[timedelta]

    def __post_init__(self) -> None:
        if self.nivel not in NIVEIS:
            raise ValueError(f"NivelSpec.nivel must be one of {sorted(NIVEIS)}, got {self.nivel!r}")
        if not (self.rotulo or "").strip():
            raise ValueError(f"NivelSpec {self.nivel}: rotulo must not be empty")
        if self.prazo_padrao is not None and self.prazo_padrao <= timedelta(0):
            raise ValueError(f"NivelSpec {self.nivel}: prazo_padrao must be positive (or None)")

    @property
    def prazo_segundos(self) -> Optional[int]:
        return None if self.prazo_padrao is None else int(self.prazo_padrao.total_seconds())


#: SAFE DEFAULTS until the business defines its SLAs (ADR one-agentic-ops §B: every business rule is DATA). The org edits
#: them in `dem_niveis`; these only seed an org that has none and back the RPC when a row is missing.
NIVEIS_PADRAO: tuple[NivelSpec, ...] = (
    NivelSpec(NIVEL_IMEDIATO, "Imediato", timedelta(hours=2)),
    NivelSpec(NIVEL_NO_DIA, "No dia", timedelta(hours=10)),
    NivelSpec(NIVEL_PROGRAMADO, "Programado", timedelta(days=3)),
    NivelSpec(NIVEL_PERIODICO, "Periódico", timedelta(days=7)),
)


@dataclass(frozen=True)
class WorkQueueConfig:
    """One work-queue host's knobs.

    Attributes:
        schema: the product's Postgres schema.
        table_prefix: prefix of every organ table / RPC / view (`dem_` => `dem_demandas`, `dem_criar`, `dem_diario`).
        niveis: the four levels' default labels + deadlines (one per level, all four required).
        timezone: IANA zone the diary groups events by (a "day" is a local business day, not a UTC one).
        org_id_expr: SQL expression an org-scoped policy compares `org_id` to. Unset => `public.current_org_id_for('<schema>')`.
    """

    schema: str
    table_prefix: str = "dem_"
    niveis: Sequence[NivelSpec] = NIVEIS_PADRAO
    timezone: str = "America/Sao_Paulo"
    org_id_expr: Optional[str] = None

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"WorkQueueConfig.{label} must be a bare lowercase identifier, got {value!r}")
        niveis = tuple(self.niveis)
        if sorted(n.nivel for n in niveis) != sorted(NIVEIS):
            raise ValueError(f"WorkQueueConfig.niveis must declare each of {sorted(NIVEIS)} exactly once")
        object.__setattr__(self, "niveis", tuple(sorted(niveis, key=lambda n: n.nivel)))
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"WorkQueueConfig.timezone {self.timezone!r} is not an IANA zone") from exc
        if "'" in self.timezone:
            raise ValueError("WorkQueueConfig.timezone must not contain a quote")
        if self.org_id_expr is None:
            object.__setattr__(self, "org_id_expr", f"public.current_org_id_for('{self.schema}')")
        elif not self.org_id_expr.strip():
            raise ValueError("WorkQueueConfig.org_id_expr must be a non-empty SQL expression (or unset)")

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    def nivel(self, n: int) -> NivelSpec:
        return next(spec for spec in self.niveis if spec.nivel == n)

    def table(self, name: str) -> str:
        return f"{self.table_prefix}{name}"

    def rpc(self, name: str) -> str:
        return f"{self.table_prefix}{name}"


@dataclass(frozen=True)
class WorkQueueContext:
    """What every handler needs, resolved by the host's `resolve_context(auth_value)`.

    `ator_kind` / `ator_id` is the calling PRINCIPAL (`user` + user id, or `agent` + agent_key): it is recorded on every
    event and is who `/minhas` lists for."""

    org_id: str
    ator_kind: str
    ator_id: str
    is_admin: bool = False


__all__ = ["NIVEIS_PADRAO", "NivelSpec", "WorkQueueConfig", "WorkQueueContext"]
