"""Daily swap matching: bring the registry in step with Vista, embed pending ativos, then run a full scan, for every Vista org.

Before 2026-12 matching only ran when someone clicked "Gerar" — 293 stored suggestions were weeks old, 94 of them
pointed at listings no longer on the market. Running once a day, after the overnight Vista refresh, keeps the
"Sugerido" column true without anyone remembering to press the button.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable
from uuid import UUID

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_MATCHING, CRON_MATCHING = "permutas_matching_diario", "40 6 * * *"


def rodar(admin: Any, orgs: list[str], **sementes: Any) -> dict[str, dict]:
    """Sync, read the owners' free text, embed pending ativos, then full scan per org. One org failing is logged and the rest still run.

    `sementes` are the embedding DI seams (`provider_resolver`, `embedder`). An embedding failure never stops
    matching: it is reported as `vetores={"disponivel": False, "motivo": "semantic layer unavailable: ...",
    "ativos_sem_vetor": n}` in the org's result and logged at error level.
    """
    from app.modules.permutas import criterios
    from app.modules.permutas import embeddings as emb
    from app.modules.permutas import service as svc
    from app.modules.permutas.vista_sync import sincronizar_vista

    saida: dict[str, dict] = {}
    for org in orgs:
        try:
            sync = sincronizar_vista(admin, org)
            # The owners' free text first, only rows whose text changed; a failure is reported, not fatal.
            leitura = asyncio.run(criterios.extrair_antes_de_gerar(admin, UUID(str(org))))
            vetores = asyncio.run(emb.embutir_pendentes(admin, UUID(str(org)), **sementes))
            r = svc.gerar_matches(admin, org)
        except Exception as exc:  # noqa: BLE001 -- logged loud per org; tomorrow's run retries
            logger.error("permutas daily: org=%s failed: %s", org, exc, exc_info=True)
            saida[org] = {"erro": str(exc)}
            continue
        saida[org] = {
            **sync,
            "gravados": r["gravados"],
            "removidos_obsoletos": r["removidos_obsoletos"],
            "indisponiveis": len(r["imoveis_indisponiveis"]),
            "criterios": leitura,
            "vetores": vetores,
        }
    return saida


def _padrao() -> tuple[Any, list[str]]:
    from app.dependencies import get_scoped_admin_client
    from app.services.imoveis_sync_scheduler import _orgs_with_credential

    admin = get_scoped_admin_client("social_wiring")
    return admin, _orgs_with_credential(admin)


async def matching_diario(
    fontes: Callable[[], tuple[Any, list[str]]] = _padrao, *, sementes: dict | None = None
) -> None:
    # poll-budget: cron once a day (06:40); per Vista org ~8 calls + 1 embeddings read pair and <=1 provider call per 64 pending ativos (catalog + registry + registry-by-code reads, ativos read, inserts/updates in chunks of 200, the scan's ~5 reads, one upsert, prune read + deletes); worst ~8 x orgs/day; idle=cron
    try:
        admin, orgs = await asyncio.to_thread(fontes)
        saida = await asyncio.to_thread(rodar, admin, orgs, **(sementes or {}))
    except Exception as exc:  # noqa: BLE001 -- logged loud; tomorrow's run retries
        logger.error("permutas daily: run failed: %s", exc, exc_info=True)
        return
    logger.info("permutas daily: %s", saida)


def configure() -> None:
    seed_scheduler.register(JOB_MATCHING, matching_diario, cron=CRON_MATCHING)
