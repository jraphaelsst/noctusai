"""The processos cron jobs on the seed scheduler (each run already sits under the Supabase request breaker's `source_scope("job:<name>")`):
the notice outbox consumer (the request path only enqueues, `AvisoService.preparar`; this is the ONLY sender), the idempotency purge, the
automatic links of the open sales nobody touched since (`vinculo_automatico.vincular_pendentes`) and the recovery sweep of their documents'
readings (`extracao.varrer_documentos`).
"""
from __future__ import annotations

import logging

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_AVISOS, CRON_AVISOS = "processos_avisos_drenar", "* * * * *"
JOB_PURGA, CRON_PURGA = "processos_idempotencia_purgar", "17 3 * * *"
JOB_VINCULOS, CRON_VINCULOS = "processos_vinculo_automatico", "41 * * * *"
JOB_EXTRACAO, CRON_EXTRACAO = "processos_extracao_varredura", "29 * * * *"


async def drenar_avisos() -> None:
    # poll-budget: cron poll every 60s; 1 calls/tick when idle (select of pending notices, partial index); worst 1440/day idle; per pending notice ~5 calls (claim, prefs, phone, send, ledger) up to 50 per tick; idle=cron
    from app.modules.processos.deps import get_servico

    try:
        tally = await get_servico().avisos.drenar(50)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries (rows stay pendente)
        logger.error("processos avisos: drain failed: %s", exc, exc_info=True)
        return
    if tally:
        logger.info("processos avisos: %s", tally)


async def purgar_idempotencia() -> None:
    # poll-budget: cron once a day (03:17); 1 calls/tick (one DELETE of ledger rows older than 24 h); worst 1/day; idle=cron
    import asyncio

    from app.modules.processos.deps import get_servico

    try:
        n = await asyncio.to_thread(get_servico().repo.purgar_idempotencia, 24)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next night retries (the window filter already ignores old rows)
        logger.error("processos idempotencia: purge failed: %s", exc, exc_info=True)
        return
    logger.info("processos idempotencia: %d rows purged", n)


async def vincular_pendentes() -> None:
    # poll-budget: cron hourly (:41); idle = 1 call (the orgs with an open sale); per org 2 calls (index, streams) + per unlinked open sale ~4 (lead, card candidates, card people, people) and 1 append + 1 box filing when it links; worst ~24*(1+2*orgs+6*open sales)/day; idle=cron
    import asyncio

    from app.modules.processos.deps import get_servico
    from app.modules.processos.vinculo_automatico import vincular_pendentes as varrer

    try:
        tally = await asyncio.to_thread(varrer, get_servico())
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next hour retries (a link is only ever an event, never half-written)
        logger.error("processos vinculos: sweep failed: %s", exc, exc_info=True)
        return
    logger.info("processos vinculos: %s", tally)


async def varrer_extracoes() -> None:
    # poll-budget: cron hourly (:29); idle = 1 call (the orgs with an open sale) + per org 2 calls (index, streams) + per open sale with an extractable confirmed file 2 (files, readings); per document re-read 1 append + 1 blob + 1 paid read + 2 writes, at most 50 per run; worst ~24*(1+2*orgs+2*open sales)/day idle; idle=cron
    from app.modules.processos import deps
    from app.modules.processos.extracao import varrer_documentos

    try:
        svc = deps.get_extracao(deps.get_servico(), deps.get_storage(), deps.get_extrator_factory(), deps.get_orcamento_extracao(),
                                deps.get_eventos_extracao())
        tally = await varrer_documentos(svc)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next hour retries (a document is only re-read through the organ)
        logger.error("processos extracao: sweep failed: %s", exc, exc_info=True)
        return
    if tally.get("encontrados"):
        logger.info("processos extracao: %s", tally)


def configure() -> None:
    seed_scheduler.register(JOB_AVISOS, drenar_avisos, cron=CRON_AVISOS)
    seed_scheduler.register(JOB_PURGA, purgar_idempotencia, cron=CRON_PURGA)
    seed_scheduler.register(JOB_VINCULOS, vincular_pendentes, cron=CRON_VINCULOS)
    seed_scheduler.register(JOB_EXTRACAO, varrer_extracoes, cron=CRON_EXTRACAO)
