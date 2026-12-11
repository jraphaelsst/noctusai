"""Atendentes (``lead_atendentes`` + ``lead_atendente_aliases``) — WHO made the first contact with a lead.

A dimension exactly like the corretor (migration 422): a canonical row plus an editable alias map, resolved at import time and
re-linkable afterwards. The old spreadsheet packed it into the ORIGEM cell ("ZAP/<NAME>"); the importer splits it
(``importer.resolvers.resolve_atendente``) and this module owns the rows.

The names themselves are DATA: nothing here (and nothing in the repository) seeds a person. The owner creates the atendentes
and their aliases through ``/api/leads/atendentes`` and ``/api/leads/atendentes/aliases``.

Read-then-write, never ``upsert()`` — same reasoning as ``dimensions_service`` (the test double's upsert does not mutate).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.primitives.exceptions import ConflictError, NotFoundError

from app.modules.leads.seed_data import normalize_alias
from app.modules.leads.services.query import chunked, iter_leads_rows

_RELINK_CHUNK_SIZE = 500
_NOT_NULLABLE_FIELDS = {"nome", "ativo"}


def _table(client: Any, name: str):
    return client.table(name)


def _new_id_and_created_at() -> tuple[str, str]:
    return str(uuid.uuid4()), datetime.now(timezone.utc).isoformat()


def list_atendentes(client: Any, org_id: UUID) -> list[dict]:
    rows = list(_table(client, "lead_atendentes").select("*").eq("org_id", str(org_id)).execute().data or [])
    rows.sort(key=lambda r: r.get("nome") or "")
    return rows


def get_atendente(client: Any, org_id: UUID, atendente_id: UUID) -> Optional[dict]:
    rows = list(
        _table(client, "lead_atendentes").select("*").eq("org_id", str(org_id)).eq("id", str(atendente_id)).execute().data or []
    )
    return rows[0] if rows else None


def create_atendente(client: Any, org_id: UUID, *, nome: str, cor: Optional[str] = None, ativo: bool = True) -> dict:
    nome_norm = normalize_alias(nome)
    if any(r.get("nome_norm") == nome_norm for r in list_atendentes(client, org_id)):
        raise ConflictError("Já existe um atendente com este nome.", resource="lead_atendentes")
    row_id, created_at = _new_id_and_created_at()
    payload = {
        "id": row_id, "org_id": str(org_id), "nome": nome, "nome_norm": nome_norm, "cor": cor, "ativo": ativo,
        "created_at": created_at, "updated_at": None,
    }
    rows = list(_table(client, "lead_atendentes").insert(payload).execute().data or [])
    return rows[0] if rows else payload


def update_atendente(client: Any, org_id: UUID, atendente_id: UUID, **patch: Any) -> Optional[dict]:
    """An explicit ``null`` clears a nullable field (``cor``); ``nome``/``ativo`` are NOT NULL, so a ``null`` for them is ignored."""
    existing = get_atendente(client, org_id, atendente_id)
    if existing is None:
        return None
    clean = {k: v for k, v in patch.items() if not (v is None and k in _NOT_NULLABLE_FIELDS)}
    if "nome" in clean:
        clean["nome_norm"] = normalize_alias(clean["nome"])
    if not clean:
        return existing
    clean["updated_at"] = datetime.now(timezone.utc).isoformat()
    rows = list(_table(client, "lead_atendentes").update(clean).eq("id", str(atendente_id)).execute().data or [])
    return rows[0] if rows else {**existing, **clean}


def count_leads_for_atendente(client: Any, org_id: UUID, atendente_id: UUID) -> int:
    resp = (
        _table(client, "leads").select("id", count="exact").eq("org_id", str(org_id)).eq("atendente_id", str(atendente_id)).execute()
    )
    return resp.count or 0


def delete_atendente(client: Any, org_id: UUID, atendente_id: UUID, *, reassign_to: Optional[UUID] = None) -> bool:
    existing = get_atendente(client, org_id, atendente_id)
    if existing is None:
        return False
    referenced = count_leads_for_atendente(client, org_id, atendente_id)
    if referenced > 0:
        if reassign_to is None:
            raise ConflictError(f"{referenced} lead(s) still reference this atendente", resource="lead_atendentes")
        ids = [r["id"] for r in iter_leads_rows(client, org_id, "id", atendente_id=str(atendente_id))]
        for chunk in chunked(ids, _RELINK_CHUNK_SIZE):
            _table(client, "leads").update({"atendente_id": str(reassign_to)}).in_("id", chunk).execute()
    _table(client, "lead_atendentes").delete().eq("id", str(atendente_id)).execute()
    return True


def list_aliases(client: Any, org_id: UUID) -> list[dict]:
    rows = list(_table(client, "lead_atendente_aliases").select("*").eq("org_id", str(org_id)).execute().data or [])
    rows.sort(key=lambda r: r.get("alias_norm") or "")
    return rows


def create_alias(client: Any, org_id: UUID, *, alias: str, atendente_id: UUID) -> dict:
    """Map a raw spelling to an atendente and re-link every lead whose ``atendente_raw`` carries that spelling (the same
    "fix the map, the history follows" behaviour the corretor aliases have)."""
    if get_atendente(client, org_id, atendente_id) is None:
        raise NotFoundError("lead_atendentes", str(atendente_id))
    alias_norm = normalize_alias(alias)
    existing = [a for a in list_aliases(client, org_id) if a["alias_norm"] == alias_norm]
    if existing:
        rows = list(
            _table(client, "lead_atendente_aliases")
            .update({"atendente_id": str(atendente_id)})
            .eq("id", str(existing[0]["id"]))
            .execute()
            .data
            or []
        )
        record = rows[0] if rows else {**existing[0], "atendente_id": str(atendente_id)}
    else:
        row_id, created_at = _new_id_and_created_at()
        payload = {
            "id": row_id, "org_id": str(org_id), "alias": alias, "alias_norm": alias_norm, "atendente_id": str(atendente_id),
            "created_at": created_at,
        }
        rows = list(_table(client, "lead_atendente_aliases").insert(payload).execute().data or [])
        record = rows[0] if rows else payload
    matching = [
        r["id"] for r in iter_leads_rows(client, org_id, "id, atendente_raw")
        if r.get("atendente_raw") and normalize_alias(r["atendente_raw"]) == alias_norm
    ]
    for chunk in chunked(matching, _RELINK_CHUNK_SIZE):
        _table(client, "leads").update({"atendente_id": str(atendente_id)}).in_("id", chunk).execute()
    return record


def delete_alias(client: Any, org_id: UUID, alias_id: UUID) -> bool:
    found = list(
        _table(client, "lead_atendente_aliases").select("id").eq("org_id", str(org_id)).eq("id", str(alias_id)).execute().data or []
    )
    if not found:
        return False
    _table(client, "lead_atendente_aliases").delete().eq("id", str(alias_id)).execute()
    return True


def build_alias_map(client: Any, org_id: UUID) -> dict[str, str]:
    """``{alias_norm: atendente_id}`` — a canonical name is also its own alias, so a sheet that spells the name resolves
    without an explicit alias row. Read ONCE per import (never per row)."""
    mapa = {r["nome_norm"]: r["id"] for r in list_atendentes(client, org_id) if r.get("nome_norm") and r.get("ativo", True)}
    mapa.update({a["alias_norm"]: a["atendente_id"] for a in list_aliases(client, org_id)})
    return mapa


__all__ = [
    "list_atendentes", "get_atendente", "create_atendente", "update_atendente", "count_leads_for_atendente", "delete_atendente",
    "list_aliases", "create_alias", "delete_alias", "build_alias_map",
]
