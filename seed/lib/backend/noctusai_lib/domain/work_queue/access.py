"""`FrontAccess` -- the per-frente gate seam the work-queue router asks on every route.

The access_fronts organ (ADR one-agentic-ops §A, `require_front`) owns WHO may see/act on WHICH frente; this organ only asks.
The router takes a FastAPI dependency that resolves, per request, to a `FrontAccess` for the calling principal (user via the
session, agent via its token) -- so this organ never imports access_fronts and the host wires the two:

    def fronts_dep(ctx=Depends(product_auth)) -> FrontAccess:        # host code, over access_fronts
        return FrontSet.from_grants(af.frentes_do_principal(ctx))     # {frente: 'read' | 'write'}; None = unrestricted

Two honest stand-ins ship here: `FrontSet` (an explicit grant map) and `allow_all_fronts()` -- the access_fronts mode
`desligado` (everyone sees everything, today's behaviour) made EXPLICIT: a host must name it, an omitted gate is not a pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Protocol, runtime_checkable

NIVEL_READ = "read"
NIVEL_WRITE = "write"
NIVEIS_ACESSO = (NIVEL_READ, NIVEL_WRITE)


@runtime_checkable
class FrontAccess(Protocol):
    """`pode(frente, nivel)`: may the caller read/write that frente. `frentes(nivel)`: the frentes it may, or None (all)."""

    def pode(self, frente: str, nivel: str) -> bool: ...

    def frentes(self, nivel: str) -> Optional[frozenset[str]]: ...


@dataclass(frozen=True)
class FrontSet:
    """An explicit grant map `{frente: 'read' | 'write'}` (write implies read). `unrestricted=True` = every frente."""

    grants: Mapping[str, str]
    unrestricted: bool = False

    def __post_init__(self) -> None:
        bad = {k: v for k, v in self.grants.items() if v not in NIVEIS_ACESSO}
        if bad:
            raise ValueError(f"FrontSet grants must be 'read' or 'write', got {bad}")

    @classmethod
    def from_grants(cls, grants: Optional[Mapping[str, str]]) -> "FrontSet":
        return cls({}, unrestricted=True) if grants is None else cls(dict(grants))

    def pode(self, frente: str, nivel: str) -> bool:
        if nivel not in NIVEIS_ACESSO:
            raise ValueError(f"nivel must be one of {NIVEIS_ACESSO}, got {nivel!r}")
        if self.unrestricted:
            return True
        granted = self.grants.get(frente)
        return granted == NIVEL_WRITE or (granted == NIVEL_READ and nivel == NIVEL_READ)

    def frentes(self, nivel: str) -> Optional[frozenset[str]]:
        if self.unrestricted:
            return None
        return frozenset(f for f in self.grants if self.pode(f, nivel))


def allow_all_fronts() -> FrontSet:
    """The `desligado` mode, explicitly: every frente, read and write."""
    return FrontSet({}, unrestricted=True)


__all__ = ["FrontAccess", "FrontSet", "NIVEIS_ACESSO", "NIVEL_READ", "NIVEL_WRITE", "allow_all_fronts"]
