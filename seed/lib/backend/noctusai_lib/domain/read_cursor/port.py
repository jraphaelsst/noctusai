"""The read-cursor seam: Protocol + Fake (in memory, over a `FakeEventStore`) + Real (the organ's RPCs) + factory.

`unread_events` is the pure rule both adapters (and the SQL) implement: events AFTER the cursor, written by someone
else, of a type the user's audience sees.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass
from typing import Any, Iterable, Literal, Optional, Protocol, Sequence

from noctusai_lib.domain.event_store.types import StoredEvent

from .config import MAX_BULK_STREAMS, valid_stream_type


@dataclass(frozen=True)
class CursorOutcome:
    """`ok` carries the cursor after the call (`advanced` False = it did not move: stale or repeated);
    `refused` a stable `code` (`invalid_arguments`, `unknown_stream`)."""

    status: Literal["ok", "refused"]
    ultima_versao_vista: int = 0
    advanced: bool = False
    code: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.status == "ok"


@dataclass(frozen=True)
class Unread:
    status: Literal["ok", "refused"]
    unread: int = 0
    ultima_versao_vista: int = 0
    ultima_versao: int = 0
    code: Optional[str] = None


def unread_events(events: Iterable[StoredEvent], ultima_versao_vista: int, user_id: str, *,
                  event_types: Optional[Sequence[str]] = None) -> list[StoredEvent]:
    """The pure rule. `event_types=None` = every type; the audience mapping (role -> types) is pack data."""
    uid = str(user_id)
    allowed = None if event_types is None else set(event_types)
    return [e for e in events
            if e.version > ultima_versao_vista
            and (allowed is None or e.event_type in allowed)
            and str(e.metadata.get("actor_id") or "") != uid]


class ReadCursorStore(Protocol):
    def advance(self, org_id: str, user_id: str, stream_type: str, stream_id: str, version: int) -> CursorOutcome: ...

    def unread(self, org_id: str, user_id: str, stream_type: str, stream_id: str, *,
               event_types: Optional[Sequence[str]] = None) -> Unread: ...

    def unread_counts(self, org_id: str, user_id: str, stream_type: str, stream_ids: Sequence[str], *,
                      event_types: Optional[Sequence[str]] = None) -> dict[str, int]: ...


def _uuid(value: Any, what: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"{what} must be a UUID, got {value!r}") from exc


class FakeReadCursorStore:
    """Behaves like the SQL organ: monotonic, clamped to the stream's version, unknown stream refused. Reads the stream
    from the `FakeEventStore` it is given. `advances` mirrors the append-only advances table."""

    def __init__(self, event_store: Any) -> None:
        self._es = event_store
        self._lock = threading.RLock()
        self._cursors: dict[tuple[str, str, str], int] = {}
        self.advances: list[dict] = []

    def advance(self, org_id, user_id, stream_type, stream_id, version) -> CursorOutcome:
        if not isinstance(version, int) or isinstance(version, bool) or version < 0 or not valid_stream_type(stream_type):
            return CursorOutcome("refused", code="invalid_arguments")
        org, user, sid = _uuid(org_id, "org_id"), _uuid(user_id, "user_id"), _uuid(stream_id, "stream_id")
        loaded = self._es.load(org, stream_type, sid)
        if loaded.version == 0:
            return CursorOutcome("refused", code="unknown_stream")
        to = min(version, loaded.version)
        with self._lock:
            prev = self._cursors.get((user, stream_type, sid), 0)
            self._cursors.setdefault((user, stream_type, sid), 0)
            if to > prev:
                self._cursors[(user, stream_type, sid)] = to
                self.advances.append({"org_id": org, "user_id": user, "stream_type": stream_type, "stream_id": sid,
                                      "de_versao": prev, "para_versao": to})
                return CursorOutcome("ok", to, True)
            return CursorOutcome("ok", prev, False)

    def unread(self, org_id, user_id, stream_type, stream_id, *, event_types=None) -> Unread:
        org, user, sid = _uuid(org_id, "org_id"), _uuid(user_id, "user_id"), _uuid(stream_id, "stream_id")
        loaded = self._es.load(org, stream_type, sid)
        if loaded.version == 0:
            return Unread("refused", code="unknown_stream")
        seen = self._cursors.get((user, stream_type, sid), 0)
        return Unread("ok", len(unread_events(loaded.events, seen, user, event_types=event_types)), seen, loaded.version)

    def unread_counts(self, org_id, user_id, stream_type, stream_ids, *, event_types=None) -> dict[str, int]:
        if len(stream_ids) > MAX_BULK_STREAMS:
            raise ValueError(f"at most {MAX_BULK_STREAMS} streams per call")
        out: dict[str, int] = {}
        for sid in stream_ids:
            u = self.unread(org_id, user_id, stream_type, sid, event_types=event_types)
            if u.status == "ok":
                out[_uuid(sid, "stream_id")] = u.unread
        return out


class RealSupabaseReadCursorStore:
    """The organ's RPCs over PostgREST (`client.rpc(name, params).execute().data`)."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def _call(self, name: str, params: dict) -> Any:
        return self._client.rpc(name, params).execute().data

    def advance(self, org_id, user_id, stream_type, stream_id, version) -> CursorOutcome:
        out = self._call("read_cursor_advance", {"p_org": _uuid(org_id, "org_id"), "p_user": _uuid(user_id, "user_id"),
                                                 "p_stream_type": stream_type, "p_stream_id": _uuid(stream_id, "stream_id"),
                                                 "p_version": version})
        if out.get("status") != "ok":
            return CursorOutcome("refused", code=out.get("code"))
        return CursorOutcome("ok", int(out["ultima_versao_vista"]), bool(out["advanced"]))

    def unread(self, org_id, user_id, stream_type, stream_id, *, event_types=None) -> Unread:
        out = self._call("read_cursor_unread", {"p_org": _uuid(org_id, "org_id"), "p_user": _uuid(user_id, "user_id"),
                                                "p_stream_type": stream_type, "p_stream_id": _uuid(stream_id, "stream_id"),
                                                "p_event_types": None if event_types is None else list(event_types)})
        if out.get("status") != "ok":
            return Unread("refused", code=out.get("code"))
        return Unread("ok", int(out["unread"]), int(out["ultima_versao_vista"]), int(out["ultima_versao"]))

    def unread_counts(self, org_id, user_id, stream_type, stream_ids, *, event_types=None) -> dict[str, int]:
        if len(stream_ids) > MAX_BULK_STREAMS:
            raise ValueError(f"at most {MAX_BULK_STREAMS} streams per call")
        out = self._call("read_cursor_unread_counts", {
            "p_org": _uuid(org_id, "org_id"), "p_user": _uuid(user_id, "user_id"), "p_stream_type": stream_type,
            "p_stream_ids": [_uuid(s, "stream_id") for s in stream_ids],
            "p_event_types": None if event_types is None else list(event_types)})
        if out.get("status") != "ok":
            raise ValueError(f"read_cursor_unread_counts refused: {out.get('code')}")
        return {k: int(v) for k, v in (out.get("counts") or {}).items()}


def make_read_cursor_store(kind: Literal["supabase", "fake"] = "supabase", *, client: Any = None,
                           event_store: Any = None) -> ReadCursorStore:
    if kind == "fake":
        if event_store is None:
            raise ValueError("the fake read-cursor store needs the FakeEventStore it reads streams from")
        return FakeReadCursorStore(event_store)
    if kind == "supabase":
        if client is None:
            raise ValueError("the supabase read-cursor store needs a client")
        return RealSupabaseReadCursorStore(client)
    raise ValueError(f"unknown read-cursor store kind {kind!r}")


__all__ = ["CursorOutcome", "FakeReadCursorStore", "ReadCursorStore", "RealSupabaseReadCursorStore", "Unread",
           "make_read_cursor_store", "unread_events"]
