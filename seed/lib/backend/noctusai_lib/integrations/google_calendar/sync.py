"""Google Calendar TWO-WAY SYNC client — Protocol + Fake (Real: ``sync_oauth.py``).

WHY A SECOND SURFACE (and not more methods on ``CalendarAdapter``)
──────────────────────────────────────────────────────────────────
``CalendarAdapter`` is the *booking* surface: a product builds an
``EventInput`` and gets an id back. Two-way sync needs things that shape
cannot carry, and adding them there would force every booking consumer
(scheduling engine, WhatsApp booking) to implement them:

- the RAW Google v3 body both ways (recurrence, attendees +
  ``responseStatus``, reminders, conferenceData, colorId, visibility,
  transparency) — the product owns the mapping to its own model;
- incremental pull with ``syncToken`` (``SyncTokenExpired`` = HTTP 410 →
  the caller re-runs a full window pull);
- optimistic concurrency on push via ``If-Match: <etag>``
  (``EtagConflict`` = HTTP 412);
- ``sendUpdates`` chosen PER CALL (the user decides whether Google emails
  the guests).

First consumer: social-wiring ``modules/agenda``. Same Protocol + Fake +
Real + factory shape as the rest of ``google_calendar``
(``KB § PATTERNS/backend/seed-fake-real-adapter.md``).
"""

from __future__ import annotations

import copy
import itertools
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal, Optional, Protocol

SendUpdates = Literal["all", "externalOnly", "none"]

__all__ = [
    "CalendarSyncClient",
    "EtagConflict",
    "FakeCalendarSyncClient",
    "SendUpdates",
    "SyncPage",
    "SyncTokenExpired",
    "make_calendar_sync_client",
]


class SyncTokenExpired(RuntimeError):
    """Google answered 410 Gone for a ``syncToken``: wipe the token, full-pull a window."""


class EtagConflict(RuntimeError):
    """Google answered 412 Precondition Failed: the event changed since ``if_match``."""


@dataclass(frozen=True)
class SyncPage:
    """Every changed item since the token (all pages already followed) + the token for next time.

    Items are raw Google v3 event bodies; deleted ones carry ``status='cancelled'``.
    Recurring-series exceptions arrive as their own items with ``recurringEventId`` +
    ``originalStartTime`` (the client never expands a series: ``singleEvents=False``).
    """

    items: list[dict[str, Any]]
    next_sync_token: Optional[str]


class CalendarSyncClient(Protocol):
    def list_calendars(self) -> list[dict[str, Any]]: ...

    def list_changes(
        self,
        calendar_id: str,
        *,
        sync_token: Optional[str] = None,
        time_min: Optional[datetime] = None,
    ) -> SyncPage: ...

    def get(self, calendar_id: str, event_id: str) -> Optional[dict[str, Any]]: ...

    def insert(
        self, calendar_id: str, body: dict[str, Any], *, send_updates: SendUpdates = "none"
    ) -> dict[str, Any]: ...

    def patch(
        self,
        calendar_id: str,
        event_id: str,
        body: dict[str, Any],
        *,
        send_updates: SendUpdates = "none",
        if_match: Optional[str] = None,
    ) -> dict[str, Any]: ...

    def delete(
        self,
        calendar_id: str,
        event_id: str,
        *,
        send_updates: SendUpdates = "none",
        if_match: Optional[str] = None,
    ) -> None: ...


@dataclass
class _FakeCal:
    events: dict[str, dict[str, Any]] = field(default_factory=dict)
    # (sequence number of the change, event id) — the change log a syncToken indexes into
    log: list[tuple[int, str]] = field(default_factory=list)


class FakeCalendarSyncClient:
    """Deterministic in-memory Google Calendar with the semantics sync depends on.

    - every write bumps the event's ``etag`` and ``updated`` and appends to a change log;
    - ``list_changes(sync_token=…)`` returns only events changed after the token;
      ``expire_tokens()`` makes the next token call raise ``SyncTokenExpired``;
    - ``patch``/``delete`` with a stale ``if_match`` raise ``EtagConflict``;
    - ``calls`` records ``(method, calendar_id, event_id, send_updates)`` for assertions;
    - ``remote_edit`` / ``remote_create`` simulate a human working in Google's own UI;
    - an instance of a recurring event is addressable as ``<id>_<YYYYMMDDTHHMMSSZ>`` (``_<YYYYMMDD>`` all-day),
      like Google: patching/deleting it materializes the instance (``recurringEventId`` + ``originalStartTime``).
    """

    def __init__(self, calendars: Optional[list[dict[str, Any]]] = None) -> None:
        self._calendars = calendars or [
            {"id": "primary", "summary": "Agenda", "primary": True, "accessRole": "owner"}
        ]
        self._cals: dict[str, _FakeCal] = {c["id"]: _FakeCal() for c in self._calendars}
        self._seq = itertools.count(1)
        self._expired = False
        self.calls: list[tuple[str, str, Optional[str], Optional[str]]] = []

    # -- helpers ----------------------------------------------------------------
    def _cal(self, calendar_id: str) -> _FakeCal:
        return self._cals.setdefault(calendar_id, _FakeCal())

    def _touch(self, calendar_id: str, body: dict[str, Any]) -> dict[str, Any]:
        n = next(self._seq)
        body["etag"] = f'"{n}"'
        body["updated"] = datetime.now(timezone.utc).isoformat()
        cal = self._cal(calendar_id)
        cal.events[body["id"]] = body
        cal.log.append((n, body["id"]))
        return copy.deepcopy(body)

    def expire_tokens(self) -> None:
        self._expired = True

    def remote_edit(self, calendar_id: str, event_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        body = copy.deepcopy(self._cal(calendar_id).events[event_id])
        body.update(copy.deepcopy(changes))
        return self._touch(calendar_id, body)

    def remote_create(self, calendar_id: str, body: dict[str, Any]) -> dict[str, Any]:
        body = copy.deepcopy(body)
        body.setdefault("id", uuid.uuid4().hex)
        body.setdefault("status", "confirmed")
        return self._touch(calendar_id, body)

    def _instancia(self, calendar_id: str, event_id: str) -> Optional[dict[str, Any]]:
        """Google addresses one instance of a recurring event as ``<id>_<YYYYMMDD[THHMMSSZ]>``."""
        base_id, _, sufixo = event_id.rpartition("_")
        base = self._cal(calendar_id).events.get(base_id)
        if not base or not base.get("recurrence") or not sufixo:
            return None
        if len(sufixo) == 8:
            original: dict[str, Any] = {"date": f"{sufixo[:4]}-{sufixo[4:6]}-{sufixo[6:]}"}
        else:
            original = {"dateTime": datetime.strptime(sufixo, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat()}
        inst = {k: copy.deepcopy(v) for k, v in base.items() if k not in ("recurrence", "etag", "updated")}
        inst.update({"id": event_id, "recurringEventId": base_id, "originalStartTime": original})
        return inst

    def event(self, calendar_id: str, event_id: str) -> Optional[dict[str, Any]]:
        got = self._cal(calendar_id).events.get(event_id)
        return copy.deepcopy(got) if got else None

    # -- Protocol ---------------------------------------------------------------
    def list_calendars(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._calendars)

    def list_changes(self, calendar_id, *, sync_token=None, time_min=None) -> SyncPage:
        cal = self._cal(calendar_id)
        if sync_token is not None:
            if self._expired:
                self._expired = False
                raise SyncTokenExpired(calendar_id)
            since = int(sync_token)
            ids: list[str] = []
            for n, eid in cal.log:
                if n > since and eid not in ids:
                    ids.append(eid)
            items = [copy.deepcopy(cal.events[i]) for i in ids]
        else:
            items = [copy.deepcopy(b) for b in cal.events.values() if b.get("status") != "cancelled"]
        last = cal.log[-1][0] if cal.log else 0
        return SyncPage(items=items, next_sync_token=str(last))

    def get(self, calendar_id, event_id):
        self.calls.append(("get", calendar_id, event_id, None))
        return self.event(calendar_id, event_id)

    def insert(self, calendar_id, body, *, send_updates="none"):
        self.calls.append(("insert", calendar_id, None, send_updates))
        body = copy.deepcopy(body)
        body["id"] = body.get("id") or uuid.uuid4().hex
        body.setdefault("status", "confirmed")
        body["htmlLink"] = f"https://calendar.google.com/calendar/event?eid={body['id']}"
        return self._touch(calendar_id, body)

    def patch(self, calendar_id, event_id, body, *, send_updates="none", if_match=None):
        self.calls.append(("patch", calendar_id, event_id, send_updates))
        current = self._cal(calendar_id).events.get(event_id) or self._instancia(calendar_id, event_id)
        if current is None:
            raise KeyError(event_id)
        if if_match is not None and current.get("etag") != if_match:
            raise EtagConflict(event_id)
        merged = copy.deepcopy(current)
        merged.update(copy.deepcopy(body))
        return self._touch(calendar_id, merged)

    def delete(self, calendar_id, event_id, *, send_updates="none", if_match=None):
        self.calls.append(("delete", calendar_id, event_id, send_updates))
        current = self._cal(calendar_id).events.get(event_id) or self._instancia(calendar_id, event_id)
        if current is None or current.get("status") == "cancelled":
            return
        if if_match is not None and current.get("etag") != if_match:
            raise EtagConflict(event_id)
        gone = copy.deepcopy(current)
        gone["status"] = "cancelled"
        self._touch(calendar_id, gone)


def make_calendar_sync_client(
    resolver=None, *, tenant_id: Optional[str] = None, use_fake: bool = False
) -> CalendarSyncClient:
    """Fake when ``use_fake`` or no resolver; else the OAuth Real (``sync_oauth``).

    A resolver with NO credentials for the tenant raises ``LookupError`` — a sync run
    against a disconnected account must fail loud, never silently "sync" into a Fake.
    """
    if use_fake or resolver is None:
        return FakeCalendarSyncClient()
    creds = resolver.get_credentials(tenant_id)
    if creds is None:
        raise LookupError(f"no Google Calendar credentials for tenant {tenant_id!r}")
    from noctusai_lib.integrations.google_calendar.sync_oauth import GoogleCalendarSyncClient

    return GoogleCalendarSyncClient(resolver, tenant_id=tenant_id)
