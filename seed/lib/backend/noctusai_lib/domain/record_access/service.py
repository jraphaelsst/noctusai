"""`RecordAccess` -- grant / revoke / ask, on top of the event store (Fake or Real: the store is the seam).

The log is the truth: `participants()` folds the stream; the sync projection (`record_access_participantes`) is the
read model the RLS helper and list queries use, written INSIDE `es_append` so a revoke is effective at once.
"""
from __future__ import annotations

import uuid
from typing import Any, Optional

from noctusai_lib.domain.event_store import FakeEventStore
from noctusai_lib.domain.event_store.execute import ExecuteResult, execute
from noctusai_lib.domain.event_store.types import StoredEvent

from .config import ACCESS_EVENT_TYPES, HANDLER_NAME, PROJECTION_NAME, RecordAccessConfig
from .fold import Participant, apply_access_events, decide_grant, decide_revoke, fold_participants


def _collect(state: tuple, event: StoredEvent) -> tuple:
    return state + (event,) if event.event_type in ACCESS_EVENT_TYPES else state


def register_projection(store: Any, cfg: RecordAccessConfig) -> Optional[str]:
    """Register the SYNC projection on `store`. Fake: creates the read-model table and binds the Python twin; Real:
    names the SQL handler the migration created. Returns the store's refusal code, or None."""
    if isinstance(store, FakeEventStore):
        store.create_table(cfg.table)
        return store.register_projection(PROJECTION_NAME, handler=apply_access_events, target=cfg.table,
                                         stream_types=cfg.stream_types, mode="sync")
    return store.register_projection(PROJECTION_NAME, handler=HANDLER_NAME, target=cfg.table,
                                     stream_types=cfg.stream_types, mode="sync")


class RecordAccess:
    def __init__(self, store: Any, cfg: RecordAccessConfig) -> None:
        self.store, self.cfg = store, cfg

    def _check(self, stream_type: str) -> None:
        if stream_type not in self.cfg.stream_types:
            raise ValueError(f"stream type {stream_type!r} is not covered by this record_access ({self.cfg.stream_types!r})")

    def grant(self, org_id: str, stream_type: str, stream_id: str, user_id: str, papel: str, *,
              actor_id: Optional[str] = None, actor_kind: str = "user", command_id: Optional[str] = None) -> ExecuteResult:
        self._check(stream_type)
        return execute(self.store, org_id, stream_type, stream_id,
                       lambda ev: decide_grant(fold_participants(ev), user_id, papel, actor_id=actor_id,
                                               actor_kind=actor_kind, command_id=command_id),
                       evolve=_collect, initial=())

    def revoke(self, org_id: str, stream_type: str, stream_id: str, user_id: str, *, actor_id: Optional[str] = None,
               actor_kind: str = "user", command_id: Optional[str] = None) -> ExecuteResult:
        self._check(stream_type)
        return execute(self.store, org_id, stream_type, stream_id,
                       lambda ev: decide_revoke(fold_participants(ev), user_id, actor_id=actor_id,
                                                actor_kind=actor_kind, command_id=command_id),
                       evolve=_collect, initial=())

    def participants(self, org_id: str, stream_type: str, stream_id: str, *, active_only: bool = True) -> list[Participant]:
        self._check(stream_type)
        loaded = self.store.load(org_id, stream_type, stream_id)
        state = fold_participants(loaded.events)
        return [p for p in state.values() if p.active or not active_only]

    def can_access(self, org_id: str, stream_type: str, stream_id: str, user_id: str) -> bool:
        return any(p.user_id == str(uuid.UUID(str(user_id))) for p in self.participants(org_id, stream_type, stream_id))


__all__ = ["RecordAccess", "register_projection"]
