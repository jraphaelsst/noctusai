"""The decisions store: row reads (`OrgTableStore`) + the atomic `DecisionLedger` (Protocol + Fake + Supabase).

The two writes that must be atomic -- a session with its participants, a decision with its subjects and `opened` event, and every
later event under its rules -- are the ledger. The Supabase one calls the `dec_open_session` / `dec_record` RPCs; the Fake mirrors
them over the Fake tables so the SAME suite runs against both.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol, runtime_checkable

from noctusai_lib.domain._organ_common import OrgTableStore, TableSpec, UniqueKey, make_org_table_store

from .config import DecisionsConfig
from .errors import AlreadyGraded, DecisionNotFound, NotDone, NotOpen
from .sql import ERR_ALREADY_GRADED, ERR_NOT_DONE, ERR_NOT_FOUND, ERR_NOT_OPEN, UQ_GRADED, UQ_OPENED, UQ_OUTCOME, UQ_OVERDUE, UQ_SUBJECTS
from .types import (
    EVENT_FOLLOW_UP_OVERDUE, EVENT_GRADED, EVENT_KINDS, EVENT_MARKED_DONE, EVENT_OPENED, OUTCOME_EVENTS,
)

T_SESSIONS, T_PARTICIPANTS, T_DECISIONS, T_SUBJECTS, T_EVENTS = "sessions", "participants", "decisions", "subjects", "events"
_DECISION_COLS = (
    "session_id", "kind", "reason_code", "reason_note", "owner_party", "owner_role", "due_on", "review_after_days", "review_on",
    "trigger_metric", "trigger_value", "trigger_window", "trigger_source", "trigger_captured_at", "trigger_definition_version",
)
_EVENT_COLS = (
    "actor_id", "note", "after_metric", "after_value", "after_window", "after_source", "after_captured_at", "grade", "delta", "delta_pct",
)


def table_specs(cfg: DecisionsConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guards the DDL carries (so the Fake refuses what the database refuses)."""
    p = cfg.table_prefix
    key = ("decision_id",)

    def when(*events: str):
        return lambda r: r.get("event") in events

    return {
        T_SESSIONS: TableSpec(cfg.table(T_SESSIONS), timestamps=("created_at",), defaults={"notes": None, "actor_id": None}),
        T_PARTICIPANTS: TableSpec(cfg.table(T_PARTICIPANTS), timestamps=("created_at",), defaults={"party": None}),
        T_DECISIONS: TableSpec(cfg.table(T_DECISIONS), timestamps=("created_at",), defaults={c: None for c in _DECISION_COLS}),
        T_SUBJECTS: TableSpec(
            cfg.table(T_SUBJECTS), timestamps=("created_at",),
            unique=(UniqueKey(UQ_SUBJECTS.format(p=p), ("decision_id", "subject_kind", "subject_ref")),),
        ),
        T_EVENTS: TableSpec(
            cfg.table(T_EVENTS), timestamps=("created_at",),
            unique=(
                UniqueKey(UQ_OPENED.format(p=p), key, where=when(EVENT_OPENED)),
                UniqueKey(UQ_OUTCOME.format(p=p), key, where=when(*OUTCOME_EVENTS)),
                UniqueKey(UQ_GRADED.format(p=p), key, where=when(EVENT_GRADED)),
                UniqueKey(UQ_OVERDUE.format(p=p), key, where=when(EVENT_FOLLOW_UP_OVERDUE)),
            ),
            defaults={c: None for c in _EVENT_COLS},
        ),
    }


@runtime_checkable
class DecisionLedger(Protocol):
    """The atomic writes (RPC shapes). `open_session` -> `{"changed", "session_id"}`; `record` -> `{"changed", "event", "decision_id"}`.
    `record` raises `DecisionNotFound` / `NotOpen` / `NotDone` / `AlreadyGraded`."""

    def open_session(self, org_id: str, row: Mapping[str, Any]) -> dict: ...

    def record(self, org_id: str, row: Mapping[str, Any]) -> dict: ...


class FakeDecisionLedger:
    """In-memory ledger over the Fake tables: same refusals, same rows, same idempotence as the RPCs."""

    def __init__(self, tables: OrgTableStore) -> None:
        self._t = tables

    def open_session(self, org_id: str, row: Mapping[str, Any]) -> dict:
        saved = self._t.insert(T_SESSIONS, org_id, [{
            "scope_kind": row["scope_kind"], "scope_ref": row["scope_ref"], "held_at": row["held_at"], "kind": row["kind"],
            "notes": row.get("notes"), "actor_id": row.get("actor_id"),
        }])[0]
        parts = [{"session_id": saved["id"], "role": p["role"], "party": p.get("party")} for p in row.get("participants") or ()]
        if parts:
            self._t.insert(T_PARTICIPANTS, org_id, parts)
        return {"changed": True, "session_id": saved["id"]}

    def _events(self, org_id: str, decision_id: str) -> list[str]:
        return [r["event"] for r in self._t.select(T_EVENTS, org_id, eq={"decision_id": decision_id})]

    def record(self, org_id: str, row: Mapping[str, Any]) -> dict:
        event = row["event"]
        if event not in EVENT_KINDS:
            raise ValueError(f"unknown decisions event {event!r}")
        if event == EVENT_OPENED:
            if self._t.get(T_SESSIONS, org_id, str(row["session_id"])) is None:
                raise DecisionNotFound(ERR_NOT_FOUND)
            decision = self._t.insert(T_DECISIONS, org_id, [{c: row.get(c) for c in _DECISION_COLS}])[0]
            decision_id = decision["id"]
            subjects = [{"decision_id": decision_id, "subject_kind": s["kind"], "subject_ref": s["ref"]} for s in row.get("subjects") or ()]
            if subjects:
                self._t.insert(T_SUBJECTS, org_id, subjects)
        else:
            decision_id = str(row["decision_id"])
            if self._t.get(T_DECISIONS, org_id, decision_id) is None:
                raise DecisionNotFound(ERR_NOT_FOUND)
            seen = self._events(org_id, decision_id)
            has_outcome = any(e in OUTCOME_EVENTS for e in seen)
            if event in OUTCOME_EVENTS and has_outcome:
                raise NotOpen(ERR_NOT_OPEN)
            if event == EVENT_GRADED:
                if EVENT_MARKED_DONE not in seen:
                    raise NotDone(ERR_NOT_DONE)
                if EVENT_GRADED in seen:
                    raise AlreadyGraded(ERR_ALREADY_GRADED)
            if event == EVENT_FOLLOW_UP_OVERDUE:
                if EVENT_FOLLOW_UP_OVERDUE in seen:
                    return {"changed": False, "event": None, "decision_id": decision_id}
                if has_outcome:
                    raise NotOpen(ERR_NOT_OPEN)
        saved = self._t.insert(T_EVENTS, org_id, [{"decision_id": decision_id, "event": event, **{c: row.get(c) for c in _EVENT_COLS}}])[0]
        return {"changed": True, "event": event, "decision_id": decision_id, "row": saved}


class SupabaseDecisionLedger:
    """The Real ledger: the `dec_open_session` / `dec_record` RPCs over a SERVICE-ROLE client (schema-pinned, like the other organs)."""

    def __init__(self, client: Any, cfg: DecisionsConfig) -> None:
        self._client, self._cfg = client, cfg

    def _rpc(self, name: str, org_id: str, row: Mapping[str, Any]) -> dict:
        try:
            data = self._client.rpc(self._cfg.table(name), {"p_org": str(org_id), "p_row": dict(row)}).execute().data
        except Exception as exc:  # noqa: BLE001 - narrowed below: only the RPC's own refusals are translated, the rest re-raises
            text = str(exc)
            for marker, cls in ((ERR_NOT_FOUND, DecisionNotFound), (ERR_NOT_OPEN, NotOpen), (ERR_NOT_DONE, NotDone), (ERR_ALREADY_GRADED, AlreadyGraded)):
                if marker in text:
                    raise cls(marker) from exc
            raise
        if isinstance(data, list):
            data = data[0] if data else {}
        return dict(data or {})

    def open_session(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._rpc("open_session", org_id, row)

    def record(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._rpc("record", org_id, row)


@dataclass(frozen=True)
class DecisionStore:
    tables: OrgTableStore
    ledger: DecisionLedger


def build_decisions_store(cfg: DecisionsConfig, *, use_fake: bool = False, supabase_client: Any = None) -> DecisionStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return DecisionStore(tables, FakeDecisionLedger(tables))
    return DecisionStore(tables, SupabaseDecisionLedger(supabase_client, cfg))


__all__ = [
    "DecisionLedger", "DecisionStore", "FakeDecisionLedger", "SupabaseDecisionLedger", "T_DECISIONS", "T_EVENTS", "T_PARTICIPANTS",
    "T_SESSIONS", "T_SUBJECTS", "build_decisions_store", "table_specs",
]
