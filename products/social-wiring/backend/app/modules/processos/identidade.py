"""WHO is this user, in THIS org -- resolved by SW from the trusted rows, never from what the BFF (or `user_metadata`) says.

`org_memberships` (status active) gives the role: `owner` -> dono, `admin` -> admin, `member` -> corretor (contract assumption A1);
`public.user_permission_grants` gives the capabilities (`minuta.aprovar`: Gilson + Marina). Names/phones come from `noctus_users`.
Protocol + Fake + Supabase; the Fake backs every test.
"""
from __future__ import annotations

from typing import Any, Optional, Protocol, Sequence

from noctusai_lib.domain.org_memberships import get_membership, list_active_memberships, profiles_by_id

from .domain import GRANT_APROVAR_MINUTA

_PAPEL_DO_ORG_ROLE = {"owner": "dono", "admin": "admin", "member": "corretor"}
CAPACIDADES = (GRANT_APROVAR_MINUTA,)


def papel_do_org_role(org_role: Optional[str]) -> Optional[str]:
    return _PAPEL_DO_ORG_ROLE.get(org_role or "")


class Identidade(Protocol):
    def membro(self, org_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """`{papel, grants}` of an ACTIVE member of the org, else None (unknown / suspended / other org)."""
    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """`{user_id: {nome, telefone|None, papel}}` for the ids that belong to the org."""
    def equipe(self, org_id: str) -> list[dict[str, Any]]:
        """Every active member: `[{user_id, nome, papel, ativo}]`."""


class FakeIdentidade:
    def __init__(self, org_id: str, membros: Optional[dict[str, dict[str, Any]]] = None) -> None:
        # membros: user_id -> {papel, nome, grants?, telefone?, ativo?}
        self.org_id = org_id
        self.membros = membros or {}

    def membro(self, org_id, user_id):
        m = self.membros.get(str(user_id))
        if org_id != self.org_id or m is None or m.get("ativo", True) is False:
            return None
        return {"papel": m["papel"], "grants": frozenset(m.get("grants", ()))}

    def pessoas(self, org_id, ids):
        if org_id != self.org_id:
            return {}
        return {i: {"nome": self.membros[i].get("nome"), "telefone": self.membros[i].get("telefone"), "papel": self.membros[i]["papel"]}
                for i in map(str, ids) if i in self.membros}

    def equipe(self, org_id):
        if org_id != self.org_id:
            return []
        return [{"user_id": i, "nome": m.get("nome"), "papel": m["papel"], "ativo": m.get("ativo", True)} for i, m in self.membros.items()]


class SupabaseIdentidade:
    """`core` = the `public`-schema service client (memberships, noctus_users, grants)."""

    def __init__(self, core: Any) -> None:
        self.core = core

    def membro(self, org_id, user_id):
        m = get_membership(self.core, org_id, user_id)
        if not m or m.get("status") != "active":
            return None
        papel = papel_do_org_role(m.get("org_role"))
        if papel is None:
            return None
        rows = (self.core.table("user_permission_grants").select("permission").eq("user_id", str(user_id))
                .in_("permission", list(CAPACIDADES)).execute().data or [])
        return {"papel": papel, "grants": frozenset(r["permission"] for r in rows)}

    def pessoas(self, org_id, ids):
        ids = sorted({str(i) for i in ids if i})
        if not ids:
            return {}
        papeis = {str(r["user_id"]): papel_do_org_role(r.get("org_role")) for r in list_active_memberships(self.core, org_id)}
        perfis = profiles_by_id(self.core, [i for i in ids if i in papeis], "id,nome,telefone")
        return {i: {"nome": p.get("nome"), "telefone": p.get("telefone"), "papel": papeis.get(i)} for i, p in perfis.items()}

    def equipe(self, org_id):
        ativos = list_active_memberships(self.core, org_id)
        perfis = profiles_by_id(self.core, [str(r["user_id"]) for r in ativos], "id,nome")
        return [{"user_id": str(r["user_id"]), "nome": (perfis.get(str(r["user_id"])) or {}).get("nome"),
                 "papel": papel_do_org_role(r.get("org_role")), "ativo": True}
                for r in ativos if papel_do_org_role(r.get("org_role"))]
