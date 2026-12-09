"""The agent-inbox store: row reads (`OrgTableStore`) + the atomic `InboxLedger` (Protocol + Fake + Supabase).

Every write that must be atomic (state + lifecycle event) is a ledger method. The Supabase ledger calls the `ain_*` RPC (one
transaction); the Fake mirrors each RPC over the Fake tables so the SAME suite runs against both, and the SQL itself is replayed
on a real Postgres in `test_sql.py`. Every method takes its clock in `row["now"]`, so time is data, never a patch.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Optional, Protocol, runtime_checkable
from uuid import uuid4

from noctusai_lib.domain._organ_common import OrgTableStore, TableSpec, UniqueKey, make_org_table_store

from .config import AgentInboxConfig
from .errors import (
    ApprovalNotFound, HopLimitReached, LeaseLost, PayloadTooLarge, LedgerInvalid, PepperRequired, RunAlreadyFinished, RunNotFound, SendNotAllowed, SourceConflict, SwitchOff,
    TimerCapReached, TimerNotFound,
)
from .sql import (
    ERASE_DIGITS_TAIL, ERASE_REASON_PATTERN, ERASE_REF_NOT_PATTERN, ERASE_REF_PATTERN, ERASE_SUBJECT_IN_REF_MIN, ERASE_UUID_PATTERN,
    ERR_HOP_LIMIT, ERR_PAYLOAD_TOO_LARGE, ERR_SOURCE_CONFLICT, UQ_TIMERS_ACTIVE, ERR_ACTOR, ERR_PEPPER, ERR_ALREADY_FINISHED, ERR_APPROVAL_NOT_FOUND, ERR_DRAFT, ERR_INVALID, ERR_REASON, ERR_RUN_NOT_ENDED, ERR_RUN_NOT_FOUND, ERR_SEND_NOT_ALLOWED, ERR_SWITCH_OFF,
    ERR_STALE_LEASE, ERR_TIMER_CAP, ERR_TIMER_NOT_FOUND, UQ_APPROVALS_RUN, UQ_EVENTS_SOURCE, UQ_INBOXES_KEY, UQ_RUNS_GENERATION,
    UQ_RUNS_IDEM, UQ_RUNS_LIVE,
)
from .types import (
    LC_EVENT_DROPPED_ERASED, SOURCE_PATTERN, TOMBSTONE_PEPPER_MIN,
    APPROVAL_DECIDED, APPROVAL_EXPIRED, APPROVAL_PENDING, ERASED_PREFIX, ERASURE_DEFAULT_REASON, EV_ERASED, KEPT_LOG_REASONS, KEPT_REASON_PATTERN, LC_SEND_RESOLVED, LC_SUBJECT_ERASED, DECISIONS, DECISION_REJECTED, EV_CLAIMED, EV_DEAD, EV_DONE, EV_PENDING,
    EV_REFUSED, EVENT_KINDS, FINISH_OUTCOMES, LC_APPROVAL_DECIDED, LC_APPROVAL_EXPIRED, LC_APPROVAL_LATE_IGNORED,
    LC_APPROVAL_REQUESTED, LC_DAILY_CAP_REACHED, LC_EVENT_DEAD, LC_EVENT_RECEIVED, LC_EVENT_REQUEUED, LC_EVENT_REFUSED, LC_EVENTS_RELEASED, LC_RUN_FEEDBACK, LC_SEND_EXPIRED, RATINGS, RESERVED_KINDS, RESERVED_SOURCES,
    SEND_APPROVAL, SEND_AUTO, SEND_MODES, SEND_QUIET,
    LC_RUN_EXPIRED, LC_RUN_FAILED, LC_RUN_NEEDS_APPROVAL, LC_RUN_QUIET, LC_RUN_SENT, LC_RUN_STARTED, LC_SEND_ENQUEUED,
    LC_SWITCH_CHANGED, LC_TIMER_CANCELLED, LC_TIMER_FIRED, LC_TIMER_SET, LIFECYCLE_EVENTS, OUTCOME_FAILED, OUTCOME_NEEDS_APPROVAL,
    OUTCOME_SEND, OUTCOMES, RUN_EXPIRED, RUN_FAILED, RUN_FINISHED, RUN_RUNNING, TIMER_ACTIVE, TIMER_CANCELLED, TIMER_FIRED, KIND_APPROVAL,
    KIND_TIMER, send_idem_key,
)

T_INBOXES, T_EVENTS_IN, T_RUNS, T_APPROVALS, T_TIMERS, T_SWITCHES, T_LOG = (
    "inboxes", "inbox_events", "runs", "approvals", "timers", "switches", "events",
)


def table_specs(cfg: AgentInboxConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guards the DDL carries (so the Fake refuses what the database refuses)."""
    p = cfg.table_prefix
    return {
        T_INBOXES: TableSpec(cfg.table(T_INBOXES), timestamps=("created_at",),
                             unique=(UniqueKey(UQ_INBOXES_KEY.format(p=p), ("agent_key", "subject_key")),),
                             defaults={"generation": 0, "current_run_id": None, "lease_owner": None, "lease_expires_at": None, "erased": False}),
        T_EVENTS_IN: TableSpec(cfg.table(T_EVENTS_IN), timestamps=(),
                               unique=(UniqueKey(UQ_EVENTS_SOURCE.format(p=p), ("agent_key", "source", "source_id")),),
                               defaults={"payload": {}, "hop": 0, "status": EV_PENDING, "attempts": 0, "run_id": None,
                                         "correlation_id": None, "causation_id": None, "refused_reason": None, "retry_at": None, "requeued_at": None, "passed_over": 0,
                                         "settled_at": None}),
        T_RUNS: TableSpec(cfg.table(T_RUNS), timestamps=(),
                          unique=(UniqueKey(UQ_RUNS_LIVE.format(p=p), ("inbox_id",), where=lambda r: r.get("status") == RUN_RUNNING),
                                  UniqueKey(UQ_RUNS_GENERATION.format(p=p), ("inbox_id", "generation")),
                                  UniqueKey(UQ_RUNS_IDEM.format(p=p), ("idem_key",), where=lambda r: r.get("idem_key") is not None)),
                          defaults={"outcome": None, "reason": None, "draft": None, "idem_key": None, "finished_at": None,
                                    "enqueued_at": None, "send_expired_at": None, "hop": 0, "correlation_id": None}),
        T_APPROVALS: TableSpec(cfg.table(T_APPROVALS), timestamps=(), unique=(UniqueKey(UQ_APPROVALS_RUN.format(p=p), ("run_id",)),),
                               defaults={"decision": None, "decided_by": None, "decided_reason": None, "decided_at": None, "correlation_id": None,
                                         "mirror_closed_at": None, "mirror_offered_at": None}),
        T_TIMERS: TableSpec(cfg.table(T_TIMERS), timestamps=(),
                            unique=(UniqueKey(UQ_TIMERS_ACTIVE.format(p=p), ("inbox_id", "label", "due_at"),
                                              where=lambda r: r.get("status") == TIMER_ACTIVE),),
                            defaults={"payload": {}, "hop": 0, "created_by": None, "fired_at": None, "cancelled_at": None,
                                      "correlation_id": None, "causation_id": None, "causation_ids": []}),
        # `id` exists only in the Fake rows (the DDL keys the table by (org_id, agent_key)); the host reads it with `select`.
        T_SWITCHES: TableSpec(cfg.table(T_SWITCHES), timestamps=(), defaults={"send_mode": SEND_QUIET, "daily_cap": None, "updated_by": None, "reason": None}),
        T_LOG: TableSpec(cfg.table(T_LOG), timestamps=(), defaults={"inbox_id": None, "run_id": None, "agent_key": None,
                                                                    "subject_key": None, "actor": None, "reason": None, "detail": None,
                                                                    "rating": None}),
    }


@runtime_checkable
class InboxLedger(Protocol):
    """The atomic writes, one per RPC. Each takes the org (None = any org where the RPC allows it) and a row dict that carries
    its clock (`now`) and limits; each returns the RPC's JSON dict. Refusals raise the exceptions of `errors`."""

    def receive(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def claim(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict: ...
    def heartbeat(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def finish(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def fail(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def sweep(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict: ...
    def timer_set(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def timer_cancel(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def timers_fire(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict: ...
    def approval_decide(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def switch_set(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def mark_enqueued(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def requeue(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def feedback(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def report(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def sends_pending(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict: ...
    def send_expire(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def send_check(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def mirror_closed(self, org_id: str, row: Mapping[str, Any]) -> dict: ...
    def erase_subject(self, org_id: str, row: Mapping[str, Any]) -> dict: ...


def _digits(text: str) -> str:
    return re.sub(r"[^0-9]", "", text)


def _is_code_of(code: str, subject: str) -> bool:
    """True when `code` (an actor, a reference or a reason) is, contains or encodes the subject, or is a bare number: a phone in ANY
    format is caught by comparing digits only (the last digits of the subject against the digits of the code)."""
    sd, cd = _digits(subject), _digits(code)
    return bool(code.lower() == subject.lower()
                or (len(subject) >= ERASE_SUBJECT_IN_REF_MIN and subject.lower() in code.lower())
                or (len(sd) >= ERASE_DIGITS_TAIL and sd[-ERASE_DIGITS_TAIL:] in cd)
                or (6 <= len(sd) < ERASE_DIGITS_TAIL and sd in cd)
                or (re.fullmatch(ERASE_REF_NOT_PATTERN, code) and not re.fullmatch(ERASE_UUID_PATTERN, code)))


def erasure_request_problem(subject: Any, actor: Any, request_ref: Any, reason: Any = None) -> Optional[str]:
    """What is wrong with an erasure request, as the field name (`actor` = missing, `actor_code`, `subject_key`, `request_ref`, `reason`), else
    None. The actor, the reference and the reason are CODES: a short token, never prose, an address, a name or a phone number in any format,
    and never the subject itself. (A shape check cannot prove a code carries no personal data: it refuses what is plainly not a code.)"""
    if not isinstance(actor, str) or not actor.strip():
        return "actor"
    subject = subject.strip() if isinstance(subject, str) else ""
    if not subject or len(subject) > 200 or subject.startswith(ERASED_PREFIX):
        return "subject_key"
    actor, ref = actor.strip(), (request_ref.strip() if isinstance(request_ref, str) else "")
    rsn = (str(reason).strip() if isinstance(reason, str) else "") or ERASURE_DEFAULT_REASON
    if not isinstance(request_ref, str) or not re.fullmatch(ERASE_REF_PATTERN, ref):
        return "request_ref"
    if not re.fullmatch(ERASE_REF_PATTERN, actor):
        return "actor_code"
    if (reason is not None and not isinstance(reason, str)) or not re.fullmatch(ERASE_REASON_PATTERN, rsn):
        return "reason"
    for code, name in ((actor, "actor_code"), (ref, "request_ref"), (rsn, "reason")):
        if _is_code_of(code, subject):
            return name
    return None


def _lp(text: str) -> str:
    return f"{len(text.encode('utf-8'))}:{text}"


def tombstone_digest(pepper: str, org: str, agent: str, source: str, source_id: str) -> str:
    """The key kept for an erased source id (mirror of the SQL expression): a hash over the HOST's secret + org + agent + source + source id,
    each field length-prefixed so no two different inputs concatenate alike; nothing else (no inbox, no subject)."""
    return hashlib.sha256("|".join(_lp(f) for f in (pepper, org, agent, source, source_id)).encode("utf-8")).hexdigest()


def _orgs(org_id: Optional[str], known: "set[str]") -> list[str]:
    """Only None means every org; an empty string is a bug in the caller, never 'any'."""
    if org_id is None:
        return sorted(known)
    if not str(org_id).strip():
        raise ValueError("an empty org id is not 'any org' (pass None for every org)")
    return [str(org_id)]


def parse_ts(value: Any) -> datetime:
    """A timestamp as an aware UTC datetime (accepts a datetime, an ISO string with `Z` or an offset)."""
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _payload_bytes(payload: Any) -> int:
    """Size of a payload as Postgres counts it (the JSON text of the jsonb value, in bytes)."""
    return len(json.dumps(payload if payload is not None else {}, ensure_ascii=False).encode("utf-8"))


def _retry_delay(retry: Optional[Mapping[str, Any]], attempts: int) -> float:
    """Backoff before a released event is claimable again: exponential, capped, full jitter (the jobs organ's shape)."""
    if not retry:
        return 0.0
    ceiling = min(float(retry.get("base_s", 0)) * float(retry.get("mult", 1)) ** max(attempts - 1, 0), float(retry.get("max_s", 0)))
    return ceiling * (random.random() if retry.get("jitter", True) else 1.0)


def _day_start(now: datetime) -> datetime:
    return now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


class FakeInboxLedger:
    """In-memory ledger over the Fake tables: same refusals, same rows, same events as the `ain_*` RPCs. One lock plays the part
    of the row locks (`FOR UPDATE SKIP LOCKED`): a call is atomic, so racing threads serialize like racing transactions."""

    def __init__(self, tables: OrgTableStore) -> None:
        self._t = tables
        self._lock = threading.RLock()
        self._tombstones: set[tuple[str, str]] = set()
        self._orgs: set[str] = set()

    # -- helpers ---------------------------------------------------------------------------------------------------------
    @staticmethod
    def _now(row: Mapping[str, Any]) -> datetime:
        return parse_ts(row["now"]) if row.get("now") else datetime.now(timezone.utc)

    def _first(self, table: str, org: str, **eq: Any) -> Optional[dict]:
        rows = self._t.select(table, org, eq=eq, limit=1)
        return rows[0] if rows else None

    def _log(self, org: str, inbox: Optional[str], run: Optional[str], agent: Optional[str], subject: Optional[str], event: str,
             actor: Optional[str], reason: Optional[str], detail: Optional[dict], at: datetime, rating: Optional[str] = None) -> None:
        if event not in LIFECYCLE_EVENTS:
            raise ValueError(f"unknown lifecycle event {event!r}")
        self._t.insert(T_LOG, org, [{"inbox_id": inbox, "run_id": run, "agent_key": agent, "subject_key": subject, "event": event,
                                     "actor": actor, "reason": reason, "detail": detail, "rating": rating,
                                     "created_at": iso(at)}])

    def _ensure_inbox(self, org: str, agent: str, subject: str, now: datetime) -> dict:
        found = self._first(T_INBOXES, org, agent_key=agent, subject_key=subject)
        if found:
            return found
        self._orgs.add(str(org))
        return self._t.insert(T_INBOXES, org, [{"agent_key": agent, "subject_key": subject, "created_at": iso(now)}])[0]

    def _live_run(self, org: str, run_id: str, gen: int, now: datetime, allow_finished: bool) -> dict:
        run = self._t.get(T_RUNS, org, str(run_id))
        if run is None:
            raise RunNotFound(ERR_RUN_NOT_FOUND)
        inbox = self._t.get(T_INBOXES, org, run["inbox_id"])
        if allow_finished and run["status"] == RUN_FINISHED and run["generation"] == gen:
            return run
        if (run["status"] != RUN_RUNNING or run["generation"] != gen or inbox["generation"] != gen
                or inbox["current_run_id"] != run["id"] or inbox["lease_expires_at"] is None
                or parse_ts(inbox["lease_expires_at"]) <= now):
            raise LeaseLost(ERR_STALE_LEASE)
        return run

    def _erased(self, org: str, inbox_id: str) -> bool:
        inbox = self._t.get(T_INBOXES, org, inbox_id)
        return bool(inbox and inbox.get("erased"))

    def _clear_lease(self, org: str, inbox_id: str) -> None:
        self._t.update(T_INBOXES, org, inbox_id, {"current_run_id": None, "lease_owner": None, "lease_expires_at": None})

    def _release_run_events(self, org: str, inbox_id: str, run_id: str, agent: str, subject: str, now: datetime, max_attempts: int,
                            refund: bool = False, retry: Optional[Mapping[str, Any]] = None) -> dict:
        released = dead = 0
        claimed = self._t.select(T_EVENTS_IN, org, eq={"run_id": run_id, "status": EV_CLAIMED}, order=[("received_at", False), ("id", False)])
        # ONE backoff per run, drawn once and shared by its events: they come back together as the same batch (a delay per event would
        # split a failed batch into pieces); the ceiling follows the event with the most attempts
        delay = 0.0 if refund or not claimed else _retry_delay(retry, max(e["attempts"] for e in claimed))
        for e in claimed:
            if e["attempts"] >= max_attempts and not refund:
                self._t.update(T_EVENTS_IN, org, e["id"], {"status": EV_DEAD, "settled_at": iso(now)})
                self._log(org, inbox_id, run_id, agent, subject, LC_EVENT_DEAD, "system", "attempts_exhausted",
                          {"event_id": e["id"], "attempts": e["attempts"]}, now)
                dead += 1
            else:
                self._t.update(T_EVENTS_IN, org, e["id"], {"status": EV_PENDING, "run_id": None,
                                                             "attempts": max(e["attempts"] - 1, 0) if refund else e["attempts"],
                                                             "retry_at": iso(now + timedelta(seconds=delay)) if delay > 0 else None})
                released += 1
        if released:
            self._log(org, inbox_id, run_id, agent, subject, LC_EVENTS_RELEASED, "system", "switch_off" if refund else "run_did_not_finish",
                      {"released": released}, now)
        return {"released": released, "dead": dead}

    def _release_expired(self, org: str, inbox_id: str, now: datetime, max_attempts: int, retry: Optional[Mapping[str, Any]] = None) -> int:
        i = self._t.get(T_INBOXES, org, inbox_id)
        if i is None or i["current_run_id"] is None or parse_ts(i["lease_expires_at"]) > now:
            return 0
        self._t.update(T_RUNS, org, i["current_run_id"], {"status": RUN_EXPIRED, "outcome": OUTCOME_FAILED, "reason": "lease_expired",
                                                           "finished_at": iso(now)})
        self._log(org, i["id"], i["current_run_id"], i["agent_key"], i["subject_key"], LC_RUN_EXPIRED, "system", "lease_expired",
                  {"generation": i["generation"], "lease_owner": i["lease_owner"]}, now)
        self._release_run_events(org, i["id"], i["current_run_id"], i["agent_key"], i["subject_key"], now, max_attempts, False, retry)
        self._clear_lease(org, i["id"])
        return 1

    # -- RPCs ------------------------------------------------------------------------------------------------------------
    def receive(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            agent, subject = row["agent_key"], str(row["subject_key"]).strip()
            source, sid = str(row["source"]).strip(), str(row["source_id"]).strip()
            hop, max_hop = int(row.get("hop") or 0), int(row.get("max_hop", 3))
            if row.get("kind") not in EVENT_KINDS or hop < 0 or not source or not sid or not subject:
                raise LedgerInvalid(ERR_INVALID)
            if row.get("kind") in RESERVED_KINDS or source in RESERVED_SOURCES or not re.fullmatch(SOURCE_PATTERN, source):
                raise LedgerInvalid(ERR_INVALID)  # a timer or an approval is written only by the organ itself; a source is a short code
            if subject.startswith(ERASED_PREFIX):
                raise LedgerInvalid(ERR_INVALID)  # the prefix of an erased subject belongs to the organ
            if _payload_bytes(row.get("payload")) > int(row.get("max_payload_bytes", 2_147_483_647)):
                raise PayloadTooLarge(ERR_PAYLOAD_TOO_LARGE)
            pepper, prev = str(row.get("pepper") or ""), str(row.get("pepper_prev") or "")
            if not pepper and any(o == org for o, _ in self._tombstones):
                raise PepperRequired(ERR_PEPPER)  # this org has erased source ids: without the host secret they cannot be recognised
            if pepper and ((org, tombstone_digest(pepper, org, agent, source, sid)) in self._tombstones
                           or (prev and (org, tombstone_digest(prev, org, agent, source, sid)) in self._tombstones)):
                # counted per agent, naming no one: no inbox, no subject, no source id
                self._log(org, None, None, agent, None, LC_EVENT_DROPPED_ERASED, "system", None, {"source": source}, now)
                return {"created": False, "wake": False, "event": None, "erased": True}  # an erased source id is never acted on again
            existing = self._first(T_EVENTS_IN, org, agent_key=agent, source=source, source_id=sid)
            if existing:
                if existing["subject_key"] != subject:
                    raise SourceConflict(ERR_SOURCE_CONFLICT)  # the same source id under another subject is never a repeat
                return {"created": False, "wake": False, "event": existing}
            inbox = self._ensure_inbox(org, agent, subject, now)
            refused = hop > max_hop
            ev = self._t.insert(T_EVENTS_IN, org, [{
                "inbox_id": inbox["id"], "agent_key": agent, "subject_key": subject, "kind": row["kind"], "source": source,
                "source_id": sid, "payload": dict(row.get("payload") or {}), "hop": hop,
                "status": EV_REFUSED if refused else EV_PENDING, "refused_reason": "hop_limit" if refused else None,
                "correlation_id": row.get("correlation_id") or None, "causation_id": row.get("causation_id") or None,
                "received_at": iso(now)}])[0]
            self._log(org, inbox["id"], None, agent, subject, LC_EVENT_REFUSED if refused else LC_EVENT_RECEIVED, source,
                      ev["refused_reason"], {"event_id": ev["id"], "kind": ev["kind"], "hop": hop}, now)
            return {"created": True, "wake": not refused, "event": ev}

    @staticmethod
    def _eligible(e: Mapping[str, Any], now: datetime) -> bool:
        """Pending and not waiting out a retry backoff."""
        return e["status"] == EV_PENDING and (e.get("retry_at") is None or parse_ts(e["retry_at"]) <= now)

    def claim(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        with self._lock:
            now = self._now(row)
            worker = str(row.get("worker_id") or "").strip()
            if not worker:
                raise LedgerInvalid(ERR_INVALID)
            agent = row.get("agent_key") or None
            lease, max_attempts, default_cap = int(row.get("lease_s", 300)), int(row.get("max_attempts", 3)), int(row.get("default_cap", 20))
            agent_default_cap, batch = int(row.get("agent_default_cap", 200)), int(row.get("max_batch_events", 50))
            max_age, retry = int(row.get("max_event_age_s", 0)), row.get("retry")
            max_bytes = int(row.get("max_batch_bytes", 2 ** 63 - 1))
            capped_agents: set[tuple[str, str]] = set()
            day = _day_start(now)
            candidates: list[tuple[datetime, str, str]] = []
            for org in _orgs(org_id, self._orgs):
                switches = {s["agent_key"]: s for s in self._t.select(T_SWITCHES, org) if s["enabled"]}
                for i in self._t.select(T_INBOXES, org):
                    if i["agent_key"] not in switches or (agent and i["agent_key"] != agent) or i.get("erased"):
                        continue
                    if (org, i["agent_key"]) in capped_agents:
                        continue
                    if i["lease_expires_at"] is not None and parse_ts(i["lease_expires_at"]) > now:
                        continue
                    open_events = [e for e in self._t.select(T_EVENTS_IN, org, eq={"inbox_id": i["id"]})
                                   if e["status"] == EV_CLAIMED or self._eligible(e, now)]
                    if open_events:
                        candidates.append((min(parse_ts(e["received_at"]) for e in open_events), i["id"], org))
            capped = 0
            for _first_at, inbox_id, org in sorted(candidates):
                if self._t.get(T_INBOXES, org, inbox_id)["current_run_id"] is not None:
                    self._release_expired(org, inbox_id, now, max_attempts, retry)
                i = self._t.get(T_INBOXES, org, inbox_id)
                if max_age > 0:  # too old to act on: not run, but visible (dead_events) and requeueable by a named actor
                    for e in self._t.select(T_EVENTS_IN, org, eq={"inbox_id": inbox_id, "status": EV_PENDING},
                                            order=[("received_at", False), ("id", False)]):
                        born = parse_ts(e["requeued_at"] or e["received_at"])  # a requeue restarts the age
                        if born < now - timedelta(seconds=max_age):
                            self._t.update(T_EVENTS_IN, org, e["id"], {"status": EV_DEAD, "settled_at": iso(now)})
                            self._log(org, inbox_id, None, i["agent_key"], i["subject_key"], LC_EVENT_DEAD, "system", "event_too_old",
                                      {"event_id": e["id"], "age_s": (now - born).total_seconds()}, now)
                pending = [e for e in self._t.select(T_EVENTS_IN, org, eq={"inbox_id": inbox_id, "status": EV_PENDING},
                                                     order=[("received_at", False), ("id", False)]) if self._eligible(e, now)]
                if not pending:
                    continue
                sw = self._first(T_SWITCHES, org, agent_key=i["agent_key"])
                agent_cap = sw["daily_cap"] if sw and sw["daily_cap"] is not None else agent_default_cap
                runs_today = [r for r in self._t.select(T_RUNS, org, eq={"inbox_id": inbox_id}) if parse_ts(r["started_at"]) >= day]
                agent_runs = [r for r in self._t.select(T_RUNS, org, eq={"agent_key": i["agent_key"]}) if parse_ts(r["started_at"]) >= day]
                if len(runs_today) >= default_cap or len(agent_runs) >= agent_cap:
                    capped += 1
                    if len(agent_runs) >= agent_cap:
                        capped_agents.add((org, i["agent_key"]))
                    if not any(l["event"] == LC_DAILY_CAP_REACHED and parse_ts(l["created_at"]) >= day
                               for l in self._t.select(T_LOG, org, eq={"inbox_id": inbox_id})):
                        self._log(org, inbox_id, None, i["agent_key"], i["subject_key"], LC_DAILY_CAP_REACHED, "system", "daily_run_cap",
                                  {"cap": default_cap, "runs_today": len(runs_today), "agent_cap": agent_cap,
                                   "agent_runs_today": len(agent_runs), "scope": "inbox" if len(runs_today) >= default_cap else "agent"}, now)
                    continue
                run_id, gen = str(uuid4()), i["generation"] + 1
                # an approval event is its own batch; else an event on its last attempt is claimed alone (a poison event must not
                # take a healthy batch down with it)
                def last_attempt(e: Mapping[str, Any]) -> bool:
                    return max_attempts >= 2 and e["attempts"] >= 1 and e["attempts"] >= max_attempts - 1

                chosen = [e for e in pending if e["kind"] == KIND_APPROVAL][:1]
                if not chosen:
                    poison = next((e for e in pending if last_attempt(e)), None)
                    if poison is not None:
                        fresh = [e for e in pending if e["kind"] != KIND_APPROVAL and not last_attempt(e)]
                        # fresh events first, but ONE fresh batch at most may pass a due last-attempt event over: then it runs alone
                        if not fresh or poison["passed_over"] >= 1:
                            chosen = [poison]
                        else:
                            self._t.update(T_EVENTS_IN, org, poison["id"], {"passed_over": poison["passed_over"] + 1})
                if chosen:
                    batch_rows = chosen
                else:
                    batch_rows, used = [], 0
                    for e in [x for x in pending if x["kind"] != KIND_APPROVAL and not last_attempt(x)][:batch]:
                        if batch_rows and used + _payload_bytes(e["payload"]) > max_bytes:  # the first event is always taken
                            break
                        batch_rows.append(e)
                        used += _payload_bytes(e["payload"])
                events = [self._t.update(T_EVENTS_IN, org, e["id"], {"status": EV_CLAIMED, "run_id": run_id, "attempts": e["attempts"] + 1})
                          for e in batch_rows]
                expires = now + timedelta(seconds=lease)
                # a batch holding a human message (kind message, hop 0) starts a new chain: hop 0; else the deepest hop
                hop = 0 if any(e["kind"] == "message" and e["hop"] == 0 for e in events) else max(e["hop"] for e in events)
                corr = next((e["correlation_id"] for e in events if e.get("correlation_id")), None)
                run = self._t.insert(T_RUNS, org, [{"id": run_id, "inbox_id": inbox_id, "agent_key": i["agent_key"],
                                                    "subject_key": i["subject_key"], "generation": gen, "worker_id": worker,
                                                    "status": RUN_RUNNING, "event_count": len(events), "hop": hop, "correlation_id": corr,
                                                    "started_at": iso(now), "lease_expires_at": iso(expires)}])[0]
                self._t.update(T_INBOXES, org, inbox_id, {"generation": gen, "current_run_id": run_id, "lease_owner": worker,
                                                          "lease_expires_at": iso(expires)})
                self._log(org, inbox_id, run_id, i["agent_key"], i["subject_key"], LC_RUN_STARTED, worker, None,
                          {"generation": gen, "events": len(events)}, now)
                return {"claimed": True, "capped": capped, "hop": hop, "run": run, "events": events}
            return {"claimed": False, "capped": capped}

    def heartbeat(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            run = self._live_run(org, row["run_id"], int(row["generation"]), now, False)
            expires = iso(now + timedelta(seconds=int(row.get("lease_s", 300))))
            self._t.update(T_RUNS, org, run["id"], {"lease_expires_at": expires})
            self._t.update(T_INBOXES, org, run["inbox_id"], {"lease_expires_at": expires})
            return {"lease_expires_at": expires}

    def finish(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            outcome, reason = row.get("outcome"), (row.get("reason") or "").strip()
            if outcome not in FINISH_OUTCOMES:
                raise LedgerInvalid(ERR_INVALID)
            if not reason:
                raise LedgerInvalid(ERR_REASON)
            run = self._live_run(org, row["run_id"], int(row["generation"]), now, True)
            if run["status"] == RUN_FINISHED:
                if run["outcome"] != outcome:
                    raise RunAlreadyFinished(ERR_ALREADY_FINISHED)
                ap = self._first(T_APPROVALS, org, run_id=run["id"])
                return {"changed": False, "run": run, "idem_key": run["idem_key"], "approval": ap, "more_pending": False}
            draft, summary = row.get("draft"), row.get("summary")
            cap = int(row.get("max_payload_bytes", 2 ** 31 - 1))
            approval = None
            mode = SEND_QUIET
            if outcome != "quiet":
                sw = self._first(T_SWITCHES, org, agent_key=run["agent_key"])
                if not (sw and sw["enabled"]):
                    raise SwitchOff(ERR_SWITCH_OFF)  # the caller releases the batch (fail with refund), nothing is lost
                mode = sw["send_mode"]
                if mode == SEND_QUIET or (outcome == OUTCOME_NEEDS_APPROVAL and mode not in (SEND_APPROVAL, SEND_AUTO)):
                    raise SendNotAllowed(ERR_SEND_NOT_ALLOWED)
            if outcome == OUTCOME_SEND:
                # every approval event of the batch must name an approval of THIS inbox, approved within its expiry, and the send must
                # also happen within it; what is sent is the approved (stored) draft
                approved: list[dict] = []
                events = self._t.select(T_EVENTS_IN, org, eq={"run_id": run["id"], "kind": KIND_APPROVAL})
                for e in events:
                    a = self._t.get(T_APPROVALS, org, str((e["payload"] or {}).get("approval_id")))
                    if not (a and a["inbox_id"] == run["inbox_id"] and a["status"] == APPROVAL_DECIDED and a["decision"] == "approved"
                            and parse_ts(a["decided_at"]) <= parse_ts(a["expires_at"]) and now <= parse_ts(a["expires_at"])):
                        raise SendNotAllowed(ERR_SEND_NOT_ALLOWED)
                    approved.append(a)
                if mode == SEND_APPROVAL and not events:
                    raise SendNotAllowed(ERR_SEND_NOT_ALLOWED)
                if approved:  # with an approval behind the send, ONLY the stored draft (no fallback); latest decision, tie: smaller id
                    latest = min(approved, key=lambda a: (-parse_ts(a["decided_at"]).timestamp(), a["id"]))
                    draft = latest["draft"]
                if not isinstance(draft, dict):
                    raise LedgerInvalid(ERR_DRAFT)
                if not approved and _payload_bytes(draft) > cap // 2:  # only what is STORED is bounded: with an approval the draft is ignored
                    raise PayloadTooLarge(ERR_PAYLOAD_TOO_LARGE)
                run = self._t.update(T_RUNS, org, run["id"], {"status": RUN_FINISHED, "outcome": outcome, "reason": reason, "draft": draft,
                                                               "idem_key": send_idem_key(run["id"]), "finished_at": iso(now)})
            elif outcome == "quiet":
                run = self._t.update(T_RUNS, org, run["id"], {"status": RUN_FINISHED, "outcome": outcome, "reason": reason,
                                                               "finished_at": iso(now)})
            else:
                if not isinstance(draft, dict):
                    raise LedgerInvalid(ERR_DRAFT)
                if _payload_bytes(draft) > cap // 2 or summary is not None and _payload_bytes(summary) > cap // 4:
                    raise PayloadTooLarge(ERR_PAYLOAD_TOO_LARGE)  # both are copied into the approval's decision event
                ttl = min(int(row.get("approval_ttl_s", 86_400)), int(row.get("max_approval_ttl_s", 604_800)))
                if ttl < 1:
                    raise LedgerInvalid(ERR_INVALID)
                hop = run["hop"]
                run = self._t.update(T_RUNS, org, run["id"], {"status": RUN_FINISHED, "outcome": outcome, "reason": reason,
                                                               "finished_at": iso(now)})
                approval = self._t.insert(T_APPROVALS, org, [{
                    "inbox_id": run["inbox_id"], "run_id": run["id"], "agent_key": run["agent_key"], "subject_key": run["subject_key"],
                    "hop": hop, "correlation_id": run["correlation_id"], "summary": summary, "draft": draft, "status": APPROVAL_PENDING,
                    "expires_at": iso(now + timedelta(seconds=ttl)), "created_at": iso(now)}])[0]
                self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_APPROVAL_REQUESTED, run["worker_id"],
                          reason, {"approval_id": approval["id"], "expires_at": approval["expires_at"]}, now)
            for e in self._t.select(T_EVENTS_IN, org, eq={"run_id": run["id"], "status": EV_CLAIMED}):
                self._t.update(T_EVENTS_IN, org, e["id"], {"status": EV_DONE, "settled_at": iso(now)})
            self._clear_lease(org, run["inbox_id"])
            event = {OUTCOME_SEND: LC_RUN_SENT, "quiet": LC_RUN_QUIET, OUTCOME_NEEDS_APPROVAL: LC_RUN_NEEDS_APPROVAL}[outcome]
            self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], event, run["worker_id"], reason,
                      {"generation": run["generation"], "events": run["event_count"]}, now)
            more = bool(self._t.select(T_EVENTS_IN, org, eq={"inbox_id": run["inbox_id"], "status": EV_PENDING}, limit=1))
            return {"changed": True, "run": run, "idem_key": run["idem_key"], "approval": approval, "more_pending": more}

    def fail(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            reason = (row.get("reason") or "").strip()
            if not reason:
                raise LedgerInvalid(ERR_REASON)
            run = self._live_run(org, row["run_id"], int(row["generation"]), now, False)
            run = self._t.update(T_RUNS, org, run["id"], {"status": RUN_FAILED, "outcome": OUTCOME_FAILED, "reason": reason,
                                                           "finished_at": iso(now)})
            out = self._release_run_events(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], now,
                                           int(row.get("max_attempts", 3)), bool(row.get("refund", False)), row.get("retry"))
            self._clear_lease(org, run["inbox_id"])
            self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_RUN_FAILED, run["worker_id"], reason,
                      {"generation": run["generation"], **out}, now)
            return {"run": run, **out}

    def sweep(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        with self._lock:
            now, max_attempts = self._now(row), int(row.get("max_attempts", 3))
            runs = apps = 0
            expired: list[dict] = []
            unclosed: list[dict] = []
            for org in _orgs(org_id, self._orgs):
                for i in self._t.select(T_INBOXES, org):
                    if i["current_run_id"] is not None and parse_ts(i["lease_expires_at"]) <= now:
                        runs += self._release_expired(org, i["id"], now, max_attempts, row.get("retry"))
                for a in self._t.select(T_APPROVALS, org, eq={"status": APPROVAL_PENDING}):
                    if parse_ts(a["expires_at"]) < now:
                        self._t.update(T_APPROVALS, org, a["id"], {"status": APPROVAL_EXPIRED})
                        self._log(org, a["inbox_id"], a["run_id"], a["agent_key"], a["subject_key"], LC_APPROVAL_EXPIRED, "system",
                                  "expired", {"approval_id": a["id"], "expires_at": a["expires_at"]}, now)
                        apps += 1
                # an approval the erasure closed early keeps its mirror open until its ORIGINAL expiry
                unclosed += [a for a in self._t.select(T_APPROVALS, org, eq={"status": APPROVAL_EXPIRED}, is_null=["mirror_closed_at"])
                             if parse_ts(a["expires_at"]) <= now]
            # the ones offered LONGEST AGO go first and each offer is stamped: a mirror that stays stuck cannot hold the window
            unclosed.sort(key=lambda a: (a["mirror_offered_at"] is not None, parse_ts(a["mirror_offered_at"]) if a["mirror_offered_at"] else now,
                                         parse_ts(a["expires_at"]), a["id"]))
            for a in unclosed[: int(row.get("mirror_limit", 100))]:
                stamp = a["expires_at"] if str(a["subject_key"]).startswith(ERASED_PREFIX) else iso(now)  # an erased row: its own time
                self._t.update(T_APPROVALS, a["org_id"], a["id"], {"mirror_offered_at": stamp})
                expired.append({"org_id": a["org_id"], "approval_id": a["id"]})
            return {"expired_runs": runs, "expired_approvals": apps, "expired": expired}

    def timer_set(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            label = str(row.get("label") or "").strip()
            if not label or not row.get("due_at") or len(label) > 200:
                raise LedgerInvalid(ERR_INVALID)
            hop, subject = int(row.get("hop") or 0), str(row["subject_key"]).strip()
            if subject.startswith(ERASED_PREFIX):
                raise LedgerInvalid(ERR_INVALID)
            if hop > int(row.get("max_hop", 3)):
                raise HopLimitReached(ERR_HOP_LIMIT)  # a timer that could only fire refused is refused when set
            if _payload_bytes(row.get("payload")) > int(row.get("max_payload_bytes", 2_147_483_647)):
                raise PayloadTooLarge(ERR_PAYLOAD_TOO_LARGE)
            if row.get("run_id"):
                run = self._live_run(org, row["run_id"], int(row["generation"]), now, False)
                if run["agent_key"] != row["agent_key"] or run["subject_key"] != subject:
                    raise LedgerInvalid(ERR_INVALID)  # a run sets timers on its own inbox only
            inbox = self._ensure_inbox(org, row["agent_key"], subject, now)
            causes = {str(c) for c in (row.get("causation_ids") or [])}
            if row.get("run_id") and causes:  # a retried run (or a piece of the same batch) sets the same follow-up: cause + label
                # an event requeued after the timer was set is a new cause: it does not match the old timer
                cause_events = self._t.select(T_EVENTS_IN, org, in_={"id": sorted(causes)})
                requeued = {e["id"]: e["requeued_at"] for e in cause_events if e["requeued_at"]}
                fired_here = {str(e["source_id"]).split("@")[0] for e in cause_events if e["source"] == "timer"}  # timers that fired into this batch
                gone = {str(i) for i in (row.get("exclude_ids") or [])}  # cancelled (or found fired) by this very run

                def caused(t: Mapping[str, Any]) -> bool:
                    if t["id"] in fired_here or t["id"] in gone:
                        return False
                    return any(c in causes and (c not in requeued or parse_ts(t["created_at"]) >= parse_ts(requeued[c]))
                               for c in map(str, t["causation_ids"]))

                again = [t for t in self._t.select(T_TIMERS, org, eq={"inbox_id": inbox["id"], "label": label})
                         if t["status"] != TIMER_CANCELLED and caused(t)]
                if again:
                    first = sorted(again, key=lambda t: t["created_at"])[0]
                    if first["status"] == TIMER_ACTIVE:  # events join an active timer only
                        first = self._t.update(T_TIMERS, org, first["id"], {"causation_ids": sorted({*map(str, first["causation_ids"]), *causes})})
                    return {"timer": first, "created": False}
            due = iso(parse_ts(row["due_at"]))
            same = [t for t in self._t.select(T_TIMERS, org, eq={"inbox_id": inbox["id"], "label": label, "status": TIMER_ACTIVE})
                    if parse_ts(t["due_at"]) == parse_ts(due)]
            if same:
                return {"timer": same[0], "created": False}
            if len(self._t.select(T_TIMERS, org, eq={"inbox_id": inbox["id"], "status": TIMER_ACTIVE})) >= int(row.get("max_timers", 20)):
                raise TimerCapReached(ERR_TIMER_CAP)
            t = self._t.insert(T_TIMERS, org, [{
                "inbox_id": inbox["id"], "agent_key": inbox["agent_key"], "subject_key": inbox["subject_key"], "label": label,
                "due_at": due, "payload": dict(row.get("payload") or {}), "hop": hop,
                "correlation_id": row.get("correlation_id") or None, "causation_id": row.get("causation_id") or None,
                "causation_ids": sorted(causes), "status": TIMER_ACTIVE, "created_by": row.get("actor") or None, "created_at": iso(now)}])[0]
            self._log(org, inbox["id"], None, inbox["agent_key"], inbox["subject_key"], LC_TIMER_SET, t["created_by"], None,
                      {"timer_id": t["id"], "label": label, "due_at": t["due_at"]}, now)
            return {"timer": t, "created": True}

    def timer_cancel(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            run = self._live_run(org, row["run_id"], int(row["generation"]), now, False) if row.get("run_id") else None
            t = self._t.get(T_TIMERS, org, str(row["timer_id"]))
            if (t is None or (row.get("agent_key") and t["agent_key"] != row["agent_key"])
                    or (row.get("subject_key") and t["subject_key"] != str(row["subject_key"]).strip())
                    or (run is not None and t["inbox_id"] != run["inbox_id"])):
                raise TimerNotFound(ERR_TIMER_NOT_FOUND)
            if t["status"] != TIMER_ACTIVE:
                return {"changed": False, "timer": t}
            t = self._t.update(T_TIMERS, org, t["id"], {"status": TIMER_CANCELLED, "cancelled_at": iso(now)})
            self._log(org, t["inbox_id"], None, t["agent_key"], t["subject_key"], LC_TIMER_CANCELLED, row.get("actor") or None, None,
                      {"timer_id": t["id"], "label": t["label"]}, now)
            return {"changed": True, "timer": t}

    def timers_fire(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        with self._lock:
            now, max_hop, limit = self._now(row), int(row.get("max_hop", 3)), int(row.get("limit", 100))
            due: list[tuple[datetime, str, str]] = []
            for org in _orgs(org_id, self._orgs):
                due += [(parse_ts(t["due_at"]), t["id"], org) for t in self._t.select(T_TIMERS, org, eq={"status": TIMER_ACTIVE})
                        if parse_ts(t["due_at"]) <= now]
            fired, events = 0, []
            for due_at, timer_id, org in sorted(due)[:limit]:
                t = self._t.update(T_TIMERS, org, timer_id, {"status": TIMER_FIRED, "fired_at": iso(now)})
                sid = f"{t['id']}@{due_at.strftime('%Y-%m-%dT%H:%M:%S.%fZ')}"
                if self._first(T_EVENTS_IN, org, agent_key=t["agent_key"], source="timer", source_id=sid):
                    continue
                refused = t["hop"] > max_hop
                ev = self._t.insert(T_EVENTS_IN, org, [{
                    "inbox_id": t["inbox_id"], "agent_key": t["agent_key"], "subject_key": t["subject_key"], "kind": KIND_TIMER,
                    "source": "timer", "source_id": sid, "hop": t["hop"], "correlation_id": t["correlation_id"],
                    "causation_id": t["causation_id"],
                    "payload": {"timer_id": t["id"], "label": t["label"], "due_at": t["due_at"],
                                "late_by_s": (now - due_at).total_seconds(), "payload": t["payload"]},
                    "status": EV_REFUSED if refused else EV_PENDING, "refused_reason": "hop_limit" if refused else None,
                    "received_at": iso(now)}])[0]
                self._log(org, t["inbox_id"], None, t["agent_key"], t["subject_key"], LC_EVENT_REFUSED if refused else LC_TIMER_FIRED,
                          "system", ev["refused_reason"], {"timer_id": t["id"], "event_id": ev["id"], "due_at": t["due_at"]}, now)
                fired += 1
                events.append(ev)
            return {"fired": fired, "events": events}

    def approval_decide(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            decision, actor = row.get("decision"), row.get("actor") or None
            reason = (row.get("reason") or "").strip() or None
            if decision not in DECISIONS:
                raise LedgerInvalid(ERR_INVALID)
            if actor is None:
                raise LedgerInvalid(ERR_ACTOR)  # a decision names who made it
            if decision == DECISION_REJECTED and reason is None:
                raise LedgerInvalid(ERR_REASON)
            if len(str(actor)) > 200 or len(reason or "") > 2000:  # both ride in the decision event: bounded
                raise LedgerInvalid(ERR_INVALID)
            a = self._t.get(T_APPROVALS, org, str(row["approval_id"]))
            if a is None:
                raise ApprovalNotFound(ERR_APPROVAL_NOT_FOUND)
            if a["status"] == APPROVAL_DECIDED:
                return {"accepted": False, "status": "decided", "reason": "already_decided", "approval": a}
            if self._erased(org, a["inbox_id"]):
                reason = None  # the person was erased: a late decision stores no free text about them
            if a["status"] == APPROVAL_EXPIRED or now > parse_ts(a["expires_at"]):
                if a["status"] == APPROVAL_PENDING:
                    a = self._t.update(T_APPROVALS, org, a["id"], {"status": APPROVAL_EXPIRED})
                    self._log(org, a["inbox_id"], a["run_id"], a["agent_key"], a["subject_key"], LC_APPROVAL_EXPIRED, "system", "expired",
                              {"approval_id": a["id"], "expires_at": a["expires_at"]}, now)
                self._log(org, a["inbox_id"], a["run_id"], a["agent_key"], a["subject_key"], LC_APPROVAL_LATE_IGNORED, actor, reason,
                          {"approval_id": a["id"], "decision": decision, "expires_at": a["expires_at"]}, now)
                return {"accepted": False, "status": "expired", "reason": "expired", "approval": a}
            a = self._t.update(T_APPROVALS, org, a["id"], {"status": APPROVAL_DECIDED, "decision": decision, "decided_by": actor,
                                                            "decided_reason": reason, "decided_at": iso(now)})
            self._log(org, a["inbox_id"], a["run_id"], a["agent_key"], a["subject_key"], LC_APPROVAL_DECIDED, actor, reason,
                      {"approval_id": a["id"], "decision": decision}, now)
            refused = a["hop"] > int(row.get("max_hop", 3))
            existing = self._first(T_EVENTS_IN, org, agent_key=a["agent_key"], source="approval", source_id=a["id"])
            ev = existing or self._t.insert(T_EVENTS_IN, org, [{
                "inbox_id": a["inbox_id"], "agent_key": a["agent_key"], "subject_key": a["subject_key"], "kind": KIND_APPROVAL,
                "source": "approval", "source_id": a["id"], "hop": a["hop"], "correlation_id": a["correlation_id"],
                "payload": {"approval_id": a["id"], "decision": decision, "run_id": a["run_id"], "summary": a["summary"],
                            "draft": a["draft"], "decided_by": actor, "reason": reason},
                "status": EV_REFUSED if refused else EV_PENDING, "refused_reason": "hop_limit" if refused else None,
                "received_at": iso(now)}])[0]
            return {"accepted": True, "status": "decided", "wake": ev["status"] == EV_PENDING, "event": ev, "approval": a}

    def switch_set(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            agent, reason, actor = row.get("agent_key"), (row.get("reason") or "").strip(), row.get("actor") or None
            if not reason:
                raise LedgerInvalid(ERR_REASON)
            if not agent or not isinstance(row.get("enabled"), bool):
                raise LedgerInvalid(ERR_INVALID)
            old = self._first(T_SWITCHES, org, agent_key=agent)
            cap = row["daily_cap"] if "daily_cap" in row else (old["daily_cap"] if old else None)
            if cap is not None and int(cap) < 1:
                raise LedgerInvalid(ERR_INVALID)
            mode = row.get("send_mode") or (old["send_mode"] if old else SEND_QUIET)
            if mode not in SEND_MODES:
                raise LedgerInvalid(ERR_INVALID)
            if old and old["enabled"] == row["enabled"] and old["daily_cap"] == cap and old["send_mode"] == mode:
                return {"changed": False, "switch": old}
            patch = {"enabled": row["enabled"], "send_mode": mode, "daily_cap": cap, "updated_by": actor, "reason": reason, "updated_at": iso(now)}
            new = self._t.update(T_SWITCHES, org, old["id"], patch) if old else self._t.insert(T_SWITCHES, org, [{"agent_key": agent, **patch}])[0]
            self._orgs.add(org)
            self._log(org, None, None, agent, None, LC_SWITCH_CHANGED, actor, reason,
                      {"from": {"enabled": bool(old and old["enabled"]), "daily_cap": old["daily_cap"] if old else None,
                                "send_mode": old["send_mode"] if old else SEND_QUIET},
                       "to": {"enabled": row["enabled"], "daily_cap": cap, "send_mode": mode}}, now)
            return {"changed": True, "switch": new}

    def mark_enqueued(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            run = self._t.get(T_RUNS, org, str(row["run_id"]))
            if run is None:
                raise RunNotFound(ERR_RUN_NOT_FOUND)
            if run["outcome"] != OUTCOME_SEND:
                raise LedgerInvalid(ERR_INVALID)
            if run["enqueued_at"] is not None:
                return {"changed": False, "run": run}
            if self._erased(org, run["inbox_id"]):  # erased while the host was handing the draft over: nothing is recorded as sent
                return {"changed": False, "erased": True, "run": run}
            run = self._t.update(T_RUNS, org, run["id"], {"enqueued_at": iso(now)})
            self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_SEND_ENQUEUED, run["worker_id"], None,
                      {"idem_key": run["idem_key"]}, now)
            return {"changed": True, "run": run}

    def requeue(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            actor, reason = str(row.get("actor") or "").strip(), str(row.get("reason") or "").strip()
            if not actor:
                raise LedgerInvalid(ERR_ACTOR)
            if not reason:
                raise LedgerInvalid(ERR_REASON)
            ids = [str(i) for i in (row.get("event_ids") or [])]
            done: list[dict] = []
            for ev in sorted(self._t.select(T_EVENTS_IN, org), key=lambda e: (e["received_at"], e["id"])):
                if ev["id"] in ids and ev["status"] == EV_DEAD and not self._erased(org, ev["inbox_id"]):
                    ev = self._t.update(T_EVENTS_IN, org, ev["id"], {"status": EV_PENDING, "attempts": 0, "passed_over": 0, "run_id": None,
                                                                "settled_at": None, "requeued_at": iso(now)})
                    self._log(org, ev["inbox_id"], None, ev["agent_key"], ev["subject_key"], LC_EVENT_REQUEUED, actor, reason,
                              {"event_id": ev["id"]}, now)
                    done.append(ev)
            return {"requeued": done, "skipped": len(set(ids)) - len(done), "wake": bool(done)}

    def feedback(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            actor, rating = str(row.get("actor") or "").strip(), row.get("rating")
            if not actor:
                raise LedgerInvalid(ERR_ACTOR)
            if rating not in RATINGS:
                raise LedgerInvalid(ERR_INVALID)
            run = self._t.get(T_RUNS, org, str(row["run_id"]))
            if run is None:
                raise RunNotFound(ERR_RUN_NOT_FOUND)
            if run["status"] == RUN_RUNNING:
                raise LedgerInvalid(ERR_RUN_NOT_ENDED)
            reason = None if self._erased(org, run["inbox_id"]) else (str(row.get("reason") or "").strip() or None)  # no free text about an erased person
            self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_RUN_FEEDBACK, actor,
                      reason, {"outcome": run["outcome"]}, now, rating=rating)
            return {"recorded": True, "rating": rating, "run": run}

    def report(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            until = parse_ts(row["until"]) if row.get("until") else now
            since = parse_ts(row["since"]) if row.get("since") else until - timedelta(days=7)
            agent = row.get("agent_key") or None
            latest: dict[str, str] = {}
            for e in sorted(self._t.select(T_LOG, org, eq={"event": LC_RUN_FEEDBACK}), key=lambda e: parse_ts(e["created_at"])):
                latest[e["run_id"]] = e["rating"]  # stable sort: a later row of the same instant wins, like the SQL's id tie-break
            agents: dict[str, dict] = {}
            for r in self._t.select(T_RUNS, org):
                if not since <= parse_ts(r["started_at"]) < until or (agent and r["agent_key"] != agent):
                    continue
                dead = sum(1 for d in self._t.select(T_EVENTS_IN, org, eq={"agent_key": r["agent_key"], "status": EV_DEAD})
                           if d["settled_at"] and since <= parse_ts(d["settled_at"]) < until)
                a = agents.setdefault(r["agent_key"], {"agent_key": r["agent_key"], "runs": 0,
                                                       "outcomes": {o: 0 for o in OUTCOMES}, "dead_events": dead,
                                                       "feedback": {k: 0 for k in RATINGS}})
                a["runs"] += 1
                if r["outcome"]:
                    a["outcomes"][r["outcome"]] += 1
                if r["id"] in latest:
                    a["feedback"][latest[r["id"]]] += 1
            return {"since": iso(since), "until": iso(until), "agents": [agents[k] for k in sorted(agents)]}

    def sends_pending(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        with self._lock:
            runs: list[dict] = []
            for org in _orgs(org_id, self._orgs):
                runs += [r for r in self._t.select(T_RUNS, org, eq={"outcome": OUTCOME_SEND}, is_null=["enqueued_at", "send_expired_at"])]
            runs.sort(key=lambda r: (parse_ts(r["finished_at"]), r["id"]))
            seen: dict[tuple[str, str], int] = {}
            ranked = []
            for r in runs:  # round-robin per (org, agent): the oldest of each first, then the second of each...
                key = (r["org_id"], r["agent_key"])
                seen[key] = seen.get(key, 0) + 1
                ranked.append((seen[key], parse_ts(r["finished_at"]), r["id"], r))
            ranked.sort(key=lambda x: x[:3])
            window, age = [x[3] for x in ranked][: int(row.get("limit", 100))], row.get("max_age_s")
            now = self._now(row)
            return {"runs": [{**r, "too_old": age is not None and parse_ts(r["finished_at"]) < now - timedelta(seconds=int(age))} for r in window]}

    def send_expire(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            reason = str(row.get("reason") or "").strip()
            if not reason:
                raise LedgerInvalid(ERR_REASON)
            run = self._t.get(T_RUNS, org, str(row["run_id"]))
            if run is None:
                raise RunNotFound(ERR_RUN_NOT_FOUND)
            if run["outcome"] != OUTCOME_SEND:
                raise LedgerInvalid(ERR_INVALID)
            if run["enqueued_at"] is not None or run["send_expired_at"] is not None:
                return {"changed": False, "run": run}
            run = self._t.update(T_RUNS, org, run["id"], {"send_expired_at": iso(now)})
            self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_SEND_EXPIRED, "system", reason,
                      {"idem_key": run["idem_key"], "finished_at": run["finished_at"]}, now)
            return {"changed": True, "run": run}

    def send_check(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now = str(org_id), self._now(row)
            run = self._t.get(T_RUNS, org, str(row["run_id"]))
            if run is None:
                raise RunNotFound(ERR_RUN_NOT_FOUND)
            if run["outcome"] != OUTCOME_SEND:
                return {"allowed": False, "reason": "not_a_send"}
            if self._erased(org, run["inbox_id"]):
                return {"allowed": False, "reason": "erased"}
            if run["send_expired_at"] is not None:
                return {"allowed": False, "reason": "expired"}
            if row.get("resolve") and row.get("max_age_s") is not None and parse_ts(run["finished_at"]) < now - timedelta(seconds=int(row["max_age_s"])):
                return {"allowed": False, "reason": "too_old"}  # a stale send is never delivered, in any mode
            why = self._send_blocker(org, run, now)
            if why:
                return {"allowed": False, "reason": why}
            if row.get("resolve"):
                # DELIVERY time: the only place the draft and the subject leave the organ for the outbox; a durable record says when
                self._log(org, run["inbox_id"], run["id"], run["agent_key"], run["subject_key"], LC_SEND_RESOLVED, "system", None,
                          {"idem_key": run["idem_key"]}, now)
                return {"allowed": True, "run_id": run["id"], "agent_key": run["agent_key"], "subject_key": run["subject_key"],
                        "draft": run["draft"], "hop": run["hop"], "correlation_id": run["correlation_id"], "idem_key": run["idem_key"]}
            return {"allowed": True}

    def _send_blocker(self, org: str, run: Mapping[str, Any], now: datetime) -> Optional[str]:
        sw = self._first(T_SWITCHES, org, agent_key=run["agent_key"])
        if not sw or not sw["enabled"]:
            return "switch_off"
        if sw["send_mode"] == SEND_QUIET:
            return "mode_quiet"
        return None if self._send_released(org, run, now) else "approval_missing"

    def _send_released(self, org: str, run: Mapping[str, Any], now: datetime) -> bool:
        sw = self._first(T_SWITCHES, org, agent_key=run["agent_key"])
        if not sw or not sw["enabled"] or sw["send_mode"] == SEND_QUIET:
            return False
        if sw["send_mode"] != SEND_APPROVAL:
            return True
        events = self._t.select(T_EVENTS_IN, org, eq={"run_id": run["id"], "kind": KIND_APPROVAL})
        for e in events:
            a = self._t.get(T_APPROVALS, org, str((e["payload"] or {}).get("approval_id")))
            if not (a and a["inbox_id"] == run["inbox_id"] and a["status"] == APPROVAL_DECIDED and a["decision"] == "approved"
                    and parse_ts(a["decided_at"]) <= parse_ts(a["expires_at"]) and now <= parse_ts(a["expires_at"])):
                return False
        return bool(events)

    def mirror_closed(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org, now, n = str(org_id), self._now(row), 0
            for aid in [str(i) for i in (row.get("approval_ids") or [])]:
                a = self._t.get(T_APPROVALS, org, aid)
                erased = a is not None and str(a["subject_key"]).startswith(ERASED_PREFIX)
                if a is not None and a["status"] == APPROVAL_EXPIRED and a["mirror_closed_at"] is None and (not erased or parse_ts(a["expires_at"]) <= now):
                    self._t.update(T_APPROVALS, org, aid, {"mirror_closed_at": a["expires_at"] if erased else iso(now)})
                    n += 1
            return {"closed": n}

    def erase_subject(self, org_id: str, row: Mapping[str, Any]) -> dict:
        """Mirror of `ain_erase_subject` (read its comment): one atomic call (the lock plays the part of the row and advisory locks)."""
        with self._lock:
            org, now = str(org_id), self._now(row)
            problem = erasure_request_problem(row.get("subject_key"), row.get("actor"), row.get("request_ref"), row.get("reason"))
            if len(str(row.get("pepper") or "")) < TOMBSTONE_PEPPER_MIN:
                raise LedgerInvalid(ERR_INVALID)  # no secret, no erasure: the tombstone would be guessable
            if problem == "actor":
                raise LedgerInvalid(ERR_ACTOR)
            if problem:
                raise LedgerInvalid(ERR_INVALID)
            subject, actor, ref = str(row["subject_key"]).strip(), str(row["actor"]).strip(), str(row["request_ref"]).strip()
            reason = str(row.get("reason") or "").strip() or ERASURE_DEFAULT_REASON
            inboxes = self._t.select(T_INBOXES, org, eq={"subject_key": subject}, order=[("id", False)])
            zero = {k: 0 for k in ("inboxes", "events", "runs", "approvals", "timers", "log_rows", "runs_fenced", "sends_stopped",
                                   "approvals_closed", "timers_cancelled")}
            if not inboxes:
                return {"found": False, **zero, "by_agent": {}}  # nothing matched: nothing written, no record of an erasure
            ids = {i["id"] for i in inboxes}
            stand_in = {i["id"]: f"{ERASED_PREFIX}{uuid4()}" for i in inboxes}

            def mine(r: Mapping[str, Any]) -> bool:
                return r["inbox_id"] in ids

            runs_all = [r for r in self._t.select(T_RUNS, org) if mine(r)]
            aps_all = [a for a in self._t.select(T_APPROVALS, org) if mine(a)]
            events = [e for e in self._t.select(T_EVENTS_IN, org) if mine(e)]
            timers = [t for t in self._t.select(T_TIMERS, org) if mine(t)]

            def unsent(r: Mapping[str, Any]) -> bool:
                return r["outcome"] == OUTCOME_SEND and r["enqueued_at"] is None and r["send_expired_at"] is None

            by_agent: dict[str, dict[str, int]] = {}
            for i in inboxes:
                a = by_agent.setdefault(i["agent_key"], dict.fromkeys(("inboxes", "events_erased", "runs_fenced", "sends_stopped",
                                                                        "approvals_closed", "timers_cancelled"), 0))
                a["inboxes"] += 1
            for e in events:
                by_agent[e["agent_key"]]["events_erased"] += e["status"] in (EV_PENDING, EV_CLAIMED)
            for r in runs_all:
                by_agent[r["agent_key"]]["runs_fenced"] += r["status"] == RUN_RUNNING
                by_agent[r["agent_key"]]["sends_stopped"] += unsent(r)
            for a_ in aps_all:
                by_agent[a_["agent_key"]]["approvals_closed"] += a_["status"] == APPROVAL_PENDING
            for t in timers:
                by_agent[t["agent_key"]]["timers_cancelled"] += t["status"] == TIMER_ACTIVE
            for e in events:  # a hash of every erased source id (no inbox, no subject): a redelivery is not acted on again
                if not str(e["source_id"]).startswith(ERASED_PREFIX):
                    self._tombstones.add((org, tombstone_digest(str(row["pepper"]), org, e["agent_key"], e["source"], e["source_id"])))
            n_unsent = sum(unsent(r) for r in runs_all)
            fenced = 0
            for r in runs_all:  # a run in progress is failed: its lease and generation are gone, so a late finish / heartbeat is refused
                if r["status"] == RUN_RUNNING:
                    self._t.update(T_RUNS, org, r["id"], {"status": RUN_FAILED, "outcome": OUTCOME_FAILED, "reason": "erased", "finished_at": r["started_at"]})
                    fenced += 1  # never the erasure instant on a kept row
            for i in inboxes:
                self._clear_lease(org, i["id"])
            for e in events:
                open_ = e["status"] in (EV_PENDING, EV_CLAIMED)  # a DEAD event stays dead (the period's dead-letter count holds), never requeued
                self._t.update(T_EVENTS_IN, org, e["id"], {
                    "subject_key": stand_in[e["inbox_id"]], "source_id": f"{ERASED_PREFIX}{e['id']}", "payload": {}, "correlation_id": None,
                    "retry_at": None, "status": EV_ERASED if open_ else e["status"], "settled_at": e["received_at"] if open_ else e["settled_at"]})
            for r in self._t.select(T_RUNS, org):
                if not mine(r):
                    continue
                keep = r["reason"] in KEPT_LOG_REASONS or bool(re.fullmatch(KEPT_REASON_PATTERN, str(r["reason"] or "")))
                self._t.update(T_RUNS, org, r["id"], {
                    "subject_key": stand_in[r["inbox_id"]], "reason": r["reason"] if keep else "erased", "correlation_id": None,
                    "draft": {"erased": True} if r["outcome"] == OUTCOME_SEND else None,
                    "send_expired_at": (r["finished_at"] or r["started_at"]) if unsent(r) else r["send_expired_at"]})
            closed = sum(a_["status"] == APPROVAL_PENDING for a_ in aps_all)
            for a_ in aps_all:
                self._t.update(T_APPROVALS, org, a_["id"], {
                    "subject_key": stand_in[a_["inbox_id"]], "summary": None, "draft": None, "decided_reason": None, "correlation_id": None,
                    "status": APPROVAL_EXPIRED if a_["status"] == APPROVAL_PENDING else a_["status"]})
            cancelled = sum(t["status"] == TIMER_ACTIVE for t in timers)
            for t in timers:
                active = t["status"] == TIMER_ACTIVE
                self._t.update(T_TIMERS, org, t["id"], {
                    "subject_key": stand_in[t["inbox_id"]], "label": "erased", "payload": {}, "correlation_id": None,
                    "status": TIMER_CANCELLED if active else t["status"], "cancelled_at": t["created_at"] if active else t["cancelled_at"]})
            logs = [l for l in self._t.select(T_LOG, org) if l["subject_key"] is not None and (l["inbox_id"] in ids or l["subject_key"] == subject)]
            for l in logs:  # the append-only log: dates, actors, events and outcomes stay; subject, free-text reasons and labels go
                detail = None if l["detail"] is None else {k: v for k, v in l["detail"].items() if k != "label"}
                keep = l["reason"] in KEPT_LOG_REASONS or bool(re.fullmatch(KEPT_REASON_PATTERN, str(l["reason"] or "")))
                self._t.update(T_LOG, org, l["id"], {"subject_key": stand_in.get(l["inbox_id"]) or f"{ERASED_PREFIX}{uuid4()}",
                                                       "reason": l["reason"] if keep else None, "detail": detail})
            for i in inboxes:
                self._t.update(T_INBOXES, org, i["id"], {"subject_key": stand_in[i["id"]], "erased": True})
            counts = {"inboxes": len(inboxes), "events": len(events), "runs": len(runs_all), "approvals": len(aps_all), "timers": len(timers),
                      "log_rows": len(logs), "runs_fenced": fenced, "sends_stopped": n_unsent, "approvals_closed": closed,
                      "timers_cancelled": cancelled}
            by_agent = {k: {c: int(n) for c, n in v.items()} for k, v in by_agent.items()}
            # the ONE record: actor + reason code on the DAY only (no reference, no counts, no id: each would lead to one stand-in)
            self._log(org, None, None, None, None, LC_SUBJECT_ERASED, actor, reason, None, now.replace(hour=0, minute=0, second=0, microsecond=0))
            return {"found": True, **counts, "by_agent": by_agent}


_TRANSLATE = (
    (ERR_STALE_LEASE, LeaseLost), (ERR_RUN_NOT_FOUND, RunNotFound), (ERR_ALREADY_FINISHED, RunAlreadyFinished),
    (ERR_TIMER_CAP, TimerCapReached), (ERR_TIMER_NOT_FOUND, TimerNotFound), (ERR_APPROVAL_NOT_FOUND, ApprovalNotFound),
    (ERR_RUN_NOT_ENDED, LedgerInvalid), (ERR_PEPPER, PepperRequired), (ERR_ACTOR, LedgerInvalid), (ERR_SWITCH_OFF, SwitchOff), (ERR_SEND_NOT_ALLOWED, SendNotAllowed), (ERR_REASON, LedgerInvalid), (ERR_DRAFT, LedgerInvalid), (ERR_SOURCE_CONFLICT, SourceConflict), (ERR_PAYLOAD_TOO_LARGE, PayloadTooLarge), (ERR_HOP_LIMIT, HopLimitReached), (ERR_INVALID, LedgerInvalid),
)


class SupabaseInboxLedger:
    """The Real ledger: the `ain_*` RPCs over a SERVICE-ROLE client (schema-pinned, like the other organs)."""

    def __init__(self, client: Any, cfg: AgentInboxConfig) -> None:
        self._client, self._cfg = client, cfg

    def _call(self, name: str, org_id: Optional[str], row: Mapping[str, Any], *, any_org: bool = False) -> dict:
        if org_id is None and not any_org:
            raise ValueError(f"{name}: an org id is required")
        if org_id is not None and not str(org_id).strip():
            raise ValueError(f"{name}: an empty org id is not 'any org' (pass None for every org)")
        try:
            data = self._client.rpc(self._cfg.table(name), {"p_org": None if org_id is None else str(org_id), "p_row": dict(row)}).execute().data
        except Exception as exc:  # noqa: BLE001 - narrowed below: only the RPCs' own refusals are translated, the rest re-raises
            text = str(exc)
            for marker, error in _TRANSLATE:
                if marker in text:
                    raise error(marker) from exc
            raise
        if isinstance(data, list):
            data = data[0] if data else {}
        return dict(data or {})

    def receive(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("receive", org_id, row)

    def claim(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        return self._call("claim", org_id, row, any_org=True)

    def heartbeat(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("heartbeat", org_id, row)

    def finish(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("finish", org_id, row)

    def fail(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("fail", org_id, row)

    def sweep(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        return self._call("sweep", org_id, row, any_org=True)

    def timer_set(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("timer_set", org_id, row)

    def timer_cancel(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("timer_cancel", org_id, row)

    def timers_fire(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        return self._call("timers_fire", org_id, row, any_org=True)

    def approval_decide(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("approval_decide", org_id, row)

    def switch_set(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("switch_set", org_id, row)

    def mark_enqueued(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("mark_enqueued", org_id, row)

    def requeue(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("requeue", org_id, row)

    def feedback(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("feedback", org_id, row)

    def report(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("report", org_id, row)

    def sends_pending(self, org_id: Optional[str], row: Mapping[str, Any]) -> dict:
        return self._call("sends_pending", org_id, row, any_org=True)

    def send_expire(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("send_expire", org_id, row)

    def send_check(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("send_check", org_id, row)

    def mirror_closed(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("mirror_closed", org_id, row)

    def erase_subject(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._call("erase_subject", org_id, row)


@dataclass(frozen=True)
class AgentInboxStore:
    tables: OrgTableStore
    ledger: InboxLedger


def build_agent_inbox_store(cfg: AgentInboxConfig, *, use_fake: bool = False, supabase_client: Any = None) -> AgentInboxStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return AgentInboxStore(tables, FakeInboxLedger(tables))
    return AgentInboxStore(tables, SupabaseInboxLedger(supabase_client, cfg))


__all__ = [
    "AgentInboxStore", "FakeInboxLedger", "InboxLedger", "erasure_request_problem", "SupabaseInboxLedger", "T_APPROVALS", "T_EVENTS_IN", "T_INBOXES", "T_LOG",
    "T_RUNS", "T_SWITCHES", "T_TIMERS", "build_agent_inbox_store", "iso", "parse_ts", "table_specs",
]
