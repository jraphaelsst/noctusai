"""Notification dispatch -- a product's NOTIFICATIONS AGENT sends scheduled notices to its internal staff.

The organ every product's notifications agent runs on (social-wiring first; each product declares its own catalog and
sender agent). Product-agnostic; the host supplies the catalog, the WhatsApp line resolver and the recipient source.

    cfg = NotificationDispatchConfig(schema="social_wiring", product="social-wiring", sender_agent_key="notificacoes-sw")
    catalogo = CatalogoNotificacoes("social-wiring", [TipoNotificacao(...), ...]); catalogo.declarar_no_core()
    store = build_notification_store(cfg, supabase_client=admin)
    scheduler = NotificationScheduler(cfg, catalogo, store)             # the seam host features call
    scheduler.agendar(org, Principal.user(uid), quando, "agenda.lembrete", Ref("agenda_evento", ev_id), ["whatsapp"])
    dispatcher = NotificationDispatcher(cfg, catalogo, store, channels=make_channels(whatsapp_client_for_org=...),
                                        policy=MembershipRecipientPolicy(core_client))
    await dispatcher.processar()                                       # the job body

* catalog as DATA (`TipoNotificacao`: tipo, description, allowed channels, one pt-BR template per channel, default on/off,
  audience) -- every tipo is also a kind on core's owner catalog (switch + send ledger).
* per-principal preferences (channels, quiet hours, E.164 WhatsApp, email, opted-out tipos) + a per-org kill switch
  (`desligado | somente_dono | equipe`, default `somente_dono`).
* idempotent scheduling, a lease-based claim, retry with backoff for the failed channels only, per-org/channel pacing.
* composition seam: `TemplateComposer` (default, deterministic) or `DelegatingComposer` (the notifications agent writes).
* append-only events for every step (measurement: delivery rate per tipo/channel, time-to-send, suppression reasons).
KB § PATTERNS/backend/notification-dispatch-organ.md.
"""
from .catalog import CatalogoNotificacoes
from .channels import Channel, DigestEmailChannel, FakeChannel, WahaWhatsAppChannel, make_channels
from .composer import Composer, DelegatingComposer, PedidoComposicao, TemplateComposer
from .config import NotificationDispatchConfig
from .dispatcher import NotificationDispatcher, RelatorioDespacho, preferencias_de
from .errors import ComposicaoFalhou, EnvioFalhou, InvalidState, LeaseLost, NotificationError, NotificationNotFound
from .guards import notification_dispatch_guard_probes
from .policy import FakeRecipientPolicy, MembershipRecipientPolicy, RecipientPolicy, fim_do_silencio
from .scheduler import Actor, NotificationScheduler, idem_key_padrao
from .sql import NOTIFICATION_DISPATCH_MIGRATION_HEADER, notification_dispatch_migration
from .store import (
    FakeNotificationLedger, NotificationLedger, NotificationStore, SupabaseNotificationLedger, build_notification_store,
)
from .types import (
    CANAIS, CANAL_EMAIL, CANAL_WHATSAPP, EVENTOS, MODO_DESLIGADO, MODO_EQUIPE, MODO_PADRAO, MODO_SOMENTE_DONO, MODOS, STATUSES,
    ConfigOrg, Mensagem, Preferencias, Principal, Ref, Template, TipoNotificacao,
)

__all__ = [
    "Actor", "CANAIS", "CANAL_EMAIL", "CANAL_WHATSAPP", "CatalogoNotificacoes", "Channel", "ComposicaoFalhou", "Composer",
    "ConfigOrg", "DelegatingComposer", "DigestEmailChannel", "EVENTOS", "EnvioFalhou", "FakeChannel", "FakeNotificationLedger",
    "FakeRecipientPolicy", "InvalidState", "LeaseLost", "MODOS", "MODO_DESLIGADO", "MODO_EQUIPE", "MODO_PADRAO",
    "MODO_SOMENTE_DONO", "MembershipRecipientPolicy", "Mensagem", "NOTIFICATION_DISPATCH_MIGRATION_HEADER",
    "NotificationDispatchConfig", "NotificationDispatcher", "NotificationError", "NotificationLedger", "NotificationNotFound",
    "NotificationScheduler", "NotificationStore", "PedidoComposicao", "Preferencias", "Principal", "RecipientPolicy", "Ref",
    "RelatorioDespacho", "STATUSES", "SupabaseNotificationLedger", "Template", "TemplateComposer", "TipoNotificacao",
    "WahaWhatsAppChannel", "build_notification_store", "fim_do_silencio", "idem_key_padrao", "make_channels",
    "notification_dispatch_guard_probes", "notification_dispatch_migration", "preferencias_de",
]
