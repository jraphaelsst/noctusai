"""`AgentInboxService` -- the always-on agent loop: events in, one batched run, one recorded outcome.

    receive(...)        SAVE FIRST, THINK LATER: store an event (idempotent on (agent, source, source_id)); a hop above the limit is stored refused
    claim / run_next    take the next batch of one inbox (bounded in events and bytes) under a lease + fencing generation; at most one live run per inbox
    finish / fail       end the run with ONE outcome (send | quiet | needs_approval | failed) + a required reason
    set_timer / ...     one-shot follow-ups the agent sets and cancels; due ones become inbox events (`timer_id@due_time`)
    decide_approval     a human decision comes back as an `approval` event that starts a new run; late or expired never sends
    set_switch          the master switch per (org, agent), default OFF, every change recorded with actor and reason
    dead_events / requeue_dead   dead events are listed and put back by a NAMED actor with a reason (recorded), never only terminal
    record_feedback / report     a person rates a finished run (useful | not_useful | edited, also for quiet); one read per agent and period

Save first, think later: `receive` commits the event to the database and returns; the caller may acknowledge its source only after it
returns. That insert (the unique key on (org, agent, source, source_id)) is the ONLY deduplication: there is no Redis or in-memory
claim ahead of it (a crash between such a claim and the save would make the source's retry look like a duplicate and lose the
event), and `receive` makes no AI call, transcription or download. Raw media is stored as a reference and resolved by the run.

The agent handler and the `SendDecider` are separate seams (`decider.py`); delivery is the outbox (`sink.py`), approval decisions
are the approvals organ, recurring schedules are `routines`. Nothing here sends, schedules or approves by itself.
"""
from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

from noctusai_lib.domain.approvals import ApprovalError, ApprovalService
from noctusai_lib.domain.approvals.types import STATUS_PENDING as APPROVAL_STATUS_PENDING

from .config import AgentInboxConfig
from .decider import ClaimedRun, HandlerResult, InboxEvent, QuietSendDecider, SendDecider, SendDecision
from .errors import (
    HopLimitReached, LeaseLost, LedgerInvalid, MOTIVO_OBRIGATORIO, TimerLabelReused, SourceConflict, RASCUNHO_OBRIGATORIO, AgentInboxError, SendNotAllowed, SwitchOff, conflict, invalid,
)
from .sink import SendSink
from .store import (
    T_APPROVALS, T_EVENTS_IN, T_INBOXES, T_LOG, T_RUNS, T_SWITCHES, T_TIMERS, AgentInboxStore, erasure_request_problem, iso, parse_ts,
)
from .types import (
    APPROVAL_PENDING, APPROVAL_SUBJECT_KIND, DECISION_APPROVED, DECISION_REJECTED, EV_DEAD, EV_PENDING, EVENT_KINDS, OUTCOME_FAILED, OUTCOME_QUIET, RATINGS, RESERVED_KINDS, RESERVED_SOURCES, SEND_APPROVAL, SEND_MODES,
    SEND_QUIET,
    SOURCE_PATTERN, ERASED_PREFIX, ERASURE_DEFAULT_REASON, EV_ERASED, OUTCOME_NEEDS_APPROVAL, OUTCOME_SEND, TIMER_ACTIVE,
)

logger = logging.getLogger(__name__)

_IN_CHUNK = 100
_AGENT = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
_SOURCE = re.compile(SOURCE_PATTERN)
_UNSET: Any = object()
Clock = Callable[[], datetime]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class ReceiveResult:
    """`created` False = a repeat (the stored event is returned, nothing woke). `wake` = the inbox has new work to run."""

    event: dict
    created: bool
    wake: bool


@dataclass(frozen=True)
class FinishReport:
    run: dict
    outcome: str
    changed: bool
    idem_key: Optional[str]
    approval: Optional[dict]
    more_pending: bool
    enqueued: bool


@dataclass(frozen=True)
class RunReport:
    """What `run_next` did: `status` is finished | failed | held | lease_lost, or `claim_failed` (the claim itself raised: `run` is None)."""

    status: str
    run: Optional[ClaimedRun]
    outcome: Optional[str] = None
    reason: Optional[str] = None
    finish: Optional[FinishReport] = None


@dataclass(frozen=True)
class TickReport:
    """What one dispatcher pass did."""

    timers_fired: int
    sweep: dict
    sends_enqueued: int
    sends_expired: int
    runs: tuple[RunReport, ...]
    errors: tuple[str, ...] = ()  # "<step>:<ExceptionType>" of every step of the pass that failed (each also logged with its traceback)


@dataclass(frozen=True)
class ResolvedSend:
    """What the outbox's delivery handler may send for one run: asked at DELIVERY time (`resolve_send`), never copied into the outbox."""

    run_id: str
    agent_key: str
    subject_key: str
    draft: dict
    hop: int
    correlation_id: Optional[str]
    idem_key: str = ""


#: refusals that can never become a yes (the run is erased / expired / stale / not a send); the others may change when a switch or an approval does
PERMANENT_REFUSALS = ("erased", "expired", "too_old", "not_a_send")


@dataclass(frozen=True)
class Resolution:
    """The answer of `resolve`: `send` (the content) or `reason` (why not). `permanent` tells a delivery handler whether to give up."""

    send: Optional[ResolvedSend]
    reason: Optional[str]

    @property
    def permanent(self) -> bool:
        return self.reason in PERMANENT_REFUSALS


@dataclass(frozen=True)
class ErasureReport:
    """What one `erase_subject` call did, RETURNED to the caller and kept nowhere in the organ: the counts (also per agent in `by_agent`)
    and the request reference the caller passed are the HOST's own record of the request. The organ stores neither: a reference or a count
    on the one `subject_erased` event would lead from a request to one stand-in. `found` False = nothing was stored under that subject (or
    it was all erased before): nothing was written, so repeating a request is safe and leaves no record. No id of any erased row is
    returned or kept; only what the HOST copied elsewhere is the host's to erase."""

    request_ref: str
    found: bool
    inboxes: int
    events: int
    runs: int
    approvals: int
    timers: int
    log_rows: int
    runs_fenced: int
    sends_stopped: int
    approvals_closed: int
    timers_cancelled: int
    by_agent: dict


@dataclass(frozen=True)
class DecisionResult:
    accepted: bool
    status: str
    reason: Optional[str]
    approval: dict
    event: Optional[dict] = None


class RunContext:
    """What a handler sees: the claimed run and the three things it may do while it works (heartbeat, set and cancel timers)."""

    def __init__(self, service: "AgentInboxService", run: ClaimedRun) -> None:
        self._svc, self.run = service, run
        self._labels: dict[str, tuple[datetime, str]] = {}  # label -> (due time, timer id) of what the ledger ACCEPTED in this run
        self._gone: set[str] = set()  # timers cancelled (or found already fired) in this run: a later set never matches them

    @property
    def events(self) -> tuple[InboxEvent, ...]:
        return self.run.events

    def heartbeat(self) -> None:
        """Extend the lease. Raises `LeaseLost` when a newer generation owns the inbox: stop working."""
        self._svc.heartbeat(self.run)

    def set_timer(self, label: str, due_at: datetime, payload: Optional[Mapping[str, Any]] = None) -> dict:
        """Set a one-shot timer. Labels are unique within a run: the same label again with ANOTHER due time is a real second reminder and
        raises `TimerLabelReused` (on every attempt of the run, so a retry cannot turn it into a silent loss); with the same due time it is
        the same timer."""
        due, key = parse_ts(due_at), (label.strip() if isinstance(label, str) else label)
        if key in self._labels and self._labels[key][0] != due:
            raise TimerLabelReused()
        timer = self._svc.set_timer(self.run.org_id, self.run.agent_key, self.run.subject_key, label, due_at, payload=payload,
                                    actor=self.run.worker_id, from_run=self.run, exclude_timer_ids=sorted(self._gone))
        self._labels[key] = (due, str(timer["id"]))  # only what the ledger accepted: a refused set does not use the label up
        return timer

    def cancel_timer(self, timer_id: str) -> dict:
        """Cancel a timer of THIS inbox, under this run's generation (a stale run, or another inbox's timer, is refused)."""
        out = self._svc.cancel_timer(self.run.org_id, timer_id, actor=self.run.worker_id, from_run=self.run)
        # (an unknown id or another inbox's timer raised above and frees nothing) a timer that is now cancelled, or that had already
        # fired, frees its label and is never matched again by a later set of this run
        self._gone.add(str(timer_id))
        self._labels = {k: v for k, v in self._labels.items() if v[1] != str(timer_id)}
        return out


class Handler(Protocol):
    def __call__(self, ctx: RunContext) -> HandlerResult: ...


def _as_event(row: Mapping[str, Any]) -> InboxEvent:
    return InboxEvent(id=row["id"], kind=row["kind"], source=row["source"], source_id=row["source_id"], payload=row.get("payload") or {},
                      hop=int(row["hop"]), attempts=int(row["attempts"]), received_at=str(row["received_at"]),
                      correlation_id=row.get("correlation_id"))


def _uuid_or_none(value: Optional[str]) -> Optional[str]:
    try:
        return str(uuid.UUID(str(value))) if value else None
    except ValueError:
        return None


class AgentInboxService:
    def __init__(self, store: AgentInboxStore, cfg: AgentInboxConfig, *, approvals: ApprovalService,
                 decider: Optional[SendDecider] = None, sink: Optional[SendSink] = None, clock: Clock = _utcnow) -> None:
        self._s, self._cfg, self._approvals = store, cfg, approvals
        self._decider: SendDecider = decider or QuietSendDecider()
        self._sink, self._clock = sink, clock

    # -- plumbing ----------------------------------------------------------------------------------------------------------
    def _row(self, **kw: Any) -> dict:
        return {"now": iso(self._clock()), **kw}

    def _lrow(self, **kw: Any) -> dict:
        """A row for a call that judges leases or expiries: with `lease_clock="db"` (the default) it carries NO `now`, so the database
        clock decides -- a host with a skewed clock can neither extend a lease nor revive an expired approval."""
        return dict(kw) if self._cfg.lease_clock == "db" else self._row(**kw)

    def _retry(self) -> dict:
        c = self._cfg
        return {"base_s": c.retry_backoff_s, "mult": c.retry_multiplier, "max_s": c.retry_max_backoff_s, "jitter": c.retry_jitter}

    def _latest(self, table: str, org_id: str, eq: dict, order: tuple, limit: Optional[int]) -> list[dict]:
        """The newest `limit` rows of a read, returned oldest first: new rows never become unreadable behind old ones."""
        rows = self._s.tables.select(table, org_id, eq=eq, order=[(c, True) for c in order], limit=self._limit(limit))
        return list(reversed(rows))

    def _limit(self, limit: Optional[int]) -> int:
        if limit is None:
            return self._cfg.read_limit
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= self._cfg.max_read_limit:
            raise invalid("limit", f"O limite deve estar entre 1 e {self._cfg.max_read_limit}.")
        return limit

    @staticmethod
    def _check_agent(agent_key: str, subject_key: Optional[str] = None) -> None:
        if not isinstance(agent_key, str) or not _AGENT.match(agent_key):
            raise invalid("agent_key", "Agente inválido.")
        if subject_key is not None and (not isinstance(subject_key, str) or not 1 <= len(subject_key.strip()) <= 200
                                        or subject_key.strip().startswith(ERASED_PREFIX)):
            raise invalid("subject_key", "Assunto inválido.")

    @staticmethod
    def _check_scope(org_id: Optional[str], worker_id: str) -> None:
        """A bug of the caller, refused before anything is claimed: "" is not "any org" (None is), and a run needs a worker."""
        if org_id is not None and (not isinstance(org_id, str) or not org_id.strip()):
            raise ValueError("an empty org id is not 'any org' (pass None for every org)")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("a worker id is required")

    def _run_row(self, run: ClaimedRun, **kw: Any) -> dict:
        row = dict(run_id=run.run_id, generation=run.generation, lease_s=self._cfg.lease_s, max_attempts=self._cfg.max_attempts,
                   retry=self._retry())
        row.update(kw)
        return self._lrow(**row)

    # -- switch ------------------------------------------------------------------------------------------------------------
    def set_switch(self, org_id: str, agent_key: str, enabled: bool, *, actor: Optional[str], reason: str,
                   daily_cap: Any = _UNSET, send_mode: Any = _UNSET) -> dict:
        """Turn the agent on / off for an org (default OFF) and choose what it may do at the end of a run: `send_mode` quiet (default:
        nothing but stay quiet) | approval (send only what an approved decision released) | auto. Recorded with actor and reason;
        `daily_cap` None clears the override."""
        self._check_agent(agent_key)
        if not (reason or "").strip():
            raise AgentInboxError(MOTIVO_OBRIGATORIO, "Informe o motivo da alteração.", 422, field="reason")
        if send_mode is not _UNSET and send_mode not in SEND_MODES:
            raise invalid("send_mode", "Modo de envio inválido.")
        extra = {} if daily_cap is _UNSET else {"daily_cap": daily_cap}
        if send_mode is not _UNSET:
            extra["send_mode"] = send_mode
        return self._s.ledger.switch_set(org_id, self._row(agent_key=agent_key, enabled=bool(enabled), actor=actor, reason=reason, **extra))

    def is_enabled(self, org_id: str, agent_key: str) -> bool:
        rows = self._s.tables.select(T_SWITCHES, org_id, eq={"agent_key": agent_key})
        return bool(rows and rows[0]["enabled"])

    # -- events in ---------------------------------------------------------------------------------------------------------
    def receive(self, org_id: str, agent_key: str, subject_key: str, *, kind: str, source: str, source_id: str,
                payload: Optional[Mapping[str, Any]] = None, hop: int = 0, correlation_id: Optional[str] = None,
                causation_id: Optional[str] = None) -> ReceiveResult:
        """Store an event. A repeat of (agent, source, source_id) returns the stored one and wakes nothing. A hop above the limit is
        stored `refused`. Storing never depends on the switch: events are kept while the agent is off."""
        self._check_agent(agent_key, subject_key)
        if kind not in EVENT_KINDS or kind in RESERVED_KINDS:
            raise invalid("kind", "Tipo de evento inválido.")
        if not isinstance(source, str) or not _SOURCE.match(source.strip()) or source.strip() in RESERVED_SOURCES:
            raise invalid("source", "A origem deve ser um código curto (letras minúsculas, números, _ . -).")
        if not isinstance(source_id, str) or not 1 <= len(source_id.strip()) <= 300:
            raise invalid("source_id", "Identificador de origem inválido.")
        if isinstance(hop, bool) or not isinstance(hop, int) or hop < 0:
            raise invalid("hop", "O contador de saltos deve ser um inteiro não negativo.")
        try:
            out = self._s.ledger.receive(org_id, self._row(
                agent_key=agent_key, subject_key=subject_key, kind=kind, source=source, source_id=source_id,
                payload=dict(payload or {}), hop=hop, max_hop=self._cfg.max_hop, max_payload_bytes=self._cfg.max_payload_bytes,
                correlation_id=correlation_id, causation_id=causation_id, pepper=self._cfg.tombstone_pepper,
                pepper_prev=self._cfg.tombstone_pepper_previous))
        except SourceConflict as exc:
            raise conflict("origem_em_conflito", "Esta origem já registrou este identificador para outro assunto.") from exc
        except LedgerInvalid as exc:
            if not self._cfg.tombstone_pepper:  # the org has erased source ids and this host gave no secret: nothing can be told apart
                raise AgentInboxError("tombstone_pepper_ausente", "Configure tombstone_pepper: esta organização já apagou dados.", 500) from exc
            raise
        if out.get("erased"):  # an erased source id coming again: never stored, never run
            return ReceiveResult({"status": EV_ERASED, "agent_key": agent_key, "source": source.strip(), "source_id": source_id.strip()}, False, False)
        return ReceiveResult(out["event"], bool(out["created"]), bool(out["wake"]))

    # -- timers ------------------------------------------------------------------------------------------------------------
    def set_timer(self, org_id: str, agent_key: str, subject_key: str, label: str, due_at: datetime, *,
                  payload: Optional[Mapping[str, Any]] = None, actor: Optional[str] = None, from_run: Optional[ClaimedRun] = None,
                  exclude_timer_ids: Sequence[str] = ()) -> dict:
        """A one-shot follow-up. Set from inside a run it carries `hop + 1`, so a timer chain stops at the hop limit like any other.
        Recurring schedules are `routines`, not this."""
        self._check_agent(agent_key, subject_key)
        hop = (from_run.hop + 1) if from_run is not None else 0
        fence = {}
        if from_run is not None:
            fence = {"run_id": from_run.run_id, "generation": from_run.generation, "correlation_id": from_run.correlation_id,
                     "causation_id": from_run.events[0].id if from_run.events else None,
                     "causation_ids": [e.id for e in from_run.events], "exclude_ids": [str(i) for i in exclude_timer_ids]}
        try:
            out = self._s.ledger.timer_set(org_id, self._lrow(
                agent_key=agent_key, subject_key=subject_key, label=label, due_at=iso(parse_ts(due_at)), payload=dict(payload or {}),
                hop=hop, max_hop=self._cfg.max_hop, max_timers=self._cfg.max_active_timers, actor=actor,
                max_payload_bytes=self._cfg.max_payload_bytes, **fence))
        except HopLimitReached as exc:
            raise conflict("limite_de_saltos", "O encadeamento de lembretes atingiu o limite de saltos.") from exc
        except LedgerInvalid as exc:
            raise invalid("label", "Informe o rótulo e o horário do lembrete.") from exc
        return out["timer"]

    def cancel_timer(self, org_id: str, timer_id: str, *, actor: Optional[str] = None, from_run: Optional[ClaimedRun] = None) -> dict:
        """Cancel a timer. `changed` False = it had already fired or been cancelled (a cancelled timer never fires). From a run it is
        fenced by the run's generation and limited to the run's own inbox."""
        scope = {}
        if from_run is not None:
            scope = {"run_id": from_run.run_id, "generation": from_run.generation, "agent_key": from_run.agent_key,
                     "subject_key": from_run.subject_key}
        return self._s.ledger.timer_cancel(org_id, self._lrow(timer_id=str(timer_id), actor=actor, **scope))

    def fire_due_timers(self, org_id: Optional[str] = None, *, limit: int = 100) -> list[dict]:
        """Turn due timers into inbox events (any number of dispatchers may call this at once: one event per timer@due)."""
        return self._s.ledger.timers_fire(org_id, self._lrow(limit=limit, max_hop=self._cfg.max_hop))["events"]

    def timers(self, org_id: str, agent_key: str, subject_key: str, *, active_only: bool = True, limit: Optional[int] = None) -> list[dict]:
        eq: dict[str, Any] = {"agent_key": agent_key, "subject_key": subject_key}
        if active_only:
            eq["status"] = TIMER_ACTIVE
        return self._s.tables.select(T_TIMERS, org_id, eq=eq, order=[("due_at", False)], limit=self._limit(limit))

    # -- runs --------------------------------------------------------------------------------------------------------------
    def claim(self, org_id: Optional[str], worker_id: str, *, agent_key: Optional[str] = None) -> Optional[ClaimedRun]:
        """Take the next batch of one inbox (switch on, lease free, under today's per-inbox and per-agent caps): its due pending events,
        oldest first, at most `max_batch_events` and about `max_batch_bytes` of payload, so what is left waits for the next run. An approval
        event is its own batch; an event on its last attempt runs alone, after at most one fresh batch. `org_id` None = any org."""
        out = self._s.ledger.claim(org_id, self._lrow(
            worker_id=worker_id, agent_key=agent_key, lease_s=self._cfg.lease_s, max_attempts=self._cfg.max_attempts,
            default_cap=self._cfg.daily_run_cap, agent_default_cap=self._cfg.agent_daily_run_cap,
            max_batch_events=self._cfg.max_batch_events, max_batch_bytes=self._cfg.max_batch_bytes, cap_margin=self._cfg.claim_cap_margin,
            max_event_age_s=self._cfg.max_event_age_s, retry=self._retry()))
        if not out.get("claimed"):
            return None
        run = out["run"]
        return ClaimedRun(run_id=run["id"], generation=int(run["generation"]), org_id=run["org_id"], agent_key=run["agent_key"],
                          subject_key=run["subject_key"], worker_id=run["worker_id"], lease_expires_at=parse_ts(run["lease_expires_at"]),
                          hop=int(out.get("hop", 0)), events=tuple(_as_event(e) for e in out["events"]),
                          correlation_id=run.get("correlation_id"))

    def heartbeat(self, run: ClaimedRun) -> datetime:
        """Extend the lease; a stale generation raises `LeaseLost`."""
        return parse_ts(self._s.ledger.heartbeat(run.org_id, self._run_row(run))["lease_expires_at"])

    def finish(self, run: ClaimedRun, decision: SendDecision) -> FinishReport:
        """End the run with the decision's outcome. `send` also hands the draft to the sink (idempotent on the run's key)."""
        if decision.action in (OUTCOME_SEND, OUTCOME_NEEDS_APPROVAL) and not isinstance(decision.draft, dict):
            raise AgentInboxError(RASCUNHO_OBRIGATORIO, "Um envio precisa de um rascunho.", 422, field="draft")
        extra: dict[str, Any] = {}
        if decision.action == OUTCOME_NEEDS_APPROVAL:
            extra = {"approval_ttl_s": decision.approval_ttl_s or self._cfg.approval_ttl_s, "max_approval_ttl_s": self._cfg.max_approval_ttl_s}
        out = self._s.ledger.finish(run.org_id, self._run_row(run, outcome=decision.action, reason=decision.reason, draft=decision.draft,
                                                               summary=decision.summary, max_payload_bytes=self._cfg.max_payload_bytes,
                                                               **extra))
        stored, enqueued = out["run"], False
        if decision.action == OUTCOME_NEEDS_APPROVAL and out.get("approval"):
            self._submit_to_approvals(run.org_id, out["approval"], run.run_id)
        if decision.action == OUTCOME_SEND and stored.get("enqueued_at") is None:
            enqueued = self._enqueue_send(run.org_id, stored)
        return FinishReport(stored, decision.action, bool(out["changed"]), out.get("idem_key"), out.get("approval"),
                            bool(out.get("more_pending")), enqueued)

    def fail(self, run: ClaimedRun, reason: str, *, refund_attempt: bool = False) -> dict:
        """Record the run as failed: its events go back to pending, or dead once their attempts are exhausted. `refund_attempt` gives
        the attempt back and never kills an event (the owner switched the agent off: the batch waits, it is not lost)."""
        extra: dict[str, Any] = {"refund": True} if refund_attempt else {}
        return self._s.ledger.fail(run.org_id, self._run_row(run, reason=reason, **extra))

    def sweep(self, org_id: Optional[str] = None) -> dict:
        """Expire runs whose lease ran out (events released or dead) and approvals past their expiry; each expired approval's mirror in
        the approvals organ is closed (rejected, reason `expired`) so it never stays pending there."""
        out = self._s.ledger.sweep(org_id, self._lrow(max_attempts=self._cfg.max_attempts, retry=self._retry(),
                                                       mirror_limit=self._cfg.mirror_batch))
        closed: dict[str, list[str]] = {}
        for item in out.get("expired", []):  # includes earlier expiries whose mirror close failed: they are retried here
            if self._close_mirror(item["org_id"], item["approval_id"]):
                closed.setdefault(item["org_id"], []).append(item["approval_id"])
        for org, ids in closed.items():
            self._mark_mirrors_closed(org, ids)
        return out

    def run_next(self, handler: Handler, worker_id: str, *, org_id: Optional[str] = None, agent_key: Optional[str] = None) -> Optional[RunReport]:
        """Claim one inbox, run `handler` over its batch, let the injected decider choose send / quiet / needs_approval, record it.
        A handler or decider that raises is recorded as a FAILED run (logged with the traceback), never swallowed. The caller's arguments are
        validated first (a `ValueError` for a bug of the caller); after that any error while claiming is an outage and is reported."""
        self._check_scope(org_id, worker_id)
        try:
            run = self.claim(org_id, worker_id, agent_key=agent_key)
        except Exception as exc:  # noqa: BLE001 - reported, never silent: the dispatcher keeps its loop and the next tick tries again
            logger.exception("agent_inbox.claim_failed worker=%s", worker_id)
            return RunReport("claim_failed", None, OUTCOME_FAILED, f"claim_error:{type(exc).__name__}")
        if run is None:
            return None
        try:
            result = handler(RunContext(self, run))
            decision = self._decider.decide(run, result)
            if decision.action == OUTCOME_SEND and self._sink is None:
                raise RuntimeError("the decider chose send but no SendSink is configured")
        except LeaseLost:
            logger.warning("agent_inbox.lease_lost run=%s generation=%s: the handler stopped", run.run_id, run.generation)
            return RunReport("lease_lost", run)
        except Exception as exc:  # noqa: BLE001 - recorded as a failed run below, with the traceback
            logger.exception("agent_inbox.handler_failed run=%s agent=%s", run.run_id, run.agent_key)
            reason = f"handler_error:{type(exc).__name__}"
            try:
                self.fail(run, reason)
            except LeaseLost:
                return RunReport("lease_lost", run, reason=reason)
            return RunReport("failed", run, OUTCOME_FAILED, reason)
        try:
            decision = self._ask_instead_of_send(run, decision)
            report = self.finish(run, decision)
        except LeaseLost:
            logger.warning("agent_inbox.lease_lost_at_finish run=%s", run.run_id)
            return RunReport("lease_lost", run)
        except SwitchOff:
            return self._hold(run)
        except SendNotAllowed:
            # the mode (quiet by default) or the approval does not allow what the decider chose: end the run quiet, with the reason
            # on record, instead of failing the tick and letting the events die after their attempts
            logger.warning("agent_inbox.send_not_allowed run=%s decision=%s: finished quiet", run.run_id, decision.action)
            try:
                report = self.finish(run, SendDecision(OUTCOME_QUIET, "send_not_allowed"))
            except LeaseLost:
                return RunReport("lease_lost", run)
            except Exception as exc:  # noqa: BLE001 - recorded as a failed run, never escapes the tick
                return self._failed_at_finish(run, exc)
            return RunReport("finished", run, OUTCOME_QUIET, "send_not_allowed", report)
        except Exception as exc:  # noqa: BLE001 - recorded as a failed run, never escapes the tick
            return self._failed_at_finish(run, exc)
        return RunReport("finished", run, decision.action, decision.reason, report)

    def _ask_instead_of_send(self, run: ClaimedRun, decision: SendDecision) -> SendDecision:
        """Approval mode: a `send` for something nobody approved becomes a request for approval with that very draft."""
        if decision.action != OUTCOME_SEND or any(e.kind == "approval" for e in run.events):
            return decision
        rows = self._s.tables.select(T_SWITCHES, run.org_id, eq={"agent_key": run.agent_key})
        if not (rows and rows[0]["enabled"] and rows[0]["send_mode"] == SEND_APPROVAL):
            return decision
        return SendDecision(OUTCOME_NEEDS_APPROVAL, decision.reason, draft=decision.draft, summary=decision.summary,
                            approval_ttl_s=decision.approval_ttl_s)

    def _hold(self, run: ClaimedRun) -> RunReport:
        """The switch went off during the run: nothing is sent and the batch is released with its attempt given back."""
        logger.warning("agent_inbox.switch_off run=%s agent=%s: the batch is released, not lost", run.run_id, run.agent_key)
        try:
            self.fail(run, "switch_off", refund_attempt=True)
        except LeaseLost:
            return RunReport("lease_lost", run)
        except Exception as exc:  # noqa: BLE001 - the lease expiry releases the batch; the tick goes on
            return self._failed_at_finish(run, exc)
        return RunReport("held", run, None, "switch_off")

    def _failed_at_finish(self, run: ClaimedRun, exc: Exception) -> RunReport:
        """Any other error at finish: the run is recorded as failed (its events go back), the tick never dies of it."""
        logger.exception("agent_inbox.finish_failed run=%s agent=%s", run.run_id, run.agent_key)
        reason = f"finish_error:{type(exc).__name__}"
        try:
            self.fail(run, reason)
        except LeaseLost:
            return RunReport("lease_lost", run, reason=reason)
        except Exception:  # noqa: BLE001 - the lease expiry releases the events (sweep); the tick goes on
            logger.exception("agent_inbox.fail_after_finish_error_failed run=%s", run.run_id)
        return RunReport("failed", run, OUTCOME_FAILED, reason)

    # -- sends -------------------------------------------------------------------------------------------------------------
    def _send_allowed(self, org_id: str, run: Mapping[str, Any]) -> bool:
        """Read now: the switch is on and the mode lets this run's draft go. Approval mode hands over only a run released by an
        approval that is still in time; a draft decided before a switch-off or a stricter mode is held, not sent."""
        return bool(self._s.ledger.send_check(org_id, self._lrow(run_id=run["id"]))["allowed"])

    def _enqueue_send(self, org_id: str, run: Mapping[str, Any]) -> bool:
        if self._sink is None:
            raise RuntimeError("a send outcome needs a SendSink")
        if not self._send_allowed(org_id, run):
            logger.warning("agent_inbox.send_held run=%s: the switch is off, or the mode does not release this draft; it stays pending", run["id"])
            return False
        try:
            self._sink.enqueue(org_id, agent_key=run["agent_key"], run_id=run["id"], idem_key=run["idem_key"], hop=int(run.get("hop") or 0))
            if self._s.ledger.mark_enqueued(org_id, self._row(run_id=run["id"])).get("erased"):
                # the subject was erased between the check and the sink: the outbox row is only a reference, and resolving it is refused
                # (the run is erased), so nothing leaves; never counted as sent, never retried
                logger.warning("agent_inbox.send_after_erasure run=%s: the outbox row is a reference and will be refused at delivery", run["id"])
                return False
        except Exception:  # noqa: BLE001 - the send is already on record: it stays in pending_sends and retry_sends hands it over again
            logger.exception("agent_inbox.enqueue_failed run=%s: the send stays pending for retry_sends", run["id"])
            return False
        return True

    def resolve(self, org_id: str, run_id: str) -> Resolution:
        """DELIVERY time, called by the outbox's handler for a message the sink enqueued by reference: the subject and the draft of the
        run, or WHY it must not go (`reason`: permanent = erased | expired | too_old | not_a_send; may change = switch_off | mode_quiet |
        approval_missing). Share-locks the inbox, so an erasure in flight is waited for and one that starts later waits for this call; a
        send older than `send_max_age_s` is refused in every mode. Each release writes a durable `send_resolved` lifecycle event.
        RESOLVING IS NOT CLAIMING: two resolves of one run both succeed, so the provider call must dedupe on the run's idempotency key
        (`ResolvedSend.idem_key`). After it returns, the content is in the caller's hands: an erasure arriving in the instant before the
        provider accepts it cannot recall it (the event records exactly that moment)."""
        out = self._s.ledger.send_check(org_id, self._lrow(run_id=str(run_id), resolve=True, max_age_s=self._cfg.send_max_age_s))
        if not out.get("allowed") or "draft" not in out:
            return Resolution(None, str(out.get("reason") or "not_a_send"))
        return Resolution(ResolvedSend(str(out["run_id"]), out["agent_key"], out["subject_key"], dict(out["draft"] or {}),
                                       int(out.get("hop") or 0), out.get("correlation_id"), str(out.get("idem_key") or f"ain:{out['run_id']}")), None)

    def resolve_send(self, org_id: str, run_id: str) -> Optional[ResolvedSend]:
        """`resolve(...).send`: the content, or None when it must not go (see `resolve` for why)."""
        return self.resolve(org_id, run_id).send

    def pending_sends(self, org_id: str, *, limit: Optional[int] = None) -> list[dict]:
        """Finished `send` runs whose draft has not reached the sink yet (a crash between finish and enqueue) and was not expired."""
        return self._s.tables.select(T_RUNS, org_id, eq={"outcome": OUTCOME_SEND}, is_null=["enqueued_at", "send_expired_at"],
                                     order=[("finished_at", False)], limit=self._limit(limit))

    def held_sends(self, org_id: str, *, limit: Optional[int] = None) -> list[dict]:
        """The pending sends the current switch and mode do not release (switch off, quiet, or approval mode without an approval still
        in time): they stay on record and visible here, never silently dropped."""
        return [r for r in self.pending_sends(org_id, limit=limit) if not self._send_allowed(org_id, r)]

    def retry_sends(self, org_id: Optional[str] = None, *, limit: int = 100) -> int:
        """Hand every un-enqueued send to the sink again, row by row (a row that fails does not stop the others), across all orgs
        (`org_id` None) or one. A send older than `send_max_age_s` is expired (recorded `send_expired`), never sent stale. Returns how many
        were enqueued."""
        return self._retry_sends(org_id, limit)[0]

    def _retry_sends(self, org_id: Optional[str], limit: int) -> tuple[int, int]:
        sent = expired = 0
        for run in self._s.ledger.sends_pending(org_id, self._lrow(limit=limit, max_age_s=self._cfg.send_max_age_s))["runs"]:
            org = run["org_id"]
            try:
                if run.get("too_old"):  # judged by the database, on its own clock
                    self._s.ledger.send_expire(org, self._row(run_id=run["id"], reason="send_too_old"))
                    expired += 1
                elif self._enqueue_send(org, run):
                    sent += 1
            except Exception:  # noqa: BLE001 - one bad row never stops the others; it stays pending for the next tick
                logger.exception("agent_inbox.retry_send_failed run=%s", run.get("id"))
        return sent, expired

    # -- dispatcher --------------------------------------------------------------------------------------------------------
    def tick(self, handler: Handler, worker_id: str, *, org_id: Optional[str] = None, max_runs: int = 20) -> TickReport:
        """One pass of the dispatcher: fire due timers, sweep expired leases and approvals, hand over pending sends, then run claimed
        inboxes until none is left (at most `max_runs`). Meant to be called on a schedule by the host."""
        self._check_scope(org_id, worker_id)
        errors: list[str] = []

        def step(name: str, fn: Callable[[], Any], default: Any) -> Any:
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001 - reported in the TickReport and logged: one failing step never stops the pass
                logger.exception("agent_inbox.tick_step_failed step=%s", name)
                errors.append(f"{name}:{type(exc).__name__}")
                return default

        fired = len(step("fire_due_timers", lambda: self.fire_due_timers(org_id), []))
        swept = step("sweep", lambda: self.sweep(org_id), {"expired_runs": 0, "expired_approvals": 0, "expired": []})
        sent, expired = step("retry_sends", lambda: self._retry_sends(org_id, 100), (0, 0))
        reports: list[RunReport] = []
        for _ in range(max_runs):
            report = self.run_next(handler, worker_id, org_id=org_id)
            if report is None:
                break
            reports.append(report)
            if report.status == "claim_failed":  # a broken database is not hammered max_runs times
                break
        return TickReport(fired, swept, sent, expired, tuple(reports), tuple(errors))

    # -- erasure -----------------------------------------------------------------------------------------------------------
    def erase_subject(self, org_id: str, subject_key: str, *, actor: str, request_ref: str, reason: Optional[str] = None) -> ErasureReport:
        """Erase one person's personal data, across every agent of the org, ONLY because that person (or their representative) asked:
        nothing in this organ deletes or ages out personal data on a timer. In one transaction: the inbox keeps its dates, outcomes and
        counts under a random stand-in key (a later message from the same person opens a NEW inbox); pending events, running runs, active
        timers, open approvals and unsent sends are stopped for good (a run in progress is fenced: its late finish is a `LeaseLost`, writes
        nothing back and sends nothing, and the outbox, which holds a reference only, is refused at delivery); payloads, drafts, summaries,
        decision text, labels, source ids, correlation ids and the free-text reasons of the lifecycle log are emptied; a hash of each erased
        source id is kept so a redelivery is not acted on again; one `subject_erased` event records the actor and the reason code on the DAY only (the
        request reference and the counts are returned to the caller, never stored): no person, no row id.

        `actor` (who carried it out), `request_ref` (the host's own record of the request) and `reason` (default `data_subject_request`) are
        CODES, not prose: a short token, never a name, an address or a phone number in any format, never the subject. A subject that matches
        nothing returns `found=False` and writes nothing. A repeat erases whatever arrived since.

        NOT reached, said plainly: a handler already running holds its batch in memory until it ends (its finish is refused, but it may have
        called out already); content the host copied elsewhere; the payload of ANOTHER subject that mentions this person; content already
        handed to a provider (`send_resolved` records when)."""
        if not isinstance(subject_key, str):
            raise invalid("subject_key", "Assunto inválido.")
        field = {"actor": "Informe quem está apagando os dados.", "actor_code": "Quem apaga deve ser um código curto (ex.: id do usuário), sem dados pessoais.",
                 "subject_key": "Assunto inválido.",
                 "request_ref": "A referência do pedido deve ser um código curto, sem dados pessoais.",
                 "reason": "O motivo deve ser um código curto (ex.: data_subject_request)."}
        problem = erasure_request_problem(subject_key, actor, request_ref, reason)
        if problem:
            raise invalid("actor" if problem.startswith("actor") else problem, field[problem])
        if not self._cfg.tombstone_pepper:
            raise AgentInboxError("tombstone_pepper_ausente", "Configure tombstone_pepper (um segredo do host) antes de apagar dados.", 500)
        out = self._s.ledger.erase_subject(org_id, self._row(subject_key=subject_key, actor=actor, request_ref=request_ref,
                                                              reason=reason or ERASURE_DEFAULT_REASON, pepper=self._cfg.tombstone_pepper))
        return self._erasure_report(request_ref.strip(), out)

    @staticmethod
    def _erasure_report(request_ref: str, out: Mapping[str, Any]) -> ErasureReport:
        keys = ("inboxes", "events", "runs", "approvals", "timers", "log_rows", "runs_fenced", "sends_stopped", "approvals_closed",
                "timers_cancelled")
        return ErasureReport(request_ref, bool(out.get("found", True)), *(int(out[k]) for k in keys), dict(out.get("by_agent") or {}))

    # -- approvals ---------------------------------------------------------------------------------------------------------
    def _submit_to_approvals(self, org_id: str, approval: Mapping[str, Any], run_id: str) -> None:
        self._approvals.submit(org_id, APPROVAL_SUBJECT_KIND, approval["id"], 1, note="agent inbox")  # codes and ids only, never text of the person

    def decide_approval(self, org_id: str, approval_id: str, *, approve: bool, actor_id: str,
                        reason: Optional[str] = None) -> DecisionResult:
        """THE entry point of a human decision (the approvals organ is only a mirror of it, never a second way in). `actor_id` is
        required: a decision names who made it. In time: recorded, mirrored in the approvals organ, and an `approval` event starts a new
        run. Late or expired: ignored (recorded) and the mirror is closed, so it can never lead to a send. A repeat changes nothing."""
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise invalid("actor_id", "Informe quem está decidindo.")
        decision = DECISION_APPROVED if approve else DECISION_REJECTED
        if not approve and not (reason or "").strip():
            raise AgentInboxError(MOTIVO_OBRIGATORIO, "Informe o motivo da rejeição.", 422, field="reason")
        out = self._s.ledger.approval_decide(org_id, self._lrow(approval_id=str(approval_id), decision=decision, actor=actor_id,
                                                                 reason=reason, max_hop=self._cfg.max_hop))
        approval = out["approval"]
        if approval["status"] == "decided":
            self._record_audit(org_id, approval)
        elif approval["status"] == "expired" and self._mirror_may_close(approval) and self._close_mirror(org_id, approval["id"]):
            self._mark_mirrors_closed(org_id, [approval["id"]])
        return DecisionResult(bool(out["accepted"]), out["status"], out.get("reason"), approval, out.get("event"))

    def _record_audit(self, org_id: str, approval: Mapping[str, Any]) -> None:
        """Mirror the decision into the approvals organ (the decision audit). Heals a missing submit or decision on a repeat."""
        self._submit_to_approvals(org_id, approval, approval["run_id"])
        state = self._approvals.state(org_id, APPROVAL_SUBJECT_KIND, approval["id"])
        if state.status != APPROVAL_STATUS_PENDING:
            return
        actor = _uuid_or_none(approval.get("decided_by"))
        try:
            if approval["decision"] == DECISION_APPROVED:
                self._approvals.approve(org_id, APPROVAL_SUBJECT_KIND, approval["id"], 1, actor_id=actor, note=approval.get("decided_by"))
            else:
                # the decision text stays in the organ (erasable); the mirror gets a code, never the words
                self._approvals.reject(org_id, APPROVAL_SUBJECT_KIND, approval["id"], 1, actor_id=actor, motivo="rejected",
                                       note=approval.get("decided_by"))
        except ApprovalError:
            logger.exception("agent_inbox.approvals_audit_failed approval=%s", approval["id"])
            raise

    def _mirror_may_close(self, approval: Mapping[str, Any]) -> bool:
        """An approval the erasure closed early keeps its mirror open until its ORIGINAL expiry: closing it at the decision's time would
        stamp a moment of the erasure's neighbourhood on the approvals organ."""
        if not str(approval.get("subject_key") or "").startswith(ERASED_PREFIX):
            return True
        return parse_ts(approval["expires_at"]) <= self._clock()

    def _close_mirror(self, org_id: str, approval_id: str) -> bool:
        """An approval that expired is closed in the approvals organ too (rejected, reason `expired`), healing a missing submit. ANY error
        is logged and swallowed (one mirror never breaks a sweep or a tick) and returns False: the approval stays unmarked, so the next
        sweep offers it again."""
        try:
            self._approvals.submit(org_id, APPROVAL_SUBJECT_KIND, approval_id, 1, note="agent inbox: expired")
            if self._approvals.state(org_id, APPROVAL_SUBJECT_KIND, approval_id).status == APPROVAL_STATUS_PENDING:
                self._approvals.reject(org_id, APPROVAL_SUBJECT_KIND, approval_id, 1, motivo="expired", note="agent inbox: expired")
            return True
        except Exception:  # noqa: BLE001 - logged, never escapes the dispatcher; retried by the next sweep
            logger.exception("agent_inbox.approvals_mirror_close_failed approval=%s", approval_id)
            return False

    def _mark_mirrors_closed(self, org_id: str, approval_ids: list[str]) -> None:
        try:
            self._s.ledger.mirror_closed(org_id, self._lrow(approval_ids=[str(i) for i in approval_ids]))
        except Exception:  # noqa: BLE001 - the mirror IS closed; an unmarked approval is only offered (and found closed) again
            logger.exception("agent_inbox.mirror_mark_failed approvals=%s", approval_ids)

    def pending_approvals(self, org_id: str, agent_key: Optional[str] = None, *, limit: Optional[int] = None) -> list[dict]:
        eq: dict[str, Any] = {"status": APPROVAL_PENDING}
        if agent_key:
            eq["agent_key"] = agent_key
        return self._s.tables.select(T_APPROVALS, org_id, eq=eq, order=[("expires_at", False)], limit=self._limit(limit))

    # -- dead events -------------------------------------------------------------------------------------------------------
    def dead_events(self, org_id: str, agent_key: Optional[str] = None, subject_key: Optional[str] = None, *,
                    limit: Optional[int] = None) -> list[dict]:
        """Events that ran out of attempts (visible, not lost), oldest first."""
        eq: dict[str, Any] = {"status": EV_DEAD}
        if agent_key:
            eq["agent_key"] = agent_key
        if subject_key:
            eq["subject_key"] = subject_key
        return self._latest(T_EVENTS_IN, org_id, eq, ("received_at", "id"), limit)

    def events_at_risk(self, org_id: str, agent_key: str, *, within_s: int = 0, limit: Optional[int] = None) -> list[dict]:
        """Pending events the age limit (`max_event_age_s`) will kill, oldest first: those already past it (the next claim ages them out --
        `within_s=0`, what the host should tell the owner BEFORE turning an agent back on) and those that will be within `within_s`.
        `reason` is why each still waits: `switch_off` (nothing runs while the agent is off, and the clock keeps running) or `waiting`.
        Read on the host clock (an estimate; the claim decides on the database clock)."""
        self._check_agent(agent_key)
        now, off = self._clock(), not self.is_enabled(org_id, agent_key)
        out: list[dict] = []
        for e in self._s.tables.select(T_EVENTS_IN, org_id, eq={"agent_key": agent_key, "status": EV_PENDING},
                                       order=[("received_at", False), ("id", False)], limit=self._limit(limit)):
            age = (now - parse_ts(e.get("requeued_at") or e["received_at"])).total_seconds()  # a requeue restarts the age
            left = self._cfg.max_event_age_s - age
            if left <= within_s:
                out.append({"event_id": e["id"], "source_id": e["source_id"], "subject_key": e["subject_key"], "kind": e["kind"],
                            "age_s": age, "expires_in_s": left, "reason": "switch_off" if off else "waiting"})
        return out

    def aged_out_events(self, org_id: str, agent_key: str, *, limit: Optional[int] = None) -> list[dict]:
        """Events the age limit killed (reason `event_too_old`), oldest first: what the owner may want requeued (`requeue_dead`). Each
        carries the event's current `status` (a requeued one is no longer dead)."""
        self._check_agent(agent_key)
        logs = self._latest(T_LOG, org_id, {"agent_key": agent_key, "event": "event_dead", "reason": "event_too_old"}, ("created_at",), limit)
        latest: dict[str, dict] = {}
        for l in logs:  # oldest first: an event that died, was requeued and died again is listed ONCE, by its latest death
            latest[str((l.get("detail") or {}).get("event_id"))] = l
        ids, events = list(latest), {}
        for at in range(0, len(ids), _IN_CHUNK):  # bounded `in` lists (a request URL has a length limit)
            events.update({e["id"]: e for e in self._s.tables.select(T_EVENTS_IN, org_id, in_={"id": ids[at:at + _IN_CHUNK]})})
        return [{"event_id": i, "source_id": events[i]["source_id"], "subject_key": events[i]["subject_key"], "kind": events[i]["kind"],
                 "status": events[i]["status"], "age_s": l["detail"].get("age_s"), "at": l["created_at"], "reason": l["reason"]}
                for i, l in latest.items() if i in events]

    def requeue_dead(self, org_id: str, event_ids: list[str], *, actor: str, reason: str) -> list[dict]:
        """Put dead events back to pending (attempts reset) -- a deliberate act by a named actor, with a reason, recorded as
        `event_requeued`. Events that are not dead are left alone. Returns the requeued events."""
        if not (actor or "").strip():
            raise invalid("actor", "Informe quem está reenfileirando.")
        if not (reason or "").strip():
            raise AgentInboxError(MOTIVO_OBRIGATORIO, "Informe o motivo.", 422, field="reason")
        return self._s.ledger.requeue(org_id, self._lrow(event_ids=[str(i) for i in event_ids], actor=actor, reason=reason))["requeued"]

    # -- feedback ----------------------------------------------------------------------------------------------------------
    def record_feedback(self, org_id: str, run_id: str, rating: str, *, actor: str, reason: Optional[str] = None) -> dict:
        """After a run has ended, a person says how useful its outcome was (`quiet` included: "you should have told me").
        Appended to the lifecycle log, tied to the run; the latest rating of a run is the one the report counts."""
        if rating not in RATINGS:
            raise invalid("rating", "Avaliação inválida.")
        if not (actor or "").strip():
            raise invalid("actor", "Informe quem está avaliando.")
        try:
            return self._s.ledger.feedback(org_id, self._row(run_id=str(run_id), rating=rating, actor=actor, reason=reason))
        except LedgerInvalid as exc:
            raise invalid("run_id", "A execução ainda não terminou.") from exc

    def report(self, org_id: str, *, since: Optional[datetime] = None, until: Optional[datetime] = None,
               agent_key: Optional[str] = None) -> dict:
        """Per agent over a period (runs started in [since, until); default the last 7 days): runs, outcome counts, feedback counts."""
        extra: dict[str, Any] = {}
        if since is not None:
            extra["since"] = iso(parse_ts(since))
        if until is not None:
            extra["until"] = iso(parse_ts(until))
        return self._s.ledger.report(org_id, self._row(agent_key=agent_key, **extra))

    # -- reads -------------------------------------------------------------------------------------------------------------
    def events(self, org_id: str, agent_key: str, subject_key: Optional[str] = None, *, status: Optional[str] = None,
               limit: Optional[int] = None) -> list[dict]:
        eq: dict[str, Any] = {"agent_key": agent_key}
        if subject_key is not None:
            eq["subject_key"] = subject_key
        if status:
            eq["status"] = status
        return self._latest(T_EVENTS_IN, org_id, eq, ("received_at", "id"), limit)

    def runs(self, org_id: str, agent_key: str, subject_key: Optional[str] = None, *, limit: Optional[int] = None) -> list[dict]:
        eq: dict[str, Any] = {"agent_key": agent_key}
        if subject_key is not None:
            eq["subject_key"] = subject_key
        return self._latest(T_RUNS, org_id, eq, ("started_at", "generation"), limit)

    def history(self, org_id: str, agent_key: str, subject_key: Optional[str] = None, *, limit: Optional[int] = None) -> list[dict]:
        """The lifecycle log (the audit trail), oldest first."""
        eq: dict[str, Any] = {"agent_key": agent_key}
        if subject_key is not None:
            eq["subject_key"] = subject_key
        return self._latest(T_LOG, org_id, eq, ("created_at",), limit)

    def switch_history(self, org_id: str, agent_key: str, *, limit: Optional[int] = None) -> list[dict]:
        """The switch's changes (who, when, why), oldest first -- filtered in the query, so a busy log cannot hide a recent change."""
        return self._latest(T_LOG, org_id, {"agent_key": agent_key, "event": "switch_changed"}, ("created_at",), limit)

    def inbox(self, org_id: str, agent_key: str, subject_key: str) -> Optional[dict]:
        rows = self._s.tables.select(T_INBOXES, org_id, eq={"agent_key": agent_key, "subject_key": subject_key})
        return rows[0] if rows else None


__all__ = [
    "AgentInboxService", "DecisionResult", "ErasureReport", "ResolvedSend", "Resolution", "PERMANENT_REFUSALS", "FinishReport", "Handler", "ReceiveResult", "RunContext", "RunReport", "TickReport", "conflict",
]
