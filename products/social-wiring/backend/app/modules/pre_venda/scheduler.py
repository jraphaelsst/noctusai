"""Intake + ledger purge as seed-scheduler cron jobs (each run sits under the Supabase request breaker's `source_scope("job:<name>")`)."""
from __future__ import annotations

import asyncio
import logging
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_ENTRADA, CRON_ENTRADA = "pre_venda_entrada", "* * * * *"
JOB_PURGA, CRON_PURGA = "pre_venda_idempotencia_purgar", "23 3 * * *"
JOB_VENDEDORES, CRON_VENDEDORES = "pre_venda_vendedores_vista", "4-59/10 * * * *"
VENDEDORES_POR_RODADA = 5


def _intake():
    from noctusai_lib.domain.event_store import make_event_store

    from app.dependencies import get_scoped_admin_client

    from app.relogio import relogio_do_ambiente

    from .fontes import SupabaseFontes
    from .intake import IntakeServico
    from .repo import SupabaseRepo

    client = get_scoped_admin_client("social_wiring")
    return IntakeServico(store=make_event_store("supabase", client=client), repo=SupabaseRepo(client), fontes=SupabaseFontes(client), clock=relogio_do_ambiente())


async def entrada() -> None:
    # poll-budget: cron poll every 60s; 1 calls/tick when idle (one RPC listing the latest configuration per org; orgs without an active configuration cost nothing more); worst 1440/day idle; per configured org ~3 calls (pending-leads RPC, + per new lead: person attach, one append); every 15th minute +2 per org (open cases, people check); idle=cron
    try:
        tally = await asyncio.to_thread(lambda: _intake().rodar())
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries (intake is idempotent)
        logger.error("pre_venda intake: run failed: %s", exc, exc_info=True)
        return
    if tally.get("casos") or tally.get("reentradas") or tally.get("unificados") or tally.get("removidos"):
        logger.info("pre_venda intake: %s", tally)


async def purgar_idempotencia() -> None:
    # poll-budget: cron once a day (03:23); 1 calls/tick (one DELETE of ledger rows older than 24 h); worst 1/day; idle=cron
    try:
        from .deps import get_servico

        n = await asyncio.to_thread(get_servico().repo.purgar_idempotencia, 24)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next night retries
        logger.error("pre_venda idempotencia: purge failed: %s", exc, exc_info=True)
        return
    logger.info("pre_venda idempotencia: %d rows purged", n)


async def vendedores_do_vista() -> None:
    # poll-budget: cron every 10 min; 1 calls/tick when idle (the latest configuration per org) + 2 per org with the module on (open cases, state of their imoveis); worst 432/day idle; at most 5 imoveis read from Vista per org and tick, each imovel read once and asked again only weekly when Vista had nothing; idle=cron
    from app.dependencies import get_scoped_admin_client
    from app.modules.imovel_hub import vendedores_vista
    from app.services.vista_credenciais import adapter_ou_none

    from .repo import SupabaseRepo

    try:
        client = get_scoped_admin_client("social_wiring")
        await rodar_vendedores(client, SupabaseRepo(client), adapter_ou_none, vendedores_vista)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries (each imovel keeps its own state)
        logger.error("pre_venda vendedores: run failed (%s)", type(exc).__name__)


async def rodar_vendedores(client: Any, repo: Any, adapter: Callable[[str], Any], vista: Any, *, agora: Optional[datetime] = None,
                           limite: int = VENDEDORES_POR_RODADA) -> dict[str, int]:
    """The owners of the imoveis that have an open lead and were not brought yet. One failing imovel never stops the others."""
    from app.modules.leads.services import vista_clientes_sync

    agora = agora or datetime.now(timezone.utc)
    tally: Counter[str] = Counter()
    for cfg in await asyncio.to_thread(repo.listar_configs_vigentes):
        if not (cfg.get("conteudo") or {}).get("ativo"):
            continue
        org = str(cfg["org_id"])
        casos = await asyncio.to_thread(repo.casos_abertos, org)
        codigos = await asyncio.to_thread(lambda: vista.pendentes(client, UUID(org), [c.get("imovel_codigo") for c in casos], agora=agora, limite=limite))
        cliente_vista = await asyncio.to_thread(adapter, org) if codigos else None
        if cliente_vista is None:
            continue
        diverg = ambig = 0
        for codigo in codigos:
            try:
                saida = await vista.importar(client, cliente_vista, UUID(org), codigo, agora=agora)
            except Exception as exc:  # noqa: BLE001 -- the imovel's row already says `erro`; the class only: a database error may quote a value
                logger.error("pre_venda vendedores: imovel=%s import failed (%s)", codigo, type(exc).__name__)
                tally["erro"] += 1
                continue
            tally[saida["status"]] += 1
            diverg, ambig = diverg + saida["divergencias"], ambig + saida["ambiguos"]
        if diverg or ambig:
            await asyncio.to_thread(vista_clientes_sync._notificar, UUID(org), diverg, ambig)
    if tally:
        logger.info("pre_venda vendedores: %s", dict(tally))
    return dict(tally)


def configure() -> None:
    seed_scheduler.register(JOB_ENTRADA, entrada, cron=CRON_ENTRADA)
    seed_scheduler.register(JOB_PURGA, purgar_idempotencia, cron=CRON_PURGA)
    seed_scheduler.register(JOB_VENDEDORES, vendedores_do_vista, cron=CRON_VENDEDORES)
