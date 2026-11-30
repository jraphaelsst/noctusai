"""OAuth Real of ``CalendarSyncClient`` (Google Calendar v3, user-delegated).

Timeouts: every request runs on an ``httplib2.Http(timeout=20)``. Retries live in ONE
layer — the consumer's sync queue (backoff + dead-letter) — so ``num_retries=0`` here.
Status mapping: 410 on a ``syncToken`` → ``SyncTokenExpired``; 412 on ``If-Match`` →
``EtagConflict``; 404/410 on delete → already gone (idempotent).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from noctusai_lib.integrations.google_calendar.credentials import (
    CalendarCredentialResolver,
    OAuthCalendarCredentials,
)
from noctusai_lib.integrations.google_calendar.sync import (
    EtagConflict,
    SendUpdates,
    SyncPage,
    SyncTokenExpired,
)

TIMEOUT_SECONDS = 20


def _status(exc: Exception) -> Optional[int]:
    resp = getattr(exc, "resp", None)
    try:
        return int(getattr(resp, "status", None)) if resp is not None else None
    except (TypeError, ValueError):
        return None


class GoogleCalendarSyncClient:
    def __init__(self, resolver: CalendarCredentialResolver, *, tenant_id: Optional[str] = None) -> None:
        self._resolver = resolver
        self._tenant_id = tenant_id
        self._svc: Any = None

    def _service(self) -> Any:
        if self._svc is not None:
            return self._svc
        import google_auth_httplib2
        import httplib2
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = self._resolver.get_credentials(self._tenant_id)
        if not isinstance(creds, OAuthCalendarCredentials):
            raise RuntimeError(
                f"GoogleCalendarSyncClient requires OAuthCalendarCredentials; got {type(creds).__name__}"
            )
        g = Credentials(
            token=creds.token,
            refresh_token=creds.refresh_token,
            token_uri=creds.token_uri,
            client_id=creds.client_id,
            client_secret=creds.client_secret,
            scopes=creds.scopes,
        )
        if not g.valid and g.refresh_token:
            g.refresh(Request())
        http = google_auth_httplib2.AuthorizedHttp(g, http=httplib2.Http(timeout=TIMEOUT_SECONDS))
        self._svc = build("calendar", "v3", http=http, cache_discovery=False)
        return self._svc

    def list_calendars(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        token = None
        while True:
            page = self._service().calendarList().list(pageToken=token).execute(num_retries=0)
            out.extend(page.get("items", []))
            token = page.get("nextPageToken")
            if not token:
                return out

    def list_changes(self, calendar_id, *, sync_token=None, time_min: Optional[datetime] = None) -> SyncPage:
        from googleapiclient.errors import HttpError

        items: list[dict[str, Any]] = []
        page_token = None
        while True:
            kwargs: dict[str, Any] = {
                "calendarId": calendar_id,
                "singleEvents": False,
                "maxResults": 250,
                "pageToken": page_token,
            }
            if sync_token:
                kwargs["syncToken"] = sync_token
                kwargs["showDeleted"] = True
            elif time_min is not None:
                kwargs["timeMin"] = time_min.isoformat()
            try:
                page = self._service().events().list(**kwargs).execute(num_retries=0)
            except HttpError as exc:
                if sync_token and _status(exc) == 410:
                    raise SyncTokenExpired(calendar_id) from exc
                raise
            items.extend(page.get("items", []))
            page_token = page.get("nextPageToken")
            if not page_token:
                return SyncPage(items=items, next_sync_token=page.get("nextSyncToken"))

    def get(self, calendar_id, event_id):
        from googleapiclient.errors import HttpError

        try:
            return self._service().events().get(calendarId=calendar_id, eventId=event_id).execute(num_retries=0)
        except HttpError as exc:
            if _status(exc) in (404, 410):
                return None
            raise

    def insert(self, calendar_id, body, *, send_updates: SendUpdates = "none"):
        req = self._service().events().insert(
            calendarId=calendar_id,
            body=body,
            sendUpdates=send_updates,
            conferenceDataVersion=1,
        )
        return req.execute(num_retries=0)

    def patch(self, calendar_id, event_id, body, *, send_updates: SendUpdates = "none", if_match=None):
        from googleapiclient.errors import HttpError

        req = self._service().events().patch(
            calendarId=calendar_id,
            eventId=event_id,
            body=body,
            sendUpdates=send_updates,
            conferenceDataVersion=1,
        )
        if if_match:
            req.headers["If-Match"] = if_match
        try:
            return req.execute(num_retries=0)
        except HttpError as exc:
            if _status(exc) == 412:
                raise EtagConflict(event_id) from exc
            raise

    def delete(self, calendar_id, event_id, *, send_updates: SendUpdates = "none", if_match=None):
        from googleapiclient.errors import HttpError

        req = self._service().events().delete(calendarId=calendar_id, eventId=event_id, sendUpdates=send_updates)
        if if_match:
            req.headers["If-Match"] = if_match
        try:
            req.execute(num_retries=0)
        except HttpError as exc:
            code = _status(exc)
            if code in (404, 410):
                return
            if code == 412:
                raise EtagConflict(event_id) from exc
            raise


__all__ = ["GoogleCalendarSyncClient"]
