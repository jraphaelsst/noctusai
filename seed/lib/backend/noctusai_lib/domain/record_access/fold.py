"""Pure core: fold the access events of ONE stream, decide a grant/revoke, and the Python twin of the SQL projection.

`apply_access_events` is the Fake event store's sync-projection handler AND the reference the SQL handler is
tested against (same events in, same rows out), so the two cannot drift silently.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, MutableMapping, Optional, Sequence

from noctusai_lib.domain.event_store.types import NewEvent, StoredEvent

from .config import ACESSO_CONCEDIDO, ACESSO_REVOGADO, valid_papel

#: Namespace for command-derived event ids (a retried command answers `replayed`, never a second event).
_ID_NS = uuid.UUID("5d6c1f0e-8a64-4c6b-9a43-2f1d7c0a9e11")


@dataclass(frozen=True)
class Participant:
    user_id: str
    papel: str
    concedido_em: str
    revogado_em: Optional[str] = None

    @property
    def active(self) -> bool:
        return self.revogado_em is None


def _uid(value: Any) -> str:
    return str(uuid.UUID(str(value)))


def fold_participants(events: Iterable[StoredEvent]) -> dict[str, Participant]:
    """`user_id -> Participant` after replaying the stream's events (other event types are ignored)."""
    state: dict[str, Participant] = {}
    for e in events:
        if e.event_type == ACESSO_CONCEDIDO:
            uid = _uid(e.data.get("user_id"))
            prev = state.get(uid)
            if prev is not None and prev.active and prev.papel == e.data.get("papel"):
                continue  # an idempotent re-grant keeps its original moment
            state[uid] = Participant(uid, str(e.data["papel"]), e.occurred_at)
        elif e.event_type == ACESSO_REVOGADO:
            uid = _uid(e.data.get("user_id"))
            prev = state.get(uid)
            if prev is not None and prev.active:
                state[uid] = Participant(uid, prev.papel, prev.concedido_em, e.occurred_at)
    return state


def command_event_id(command_id: Optional[str], kind: str, user_id: str) -> Optional[str]:
    return None if not command_id else str(uuid.uuid5(_ID_NS, f"{command_id}|{kind}|{user_id}"))


def _meta(actor_id: Optional[str], actor_kind: str) -> dict[str, Any]:
    out: dict[str, Any] = {"actor_kind": actor_kind}
    if actor_id:
        out["actor_id"] = str(actor_id)
    return out


def decide_grant(state: Mapping[str, Participant], user_id: str, papel: str, *, actor_id: Optional[str] = None,
                 actor_kind: str = "user", command_id: Optional[str] = None) -> list[NewEvent]:
    """`[]` when that user already holds that papel (idempotent); a papel change re-grants."""
    if not valid_papel(papel):
        raise ValueError(f"invalid papel {papel!r}")
    uid = _uid(user_id)
    cur = state.get(uid)
    if cur is not None and cur.active and cur.papel == papel:
        return []
    return [NewEvent(ACESSO_CONCEDIDO, {"user_id": uid, "papel": papel}, event_id=command_event_id(command_id, "g", uid),
                     metadata=_meta(actor_id, actor_kind))]


def decide_revoke(state: Mapping[str, Participant], user_id: str, *, actor_id: Optional[str] = None,
                  actor_kind: str = "user", command_id: Optional[str] = None) -> list[NewEvent]:
    """`[]` when the user holds no active access."""
    uid = _uid(user_id)
    cur = state.get(uid)
    if cur is None or not cur.active:
        return []
    return [NewEvent(ACESSO_REVOGADO, {"user_id": uid}, event_id=command_event_id(command_id, "r", uid),
                     metadata=_meta(actor_id, actor_kind))]


def apply_access_events(events: Sequence[StoredEvent], table: MutableMapping[Any, Any]) -> None:
    """Python twin of the SQL `record_access_apply`: rows keyed `(stream_type, stream_id, user_id)`."""
    for e in events:
        if e.event_type not in (ACESSO_CONCEDIDO, ACESSO_REVOGADO):
            continue
        key = (e.stream_type, e.stream_id, _uid(e.data.get("user_id")))
        actor = e.metadata.get("actor_id")
        row = table.get(key)
        if e.event_type == ACESSO_CONCEDIDO:
            papel = e.data.get("papel")
            if not valid_papel(papel):
                raise ValueError(f"invalid papel {papel!r}")
            if row is not None and row["revogado_em"] is None and row["papel"] == papel:
                continue
            table[key] = {"org_id": e.org_id, "stream_type": e.stream_type, "stream_id": e.stream_id, "user_id": key[2],
                          "papel": papel, "concedido_em": e.occurred_at, "concedido_por": actor,
                          "revogado_em": None, "revogado_por": None}
        elif row is not None and row["revogado_em"] is None:
            row["revogado_em"], row["revogado_por"] = e.occurred_at, actor


__all__ = ["Participant", "apply_access_events", "command_event_id", "decide_grant", "decide_revoke", "fold_participants"]
