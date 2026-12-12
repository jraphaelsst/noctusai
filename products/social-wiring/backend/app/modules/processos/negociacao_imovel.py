"""The red "Em negociação" flag of a property on the INTERNAL screens: it has a proposal registered that is still open.

DERIVED, never stored: the flag is a read of the case index (`processo_indice`, the projection of the event log), so it cannot drift from the
sale it describes. A property is in negotiation while at least one of its cases is

  * registered and not archived,
  * not finished against it (`terminal` false: a refused / withdrawn / preterida / cancelled / concluded case is over), and
  * not accepted (`ocupa_imovel` false: from `proposta_aceita` the property is held by that sale -- it stays "taken" through its own
    mechanism, not through this flag).

It blocks nothing (visits, other proposals) and never marks the property as sold.

🔴 INTERNAL ONLY. The flag is added at read time by the staff routers that list/show properties (`GET /api/imoveis`, `/api/imoveis/{codigo}`, the
processos picker) -- never in `imoveis_catalogo` or `imoveis`, never in the public/vitrine feed (`vitrine_exclusivos_service.CAMPOS_SAIDA`, an
allowlist), never in anything Vista or a portal reads. `tests/modules/processos/test_parceiras_e_negociacao.py` pins each of those.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from app.services import table_reads

INDICE = "processo_indice"


def aberta(linha: Mapping[str, Any]) -> bool:
    """True for a case-index row that makes its property "em negociação" (see the module docstring)."""
    return bool(linha.get("imovel_codigo")) and not linha.get("arquivado") and not linha.get("terminal") and not linha.get("ocupa_imovel")


def codigos_em_negociacao(client: Any, org_id: Any, codigos: Iterable[str]) -> set[str]:
    """Of `codigos`, those with an open proposal. `client` = the schema-scoped (social_wiring) service client; one round trip per 100 codes."""
    todos = sorted({str(c) for c in codigos if c})
    achados: set[str] = set()
    for lote in table_reads.batched(todos, 100):
        rows = (client.table(INDICE).select("imovel_codigo").eq("org_id", str(org_id)).eq("arquivado", False).eq("terminal", False)
                .eq("ocupa_imovel", False).in_("imovel_codigo", lote).execute().data or [])
        achados.update(str(r["imovel_codigo"]) for r in rows if r.get("imovel_codigo"))
    return achados
