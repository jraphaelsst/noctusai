"""The transition-log contract over a `MockSupabaseClient` (Core billing / license tests).

The seed `FakeTransitionLog` keeps its own in-memory state rows; Core's billing
tests assert on the mock DB's `subscriptions` / `licenses` tables, so this Fake
writes the state column INTO the mock table (what `<aggregate>_transition`
does in Postgres) and keeps the events in memory, with the same answers the
RPCs give: `refused` + `not_found` / `stale_state` / `invalid_actor_kind`,
`ok` + the event otherwise. The RPC itself is proven on real Postgres by the
seed conformance suite and the chain replay of migration 132.

Enters through the production seams only: `BillingContext.subscription_log_override`
/ `license_log_override`, and the `log=` argument of `license_service`.
"""
from __future__ import annotations

import uuid
from typing import Any, Optional

from noctusai_lib.domain.transition_log import TransitionLogConfig, TransitionOutcome


class MockDbTransitionLog:
    def __init__(self, db: Any, cfg: TransitionLogConfig) -> None:
        self.db = db
        self.cfg = cfg
        self.events: list[dict[str, Any]] = []

    def _row(self, org_id: str, key: Any) -> Optional[dict[str, Any]]:
        rows = self.db.table(self.cfg.state_table).select("*").eq("id", str(key)).execute().data or []
        return rows[0] if rows and str(rows[0].get(self.cfg.state_org_column)) == str(org_id) else None

    def _append(self, org_id, key, from_state, to_state, event_type, data, actor_id, actor_kind) -> dict[str, Any]:
        seq = 1 + sum(1 for e in self.events if e["entity_id"] == str(key))
        ev = {
            "id": str(uuid.uuid4()), "org_id": str(org_id), "entity_id": str(key), "seq": seq,
            "from_state": from_state, "to_state": to_state, "event_type": event_type, "data": dict(data or {}),
            "actor_id": actor_id, "actor_kind": actor_kind,
        }
        self.events.append(ev)
        return ev

    def record_created(self, org_id, key, *, data=None, actor_id=None, actor_kind="user", **_: Any) -> TransitionOutcome:
        if actor_kind not in self.cfg.actor_kinds:
            return TransitionOutcome("refused", code="invalid_actor_kind")
        row = self._row(org_id, key)
        if row is None:
            return TransitionOutcome("refused", code="not_found")
        if any(e["entity_id"] == str(key) for e in self.events):
            return TransitionOutcome("refused", code="history_exists")
        return TransitionOutcome("ok", event=self._append(
            org_id, key, None, row.get(self.cfg.state_column), "created", data, actor_id, actor_kind))

    def transition(self, org_id, key, *, from_state, to_state, event_type="transitioned", data=None, actor_id=None,
                   actor_kind="user", **_: Any) -> TransitionOutcome:
        if actor_kind not in self.cfg.actor_kinds:
            return TransitionOutcome("refused", code="invalid_actor_kind")
        row = self._row(org_id, key)
        if row is None:
            return TransitionOutcome("refused", code="not_found")
        current = row.get(self.cfg.state_column)
        if current != from_state:
            return TransitionOutcome("refused", code="stale_state", current_state=current)
        if not any(e["entity_id"] == str(key) for e in self.events):
            self._append(org_id, key, None, current, "imported_initial_state", {"synthetic": True}, None, "synthetic")
        if to_state != current:
            self.db.table(self.cfg.state_table).update({self.cfg.state_column: to_state}).eq("id", str(key)).execute()
        return TransitionOutcome("ok", event=self._append(
            org_id, key, current, to_state, event_type, data, actor_id, actor_kind))

    def of(self, key: Any) -> list[dict[str, Any]]:
        """The events of one entity, in order (excluding the synthetic first one)."""
        return [e for e in self.events if e["entity_id"] == str(key) and e["actor_kind"] != "synthetic"]

    def types(self, key: Any) -> list[str]:
        return [e["event_type"] for e in self.of(key)]


__all__ = ["MockDbTransitionLog"]
