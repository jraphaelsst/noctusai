"""Outbox -- reliable, idempotent, audited writes to systems we do not own (Vista first). An L0 seed organ (no UI, no router).

A domain change that must reach an external destination is ENQUEUED (`obx_mensagens`, idempotent on `idem_key`) together with
why (`motivo`, `autor`, `origem_evento_ref`); a job DRAINS the queue through the destination's `DeliveryHandler` with
retry/backoff and a dead-letter state. The destination's per-org switch OFF keeps messages `retido`; an operation the destination
cannot do is `nao_suportado` and the consumer's callback turns it into human work. Every change is an immutable intent-named event
in `obx_events`, written in the same transaction as the state (`obx_*` RPCs).

    cfg = OutboxConfig(schema="social_wiring")
    sql = outbox_migration(cfg)                                   # -> migrations/0NN_outbox.sql (noctus.dev.render_organ_migration)
    registry = HandlerRegistry([VistaDeliveryHandler(adapter_for_org)])  # noctusai_lib.integrations.vista.outbox_handler
    svc = OutboxService(build_outbox_store(cfg, supabase_client=admin), cfg, registry,
                        switch=lambda org, destino, op: vista_escrita_ativa(org) and op in operacoes_permitidas(org),
                        on_nao_suportado=lambda m: abrir_demanda_lancar_no_vista(m))   # returns the demand ref
    svc.enfileirar(org, destino="vista", operacao="imoveis.atualizar", payload={...}, idem_key=f"imovel:{id}:v{n}",
                   motivo="proprietário confirmou o valor", autor="Julia", origem_evento_ref=f"imovel_historico:{ev_id}")
    await svc.drenar(limite=50)                                   # from a scheduled job
"""
# NOC-REMEDIATE[outbox-organ-registration]: register this organ in noctusai_seed.organs (register_organ(OrganSpec(name="outbox", ...)),
# the line is in the S3 hand-back; the slice may not edit organs.py); destination: the one-agentic-ops orchestrator — 2026-11-30
from .config import DEFAULT_RETRY, OutboxConfig
from .errors import IllegalTransition, MessageNotFound, OutboxError, StatusMismatch
from .guards import outbox_guard_probes
from .handlers import DeliveryHandler, FakeDeliveryHandler, HandlerRegistry
from .service import DestinationSwitch, DrainReport, Enfileirada, MessageHook, OutboxService
from .sql import APPEND_ONLY_TABLES, OUTBOX_MIGRATION_HEADER, OUTBOX_TABLES, outbox_migration
from .store import FakeOutboxLedger, OutboxLedger, OutboxStore, SupabaseOutboxLedger, build_outbox_store, table_specs
from .types import (
    EVENT_KINDS, RESULTADOS, STATUS_ENTREGUE, STATUS_FALHOU, STATUS_MORTA, STATUS_NAO_SUPORTADO, STATUS_PENDENTE, STATUS_RETIDO,
    STATUSES, TRANSITIONS, DeliveryResult, Mensagem,
)

__all__ = [
    "APPEND_ONLY_TABLES", "DEFAULT_RETRY", "DeliveryHandler", "DeliveryResult", "DestinationSwitch", "DrainReport", "EVENT_KINDS",
    "Enfileirada", "FakeDeliveryHandler", "FakeOutboxLedger", "HandlerRegistry", "IllegalTransition", "Mensagem", "MessageHook",
    "MessageNotFound", "OUTBOX_MIGRATION_HEADER", "OUTBOX_TABLES", "OutboxConfig", "OutboxError", "OutboxLedger", "OutboxService",
    "OutboxStore", "RESULTADOS", "STATUSES", "STATUS_ENTREGUE", "STATUS_FALHOU", "STATUS_MORTA", "STATUS_NAO_SUPORTADO",
    "STATUS_PENDENTE", "STATUS_RETIDO", "StatusMismatch", "SupabaseOutboxLedger", "TRANSITIONS", "build_outbox_store",
    "outbox_guard_probes", "outbox_migration", "table_specs",
]
