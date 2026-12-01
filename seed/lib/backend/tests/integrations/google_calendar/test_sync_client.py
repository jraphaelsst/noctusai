"""CalendarSyncClient — the Fake's sync semantics + the Real's HTTP-status mapping (no network)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from noctusai_lib.integrations.google_calendar import (
    EtagConflict,
    FakeCalendarSyncClient,
    OAuthCalendarCredentials,
    SyncTokenExpired,
    make_calendar_sync_client,
)
from noctusai_lib.integrations.google_calendar.sync_oauth import GoogleCalendarSyncClient


def test_fake_incremental_pull_returns_only_changes_after_token() -> None:
    g = FakeCalendarSyncClient()
    a = g.insert("primary", {"summary": "A"})
    first = g.list_changes("primary")
    assert [i["id"] for i in first.items] == [a["id"]]
    b = g.remote_create("primary", {"summary": "B"})
    nxt = g.list_changes("primary", sync_token=first.next_sync_token)
    assert [i["id"] for i in nxt.items] == [b["id"]]
    assert g.list_changes("primary", sync_token=nxt.next_sync_token).items == []


def test_fake_delete_surfaces_as_cancelled_change() -> None:
    g = FakeCalendarSyncClient()
    a = g.insert("primary", {"summary": "A"})
    tok = g.list_changes("primary").next_sync_token
    g.delete("primary", a["id"], send_updates="all")
    items = g.list_changes("primary", sync_token=tok).items
    assert items[0]["status"] == "cancelled"
    assert ("delete", "primary", a["id"], "all") in g.calls


def test_fake_stale_etag_conflicts_and_token_expiry_raises() -> None:
    g = FakeCalendarSyncClient()
    a = g.insert("primary", {"summary": "A"})
    g.remote_edit("primary", a["id"], {"summary": "edited in Google"})
    with pytest.raises(EtagConflict):
        g.patch("primary", a["id"], {"summary": "ours"}, if_match=a["etag"])
    g.expire_tokens()
    with pytest.raises(SyncTokenExpired):
        g.list_changes("primary", sync_token="1")


def test_factory_fake_without_resolver_and_loud_without_credentials() -> None:
    assert isinstance(make_calendar_sync_client(), FakeCalendarSyncClient)
    r = MagicMock()
    r.get_credentials.return_value = None
    with pytest.raises(LookupError):
        make_calendar_sync_client(r, tenant_id="org-1")


def _real_with_service(service: MagicMock) -> GoogleCalendarSyncClient:
    r = MagicMock()
    r.get_credentials.return_value = OAuthCalendarCredentials(refresh_token="rt", client_id="c", client_secret="s", token="t")
    client = GoogleCalendarSyncClient(r, tenant_id="org-1")
    client._svc = service
    return client


def _http_error(status: int):
    from googleapiclient.errors import HttpError

    resp = MagicMock()
    resp.status = status
    return HttpError(resp, b"{}")


def test_real_maps_410_on_sync_token_to_sync_token_expired() -> None:
    svc = MagicMock()
    svc.events.return_value.list.return_value.execute.side_effect = _http_error(410)
    with pytest.raises(SyncTokenExpired):
        _real_with_service(svc).list_changes("primary", sync_token="abc")


def test_real_patch_sends_if_match_and_maps_412() -> None:
    svc = MagicMock()
    req = MagicMock()
    req.headers = {}
    req.execute.side_effect = _http_error(412)
    svc.events.return_value.patch.return_value = req
    with pytest.raises(EtagConflict):
        _real_with_service(svc).patch("primary", "e1", {"summary": "x"}, send_updates="all", if_match='"7"')
    assert req.headers["If-Match"] == '"7"'
    kwargs = svc.events.return_value.patch.call_args.kwargs
    assert kwargs["sendUpdates"] == "all"


def test_real_delete_of_gone_event_is_idempotent() -> None:
    svc = MagicMock()
    req = MagicMock()
    req.headers = {}
    req.execute.side_effect = _http_error(410)
    svc.events.return_value.delete.return_value = req
    _real_with_service(svc).delete("primary", "e1")


def test_real_list_changes_follows_pages() -> None:
    svc = MagicMock()
    svc.events.return_value.list.return_value.execute.side_effect = [
        {"items": [{"id": "a"}], "nextPageToken": "p2"},
        {"items": [{"id": "b"}], "nextSyncToken": "tok"},
    ]
    page = _real_with_service(svc).list_changes("primary", sync_token="t0")
    assert [i["id"] for i in page.items] == ["a", "b"]
    assert page.next_sync_token == "tok"


def test_real_builds_service_with_timeout() -> None:
    r = MagicMock()
    r.get_credentials.return_value = OAuthCalendarCredentials(refresh_token="rt", client_id="c", client_secret="s", token="t")
    with patch("googleapiclient.discovery.build") as build, patch("google.oauth2.credentials.Credentials") as creds:
        creds.return_value.valid = True
        GoogleCalendarSyncClient(r, tenant_id="o")._service()
    assert build.call_args.kwargs["http"].http.timeout == 20


def test_fake_instance_of_recurring_event_is_addressable():
    from noctusai_lib.integrations.google_calendar import FakeCalendarSyncClient

    g = FakeCalendarSyncClient()
    serie = g.insert("primary", {"summary": "Weekly", "recurrence": ["RRULE:FREQ=WEEKLY"],
                                 "start": {"dateTime": "2026-12-07T12:00:00+00:00"}})
    inst_id = f"{serie['id']}_20261214T120000Z"
    inst = g.patch("primary", inst_id, {"summary": "Moved"})
    assert inst["recurringEventId"] == serie["id"]
    assert inst["originalStartTime"] == {"dateTime": "2026-12-14T12:00:00+00:00"}
    assert "recurrence" not in inst and inst["summary"] == "Moved"
    g.delete("primary", f"{serie['id']}_20261221T120000Z")
    assert g.event("primary", f"{serie['id']}_20261221T120000Z")["status"] == "cancelled"
