"""``noctus.sw.meta_ads_report`` — live (an injected MetaAdapter double) and app (httpx.MockTransport); no network.

The double serves the golden fixture rows the way the Real adapter would (typed ``AdAnalyticsRow``s, keyed by the
pull's ``time_increment`` / ``breakdowns``), so the test proves the tool hands the RIGHT rows to the RIGHT engine
argument; the numbers themselves are the seed engine's (``ads_kpis``), asserted against the same golden values the
seed suite pins.
"""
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

from noctusai_lib.integrations.meta import AdActivity, AdCampaign, AdSet, MetaGraphError  # noqa: E402
from noctusai_lib.integrations.meta import ads_kpis as K  # noqa: E402
from noctusai_lib.integrations.meta.mappers import ad_analytics_row_from_body, split_breakdowns  # noqa: E402

from tools.noctus.sw._ad_keys import one_key  # noqa: E402
from tools.noctus.sw import meta_ads_report as tool  # noqa: E402

REPO = MCP_ROOT.parents[1]
FX = json.loads((REPO / "seed/lib/backend/tests/fixtures/meta/ads_insights_golden.json").read_text())
P41 = FX["ONE10341"]
TOKEN = "EAAsystemusertokenvalue_never_returned"
SW_KEY = "noc_" + "k" * 64
ACT = "act_111"
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", TOKEN)
    monkeypatch.setenv("META_AD_ACCOUNT_ID", "111")
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")
    monkeypatch.setenv("NOCTUS_SW_SERVICE_KEY", SW_KEY)
    monkeypatch.delenv("NOCTUS_SW_TOKEN", raising=False)


class _Adapter:
    """A MetaAdapter double for the five reads the tool makes; records every call."""

    def __init__(self, prop: dict, *, error: MetaGraphError | None = None) -> None:
        self.calls: list[tuple[str, dict]] = []
        self._error = error
        self._life = [ad_analytics_row_from_body(r, level="ad") for r in prop["lifetime_ad"]]
        self._daily = [ad_analytics_row_from_body(r, level="ad") for r in prop["daily_ad"]]
        bds = prop.get("breakdowns_window") or prop.get("breakdowns") or {}
        self._bds = {dims: [ad_analytics_row_from_body(r, level="ad", breakdown_keys=split_breakdowns([dims])) for r in rows]
                     for dims, rows in bds.items()}
        self._camps = [AdCampaign(id=c, objective=o) for c, o in prop["campaign_objectives"].items()]
        adsets = sorted({r["adset_id"] for r in prop["lifetime_ad"]})
        self._sets = [AdSet(id=s, name=f"set {s}", campaign_id=next(r["campaign_id"] for r in prop["lifetime_ad"]
                                                                        if r["adset_id"] == s)) for s in adsets]
        self._sibs = prop.get("adset_siblings") or {}

    def _rec(self, name: str, **kw):
        self.calls.append((name, kw))
        if self._error is not None:
            raise self._error

    def ad_account_insights(self, ad_account_id, **kw):
        self._rec("ad_account_insights", ad_account_id=ad_account_id, **kw)
        if kw.get("breakdowns"):
            return list(self._bds.get(",".join(kw["breakdowns"]), []))
        return list(self._daily if kw.get("time_increment") == 1 else self._life)

    def list_ad_campaigns(self, ad_account_id):
        self._rec("list_ad_campaigns", ad_account_id=ad_account_id)
        return list(self._camps)

    def list_ad_sets(self, ad_account_id, campaign_id=None):
        self._rec("list_ad_sets", ad_account_id=ad_account_id, campaign_id=campaign_id)
        return [s for s in self._sets if campaign_id is None or s.campaign_id == campaign_id] + [
            AdSet(id="999", name="someone else's set", campaign_id=campaign_id)]

    def list_ads(self, ad_account_id, adset_id=None):
        self._rec("list_ads", ad_account_id=ad_account_id, adset_id=adset_id)
        return list(self._sibs.get(adset_id, []))

    def list_activities(self, ad_account_id, since, until):
        self._rec("list_activities", ad_account_id=ad_account_id, since=since, until=until)
        ad = P41["lifetime_ad"][0]
        return [
            AdActivity(id="a1", object_id=ad["ad_id"], object_level="ad", event_type="update_ad_run_status",
                       occurred_at=datetime(2026, 11, 20, 13, 0, tzinfo=timezone.utc), actor_name="Meta"),
            AdActivity(id="a2", object_id="not-ours", object_level="ad", event_type="update_ad_run_status",
                       occurred_at=datetime(2026, 11, 21, 13, 0, tzinfo=timezone.utc), raw={"object_name": "ONE99999 x"}),
        ]


def _live(prop=P41, **kw):
    ad = _Adapter(prop, error=kw.pop("error", None))
    out = tool.meta_ads_report("one10341", since=prop.get("window_since"), _adapter=ad, _now=NOW, **kw)
    return out, ad


# ─── live ───────────────────────────────────────────────────────────────────


def test_live_report_carries_the_engine_numbers():
    out, _ = _live()
    assert out["source"] == "live" and out["captured_at"] == NOW.isoformat()
    rep = out["report"]
    assert rep["schema"] == K.SCHEMA and rep["property_code"] == "ONE10341"
    assert rep["window"] == {"since": P41["window_since"], "until": NOW.date().isoformat()}  # open until = today
    (w,) = rep["objectives_window"]
    assert w["form_leads"] == 51 and w["qualified"] == 49 and w["spend"] == pytest.approx(1212.84)
    (life,) = rep["objectives_lifetime"]
    assert life["form_leads"] == 66 and life["qualified"] == 53
    st = {b["bucket"]: b for b in rep["breakdowns"]["publisher_platform,platform_position"]}
    assert st["instagram|instagram_stories"]["form_leads"] == 48
    assert rep["pools"] and all(p["kind"] == "shared" for p in rep["pools"].values())
    json.dumps(out)  # JSON-safe end to end (datetimes rendered)


def _direct() -> dict:
    """What any consumer of the seed engine (S2b's endpoint included) computes from the same rows."""
    return K.build_property_report(
        P41["lifetime_ad"], P41["daily_ad"], property_code="ONE10341", key_of=one_key(), window_since=P41["window_since"],
        window_until=NOW.date().isoformat(),
        breakdown_rows={d: P41["breakdowns_window"].get(d, []) for d in tool.BREAKDOWNS},
        adset_siblings=P41["adset_siblings"], campaign_objectives=P41["campaign_objectives"],
    ).to_dict()


def test_live_report_equals_the_engine_called_directly():
    out, _ = _live()
    assert out["report"] == _direct()


def test_live_pulls_are_scoped_to_the_property_and_the_window():
    _, ad = _live()
    ins = [kw for n, kw in ad.calls if n == "ad_account_insights"]
    first = ins[0]
    assert first["ad_account_id"] == ACT and first["name_contains"] == "10341" and "time_increment" not in first
    ad_ids = sorted({r["ad_id"] for r in P41["lifetime_ad"]})
    for kw in ins[1:]:
        assert sorted(kw["object_ids"]) == ad_ids
    daily = [kw for kw in ins if kw.get("time_increment") == 1]
    assert len(daily) == 1 and daily[0].get("time_range") is None  # lifetime daily: fatigue needs first delivery days
    bds = [kw for kw in ins if kw.get("breakdowns")]
    assert {",".join(kw["breakdowns"]) for kw in bds} == set(tool.BREAKDOWNS)
    since = datetime.fromisoformat(P41["window_since"]).date()
    assert all(kw["time_range"] == (since, NOW.date()) for kw in bds)
    sets = [kw for n, kw in ad.calls if n == "list_ads"]
    assert sorted(kw["adset_id"] for kw in sets) == sorted({r["adset_id"] for r in P41["lifetime_ad"]})


def test_live_adsets_and_activity_are_the_propertys_only():
    out, _ = _live()
    assert sorted(s["id"] for s in out["adsets"]) == sorted({r["adset_id"] for r in P41["lifetime_ad"]})
    assert [a["id"] for a in out["activity"]] == ["a1"]
    assert out["activity"][0]["occurred_at"] == "2026-11-20T13:00:00+00:00"


def test_live_without_window_uses_lifetime_breakdowns_and_no_window():
    ad = _Adapter(P41)
    out = tool.meta_ads_report("ONE10341", _adapter=ad, _now=NOW)
    assert out["report"]["window"] is None and out["report"]["objectives_window"] == []
    bds = [kw for n, kw in ad.calls if n == "ad_account_insights" and kw.get("breakdowns")]
    assert bds and all(kw.get("time_range") is None for kw in bds)


def test_live_graph_error_is_structured_and_never_carries_the_token():
    err = MetaGraphError(f"(#17) User request limit reached for {TOKEN}", code=17, http_status=400, retry_after=60.0,
                         fbtrace_id="trace1")
    out, _ = _live(error=err)
    e = out["error"]
    assert e["codigo"] == "meta_graph_error" and e["code"] == 17 and e["rate_limited"] is True and e["retry_after"] == 60.0
    assert TOKEN not in json.dumps(out)


def test_live_no_matching_ads_is_an_error_not_an_empty_report():
    empty = {**P41, "lifetime_ad": [], "daily_ad": []}
    ad = _Adapter(empty)
    out = tool.meta_ads_report("ONE10341", _adapter=ad, _now=NOW)
    assert out["error"]["codigo"] == "sem_anuncios"


def test_live_needs_the_token_and_the_account(monkeypatch):
    monkeypatch.delenv("META_SYSTEM_USER_TOKEN")
    assert tool.meta_ads_report("ONE10341")["error"]["codigo"] == "nao_configurado"
    monkeypatch.setenv("META_SYSTEM_USER_TOKEN", TOKEN)
    monkeypatch.delenv("META_AD_ACCOUNT_ID")
    out = tool.meta_ads_report("ONE10341")
    assert out["error"]["codigo"] == "nao_configurado" and TOKEN not in json.dumps(out)


@pytest.mark.parametrize("kw, codigo", [
    ({"code": "10341"}, "codigo_invalido"),
    ({"code": "ONE10341", "since": "2026-13-01"}, "data_invalida"),
    ({"code": "ONE10341", "until": "2026-11-01"}, "janela_invalida"),
    ({"code": "ONE10341", "since": "2026-11-10", "until": "2026-11-01"}, "janela_invalida"),
    ({"code": "ONE10341", "source": "db"}, "source_invalido"),
    ({"code": "ONE10341", "org_id": "nope", "source": "app"}, "org_id_invalido"),
    ({"code": "ONE10341", "org_id": "00000000-0000-4000-8000-000000000001"}, "org_id_so_no_app"),
])
def test_invalid_arguments_are_refused(kw, codigo):
    assert tool.meta_ads_report(**kw)["error"]["codigo"] == codigo


# ─── app ────────────────────────────────────────────────────────────────────


def _app_body() -> dict:
    """The S2b endpoint's documented shape, its report computed by the engine from the same fixture rows."""
    return json.loads(json.dumps({"report": _direct(), "activity": [], "adsets": [],
                                  "captured_at": NOW.isoformat(), "source": "app"}))


def _t(seen, status=200, corpo=None):
    def handler(req):
        seen.append(req)
        return httpx.Response(status, json=corpo)
    return httpx.MockTransport(handler)


def test_app_calls_the_endpoint_with_the_service_key_and_returns_its_shape():
    seen = []
    body = _app_body()
    org = "00000000-0000-4000-8000-000000000001"
    out = tool.meta_ads_report("ONE10341", since="2026-11-01", until="2026-11-20", source="app", org_id=org,
                               _transport=_t(seen, corpo=body))
    [req] = seen
    assert req.method == "GET" and req.url.path == "/api/meta/ads/properties/ONE10341/report"
    assert dict(req.url.params) == {"since": "2026-11-01", "until": "2026-11-20", "org_id": org}
    assert req.headers["authorization"] == f"Bearer {SW_KEY}" and SW_KEY not in json.dumps(out)
    assert out == body


def test_app_unwraps_a_data_envelope():
    body = _app_body()
    out = tool.meta_ads_report("ONE10341", since="2026-11-01", source="app", _transport=_t([], corpo={"data": body}))
    assert out["report"] == body["report"]


def test_app_refuses_an_unexpected_shape():
    out = tool.meta_ads_report("ONE10341", since="2026-11-01", source="app",
                               _transport=_t([], corpo={"report": {"schema": "other/v9"}}))
    assert out["error"]["codigo"] == "resposta_inesperada"


def test_app_http_error_is_structured():
    out = tool.meta_ads_report("ONE10341", since="2026-11-01", source="app",
                               _transport=_t([], 404, {"error": {"code": "propriedade_nao_encontrada", "message": "x"}}))
    assert out["error"]["codigo"] == "propriedade_nao_encontrada" and out["error"]["http_status"] == 404


def test_parity_live_and_app_return_equal_report_for_the_same_rows():
    live, _ = _live()
    app = tool.meta_ads_report("ONE10341", since=P41["window_since"], source="app", _now=NOW,
                               _transport=_t([], corpo=_app_body()))
    assert app["report"] == json.loads(json.dumps(live["report"]))


def test_one_window_rule_open_until_is_resolved_once_for_both_sources():
    """Parity: an open `until` is today (UTC) on BOTH sources - live builds over it, app sends it explicitly."""
    seen = []
    tool.meta_ads_report("ONE10341", since="2026-11-01", source="app", _now=NOW, _transport=_t(seen, corpo=_app_body()))
    [req] = seen
    assert req.url.params["until"] == NOW.date().isoformat()
    live, _ = _live()
    assert live["report"]["window"]["until"] == req.url.params["until"]


def test_app_without_since_is_refused_not_sent():
    seen = []
    out = tool.meta_ads_report("ONE10341", source="app", _transport=_t(seen, corpo=_app_body()))
    assert out["error"]["codigo"] == "since_obrigatorio_no_app" and seen == []


def test_registered_with_the_documented_name():
    names = []

    class _S:
        def tool(self, name, description):
            names.append((name, description))
            return lambda f: f

    tool.register(_S())
    assert names[0][0] == "noctus.sw.meta_ads_report" and "read-only" in names[0][1].lower()
