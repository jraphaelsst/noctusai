"""The seam to the supplier contexts (`leads` + `clientes`): leads without a case, attaching the person, who a cliente became after a merge.
Protocol + Fake + Supabase. `pre_venda` never edits an ingestion path: every source ends in `leads`, and intake READS from there.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, Protocol, Sequence


class Fontes(Protocol):
    def leads_pendentes(self, org_id: str, desde: datetime, fontes: Sequence[str], limite: int) -> list[dict[str, Any]]:
        """Leads of the given source slugs with `created_at >= desde AND data_entrada >= desde` and no case yet, oldest first."""
    def anexar_pessoa(self, org_id: str, lead: dict[str, Any]) -> Optional[str]:
        """Make sure the lead's person (`clientes.id`) exists and is attached; return its id (None = could not, retried next tick)."""
    def clientes_existentes(self, org_id: str, ids: Sequence[str]) -> set[str]: ...
    def unificado_para(self, org_id: str, cliente_id: str) -> Optional[str]:
        """The surviving cliente id when `cliente_id` was merged away, else None."""
    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """`{cliente_id: {nome, telefone}}` for the ids that exist."""


class FakeFontes:
    def __init__(self) -> None:
        self.leads: list[dict[str, Any]] = []            # each: id, org_id, created_at, data_entrada, origem_slug, codigo_imovel, cliente_id (the person it resolves to)
        self.clientes: dict[tuple[str, str], dict[str, Any]] = {}
        self.fusoes: dict[tuple[str, str], str] = {}
        self.ja_com_caso: set[tuple[str, str]] = set()
        self.nao_anexa: set[str] = set()

    def adicionar_cliente(self, org_id: str, cid: str, nome: str = "Pessoa Teste", telefone: Optional[str] = "+5511900000000") -> None:
        self.clientes[(org_id, cid)] = {"nome": nome, "telefone": telefone}

    def leads_pendentes(self, org_id, desde, fontes, limite):
        out = [dict(lead) for lead in self.leads if lead["org_id"] == org_id and lead["origem_slug"] in fontes and lead["created_at"] >= desde
               and lead["data_entrada"] >= desde.date() and (org_id, lead["id"]) not in self.ja_com_caso]
        return sorted(out, key=lambda x: x["created_at"])[:limite]

    def anexar_pessoa(self, org_id, lead):
        if lead["id"] in self.nao_anexa:
            return None
        return lead.get("cliente_id")

    def clientes_existentes(self, org_id, ids):
        return {i for i in ids if (org_id, i) in self.clientes}

    def unificado_para(self, org_id, cliente_id):
        return self.fusoes.get((org_id, cliente_id))

    def pessoas(self, org_id, ids):
        return {i: dict(self.clientes[(org_id, i)]) for i in ids if (org_id, i) in self.clientes}


class SupabaseFontes:
    def __init__(self, client: Any) -> None:
        self.c = client

    def leads_pendentes(self, org_id, desde, fontes, limite):
        return self.c.rpc("pre_venda_leads_pendentes", {"p_org": org_id, "p_desde": desde.isoformat(), "p_fontes": list(fontes), "p_limite": int(limite)}).execute().data or []

    def anexar_pessoa(self, org_id, lead):
        from uuid import UUID

        from app.services import clientes_service

        return clientes_service.attach_lead_now(self.c, UUID(org_id), lead)

    def clientes_existentes(self, org_id, ids):
        ids = sorted(set(ids))
        out: set[str] = set()
        for i in range(0, len(ids), 100):
            rows = self.c.table("clientes").select("id").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            out.update(str(r["id"]) for r in rows)
        return out

    def unificado_para(self, org_id, cliente_id):
        rows = (self.c.table("cliente_merges").select("cliente_id_sobrevivente").eq("org_id", org_id).eq("cliente_id_absorvido", cliente_id)
                .is_("desfeito_em", "null").order("created_at", desc=True).limit(1).execute().data or [])
        return str(rows[0]["cliente_id_sobrevivente"]) if rows else None

    def pessoas(self, org_id, ids):
        ids = sorted({i for i in ids if i})
        out: dict[str, dict[str, Any]] = {}
        for i in range(0, len(ids), 100):
            rows = self.c.table("clientes").select("id,nome,chave_canonica,chave_tipo").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            for r in rows:
                out[str(r["id"])] = {"nome": r.get("nome"), "telefone": r["chave_canonica"] if r.get("chave_tipo") == "telefone" else None}
        return out
