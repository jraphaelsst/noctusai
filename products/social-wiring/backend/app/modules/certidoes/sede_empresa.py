"""Where a company's head office is — município/UF for the TJSP e-Proc pedido.

`empresas` stores no address (owner decision, migration 167), so it is looked
up at request time: the PJ party's own qualification when somebody typed it
(`atendimento_partes.pj_sede_*`, migration 193), else the public CNPJ registry.
Not found = `None`: the cell says what is missing, a sede is never guessed.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from noctusai_lib.integrations.cnpj_registry import CnpjRegistryError
from noctusai_lib.primitives.identificador import cnpj_matriz

logger = logging.getLogger(__name__)

PARTES = "atendimento_partes"


def _da_parte(db: Any, consulta: dict) -> Optional[tuple[str, str]]:
    empresa_id, org_id = consulta.get("empresa_id"), consulta.get("org_id")
    if not empresa_id or not org_id:
        return None
    rows = (
        db.table(PARTES).select("id, pj_sede_cidade, pj_sede_uf")
        .eq("org_id", str(org_id)).eq("empresa_id", str(empresa_id))
        .order("created_at", desc=True).limit(20).execute()
    ).data or []
    for r in rows:
        if r.get("pj_sede_cidade") and r.get("pj_sede_uf"):
            return r["pj_sede_cidade"], r["pj_sede_uf"]
    return None


async def _do_registro(lookup: Any, cnpj: str) -> Optional[tuple[str, str]]:
    """The registry's address of the HEAD OFFICE: a branch's CNPJ is looked up
    as its matriz (`0001`), and an answer saying "filial" is not a sede."""
    alvo = cnpj_matriz(cnpj)
    if alvo is None:
        return None
    try:
        dados = await lookup.lookup(alvo)
    except CnpjRegistryError as exc:
        # The exception text may carry the CNPJ: name only the class.
        logger.warning("certidoes: sede não encontrada no registro público (%s)", type(exc).__name__)
        return None
    if dados.matriz is False or not dados.municipio or not dados.uf:
        return None
    return dados.municipio, dados.uf


async def com_sede(db: Any, consulta: dict, *, lookup: Any = None) -> dict:
    """`consulta` plus `sede_municipio`/`sede_uf` when they are known. `lookup`
    is the DI seam (default: the public registry client)."""
    sede = _da_parte(db, consulta)
    if sede is None:
        if lookup is None:
            from app.modules.empresas.deps import get_cnpj_registry_lookup

            lookup = get_cnpj_registry_lookup()
        sede = await _do_registro(lookup, str(consulta.get("documento") or ""))
    if sede is None:
        return consulta
    return {**consulta, "sede_municipio": sede[0], "sede_uf": sede[1]}


__all__ = ["com_sede"]
