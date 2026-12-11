"""Partner agencies (migration 420): the agencies whose properties we sell without having them in the system.

A manual property may belong to one (`imovel_captacao.parceira_id`), so the performance analysis can tell "sold by us" from "sold with a
partner" and which one. The list is per org; a name is unique per org once folded (lower case, no accents, `&` read as "e", only
letters/digits/single spaces), so "Casa & Cia", "CASA E CIA" and "Cása  e Cia" are ONE partner: registering the second answers with the first
(`criada: false`) instead of failing -- the screen simply selects it. The row and its `parceira_cadastrada` event are written by ONE SQL
function in one transaction (EOA), never by two calls here.
"""
from __future__ import annotations

import re
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.primitives.accents import fold_accents
from noctusai_lib.primitives.exceptions import ValidationError_

TABELA = "imobiliaria_parceira"
NOME_MAX = 120
LISTA_TETO = 1000        # one PostgREST page; a real org has a few dozen partners


def normalizar(nome: str) -> str:
    """The folded form two spellings of the same agency share ('' when nothing is left)."""
    texto = fold_accents(nome).casefold().replace("&", " e ")
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def validar_nome(nome: Any) -> str:
    """The name to store (trimmed, inner whitespace collapsed); 422 naming the field when it is empty or too long."""
    limpo = re.sub(r"\s+", " ", str(nome or "")).strip()
    if not limpo or not normalizar(limpo):
        raise ValidationError_("Digite o nome da imobiliária parceira.", field="nome")
    if len(limpo) > NOME_MAX:
        raise ValidationError_(f"O nome da imobiliária pode ter até {NOME_MAX} letras.", field="nome")
    return limpo


def _saida(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": str(row["id"]), "nome": row["nome"]}


def listar(client: Any, org_id: UUID | str) -> list[dict[str, Any]]:
    """The org's partner agencies by name (id + name only)."""
    rows = client.table(TABELA).select("id,nome").eq("org_id", str(org_id)).order("nome").limit(LISTA_TETO).execute().data or []
    return [_saida(r) for r in rows]


def cadastrar(client: Any, org_id: UUID | str, nome: Any, *, usuario_id: Optional[UUID | str]) -> dict[str, Any]:
    """Registers a partner (or answers the one that already has this folded name). `{id, nome, criada}`."""
    limpo = validar_nome(nome)
    out = client.rpc("imobiliaria_parceira_cadastrar", {"p_org": str(org_id), "p_nome": limpo, "p_nome_norm": normalizar(limpo),
                                                        "p_por": str(usuario_id) if usuario_id else None}).execute().data
    if not isinstance(out, dict) or not out.get("id"):
        raise RuntimeError("imobiliaria_parceira_cadastrar returned no row")
    return {"id": str(out["id"]), "nome": out["nome"], "criada": bool(out.get("criada"))}


def existe(client: Any, org_id: UUID | str, parceira_id: UUID | str) -> bool:
    rows = client.table(TABELA).select("id").eq("org_id", str(org_id)).eq("id", str(parceira_id)).limit(1).execute().data or []
    return bool(rows)


def exigir_da_org(client: Any, org_id: UUID | str, parceira_id: Any) -> None:
    """422 `parceira_id` when the partner is not one of this org's (the FK alone would let another org's id through a service-role write
    only by being refused with a 500; the user gets words instead)."""
    if parceira_id is not None and not existe(client, org_id, parceira_id):
        raise ValidationError_("Escolha uma imobiliária parceira da lista.", field="parceira_id")
