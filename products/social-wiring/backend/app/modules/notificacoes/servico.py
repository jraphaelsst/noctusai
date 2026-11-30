"""Social Wiring's notifications agent, wired: the seed `notification_dispatch` organ over SW's schema, Julia's WAHA line,
the seed email integration and core's memberships.

    from app.modules.notificacoes.servico import get_notification_scheduler, Principal, Ref
    get_notification_scheduler().agendar(org_id, Principal.user(uid), quando, "agenda.lembrete",
                                         Ref("agenda_evento", ev_id), ["whatsapp", "email"],
                                         contexto={"titulo": ..., "quando": "hoje às 14:00"})

The scheduler is THE seam the agenda / tasks / demandas slices call (cancel + reschedule on the same object). Sending happens
only in the dispatcher job (`job.py`). WhatsApp leaves from the org's own line (`julia_linha.linha_da_org`: Julia's line);
the recipients are the org's internal staff (core `org_memberships`), never a lead or a customer.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Optional

from noctusai_lib.domain.notification_dispatch import (
    Actor,
    NotificationDispatchConfig,
    NotificationDispatcher,
    NotificationScheduler,
    NotificationStore,
    MembershipRecipientPolicy,
    Principal,
    Ref,
    build_notification_store,
    make_channels,
)

from app.modules.notificacoes.catalogo import CATALOGO, PRODUCT, SCHEMA, SENDER_AGENT_KEY
from app.modules.notificacoes.wake import wake_dispatcher

logger = logging.getLogger(__name__)

CFG = NotificationDispatchConfig(schema=SCHEMA, product=PRODUCT, sender_agent_key=SENDER_AGENT_KEY)

_store_override: Optional[NotificationStore] = None


def configurar_store(store: Optional[NotificationStore]) -> None:
    """DI seam (tests, scripts): install a store; None restores the Supabase one."""
    global _store_override
    _store_override = store


def get_store() -> NotificationStore:
    if _store_override is not None:
        return _store_override
    from app.dependencies import get_scoped_admin_client

    return build_notification_store(CFG, supabase_client=get_scoped_admin_client(SCHEMA))


def get_notification_scheduler() -> NotificationScheduler:
    """The seam host features call to schedule / cancel / reschedule (wakes the dispatcher on a new row)."""
    return NotificationScheduler(CFG, CATALOGO, get_store(), on_agendada=wake_dispatcher)


def _whatsapp_client_for_org(org_id: str) -> Any:
    """Julia's line of the org (raises `SemLinha` / `LinhaAmbigua` -> a named, retryable delivery failure)."""
    from noctusai_lib.integrations.whatsapp import get_whatsapp_client

    from app.services.julia_linha import linha_da_org

    return linha_da_org(org_id).waha_client(get_whatsapp_client)


def _core_client() -> Any:
    from app.dependencies import get_core_client

    return get_core_client()


def build_dispatcher(*, store: Optional[NotificationStore] = None,
                     whatsapp_client_for_org: Callable[[str], Any] = _whatsapp_client_for_org,
                     core_client: Callable[[], Any] = _core_client, **kw: Any) -> NotificationDispatcher:
    return NotificationDispatcher(
        CFG, CATALOGO, store or get_store(),
        channels=make_channels(whatsapp_client_for_org=whatsapp_client_for_org),
        policy=MembershipRecipientPolicy(core_client), **kw,
    )


__all__ = [
    "Actor", "CFG", "Principal", "Ref", "build_dispatcher", "configurar_store", "get_notification_scheduler", "get_store",
]
