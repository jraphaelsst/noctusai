"""Persistence seam of the partner corretores: Protocol + Supabase Real + in-memory Fake (migration 432).

Rows of ``corretores_parceiros`` through PostgREST, always pinned to ``org_id``. The agency a partner represents is
the partner-agency object of migration 420, reached through ``processos.parceiras`` (its Protocol + Fake + Real:
register-or-find by folded name, list) -- this module never writes ``imobiliaria_parceira`` itself.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Protocol

from app.modules.processos.parceiras import FakeParceiras, Parceiras, SupabaseParceiras

T_PARCEIROS = "corretores_parceiros"

#: Columns of `corretores_parceiros` the API may write.
COLUNAS = ("nome", "cpf", "rg", "email", "telefone", "creci", "imobiliaria_parceira_id", "imobiliaria_cnpj",
           "criado_por", "arquivado_em", "arquivado_por")


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


class ParceirosRepo(Protocol):
    #: the partner agencies (migration 420): `listar(org)` -> [{id, nome}], `cadastrar(org, nome, usuario_id=)`
    agencias: Parceiras

    def criar(self, org_id: str, row: dict) -> dict: ...

    def obter(self, org_id: str, parceiro_id: str) -> Optional[dict]: ...

    def por_cpf(self, org_id: str, cpf: str) -> Optional[dict]: ...

    def listar(self, org_id: str) -> list[dict]: ...

    def atualizar(self, org_id: str, parceiro_id: str, campos: dict) -> Optional[dict]: ...


def _primeiro(res: Any) -> Optional[dict]:
    rows = getattr(res, "data", None) or []
    return dict(rows[0]) if rows else None


def _so_colunas(row: dict) -> dict:
    return {k: v for k, v in row.items() if k in COLUNAS}


class SupabaseParceirosRepo:
    def __init__(self, client: Any) -> None:
        self.client = client
        self.agencias: Parceiras = SupabaseParceiras(client)

    def _t(self):
        return self.client.table(T_PARCEIROS)

    def criar(self, org_id, row):
        criado = _primeiro(self._t().insert({**_so_colunas(row), "org_id": str(org_id)}).execute())
        if criado is None:
            raise RuntimeError("corretores_parceiros insert returned no row")
        return criado

    def obter(self, org_id, parceiro_id):
        return _primeiro(self._t().select("*").eq("org_id", str(org_id)).eq("id", str(parceiro_id)).limit(1).execute())

    def por_cpf(self, org_id, cpf):
        return _primeiro(self._t().select("*").eq("org_id", str(org_id)).eq("cpf", cpf).limit(1).execute())

    def listar(self, org_id):
        rows = self._t().select("*").eq("org_id", str(org_id)).order("nome").execute().data or []
        return [dict(r) for r in rows if not r.get("anonimizado_em")]

    def atualizar(self, org_id, parceiro_id, campos):
        res = self._t().update(_so_colunas(campos)).eq("org_id", str(org_id)).eq("id", str(parceiro_id)).execute()
        return _primeiro(res) or self.obter(org_id, parceiro_id)


class MemoriaParceirosRepo:
    """In memory, same contract (the one-CPF-per-org index refuses like the database does)."""

    def __init__(self, *, agencias: Optional[Parceiras] = None) -> None:
        self.agencias: Parceiras = agencias or FakeParceiras()
        self.linhas: list[dict] = []

    def criar(self, org_id, row):
        limpo = _so_colunas(row)
        if limpo.get("cpf") and self.por_cpf(org_id, limpo["cpf"]):
            raise ValueError("corretores_parceiros_cpf_uq")
        p = {"id": str(uuid.uuid4()), "org_id": str(org_id), **{c: None for c in COLUNAS}, "anonimizado_em": None,
             "created_at": agora(), "updated_at": agora(), **limpo}
        self.linhas.append(p)
        return dict(p)

    def obter(self, org_id, parceiro_id):
        return next((dict(p) for p in self.linhas if p["org_id"] == str(org_id) and p["id"] == str(parceiro_id)), None)

    def por_cpf(self, org_id, cpf):
        return next((dict(p) for p in self.linhas if p["org_id"] == str(org_id) and p["cpf"] == cpf), None)

    def listar(self, org_id):
        return sorted((dict(p) for p in self.linhas if p["org_id"] == str(org_id) and not p["anonimizado_em"]),
                      key=lambda p: p["nome"])

    def atualizar(self, org_id, parceiro_id, campos):
        for p in self.linhas:
            if p["org_id"] == str(org_id) and p["id"] == str(parceiro_id):
                limpo = _so_colunas(campos)
                if limpo.get("cpf") and any(o is not p and o["org_id"] == p["org_id"] and o["cpf"] == limpo["cpf"]
                                            for o in self.linhas):
                    raise ValueError("corretores_parceiros_cpf_uq")
                p.update(limpo)
                p["updated_at"] = agora()
                return dict(p)
        return None


__all__ = ["COLUNAS", "MemoriaParceirosRepo", "ParceirosRepo", "SupabaseParceirosRepo", "T_PARCEIROS"]
