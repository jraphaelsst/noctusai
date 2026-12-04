"""`ad_period_reach` - UNIQUE reach + impressions + frequency of a PERIOD (Ads Manager's frequency).

The daily-row engine can only average daily frequency (reach is not additive across days). The agency's
rotation rule (alert 1.8, red 2.0) reads impressions / UNIQUE reach over the period, so the adapter has
one dedicated read: `time_range`, NO `time_increment`, one request per period, paginated.
"""
from __future__ import annotations

import json
from unittest.mock import patch

import httpx
import pytest

from noctusai_lib.integrations.meta import _meta_api
from noctusai_lib.integrations.meta.fake_adapter import FakeMetaAdapter
from noctusai_lib.integrations.meta.oauth_adapter import MetaOAuthAdapter


class _Resp:
    def __init__(self, payload, status_code=200):
        self._payload, self.status_code, self.headers = payload, status_code, {}

    def json(self):
        return self._payload

    @property
    def text(self):
        return json.dumps(self._payload)


def _adapter() -> MetaOAuthAdapter:
    return MetaOAuthAdapter(system_user_token="X")


def _params(call) -> dict:
    return call.kwargs.get("params") or {}


class TestRealAdapter:
    def test_one_unfiltered_request_no_time_increment_returns_the_contract_shape(self):
        body = {"data": [{"ad_id": "11", "reach": "1000", "impressions": "1900", "frequency": "1.9",
                          "date_start": "2026-11-27", "date_stop": "2026-12-03"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(body)]) as g:
            out = _adapter().ad_period_reach("123", level="ad", since="2026-11-27", until="2026-12-03")
        assert g.call_count == 1
        p = _params(g.call_args)
        assert "time_increment" not in p, "a time_increment splits the period: reach would be per day"
        assert json.loads(p["time_range"]) == {"since": "2026-11-27", "until": "2026-12-03"}
        assert p["level"] == "ad" and "filtering" not in p
        assert {"reach", "impressions", "frequency"} <= set(p["fields"].split(","))
        assert g.call_args.args[0].endswith("act_123/insights")
        assert out == [{"id": "11", "level": "ad", "since": "2026-11-27", "until": "2026-12-03",
                        "reach": 1000, "impressions": 1900, "frequency": 1.9}]

    def test_frequency_is_recomputed_from_impressions_over_unique_reach(self):
        body = {"data": [{"ad_id": "11", "reach": "800", "impressions": "1600", "frequency": "9.99"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(body)]):
            out = _adapter().ad_period_reach("1", level="ad", since="2026-11-27", until="2026-12-03")
        assert out[0]["frequency"] == pytest.approx(2.0)

    def test_zero_reach_gives_none_frequency_not_a_division_error(self):
        body = {"data": [{"ad_id": "11", "reach": "0", "impressions": "0"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(body)]):
            out = _adapter().ad_period_reach("1", level="ad", since="2026-11-27", until="2026-12-03")
        assert out[0]["frequency"] is None and out[0]["reach"] == 0

    @pytest.mark.parametrize("level,idkey", [("adset", "adset_id"), ("campaign", "campaign_id")])
    def test_ids_filter_server_side_at_the_level(self, level, idkey):
        body = {"data": [{idkey: "5", "reach": "10", "impressions": "15"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(body)]) as g:
            out = _adapter().ad_period_reach("1", level=level, since="2026-11-27", until="2026-12-03",
                                             ids=["5", "6"])
        assert json.loads(_params(g.call_args)["filtering"]) == [
            {"field": f"{level}.id", "operator": "IN", "value": ["5", "6"]}]
        assert out[0]["id"] == "5" and out[0]["level"] == level

    def test_account_level_with_ids_is_the_unique_reach_of_that_ad_set(self):
        """One row: unique people across the listed ads (what a per-property frequency needs)."""
        body = {"data": [{"account_id": "123", "reach": "500", "impressions": "900"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(body)]) as g:
            out = _adapter().ad_period_reach("123", level="account", since="2026-11-27",
                                             until="2026-12-03", ids=["11", "12"])
        assert json.loads(_params(g.call_args)["filtering"]) == [
            {"field": "ad.id", "operator": "IN", "value": ["11", "12"]}]
        assert _params(g.call_args)["level"] == "account"
        assert out == [{"id": "act_123", "level": "account", "since": "2026-11-27", "until": "2026-12-03",
                        "reach": 500, "impressions": 900, "frequency": pytest.approx(1.8)}]

    def test_paginates(self):
        p1 = {"data": [{"ad_id": "1", "reach": "10", "impressions": "10"}],
              "paging": {"next": "https://graph.facebook.com/v25.0/act_1/insights?after=A"}}
        p2 = {"data": [{"ad_id": "2", "reach": "20", "impressions": "30"}]}
        with patch.object(httpx, "get", side_effect=[_Resp(p1), _Resp(p2)]) as g:
            out = _adapter().ad_period_reach("1", level="ad", since="2026-11-27", until="2026-12-03")
        assert g.call_count == 2 and [r["id"] for r in out] == ["1", "2"]

    def test_bad_level_and_bad_dates_are_refused_before_any_call(self):
        with patch.object(httpx, "get") as g:
            with pytest.raises(ValueError):
                _adapter().ad_period_reach("1", level="pixel", since="2026-11-27", until="2026-12-03")
            with pytest.raises(ValueError):
                _adapter().ad_period_reach("1", level="ad", since="2026-12-03", until="2026-11-27")
        g.assert_not_called()

    def test_is_paced_on_the_ads_bucket(self):
        assert getattr(MetaOAuthAdapter.ad_period_reach, "__meta_ads_api__", False)
        seen: list[str] = []

        def _get(url, **kw):
            seen.append(_meta_api.current_pacing_bucket())
            return _Resp({"data": []})

        with patch.object(httpx, "get", side_effect=_get):
            _adapter().ad_period_reach("1", level="ad", since="2026-11-27", until="2026-12-03")
        assert set(seen) == {_meta_api.ADS_BUCKET}


class TestFakeAdapter:
    def _fake(self):
        f = FakeMetaAdapter()
        f.seed_ad_period_reach("act_1", [
            {"id": "11", "level": "ad", "since": "2026-11-27", "until": "2026-12-03",
             "reach": 100, "impressions": 190, "frequency": 1.9},
            {"id": "12", "level": "ad", "since": "2026-11-27", "until": "2026-12-03",
             "reach": 50, "impressions": 60, "frequency": 1.2},
            {"id": "11", "level": "ad", "since": "2026-11-20", "until": "2026-11-26",
             "reach": 90, "impressions": 100, "frequency": 1.11},
        ])
        return f

    def test_serves_level_period_and_ids_like_the_real_one(self):
        out = self._fake().ad_period_reach("1", level="ad", since="2026-11-27", until="2026-12-03", ids=["11"])
        assert [(r["id"], r["since"]) for r in out] == [("11", "2026-11-27")]

    def test_same_validation_as_the_real_one(self):
        with pytest.raises(ValueError):
            self._fake().ad_period_reach("1", level="pixel", since="2026-11-27", until="2026-12-03")
