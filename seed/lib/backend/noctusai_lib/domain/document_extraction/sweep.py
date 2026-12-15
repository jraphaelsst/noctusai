"""Recovery sweep -- re-run extractions that were started and never finished (and retry a failed one a bounded number of times).

WHY IT EXISTS. An extraction runs detached from the request that uploaded the document. If the process dies between
`processando` and a terminal status (a deploy, an OOM kill), nothing ever moves the row again: no error, no alert, no retry.
That is a silent error with a schedule attached. The sweep is the recovery; this module is its logic, generic over WHERE the
documents live (`AlvoVarredura`) and HOW one is re-run -- a product supplies the target, the policy numbers stay here.

WHAT THE PRODUCT'S TARGET RETURNS: candidate rows (dicts with at least `id`, `org_id`, `extracao_tentativas`, plus whatever it
needs to re-run), in up to four classes it queries itself (stalled, never started, failed with retries left, never read);
`mesclar_candidatos` de-duplicates them oldest-first and applies the limit.

BOUNDS (the reason a deterministically broken document cannot become its own problem)
- age: only rows idle longer than `politica.stale_apos` are candidates (the product's query), so the sweep never races a job
  that is simply still working;
- attempts: `politica.max_tentativas` caps how many times one document is STARTED; a row that exhausted it is moved to a
  visible terminal failure (`marcar_esgotado`) instead of being retried forever;
- budget: a row parked on the budget (`aguardando_orcamento(row)`) is re-run whatever the org has spent -- passing the limit
  only notifies. It is left alone only while the org's spend cannot be read (`permitido=False`, see `budget`).

Never raises on one bad row: it is counted in `falhas` and logged; the rest are still swept.
"""
from __future__ import annotations

import inspect
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Awaitable, Callable, Iterable, Optional, Protocol

from .budget import OrcamentoExtracao

logger = logging.getLogger(__name__)

__all__ = ["AlvoVarredura", "PoliticaVarredura", "mesclar_candidatos", "varrer"]


@dataclass(frozen=True)
class PoliticaVarredura:
    #: How long a non-terminal row may sit before it counts as abandoned. Longer than a real read (tens of seconds).
    stale_apos: timedelta = timedelta(minutes=20)
    #: How many times one document may be STARTED (first attempt + retries).
    max_tentativas: int = 3

    @property
    def max_retentativas_erro(self) -> int:
        return self.max_tentativas - 1


class AlvoVarredura(Protocol):
    """Where the documents live and how one is re-run (the product implements it)."""

    def candidatos(self, limite: int) -> "list[dict] | Awaitable[list[dict]]":
        """Sync or async: a target that needs an async check (the org budget) before deciding who to include may await."""

    def marcar_esgotado(self, row: dict, tentativas: int, limite_tentativas: int) -> None:
        """Move an exhausted row to a visible terminal failure that explains itself."""

    async def retomar(self, row: dict) -> Any: ...

    def aguardando_orcamento(self, row: dict) -> bool:
        """Is this row parked on the extraction budget (not waiting for a retry)?"""


def mesclar_candidatos(classes: Iterable[Iterable[dict]], limite: int) -> list[dict]:
    """De-duplicate by `id` across the candidate classes, oldest activity first (`extracao_em`, else `created_at`)."""
    vistos: set[str] = set()
    linhas: list[dict] = []
    for grupo in classes:
        for row in grupo:
            chave = str(row["id"])
            if chave in vistos:
                continue
            vistos.add(chave)
            linhas.append(row)
    linhas.sort(key=lambda r: r.get("extracao_em") or r.get("created_at") or "")
    return linhas[:limite]


async def varrer(
    alvo: AlvoVarredura,
    politica: PoliticaVarredura = PoliticaVarredura(),
    *,
    orcamento: Optional[OrcamentoExtracao] = None,
    limite: int = 50,
) -> dict:
    rows = alvo.candidatos(limite)
    if inspect.isawaitable(rows):
        rows = await rows
    retomados = esgotados = falhas = adiados = 0
    org_liberada: dict[str, bool] = {}

    for row in rows:
        tentativas = int(row.get("extracao_tentativas") or 0)
        if tentativas >= politica.max_tentativas:
            alvo.marcar_esgotado(row, tentativas, politica.max_tentativas)
            esgotados += 1
            continue
        if orcamento is not None and alvo.aguardando_orcamento(row):
            org = str(row.get("org_id"))
            if org not in org_liberada:
                org_liberada[org] = (await orcamento.verificar(org)).permitido
            if not org_liberada[org]:
                adiados += 1
                continue
        try:
            await alvo.retomar(row)
            retomados += 1
        except Exception as exc:  # noqa: BLE001 - one bad row must not stop the sweep
            logger.warning("document_extraction sweep: documento %s failed: %s", row.get("id"), exc)
            falhas += 1

    if rows:
        logger.info(
            "document_extraction sweep: %d candidate(s), %d retried, %d exhausted, %d deferred (budget), %d failed",
            len(rows), retomados, esgotados, adiados, falhas,
        )
    return {
        "encontrados": len(rows),
        "retomados": retomados,
        "esgotados": esgotados,
        "adiados_orcamento": adiados,
        "falhas": falhas,
    }
