"""``noctus.sw.meta_ads_account_report`` — live (an injected MetaAdapter double) and app (httpx.MockTransport); no network.

The tool only FETCHES: every number is `ads_kpis.build_account_report`'s, asserted against the engine called directly
over the same rows. The app source's `org_id` defaults to env `META_ADS_ORG_ID` (also for `meta_ads_report`)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

MCP_ROOT = Path(__file__).resolve().parents[1]
if str(MCP_ROOT) not in sys.path:
    sys.path.insert(0, str(MCP_ROOT))

from noctusai_lib.integrations.meta import AdActivity, AdCampaign, MetaGraphError  # noqa: E402
from noctusai_lib.integrations.meta import ads_kpis as K  # noqa: E402
from noctusai_lib.integrations.meta.mappers import ad_analytics_row_from_body  # noqa: E402

from tools.noctus.sw import meta_ads_account_report as tool  # noqa: E402
from tools.noctus.sw._ad_keys import ONE_KEY_LABEL, one_key  # noqa: E402
from tools.noctus.sw import meta_ads_report as per_property  # noqa: E402

REPO = MCP_ROOT.parents[1]
P41 = json.loads((REPO / "seed/lib/backend/tests/fixtures/meta/ads_insights_golden.json").read_text())["ONE10341"]
TOKEN = "EAAsystemusertokenvalue_never_returned"
SW_KEY = "noc_" + "k" * 64
ORG = "00000000-0000-4000-8000-000000000001"
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
SINCE = P41["window_since"]
CAMPS = [AdCampaign(id=c, name=f"Camp {c}", objective=o, effective_status="ACTIVE")
         for c, o in P41["campaign_objectives"].items()]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", TOKEN)
    monkeypatch.setenv("META_AD_ACCOUNT_ID", "111")
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")
    monkeypatch.setenv("NOCTUS_SW_SERVICE_KEY", SW_KEY)
    monkeypatch.delenv("NOCTUS_SW_TOKEN", raising=False)
    monkeypatch.delenv("META_ADS_ORG_ID", raising=False)


class _Adapter:
    def __init__(self, *, fail_on: str | None = None, error: MetaGraphError | None = None) -> None:
        self.calls: list[tuple[str, dict]] = []
        self._fail_on, self._error = fail_on, error
        self._life = [ad_analytics_row_from_body(r, level="ad") for r in P41["lifetime_ad"]]
        self._daily = [ad_analytics_row_from_body(r, level="ad") for r in P41["daily_ad"]]

    def _rec(self, name, **kw):
        self.calls.append((name, kw))
        if name == self._fail_on:
            raise self._error

    def list_ad_campaigns(self, ad_account_id):
        self._rec("list_ad_campaigns", ad_account_id=ad_account_id)
        return list(CAMPS)

    def ad_account_insights(self, ad_account_id, **kw):
        name = "daily" if kw.get("time_increment") == 1 else "lifetime"
        self._rec(name, ad_account_id=ad_account_id, **kw)
        return list(self._daily if name == "daily" else self._life)

    def list_activities(self, ad_account_id, since, until):
        self._rec("list_activities", ad_account_id=ad_account_id, since=since, until=until)
        return [AdActivity(id="a1", object_id=CAMPS[0].id, object_level="CAMPAIGN_GROUP",
                           event_type="update_campaign_run_status", actor_name="Pessoa Real", actor_id="123",
                           occurred_at=datetime(2026, 11, 20, 13, 0, tzinfo=timezone.utc),
                           old_value="ACTIVE", new_value="PAUSED")]


def _t(seen, status=200, corpo=None):
    def handler(req):
        seen.append(req)
        return httpx.Response(status, json=corpo)
    return httpx.MockTransport(handler)


def _engine(**kw) -> dict:
    p = _Adapter()
    return K.build_account_report(
        p._life, p._daily, key_of=one_key(), key_label=ONE_KEY_LABEL, window_since=SINCE, window_until=NOW.date().isoformat(), history_since=SINCE,
        campaign_objectives=P41["campaign_objectives"],
        campaigns=[{"id": c.id, "name": c.name, "objective": c.objective, "effective_status": c.effective_status}
                   for c in CAMPS], **kw)


# ─── live ───────────────────────────────────────────────────────────────────


def test_live_report_equals_the_engine_called_directly_and_reads_four_times():
    ad = _Adapter()
    out = tool.meta_ads_account_report(since=SINCE, source="live", _adapter=ad, _now=NOW)
    assert out["source"] == "live" and out["incomplete"] is False and out["captured_at"] == NOW.isoformat()
    assert [n for n, _ in ad.calls] == ["list_ad_campaigns", "lifetime", "daily", "list_activities"]
    daily = dict(ad.calls)["daily"]
    assert daily["time_range"] == (datetime.fromisoformat(SINCE).date(), NOW.date())
    rep = out["report"]
    assert rep["schema"] == K.ACCOUNT_SCHEMA and rep["window"] == {"since": SINCE, "until": NOW.date().isoformat()}
    expected = _engine(activities=[{"object_id": CAMPS[0].id, "object_level": "CAMPAIGN_GROUP",
                                    "event_type": "update_campaign_run_status",
                                    "occurred_at": datetime(2026, 11, 20, 13, 0, tzinfo=timezone.utc),
                                    "old_value": "ACTIVE", "new_value": "PAUSED"}])
    assert rep == json.loads(json.dumps(expected))
    assert "Pessoa Real" not in json.dumps(out) and TOKEN not in json.dumps(out)


def test_live_stops_the_batch_on_the_first_graph_error_and_says_incomplete():
    err = MetaGraphError("(#17) User request limit reached", code=17, error_subcode=2446079, http_status=400)
    ad = _Adapter(fail_on="daily", error=err)
    out = tool.meta_ads_account_report(since=SINCE, source="live", _adapter=ad, _now=NOW)
    assert out["error"]["codigo"] == "meta_graph_error" and out["error"]["rate_limited"] is True
    assert out["incomplete"] is True and out["reads_completed"] == ["campaigns", "lifetime_ads"]
    assert "report" not in out  # never a partial report posing as a whole one
    assert [n for n, _ in ad.calls] == ["list_ad_campaigns", "lifetime", "daily"]  # nothing after the failure


def test_live_needs_the_token_and_the_account(monkeypatch):
    monkeypatch.delenv("META_SYSTEM_USER_TOKEN")
    assert tool.meta_ads_account_report(since=SINCE, source="live")["error"]["codigo"] == "nao_configurado"
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", TOKEN)
    monkeypatch.delenv("META_AD_ACCOUNT_ID")
    assert tool.meta_ads_account_report(since=SINCE, source="live")["error"]["codigo"] == "nao_configurado"


# ─── app ────────────────────────────────────────────────────────────────────


def _body() -> dict:
    return json.loads(json.dumps({"report": _engine(activities=[]), "captured_at": NOW.isoformat(),
                                  "coverage": {"status": "complete", "history_since": SINCE}}))


def test_app_reads_the_endpoint_with_the_service_key_and_returns_its_shape():
    seen = []
    body = _body()
    out = tool.meta_ads_account_report(since="2026-11-01", until="2026-11-20", org_id=ORG, _transport=_t(seen, corpo=body))
    [req] = seen
    assert req.method == "GET" and req.url.path == "/api/meta/ads/account/report"
    assert dict(req.url.params) == {"since": "2026-11-01", "until": "2026-11-20", "org_id": ORG}
    assert req.headers["authorization"] == f"Bearer {SW_KEY}" and SW_KEY not in json.dumps(out)
    assert out == {**body, "source": "app", "incomplete": False}


def test_org_id_defaults_to_the_env_for_the_account_and_the_property_tool(monkeypatch):
    monkeypatch.setenv("META_ADS_ORG_ID", ORG)
    seen = []
    tool.meta_ads_account_report(since="2026-11-01", until="2026-11-20", _transport=_t(seen, corpo=_body()))
    assert seen[0].url.params["org_id"] == ORG
    explicit = "00000000-0000-4000-8000-000000000002"
    seen = []
    tool.meta_ads_account_report(since="2026-11-01", until="2026-11-20", org_id=explicit, _transport=_t(seen, corpo=_body()))
    assert seen[0].url.params["org_id"] == explicit
    seen = []
    per_property.meta_ads_report("ONE10341", since="2026-11-01", until="2026-11-20", source="app",
                                 _transport=_t(seen, corpo={"report": {"schema": "other/v9"}}))
    assert seen[0].url.params["org_id"] == ORG
    monkeypatch.setenv("META_ADS_ORG_ID", "not-a-uuid")
    assert tool.meta_ads_account_report(since="2026-11-01")["error"]["codigo"] == "org_id_env_invalido"


def test_save_run_posts_the_run_and_returns_it_beside_the_report():
    seen = []
    body = _body()
    run = {"id": "r1", "scope_kind": "account", "scope_key": "account", "window_since": "2026-11-01",
           "window_until": "2026-11-20", "coverage_status": "complete", "created_at": NOW.isoformat(),
           "replayed": False, "report": body, "created_by": "someone"}
    out = tool.meta_ads_account_report(since="2026-11-01", until="2026-11-20", org_id=ORG, save_run=True,
                                       _transport=_t(seen, 201, run))
    [req] = seen
    assert req.method == "POST" and req.url.path == "/api/meta/ads/account/runs"
    assert json.loads(req.content) == {"since": "2026-11-01", "until": "2026-11-20"}
    assert out["report"] == body["report"] and out["run"]["id"] == "r1" and out["run"]["scope_kind"] == "account"
    assert "created_by" not in out["run"]


def test_app_refuses_an_unexpected_shape_and_structures_http_errors():
    assert tool.meta_ads_account_report(since="2026-11-01", _transport=_t([], corpo={"report": {"schema": "x"}})
                                        )["error"]["codigo"] == "resposta_inesperada"
    out = tool.meta_ads_account_report(since="2026-11-01", _transport=_t([], 403, {"detail": "Restrito"}))
    assert out["error"]["codigo"] == "http_403" and out["error"]["http_status"] == 403


def test_open_until_is_today_and_resolved_once():
    seen = []
    tool.meta_ads_account_report(since="2026-11-01", _now=NOW, _transport=_t(seen, corpo=_body()))
    assert seen[0].url.params["until"] == NOW.date().isoformat()


@pytest.mark.parametrize("kw, codigo", [
    ({}, "since_obrigatorio"),
    ({"since": "2026-13-01"}, "data_invalida"),
    ({"since": "2026-11-10", "until": "2026-11-01"}, "janela_invalida"),
    ({"since": "2026-11-01", "source": "db"}, "source_invalido"),
    ({"since": "2026-11-01", "org_id": "nope"}, "org_id_invalido"),
    ({"since": "2026-11-01", "source": "live", "org_id": ORG}, "org_id_so_no_app"),
    ({"since": "2026-11-01", "source": "live", "save_run": True}, "save_run_so_no_app"),
    ({"since": "2026-11-01", "ad_account_id": "1"}, "ad_account_id_so_no_live"),
    ({"since": "2099-01-01"}, "janela_invalida"),
])
def test_invalid_arguments_are_refused(kw, codigo):
    seen = []
    assert tool.meta_ads_account_report(_now=NOW, _transport=_t(seen, corpo=_body()), **kw)["error"]["codigo"] == codigo
    assert seen == []


def test_registered_with_the_documented_name():
    names = []

    class _S:
        def tool(self, name, description):
            names.append((name, description))
            return lambda f: f

    tool.register(_S())
    assert names[0][0] == "noctus.sw.meta_ads_account_report" and "read-only" in names[0][1].lower()
