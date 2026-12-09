"""WHO is this user, in THIS org -- resolved by SW from the trusted rows, never from what the BFF (or `user_metadata`) says.

`org_memberships` (status active) gives the role: `owner` -> dono, `admin` -> admin, `member` and the market role `corretor` -> corretor;
the capabilities (`minuta.aprovar`: Gilson + Marina) come from `social_wiring.processo_permissoes` (org-scoped; the global
`public.user_permission_grants` has no org column, so it can never answer "in THIS org"). Names/phones come from `noctus_users`.
Protocol + Fake + Supabase; the Fake backs every test.
"""
from __future__ import annotations

from typing import Any, Optional, Protocol, Sequence

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.api.request_memo import memoize_for_request
from noctusai_lib.domain.org_memberships import get_membership, list_active_memberships, profiles_by_id

from .domain import GRANT_APROVAR_MINUTA, GRANT_DONO

#: Org role -> the base papel of this module. `juridico` is an `admin` here (no financeiro); an unmapped role stays refused (None).
_PAPEL_DO_ORG_ROLE = {"owner": "dono", "admin": "admin", "juridico": "admin", "member": "corretor", "corretor": "corretor"}
CAPACIDADES = (GRANT_APROVAR_MINUTA, GRANT_DONO)


def resolver_papel(papel_base: Optional[str], grants: "frozenset[str] | set[str]") -> Optional[str]:
    """The papel in THIS module: an org `admin` HOLDING `processos.dono` is `dono`. The capability alone never lifts a corretor
    (nor an unmapped role): it only widens an admin, so a stray grant row cannot make anybody an owner."""
    if papel_base == "admin" and GRANT_DONO in grants:
        return "dono"
    return papel_base


def papel_do_org_role(org_role: Optional[str]) -> Optional[str]:
    return _PAPEL_DO_ORG_ROLE.get(org_role or "")


class Identidade(Protocol):
    def membro(self, org_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """`{papel, grants}` of an ACTIVE member of the org, else None (unknown / suspended / other org)."""
    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """`{user_id: {nome, telefone|None, papel}}` for the ids that belong to the org."""
    def equipe(self, org_id: str) -> list[dict[str, Any]]:
        """Every active member: `[{user_id, nome, papel, ativo}]`."""
    def ativos(self, org_id: str) -> frozenset[str]:
        """The user ids of the active members whose org role maps to a papel here (what `equipe` lists, without the names: one read less)."""
    def membros(self, org_id: str) -> list[dict[str, Any]]:
        """`equipe` without the names: `[{user_id, papel, ativo}]` from the memberships alone (no profile read)."""


class FakeIdentidade:
    def __init__(self, org_id: str, membros: Optional[dict[str, dict[str, Any]]] = None) -> None:
        # membros: user_id -> {papel, nome, telefone?, ativo?}; `orgs` holds one such dict per org
        self.org_id = org_id
        self.orgs: dict[str, dict[str, dict[str, Any]]] = {org_id: membros or {}}

    @property
    def membros(self) -> dict[str, dict[str, Any]]:
        return self.orgs[self.org_id]

    def membro(self, org_id, user_id):
        m = self.orgs.get(org_id, {}).get(str(user_id))
        if m is None or m.get("ativo", True) is False:
            return None
        return {"papel": m["papel"], "grants": frozenset()}

    def pessoas(self, org_id, ids):
        mem = self.orgs.get(org_id, {})
        return {i: {"nome": mem[i].get("nome"), "telefone": mem[i].get("telefone"), "papel": mem[i]["papel"]} for i in map(str, ids) if i in mem}

    def equipe(self, org_id):
        return [{"user_id": i, "nome": m.get("nome"), "papel": m["papel"], "ativo": m.get("ativo", True)} for i, m in self.orgs.get(org_id, {}).items()]

    def ativos(self, org_id):
        return frozenset(i for i, m in self.orgs.get(org_id, {}).items() if m.get("ativo", True))

    def membros(self, org_id):
        return [{"user_id": i, "papel": m["papel"], "ativo": m.get("ativo", True)} for i, m in self.orgs.get(org_id, {}).items()]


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
        return {"papel": papel, "grants": frozenset()}      # capabilities: `processo_permissoes` (org-scoped), read by the repo

    def _ativas(self, org_id: str) -> list[dict[str, Any]]:
        """The org's active memberships, read ONCE per request (a request-scoped memo: the next request reads again, so a suspension or a role
        change is seen on the very next call; the rows are never mutated by a caller)."""
        return list(memoize_for_request(("processos.membros_ativos", str(org_id)), lambda: list_active_memberships(self.core, org_id)))

    def pessoas(self, org_id, ids):
        ids = sorted({str(i) for i in ids if i})
        if not ids:
            return {}
        # The memberships and the profiles are independent reads: both at once, then the profiles of non-members are dropped (same answer as
        # reading the profiles only of the members, one round trip shorter).
        ativas, perfis = run_parallel(lambda: self._ativas(org_id), lambda: profiles_by_id(self.core, ids, "id,nome,telefone"))
        papeis = {str(r["user_id"]): papel_do_org_role(r.get("org_role")) for r in ativas}
        return {i: {"nome": p.get("nome"), "telefone": p.get("telefone"), "papel": papeis.get(i)} for i, p in perfis.items() if i in papeis}

    def equipe(self, org_id):
        ativos = self._ativas(org_id)
        perfis = profiles_by_id(self.core, [str(r["user_id"]) for r in ativos], "id,nome")
        return [{"user_id": str(r["user_id"]), "nome": (perfis.get(str(r["user_id"])) or {}).get("nome"),
                 "papel": papel_do_org_role(r.get("org_role")), "ativo": True}
                for r in ativos if papel_do_org_role(r.get("org_role"))]

    def membros(self, org_id):
        return [{"user_id": str(r["user_id"]), "papel": papel_do_org_role(r.get("org_role")), "ativo": True}
                for r in self._ativas(org_id) if papel_do_org_role(r.get("org_role"))]

    def ativos(self, org_id):
        return frozenset(str(r["user_id"]) for r in self._ativas(org_id) if papel_do_org_role(r.get("org_role")))
