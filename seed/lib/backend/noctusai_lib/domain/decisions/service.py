"""`DecisionService` -- hold a session, record decisions made in it, follow them up, grade them.

A decision is an immutable row; everything that happens to it is an intent-named event (`opened` / `marked_done` / `marked_not_done` /
`cancelled` / `graded` / `follow_up_overdue`), so its status is a PROJECTION of the events (`project_status`), never a column that can
disagree. Kinds / reasons / parties / metrics come from the host's `DecisionsConfig`. The trigger metric is stored AS SEEN; the grade
compares it to an after-snapshot the host supplies through an `AfterSnapshotPort`.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Mapping, Optional, Sequence

from noctusai_lib.domain._organ_common import not_found

from .config import SLUG, DecisionsConfig
from .errors import (
    JA_AVALIADA, JA_RESOLVIDA, NAO_EXECUTADA, VOCABULARIO, AlreadyGraded, DecisionNotFound, NotDone, NotOpen, conflict,
    invalid,
)
from .grading import GradeResult, Snapshot, grade_change
from .port import AfterSnapshotPort
from .store import T_DECISIONS, T_EVENTS, T_SESSIONS, T_SUBJECTS, DecisionStore
from .types import (
    BETTER_HIGHER, EVENT_CANCELLED, EVENT_FOLLOW_UP_OVERDUE, EVENT_GRADED, EVENT_MARKED_DONE, EVENT_MARKED_NOT_DONE, EVENT_OPENED,
    GRADE_INSUFFICIENT, STATUS_CANCELLED, STATUS_DONE, STATUS_GRADED, STATUS_NOT_DONE, STATUS_OPEN,
)

_PAGE = 500
_BATCH = 100
_OUTCOME_STATUS = {EVENT_MARKED_DONE: STATUS_DONE, EVENT_MARKED_NOT_DONE: STATUS_NOT_DONE, EVENT_CANCELLED: STATUS_CANCELLED}


def project_status(events: Iterable[str]) -> str:
    """The status a decision's events add up to (the one derivation): open -> done | not_done | cancelled; done -> graded."""
    seen = set(events)
    if EVENT_GRADED in seen:
        return STATUS_GRADED
    for event, status in _OUTCOME_STATUS.items():
        if event in seen:
            return status
    return STATUS_OPEN


@dataclass(frozen=True)
class DecisionState:
    """A decision with its subjects, its events (oldest first) and the status they project to."""

    decision: dict
    subjects: tuple[dict, ...]
    events: tuple[dict, ...]
    status: str

    @property
    def id(self) -> str:
        return self.decision["id"]

    @property
    def graded(self) -> Optional[dict]:
        return next((e for e in self.events if e["event"] == EVENT_GRADED), None)

    @property
    def follow_up_flagged(self) -> bool:
        return any(e["event"] == EVENT_FOLLOW_UP_OVERDUE for e in self.events)


def _day(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _iso(value: Any) -> str:
    return value.isoformat() if isinstance(value, (datetime, date)) else str(value)


def _chunks(values: Sequence[Any]) -> Iterable[Sequence[Any]]:
    for i in range(0, len(values), _BATCH):
        yield values[i:i + _BATCH]


class DecisionService:
    def __init__(self, store: DecisionStore, cfg: DecisionsConfig) -> None:
        self._s, self._cfg = store, cfg

    # -- validation --------------------------------------------------------------------------------------------
    def _vocab(self, field: str, value: Any, allowed: Sequence[str]) -> str:
        if not isinstance(value, str) or value not in allowed:
            raise invalid(field, f"Valor fora do vocabulário configurado: {field}.", VOCABULARIO)
        return value

    @staticmethod
    def _slug(field: str, value: Any) -> str:
        if not isinstance(value, str) or not SLUG.match(value):
            raise invalid(field, f"Identificador inválido: {field}.")
        return value

    # -- writes ------------------------------------------------------------------------------------------------
    def open_session(self, org_id: str, *, scope_kind: str, scope_ref: str, held_at: Any, kind: str,
                     participants: Sequence[Mapping[str, Any]] = (), notes: Optional[str] = None,
                     actor_id: Optional[str] = None) -> dict:
        """Hold a session. Participants are ROLES (and optionally the party they represent) -- never personal names."""
        self._slug("scope_kind", scope_kind)
        if not isinstance(scope_ref, str) or not scope_ref.strip():
            raise invalid("scope_ref", "Informe a referência do escopo.")
        if self._cfg.session_kinds:
            self._vocab("kind", kind, self._cfg.session_kinds)
        else:
            self._slug("kind", kind)
        people = []
        for p in participants:
            role = self._slug("participants.role", p.get("role"))
            party = p.get("party")
            if party is not None:
                self._vocab("participants.party", party, self._cfg.parties)
            people.append({"role": role, "party": party})
        try:
            held = _iso(held_at)
            datetime.fromisoformat(held.replace("Z", "+00:00"))
        except ValueError:
            raise invalid("held_at", "Data da reunião inválida.") from None
        out = self._s.ledger.open_session(org_id, {
            "scope_kind": scope_kind, "scope_ref": scope_ref.strip(), "held_at": held, "kind": kind, "notes": notes,
            "actor_id": actor_id, "participants": people,
        })
        return self._s.tables.get(T_SESSIONS, org_id, out["session_id"]) or {}

    def open_decision(self, org_id: str, session_id: str, *, kind: str, subjects: Sequence[Mapping[str, str]], reason_code: str,
                      owner_party: str, reason_note: Optional[str] = None, owner_role: Optional[str] = None,
                      due_on: Any = None, review_after_days: Optional[int] = None, trigger: Optional[Snapshot] = None,
                      actor_id: Optional[str] = None, note: Optional[str] = None) -> DecisionState:
        """Record a decision made in `session_id`. `trigger` = the metric that motivated it, AS SEEN now (stored, never recomputed)."""
        self._vocab("kind", kind, self._cfg.kinds)
        self._vocab("reason_code", reason_code, self._cfg.reasons)
        self._vocab("owner_party", owner_party, self._cfg.parties)
        if owner_role is not None:
            self._slug("owner_role", owner_role)
        subs = []
        for s in subjects:
            sk = self._slug("subjects.kind", s.get("kind"))
            if self._cfg.subject_kinds:
                self._vocab("subjects.kind", sk, self._cfg.subject_kinds)
            ref = str(s.get("ref") or "").strip()
            if not ref:
                raise invalid("subjects.ref", "Informe a referência do assunto.")
            subs.append({"kind": sk, "ref": ref})
        if not subs:
            raise invalid("subjects", "Uma decisão precisa de ao menos um assunto.")
        days = review_after_days if review_after_days is not None else self._cfg.default_review_after_days
        if isinstance(days, bool) or not isinstance(days, int) or days < 1:
            raise invalid("review_after_days", "O prazo de revisão deve ser um inteiro positivo.")
        session = self._s.tables.get(T_SESSIONS, org_id, str(session_id))
        if session is None:
            raise not_found("Decisão")
        row: dict[str, Any] = {
            "event": EVENT_OPENED, "session_id": str(session_id), "kind": kind, "reason_code": reason_code, "reason_note": reason_note,
            "owner_party": owner_party, "owner_role": owner_role, "due_on": _iso(_day(due_on)) if due_on else None,
            "review_after_days": days, "review_on": _iso(_day(session["held_at"]) + timedelta(days=days)),
            "subjects": subs, "actor_id": actor_id, "note": note,
        }
        if trigger is not None:
            if trigger.metric not in self._cfg.metrics:
                raise invalid("trigger.metric", "Métrica fora do vocabulário configurado.", VOCABULARIO)
            if trigger.value is None or not trigger.captured_at:
                raise invalid("trigger", "O gatilho precisa de valor e da data em que foi visto.")
            row.update({
                "trigger_metric": trigger.metric, "trigger_value": trigger.value, "trigger_window": trigger.window,
                "trigger_source": trigger.source, "trigger_captured_at": _iso(trigger.captured_at),
                "trigger_definition_version": trigger.definition_version,
            })
        try:
            out = self._s.ledger.record(org_id, row)
        except DecisionNotFound as exc:
            raise not_found("Decisão") from exc
        return self.state(org_id, out["decision_id"])

    def mark_done(self, org_id: str, decision_id: str, *, actor_id: Optional[str] = None, note: Optional[str] = None) -> DecisionState:
        return self._event(org_id, decision_id, EVENT_MARKED_DONE, actor_id=actor_id, note=note)

    def mark_not_done(self, org_id: str, decision_id: str, *, actor_id: Optional[str] = None, note: Optional[str] = None) -> DecisionState:
        return self._event(org_id, decision_id, EVENT_MARKED_NOT_DONE, actor_id=actor_id, note=note)

    def cancel(self, org_id: str, decision_id: str, *, actor_id: Optional[str] = None, note: Optional[str] = None) -> DecisionState:
        return self._event(org_id, decision_id, EVENT_CANCELLED, actor_id=actor_id, note=note)

    def flag_overdue(self, org_id: str, decision_id: str, *, note: Optional[str] = None) -> DecisionState:
        """Record `follow_up_overdue` once for an open decision (a repeat is a no-op)."""
        return self._event(org_id, decision_id, EVENT_FOLLOW_UP_OVERDUE, note=note)

    def _event(self, org_id: str, decision_id: str, event: str, **extra: Any) -> DecisionState:
        try:
            self._s.ledger.record(org_id, {"decision_id": str(decision_id), "event": event, **extra})
        except DecisionNotFound as exc:
            raise not_found("Decisão") from exc
        except NotOpen as exc:
            raise conflict(JA_RESOLVIDA, "Esta decisão já foi resolvida.", decision_id=str(decision_id)) from exc
        return self.state(org_id, decision_id)

    def grade(self, org_id: str, decision_id: str, port: AfterSnapshotPort, *, actor_id: Optional[str] = None) -> DecisionState:
        """Grade a DONE decision: trigger snapshot (as stored) vs the port's after-snapshot. Insufficient data is a grade, not an error."""
        state = self.state(org_id, decision_id)
        if state.status == STATUS_GRADED:
            raise conflict(JA_AVALIADA, "Esta decisão já foi avaliada.", decision_id=str(decision_id))
        if state.status != STATUS_DONE:
            raise conflict(NAO_EXECUTADA, "Só uma decisão executada pode ser avaliada.", decision_id=str(decision_id))
        d = state.decision
        before = None
        if d.get("trigger_metric"):
            before = Snapshot(d["trigger_metric"], _num(d.get("trigger_value")), d.get("trigger_window"), d.get("trigger_source"),
                              d.get("trigger_captured_at"), d.get("trigger_definition_version"))
        after = self._after(port, org_id, state)
        better = self._cfg.metrics.get(before.metric, BETTER_HIGHER) if before else BETTER_HIGHER
        result: GradeResult = grade_change(before, after, better, tolerance_pct=self._cfg.tolerance_pct)
        row = {"decision_id": str(decision_id), "event": EVENT_GRADED, "actor_id": actor_id, "grade": result.grade,
               "delta": result.delta, "delta_pct": result.delta_pct,
               "note": result.reason if result.grade == GRADE_INSUFFICIENT else None}
        if after is not None:
            row.update({"after_metric": after.metric, "after_value": after.value, "after_window": after.window,
                        "after_source": after.source, "after_captured_at": after.captured_at})
        try:
            self._s.ledger.record(org_id, row)
        except NotDone as exc:
            raise conflict(NAO_EXECUTADA, "Só uma decisão executada pode ser avaliada.", decision_id=str(decision_id)) from exc
        except AlreadyGraded as exc:
            raise conflict(JA_AVALIADA, "Esta decisão já foi avaliada.", decision_id=str(decision_id)) from exc
        return self.state(org_id, decision_id)

    def _after(self, port: AfterSnapshotPort, org_id: str, state: DecisionState) -> Optional[Snapshot]:
        return port.snapshot_for(org_id, {**state.decision, "subjects": [dict(s) for s in state.subjects]})

    # -- reads -------------------------------------------------------------------------------------------------
    def history(self, org_id: str, decision_id: str) -> list[dict]:
        """Every event of the decision, oldest first (the audit trail)."""
        return self._s.tables.select(T_EVENTS, org_id, eq={"decision_id": str(decision_id)}, order=[("created_at", False)])

    def state(self, org_id: str, decision_id: str) -> DecisionState:
        decision = self._s.tables.get(T_DECISIONS, org_id, str(decision_id))
        if decision is None:
            raise not_found("Decisão")
        return self._states(org_id, [decision])[0]

    def _states(self, org_id: str, decisions: list[dict]) -> list[DecisionState]:
        ids = [d["id"] for d in decisions]
        subjects: dict[str, list[dict]] = {i: [] for i in ids}
        events: dict[str, list[dict]] = {i: [] for i in ids}
        for chunk in _chunks(ids):
            for table, into in ((T_SUBJECTS, subjects), (T_EVENTS, events)):
                for r in self._select_all(table, org_id, in_={"decision_id": list(chunk)}, order=[("created_at", False)]):
                    into[r["decision_id"]].append(r)
        return [DecisionState(d, tuple(subjects[d["id"]]), tuple(events[d["id"]]), project_status(e["event"] for e in events[d["id"]]))
                for d in decisions]

    def _select_all(self, table: str, org_id: str, **filters: Any) -> list[dict]:
        out: list[dict] = []
        while True:
            page = self._s.tables.select(table, org_id, limit=_PAGE, offset=len(out), **filters)
            out += page
            if len(page) < _PAGE:
                return out

    def _scoped(self, org_id: str, scope: Optional[tuple[str, str]], filters: dict[str, Any]) -> list[dict]:
        """Decisions matching `filters`, optionally only those of the sessions of `scope = (scope_kind, scope_ref)`."""
        if scope is None:
            return self._select_all(T_DECISIONS, org_id, order=[("created_at", False)], **filters)
        sessions = self._select_all(T_SESSIONS, org_id, eq={"scope_kind": scope[0], "scope_ref": scope[1]})
        out: list[dict] = []
        for chunk in _chunks([s["id"] for s in sessions]):
            out += self._select_all(T_DECISIONS, org_id, in_={"session_id": list(chunk)}, order=[("created_at", False)], **filters)
        return out

    def due_for_review(self, org_id: str, as_of: Any, *, scope: Optional[tuple[str, str]] = None) -> list[DecisionState]:
        """Decisions marked done whose review date has come and that have no grade yet, oldest review first."""
        rows = self._scoped(org_id, scope, {"lte": {"review_on": _iso(_day(as_of))}, "not_null": ["review_on"]})
        out = [s for s in self._states(org_id, rows) if s.status == STATUS_DONE]
        return sorted(out, key=lambda s: s.decision["review_on"])

    def overdue_without_follow_up(self, org_id: str, as_of: Any, *, scope: Optional[tuple[str, str]] = None) -> list[DecisionState]:
        """Open decisions whose `due_on` is before `as_of` and that nobody flagged yet, most overdue first."""
        rows = self._scoped(org_id, scope, {"lte": {"due_on": _iso(_day(as_of) - timedelta(days=1))}, "not_null": ["due_on"]})
        out = [s for s in self._states(org_id, rows) if s.status == STATUS_OPEN and not s.follow_up_flagged]
        return sorted(out, key=lambda s: s.decision["due_on"])

    def flag_overdue_all(self, org_id: str, as_of: Any, *, scope: Optional[tuple[str, str]] = None) -> list[DecisionState]:
        """Record `follow_up_overdue` for every decision `overdue_without_follow_up` finds; returns their new states."""
        return [self.flag_overdue(org_id, s.id) for s in self.overdue_without_follow_up(org_id, as_of, scope=scope)]

    def grade_due(self, org_id: str, as_of: Any, port: AfterSnapshotPort, *, scope: Optional[tuple[str, str]] = None) -> list[DecisionState]:
        """Grade every decision `due_for_review` finds; returns their new states."""
        return [self.grade(org_id, s.id, port) for s in self.due_for_review(org_id, as_of, scope=scope)]

    def decisions_about(self, org_id: str, subject_kind: str, subject_ref: str) -> list[DecisionState]:
        """Every decision that has `(subject_kind, subject_ref)` as a subject, newest first (a subject's history across meetings)."""
        subs = self._select_all(T_SUBJECTS, org_id, eq={"subject_kind": subject_kind, "subject_ref": subject_ref})
        ids = [s["decision_id"] for s in subs]
        rows: list[dict] = []
        for chunk in _chunks(ids):
            rows += self._select_all(T_DECISIONS, org_id, in_={"id": list(chunk)})
        return sorted(self._states(org_id, rows), key=lambda s: s.decision["created_at"], reverse=True)


def _num(value: Any) -> Optional[float]:
    return None if value is None else float(value)


__all__ = ["DecisionService", "DecisionState", "project_status"]
