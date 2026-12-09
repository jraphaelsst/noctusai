"""The platform watch's judgment: a handler that applies fixed rules, and a decider that turns its verdict into send / quiet.

No model is called anywhere. The handler never sends; it returns a verdict and, for a would-be e-mail, the fixed-text draft. The decider
owns the one policy question the organ cannot answer for it: in `quiet` mode a `send` is refused by the organ and a quiet run keeps only
its reason, so the decider itself returns quiet with the reason `avisaria:<rule>` -- the trial's week one then leaves data.

Rule order on the timer that fires 15 minutes after an event: product asleep -> recovered -> already told in 24 h -> daily limit -> send.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Callable, Mapping, Optional, Protocol

from noctusai_lib.domain.agent_inbox import ClaimedRun, HandlerResult, RunContext, SendDecision
from noctusai_lib.domain.outbox.types import STATUS_ENTREGUE

from app.services.operations_service import overdue_since, parse_ts
from app.services.platform_watch.sources import AGENT_KEY, STOPPED_PRODUCT_AT, SupabaseWatchReader
from app.services.platform_watch.templates import draft_for

WAIT = timedelta(minutes=15)       # an event waits this long to see whether the routine recovers by itself
TOLD_WINDOW = timedelta(hours=24)  # one subject is e-mailed at most once in this window
DAILY_LIMIT = 5                    # e-mails (or would-be e-mails in quiet mode) in 24 h, across subjects
RULE_SEND = "ainda_falhando"
WOULD_SEND = "avisaria:"           # prefix of the reason a quiet-mode run records instead of sending


class Facts(Protocol):
    def asleep(self, product: str) -> bool: ...
    def still_failing(self, payload: Mapping[str, Any]) -> bool: ...
    def told_24h(self, subject: str) -> int: ...
    def sent_24h(self) -> int: ...


class DbFacts:
    """The current state a rule needs, read only when a 15-minute timer fires (an idle tick never calls it)."""

    def __init__(self, reader: SupabaseWatchReader, get_inbox: Callable[[], Any], get_outbox: Callable[[], Any], org_id: str,
                 destino: str, clock: Callable[[], datetime]) -> None:
        self._r, self._inbox, self._outbox, self._org, self._destino, self._clock = reader, get_inbox, get_outbox, org_id, destino, clock

    def asleep(self, product: str) -> bool:
        return product not in self._r.awake()

    def still_failing(self, payload: Mapping[str, Any]) -> bool:
        now, rows = self._clock(), self._r.routines()
        product, job, kind = str(payload.get("product")), str(payload.get("job") or ""), payload.get("kind")
        late = [r for r in rows if r.get("product") == product and overdue_since(dict(r), parse_ts(r.get("last_started_at")), now) is not None]
        if kind == "paradas":
            return len(late) >= STOPPED_PRODUCT_AT
        if kind == "faltou":
            return any(r.get("job") == job for r in late)
        return any(r.get("job") == job and r.get("last_status") == "error" for r in rows if r.get("product") == product) \
            or any(r.get("job") == job for r in late)

    def _delivered_run_ids(self) -> set[str]:
        msgs = self._outbox().listar(self._org, status=STATUS_ENTREGUE, destino=self._destino, limit=100)
        return {str(m.payload.get("run_id")) for m in msgs}

    def _told(self, subject: Optional[str]) -> int:
        """E-mails that REALLY left (outbox `entregue`) plus quiet-mode would-be e-mails, within 24 h. A send that was lost does not count."""
        cutoff = self._clock() - TOLD_WINDOW
        delivered = self._delivered_run_ids()
        n = 0
        for run in self._inbox().runs(self._org, AGENT_KEY, subject, limit=200):
            started = parse_ts(run.get("started_at"))
            if started is None or started < cutoff:
                continue
            if (run.get("outcome") == "send" and str(run.get("id")) in delivered) or \
                    (run.get("outcome") == "quiet" and str(run.get("reason") or "").startswith(WOULD_SEND)):
                n += 1
        return n

    def told_24h(self, subject: str) -> int:
        return self._told(subject)

    def sent_24h(self) -> int:
        return self._told(None)


class PlatformWatchHandler:
    def __init__(self, facts: Facts, clock: Callable[[], datetime], wait: timedelta = WAIT) -> None:
        self._facts, self._clock, self._wait = facts, clock, wait

    def __call__(self, ctx: RunContext) -> HandlerResult:
        events = ctx.events
        timers = [e for e in events if e.kind == "timer"]
        if not timers:  # a new failure: wait before telling anyone
            first = events[0]
            ctx.set_timer(f"confirmar:{first.source_id}"[:200], self._clock() + self._wait, payload=dict(first.payload))
            return _quiet("aguardando_confirmacao")
        fired = dict(timers[-1].payload)  # the organ wraps the timer's own payload (the alert we filed) under `payload`
        payload = dict(fired.get("payload") or {})
        product = str(payload.get("product") or "")
        if self._facts.asleep(product):
            return _quiet("produto_adormecido")
        if not self._facts.still_failing(payload):
            return _quiet("recuperou")
        if self._facts.told_24h(ctx.run.subject_key) > 0:
            return _quiet("ja_avisado")
        if self._facts.sent_24h() >= DAILY_LIMIT:
            return _quiet("limite_diario")
        return HandlerResult(draft=draft_for(payload), summary={"subject": ctx.run.subject_key, "kind": payload.get("kind")},
                             detail={"decision": "send", "reason": RULE_SEND})


def _quiet(reason: str) -> HandlerResult:
    return HandlerResult(detail={"decision": "quiet", "reason": reason})


class PlatformWatchDecider:
    """`send_mode()` is read per decision: the owner may change the mode while the agent runs."""

    def __init__(self, send_mode: Callable[[], str]) -> None:
        self._mode = send_mode

    def decide(self, run: ClaimedRun, result: HandlerResult) -> SendDecision:
        detail = result.detail or {}
        reason = str(detail.get("reason") or "sem_motivo")
        if detail.get("decision") != "send" or not isinstance(result.draft, dict):
            return SendDecision("quiet", reason)
        if self._mode() == "quiet":
            return SendDecision("quiet", f"{WOULD_SEND}{reason}")
        return SendDecision("send", reason, draft=result.draft, summary=result.summary)
