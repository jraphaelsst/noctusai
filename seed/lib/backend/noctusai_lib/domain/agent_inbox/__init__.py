"""Agent inbox -- the durable foundation of ALWAYS-ON agents: the agent sleeps, an event wakes ONE run, the run may end by sending
nothing. An L0 seed organ (no UI, no router: the host exposes endpoints and schedules the dispatcher).

An inbox is `(org_id, agent_key, subject_key)`. `receive` stores an event (message | timer | alert | approval), idempotent on
`(agent, source, source_id)`; an event past the hop limit is stored `refused`. `claim` takes ALL the pending events of one inbox
under a lease with a fencing generation (at most one live run per inbox; a stale generation is refused; an expired lease makes
the events claimable again, `dead` after N attempts). Every run ends with exactly one outcome -- `send` (a draft + an outbox
idempotency key derived from the run) | `quiet` (a normal success) | `needs_approval` (stored with an expiry; the decision returns as
an `approval` event; a late or expired one never sends) | `failed` -- and a required reason. Timers are one-shot, set and cancelled
by the agent; due ones become events `timer_id@due_time`. A master switch per (org, agent) defaults OFF and a daily run cap bounds
cost. Every change is an immutable intent-named event in `ain_events`, written in the same transaction as the state.

Reused, not reimplemented: recurring schedules are `routines`; delivery is the `outbox` (`OutboxSendSink`); approval decisions are
`approvals`. The agent handler and the `SendDecider` are separate seams; the safe default decider stays quiet.

Save first, think later: `receive` commits the event and returns; the caller acknowledges its source only afterwards. The database
insert is the ONLY deduplication (no Redis or in-memory claim ahead of it: a crash between that claim and the save would make the
source's retry look like a duplicate and lose the event), and `receive` makes no AI call, transcription or download -- raw media is
stored as a reference and resolved by the run. Dead events are listed (`dead_events`) and put back by a named actor with a reason
(`requeue_dead`). After a run ends a person rates it (`record_feedback`: useful | not_useful | edited, `quiet` included) and
`report` returns, per agent and period, runs, outcome counts and feedback counts.

    cfg = AgentInboxConfig(schema="social_wiring")
    sql = agent_inbox_migration(cfg)                          # -> migrations/0NN_agent_inbox.sql (noctus.dev.render_organ_migration)
    svc = AgentInboxService(build_agent_inbox_store(cfg, supabase_client=admin), cfg, approvals=approval_service,
                            decider=MyDecider(), sink=OutboxSendSink(outbox_service, destino="whatsapp", operacao="mensagens.enviar"))
    svc.set_switch(org, "watch", True, actor=user, reason="pilot on")        # default OFF
    svc.receive(org, "watch", subject, kind="alert", source="platform", source_id=alert_id, payload={...})
    svc.run_next(my_handler, worker_id="w1")                  # from the scheduled dispatcher; also: fire_due_timers(), sweep()
"""
from .config import AgentInboxConfig
from .decider import (
    ClaimedRun, FakeSendDecider, HandlerResult, InboxEvent, QuietSendDecider, SendDecider, SendDecision,
)
from .errors import (
    AgentInboxError, ApprovalNotFound, HopLimitReached, LeaseLost, PayloadTooLarge, LedgerInvalid, PepperRequired, RunAlreadyFinished, RunNotFound, SendNotAllowed, SourceConflict, SwitchOff, TimerCapReached,
    TimerLabelReused, TimerNotFound,
)
from .guards import agent_inbox_guard_probes
from .service import (
    AgentInboxService, DecisionResult, ErasureReport, FinishReport, ResolvedSend, Resolution, PERMANENT_REFUSALS, Handler, ReceiveResult, RunContext, RunReport, TickReport,
)
from .delivery import AgentSendDelivery, ProviderNotSent, ProviderRefused, ProviderUncertain
from .sink import FakeSendSink, OutboxSendSink, SendSink
from .sql import AGENT_INBOX_MIGRATION_HEADER, AGENT_INBOX_TABLES, APPEND_ONLY_TABLES, agent_inbox_migration
from .store import (
    AgentInboxStore, FakeInboxLedger, InboxLedger, SupabaseInboxLedger, build_agent_inbox_store, erasure_request_problem, table_specs,
)
from .types import (
    APPROVAL_SUBJECT_KIND, EVENT_KINDS, FINISH_OUTCOMES, LIFECYCLE_EVENTS, OUTCOMES, RATINGS, send_idem_key, timer_source_id,
)

__all__ = [
    "AGENT_INBOX_MIGRATION_HEADER", "AGENT_INBOX_TABLES", "APPEND_ONLY_TABLES", "APPROVAL_SUBJECT_KIND", "AgentInboxConfig",
    "AgentInboxError", "AgentInboxService", "ErasureReport", "ResolvedSend", "Resolution", "PERMANENT_REFUSALS", "AgentSendDelivery", "ProviderNotSent", "ProviderRefused", "ProviderUncertain", "AgentInboxStore", "ApprovalNotFound", "HopLimitReached", "SourceConflict", "ClaimedRun", "DecisionResult", "EVENT_KINDS",
    "FINISH_OUTCOMES", "FakeInboxLedger", "FakeSendDecider", "FakeSendSink", "FinishReport", "Handler", "HandlerResult", "InboxEvent",
    "InboxLedger", "LIFECYCLE_EVENTS", "LeaseLost", "LedgerInvalid", "PepperRequired", "OUTCOMES", "OutboxSendSink", "QuietSendDecider", "RATINGS",
    "ReceiveResult", "PayloadTooLarge", "TickReport", "RunAlreadyFinished", "RunContext", "RunNotFound", "RunReport", "SendDecider", "SendDecision", "SendNotAllowed", "SwitchOff",
    "SendSink", "SupabaseInboxLedger", "TimerCapReached", "TimerNotFound", "agent_inbox_guard_probes", "agent_inbox_migration",
    "build_agent_inbox_store", "erasure_request_problem", "send_idem_key", "table_specs", "timer_source_id",
]
