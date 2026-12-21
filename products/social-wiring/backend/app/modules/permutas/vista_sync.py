"""Keep the swap registry in step with Vista: every listing Vista marks as accepting a swap is offered.

WHY. On 2026-12-08, 278 catalog listings carried `aceita_permuta = true` but only 115 of them had a row in
`permuta_ativos`, so 163 listings whose owners accept a swap were never matched against anything. The swap
registry was a one-off import plus hand entry; nothing kept it current.

WHAT IT DOES, per org:

* a listing that is available for a swap (Vista says it accepts one, it is for sale, it is not delisted) and has
  NO `natureza='imovel'` row yet gets one: origem 'vista', status 'ativo', no interests (an "open" owner, which
  the scorer credits neutrally);
* a row this sync created (origem 'vista') is paused when its listing stops being available and made active
  again when it comes back. Rows a person or the legacy import created are never written here: the matcher
  already leaves an unavailable listing out (`adapter.motivo_indisponivel`), and their status is a person's call.

🔴 NEVER PAUSES ON AN EMPTY READ. If the catalog read returns nothing, "no listing is available" is far likelier a
failed read than the truth, so nothing is paused (same rule as the full-scan prune in `service.gerar_matches`).

KNOWN LIMIT. Vista gives no owner identity for these listings, so two listings of the same owner can still be
paired with each other. The rows carry no phone/email; when an owner is known, a person fills it in.
"""
from __future__ import annotations

import logging
from typing import Any

from noctusai_lib.integrations.persistence.paging import iter_paged_rows

from app.modules.permutas import adapter

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
ORIGEM_VISTA = "vista"


def _t(client: Any, table: str):
    return client.schema(SCHEMA).table(table)


def _ofertados_no_vista(client: Any, org: str) -> dict[str, dict]:
    """Catalog listings flagged `aceita_permuta = true`, by código. `exibir_no_site`: the job never offers an unpublished listing by
    itself (a person may still register one by hand)."""
    linhas = iter_paged_rows(
        lambda start, end: (
            _t(client, "imoveis")
            .select("codigo,status,aceita_permuta,exibir_no_site")
            .eq("org_id", org)
            .eq("aceita_permuta", True)
            .order("codigo")
            .range(start, end)
            .execute()
        ).data,
        id_key="codigo",
        label=f"imoveis aceita_permuta for org_id={org}",
    )
    return {r["codigo"]: r for r in linhas if r.get("codigo")}


def _ativos_imovel(client: Any, org: str) -> list[dict]:
    return list(iter_paged_rows(
        lambda start, end: (
            _t(client, "permuta_ativos")
            .select("id,imovel_codigo,status,origem")
            .eq("org_id", org)
            .eq("natureza", "imovel")
            .order("id")
            .range(start, end)
            .execute()
        ).data,
        label=f"permuta_ativos imovel for org_id={org}",
    ))


def sincronizar_vista(client: Any, org_id: Any) -> dict:
    """Bring the org's swap registry in step with Vista. Returns {inseridos, pausados, reativados}."""
    org = str(org_id)
    ofertados = _ofertados_no_vista(client, org)
    registros = adapter.registros_por_codigo(client, org, ofertados)
    disponiveis = {
        codigo for codigo, imovel in ofertados.items()
        if imovel.get("exibir_no_site") is not False and adapter.motivo_indisponivel(imovel, registros.get(adapter.canonico(codigo))) is None
    }

    ativos = _ativos_imovel(client, org)
    ja_registrados = {a["imovel_codigo"] for a in ativos if a.get("imovel_codigo")}

    novos = [
        {"org_id": org, "natureza": "imovel", "imovel_codigo": codigo, "origem": ORIGEM_VISTA, "status": "ativo"}
        for codigo in sorted(disponiveis - ja_registrados)
    ]
    for i in range(0, len(novos), 200):
        _t(client, "permuta_ativos").insert(novos[i:i + 200]).execute()

    pausar: list[str] = []
    reativar: list[str] = []
    if ofertados:
        for a in ativos:
            if a.get("origem") != ORIGEM_VISTA:
                continue
            disponivel = a.get("imovel_codigo") in disponiveis
            if a.get("status") == "ativo" and not disponivel:
                pausar.append(a["id"])
            elif a.get("status") == "pausado" and disponivel:
                reativar.append(a["id"])

    for status, ids in (("pausado", pausar), ("ativo", reativar)):
        for i in range(0, len(ids), 200):
            _t(client, "permuta_ativos").update({"status": status}).eq("org_id", org).in_(
                "id", ids[i:i + 200]
            ).execute()

    resultado = {"inseridos": len(novos), "pausados": len(pausar), "reativados": len(reativar)}
    logger.info("permutas.sincronizar_vista org=%s ofertados=%d disponiveis=%d %s",
                org, len(ofertados), len(disponiveis), resultado)
    return resultado


__all__ = ["sincronizar_vista", "ORIGEM_VISTA"]
