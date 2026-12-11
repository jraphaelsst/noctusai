"""The two scheduled lead reports, as seed-scheduler cron jobs (timezone America/Sao_Paulo):

* ``leads_relatorio_semanal`` — Monday 07:00, the PREVIOUS week (Mon..Sun).
* ``leads_relatorio_mensal``  — day 1, 07:00, the PREVIOUS calendar month.

Each pass walks the orgs that switched that kind ON (``lead_relatorio_config``; ships OFF, so a fresh deploy sends nothing), generates
the run (idempotent per org/kind/period — a restart or a misfire re-fires into the existing run and delivers nothing twice) and
delivers it. One org's failure never stops the next, and nothing raises out of a job. ``executar`` is the testable core: the clock,
the client, the reads and the delivery seams are all arguments.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.api import scheduler as seed_scheduler

from app.modules.leads.relatorios import entrega as entrega_mod
from app.modules.leads.relatorios import periodos, servico
from app.modules.leads.relatorios.fonte import FonteSupabase

logger = logging.getLogger(__name__)

JOB_SEMANAL, CRON_SEMANAL = "leads_relatorio_semanal", "0 7 * * 1"
JOB_MENSAL, CRON_MENSAL = "leads_relatorio_mensal", "0 7 1 * *"
_FLAG = {"semanal": "semanal_ativo", "mensal": "mensal_ativo"}
_PERIODO = {"semanal": periodos.semana_anterior, "mensal": periodos.mes_anterior}


def _client() -> Any:
    from app.modules.leads.deps import get_leads_client

    return get_leads_client()


def orgs_ligadas(client: Any, kind: str) -> list[str]:
    rows = client.table("lead_relatorio_config").select("org_id").eq(_FLAG[kind], True).execute().data or []
    return sorted({str(r["org_id"]) for r in rows})


async def executar(
    kind: str, *, client: Any, agora: Optional[datetime] = None,
    fonte_factory: Callable[[Any], FonteSupabase] = FonteSupabase,
    deps_factory: Callable[[], entrega_mod.EntregaDeps] = entrega_mod.entrega_padrao,
) -> dict[str, Any]:
    """One pass for ``kind``. Returns ``{org_id: "gerado" | "ja_existia" | "erro"}`` (logs / tests)."""
    hoje = periodos.hoje_sp(agora or datetime.now(timezone.utc))
    de, ate = _PERIODO[kind](hoje)
    out: dict[str, Any] = {}
    for org in orgs_ligadas(client, kind):
        try:
            org_id = UUID(org)
            run, criado = servico.gerar(client, fonte_factory(client), org_id, kind, de, ate, origem="agendado")
            if criado:
                await entrega_mod.entregar(client, org_id, run, servico.ler_config(client, org_id), deps_factory())
            out[org] = "gerado" if criado else "ja_existia"
        except Exception:  # noqa: BLE001 -- one org never stops the next; the failure is logged loud
            logger.exception("leads relatorio %s: failed for org=%s", kind, org)
            out[org] = "erro"
    return out


async def run_semanal() -> None:
    # poll-budget: cron weekly (Mon 07:00); 1 call/tick when no org has it on (config select); worst 52/year idle; per org ~12 reads (views, 3 windows) + 2 writes + the sends; idle=cron
    try:
        logger.info("leads relatorio semanal: %s", await executar("semanal", client=_client()))
    except Exception:  # noqa: BLE001 - a scheduler job must not die
        logger.exception("leads relatorio semanal: run failed")


async def run_mensal() -> None:
    # poll-budget: cron monthly (day 1, 07:00); 1 call/tick when no org has it on (config select); worst 12/year idle; per org ~12 reads (views, 3 windows) + 2 writes + the sends; idle=cron
    try:
        logger.info("leads relatorio mensal: %s", await executar("mensal", client=_client()))
    except Exception:  # noqa: BLE001 - a scheduler job must not die
        logger.exception("leads relatorio mensal: run failed")


def configure(*, scheduler: Any = None) -> None:
    """Register both jobs on the seed scheduler. Idempotent. An hour of grace: a deploy restarting the container at 07:00 must not
    skip the owner's report (the run is idempotent, so a late fire never doubles it)."""
    sched = scheduler or seed_scheduler
    sched.register(JOB_SEMANAL, run_semanal, cron=CRON_SEMANAL, misfire_grace_time=3600)
    sched.register(JOB_MENSAL, run_mensal, cron=CRON_MENSAL, misfire_grace_time=3600)
    logger.info("leads relatorios scheduler configured: semanal %r, mensal %r", CRON_SEMANAL, CRON_MENSAL)


__all__ = ["JOB_SEMANAL", "JOB_MENSAL", "CRON_SEMANAL", "CRON_MENSAL", "configure", "executar", "orgs_ligadas"]
