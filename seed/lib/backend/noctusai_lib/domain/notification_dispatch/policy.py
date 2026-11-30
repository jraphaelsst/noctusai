"""Who may receive, and when: the recipient policy (INTERNAL staff only) and quiet hours.

`RecipientPolicy.pode_receber(org, principal, modo)` is checked at SEND time (not only at scheduling), so a member who left the
org, or an org switched to `somente_dono`, stops receiving immediately. `MembershipRecipientPolicy` reads core's
`org_memberships`: an active membership is required; `somente_dono` additionally needs `org_role == 'owner'`. Leads and
customers are never members, so they can never be recipients.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, runtime_checkable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .types import FUSO_PADRAO, MODO_DESLIGADO, MODO_EQUIPE, MODO_SOMENTE_DONO, PRINCIPAL_USER, Principal

logger = logging.getLogger(__name__)
OWNER_ROLE = "owner"


@runtime_checkable
class RecipientPolicy(Protocol):
    def pode_receber(self, org_id: str, principal: Principal, modo: str) -> tuple[bool, str]: ...


def _decide(membership: Optional[Mapping[str, Any]], modo: str) -> tuple[bool, str]:
    if modo == MODO_DESLIGADO:
        return False, "org_desligada"
    if not membership or membership.get("status") != "active":
        return False, "nao_membro"
    if modo == MODO_SOMENTE_DONO and membership.get("org_role") != OWNER_ROLE:
        return False, "somente_dono"
    if modo not in (MODO_SOMENTE_DONO, MODO_EQUIPE):
        return False, f"modo_desconhecido:{modo}"
    return True, "ok"


class MembershipRecipientPolicy:
    """Core's `org_memberships` is the truth. `core_client()` returns a service-role core client (DI seam)."""

    def __init__(self, core_client: Callable[[], Any]) -> None:
        self._core_client = core_client

    def pode_receber(self, org_id: str, principal: Principal, modo: str) -> tuple[bool, str]:
        if principal.kind != PRINCIPAL_USER:
            return False, "principal_nao_usuario"
        from noctusai_lib.domain.org_memberships import get_membership

        return _decide(get_membership(self._core_client(), str(org_id), principal.id), modo)


@dataclass
class FakeRecipientPolicy:
    """`membros[(org_id, user_id)] = org_role` (status active)."""

    membros: dict[tuple[str, str], str] = field(default_factory=dict)

    def pode_receber(self, org_id: str, principal: Principal, modo: str) -> tuple[bool, str]:
        if principal.kind != PRINCIPAL_USER:
            return False, "principal_nao_usuario"
        role = self.membros.get((str(org_id), principal.id))
        return _decide({"status": "active", "org_role": role} if role else None, modo)


def _zone(fuso: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(fuso or FUSO_PADRAO)
    except (ZoneInfoNotFoundError, ValueError):
        logger.warning("notification policy: unknown time zone %r -- using %s", fuso, FUSO_PADRAO)
        return ZoneInfo(FUSO_PADRAO)


def fim_do_silencio(agora: datetime, inicio: Optional[time], fim: Optional[time], fuso: Optional[str]) -> Optional[datetime]:
    """When `agora` falls inside the quiet window [inicio, fim) in the principal's zone, the UTC instant it ends; else None.
    A window crossing midnight (22:00 -> 07:00) is supported; inicio == fim (or either missing) means no quiet hours."""
    if inicio is None or fim is None or inicio == fim:
        return None
    tz = _zone(fuso)
    local = agora.astimezone(tz)
    t = local.time().replace(tzinfo=None)
    if inicio < fim:
        dentro = inicio <= t < fim
        fim_dia = local.date()
    else:
        dentro = t >= inicio or t < fim
        fim_dia = local.date() + timedelta(days=1) if t >= inicio else local.date()
    if not dentro:
        return None
    return datetime.combine(fim_dia, fim, tzinfo=tz).astimezone(timezone.utc)


__all__ = ["FakeRecipientPolicy", "MembershipRecipientPolicy", "OWNER_ROLE", "RecipientPolicy", "fim_do_silencio"]
