"""The platform watch's judgment: a handler that applies fixed rules, and a decider that turns its verdict into send / quiet.

No model is called anywhere. The handler never sends; it returns a verdict and, for a would-be e-mail, the fixed-text draft. The decider
owns the one policy question the organ cannot answer for it: in `quiet` mode a `send` is refused by the organ and a quiet run keeps only
its reason, so the decider itself returns quiet with the reason `avisaria:<rule>` -- the trial's week one then leaves data.

Rule order on the timer that fires 15 minutes after an event: product asleep -> recovered -> already told in 24 h -> daily limit -> send.

"Told" and the daily count are by DECISION, not by delivery: a send that is waiting for the drain (not yet enqueued, `pendente`,
`falhou`, `retido`) already counts, because one tick judges many inboxes before the drain delivers any of them. Only a message that
ended `morta` / `nao_suportado` (or a run that expired) is given back: that e-mail never left.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Callable, Iterable, Mapping, Optional, Protocol

from noctusai_lib.domain.agent_inbox import ClaimedRun, HandlerResult, RunContext, SendDecision
from noctusai_lib.domain.outbox.types import STATUS_MORTA, STATUS_NAO_SUPORTADO

from app.services.operations_service import overdue_since, parse_ts
from app.services.platform_watch.sources import AGENT_KEY, STOPPED_PRODUCT_AT, Candidate, SupabaseWatchReader
from app.services.platform_watch.templates import draft_for

WAIT = timedelta(minutes=15)       # an event waits this long to see whether the routine recovers by itself
TOLD_WINDOW = timedelta(hours=24)  # one subject is e-mailed at most once in this window
DAILY_LIMIT = 5                    # e-mails (or would-be e-mails in quiet mode) in 24 h, across subjects
RULE_SEND = "ainda_falhando"
WOULD_SEND = "avisaria:"           # prefix of the reason a quiet-mode run records instead of sending


class Facts(Protocol):
    def asleep(self, product: str) -> bool: ...
    def still_failing(self, payload: Mapping[str, Any]) -> bool: ...
    def counts_24h(self, subject: str) -> tuple[int, int]: ...  # (told for this subject, sent across subjects), ONE read per judgment
    def admit(self, candidates: Iterable[Candidate]) -> tuple[list[Candidate], dict[str, int]]: ...


class DbFacts:
    """The current state a rule needs, read only when a 15-minute timer fires or a collection has candidates (an idle tick never calls it)."""

    def __init__(self, reader: SupabaseWatchReader, get_inbox: Callable[[], Any], get_outbox: Callable[[], Any], org_id: str,
                 destino: str, clock: Callable[[], datetime], send_mode: Callable[[], str] = lambda: "auto") -> None:
        self._r, self._inbox, self._outbox, self._org, self._destino, self._clock = reader, get_inbox, get_outbox, org_id, destino, clock
        self._mode = send_mode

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

    def _dead_run_ids(self) -> set[str]:
        """Runs whose message ended for good without leaving: they are given back to the count."""
        dead: set[str] = set()
        for status in (STATUS_MORTA, STATUS_NAO_SUPORTADO):
            dead |= {str(m.payload.get("run_id")) for m in self._outbox().listar(self._org, status=status, destino=self._destino, limit=100)}
        return dead

    def _counted(self) -> list[dict]:
        """The runs of the last 24 h that count: a decided send that did not end dead, and (quiet mode only) a would-be send."""
        cutoff, quiet = self._clock() - TOLD_WINDOW, self._mode() == "quiet"
        runs = [r for r in self._inbox().runs(self._org, AGENT_KEY, None, limit=500)
                if (started := parse_ts(r.get("started_at"))) is not None and started >= cutoff]
        dead = self._dead_run_ids() if any(r.get("outcome") == "send" for r in runs) else set()
        return [r for r in runs if (r.get("outcome") == "send" and r.get("status") != "expired" and str(r.get("id")) not in dead)
                or (quiet and r.get("outcome") == "quiet" and str(r.get("reason") or "").startswith(WOULD_SEND))]

    def counts_24h(self, subject: str) -> tuple[int, int]:
        counted = self._counted()
        return sum(1 for r in counted if r.get("subject_key") == subject), len(counted)

    def admit(self, candidates: Iterable[Candidate]) -> tuple[list[Candidate], dict[str, int]]:
        """File no event for a subject already told in 24 h, nor any while the daily limit is reached: such an event can only end in
        `ja_avisado` / `limite_diario`, and filing it hourly spent the agent's whole run budget on subjects that were already answered."""
        cands = list(candidates)
        if not cands:
            return [], {"told": 0, "limit": 0}
        counted = self._counted()
        if len(counted) >= DAILY_LIMIT:
            return [], {"told": 0, "limit": len(cands)}
        told = {r.get("subject_key") for r in counted}
        kept = [c for c in cands if c.subject not in told]
        return kept, {"told": len(cands) - len(kept), "limit": 0}


class PlatformWatchHandler:
    def __init__(self, facts: Facts, clock: Callable[[], datetime], wait: timedelta = WAIT) -> None:
        self._facts, self._clock, self._wait = facts, clock, wait

    def admit(self, candidates: Iterable[Candidate]) -> tuple[list[Candidate], dict[str, int]]:
        return self._facts.admit(candidates)

    def __call__(self, ctx: RunContext) -> HandlerResult:
        timers = [e for e in ctx.events if e.kind == "timer"]
        for event in (e for e in ctx.events if e.kind != "timer"):  # every NEW alert in the batch waits its own fifteen minutes
            ctx.set_timer(f"confirmar:{event.source_id}"[:200], self._clock() + self._wait, payload=dict(event.payload))
        if not timers:
            return _quiet("aguardando_confirmacao")
        verdicts = []
        for timer in timers:  # the organ wraps the timer's own payload (the alert we filed) under `payload`
            payload = dict(dict(timer.payload).get("payload") or {})
            verdicts.append((payload, self._judge(ctx, payload)))
        for payload, reason in reversed(verdicts):  # the latest still-failing situation is the one the e-mail names
            if reason is None:
                return HandlerResult(draft=draft_for(payload), summary={"subject": ctx.run.subject_key, "kind": payload.get("kind")},
                                     detail={"decision": "send", "reason": RULE_SEND})
        return _quiet(verdicts[-1][1] or "sem_motivo")

    def _judge(self, ctx: RunContext, payload: Mapping[str, Any]) -> Optional[str]:
        """None = send; otherwise the reason for staying quiet."""
        if self._facts.asleep(str(payload.get("product") or "")):
            return "produto_adormecido"
        if not self._facts.still_failing(payload):
            return "recuperou"
        told, sent = self._facts.counts_24h(ctx.run.subject_key)
        if told > 0:
            return "ja_avisado"
        if sent >= DAILY_LIMIT:
            return "limite_diario"
        return None


def _quiet(reason: str) -> HandlerResult:
    return HandlerResult(detail={"decision": "quiet", "reason": reason})


class PlatformWatchDecider:
    """`send_mode()` is read per decision: the owner may change the mode while the agent runs. The agent has two modes, `quiet` and `auto`;
    `approval` is refused loudly by the job before anything is collected, and here (belt and braces) it can never become a send."""

    def __init__(self, send_mode: Callable[[], str]) -> None:
        self._mode = send_mode

    def decide(self, run: ClaimedRun, result: HandlerResult) -> SendDecision:
        detail = result.detail or {}
        reason = str(detail.get("reason") or "sem_motivo")
        if detail.get("decision") != "send" or not isinstance(result.draft, dict):
            return SendDecision("quiet", reason)
        mode = self._mode()
        if mode == "quiet":
            return SendDecision("quiet", f"{WOULD_SEND}{reason}")
        if mode != "auto":
            return SendDecision("quiet", "modo_nao_suportado")
        return SendDecision("send", reason, draft=result.draft, summary=result.summary)
