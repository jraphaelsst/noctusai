"""Meta's ad-account SCORE limit (code 17 / subcode 2446079, "User request limit reached").

Born 2026-12-03: a 5-property live `meta_ads_report` batch was blocked after the first property.
Meta's Marketing API "Ad Account Level API-Level Limits" (score-based, per ad account): a read is
1 point, a write 3; the score decays over 300 s; at the development/limited tier the maximum score
is 60 and reaching it BLOCKS the account for 300 s (full tier: 9000 and 60 s). Three faults let a
batch walk into it and stay there:

  1. every Graph call paced on the shared "meta" bucket (3 req/s, burst 5): 60 reads in ~20 s;
  2. the throttle carried no wait hint our parser read (v25 sends no Retry-After for it), so the
     retry loop backed off a few seconds and retried 6 times INTO the block (each retry is scored);
  3. the next property started at once.

The fix: Ads API calls pace on their own "meta_ads" bucket, sized to the dev-tier score; a 17/2446079
carries the documented block as its wait, so it surfaces as `MetaRetryLater` (never retried inline).
"""
from __future__ import annotations

import json
from unittest.mock import patch

import httpx
import pytest

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.meta import MetaGraphError, _meta_api
from noctusai_lib.integrations.meta.oauth_adapter import MetaOAuthAdapter
from noctusai_lib.integrations.meta._meta_api import MetaRetryLater


class _Resp:
    def __init__(self, payload, status_code=200, headers=None):
        self._payload, self.status_code, self.headers = payload, status_code, headers or {}

    def json(self):
        return self._payload

    @property
    def text(self):
        return json.dumps(self._payload)


def _buc(tier: str, kind: str = "ads_insights", regain: int = 0) -> dict[str, str]:
    return {"x-business-use-case-usage": json.dumps({"873": [{
        "type": kind, "call_count": 100, "total_cputime": 1, "total_time": 1,
        "estimated_time_to_regain_access": regain, "ads_api_access_tier": tier}]})}


def _score_block(headers=None) -> _Resp:
    return _Resp({"error": {"message": "User request limit reached", "code": 17,
                            "error_subcode": 2446079, "type": "OAuthException"}}, 400, headers=headers)


_OK = _Resp({"data": []})


def _err(resp: _Resp) -> MetaGraphError:
    """The error `_raise_for_graph_error` builds from a Graph response (the real parser, no seam)."""
    with pytest.raises(MetaGraphError) as ei:
        _meta_api._raise_for_graph_error(resp.json(), http_status=resp.status_code, headers=resp.headers)
    return ei.value


class TestScoreBlockWait:
    def test_dev_tier_block_is_300s_and_not_retried_inline(self):
        with patch.object(httpx, "get", side_effect=[_score_block(_buc("development_access")), _OK]) as g:
            with _meta_api.ads_api_pacing(), pytest.raises(MetaRetryLater) as ei:
                _meta_api.graph_get("act_1/insights", access_token="x")
        assert g.call_count == 1, "a retry inside the block is scored and extends it"
        assert ei.value.retry_after == pytest.approx(300.0)
        assert ei.value.is_rate_limited and isinstance(ei.value, MetaGraphError)

    def test_full_tier_block_is_60s(self):
        err = _err(_score_block(_buc("standard_access")))
        assert err.retry_after == pytest.approx(60.0)

    def test_no_tier_header_assumes_the_longer_dev_block(self):
        err = _err(_score_block())
        assert err.retry_after == pytest.approx(300.0)

    def test_a_longer_vendor_hint_still_wins(self):
        err = _err(_score_block(_buc("development_access", regain=12)))
        assert err.retry_after == pytest.approx(720.0)

    def test_ad_account_usage_reset_time_is_read(self):
        hdr = {"x-ad-account-usage": json.dumps({"acc_id_util_pct": 100, "reset_time_duration": 420})}
        err = _err(_Resp({"error": {"message": "limit", "code": 613}}, 400, hdr))
        assert err.retry_after == pytest.approx(420.0)

    def test_other_throttles_keep_their_behaviour(self):
        err = _err(_Resp({"error": {"message": "limit", "code": 4}}, 400))
        assert err.is_rate_limited and err.retry_after is None


class TestAdsPacing:
    def _calls(self, n: int, *, ads: bool) -> float:
        clock = rate_limit.VirtualClock()
        rate_limit.set_default_clock(clock)
        rate_limit._reset_all_buckets()
        with patch.object(httpx, "get", side_effect=[_OK] * n):
            if ads:
                with _meta_api.ads_api_pacing():
                    for _ in range(n):
                        _meta_api.graph_get("act_1/insights", access_token="x")
            else:
                for _ in range(n):
                    _meta_api.graph_get("me", access_token="x")
        return clock.monotonic()

    def test_ads_calls_stay_under_the_dev_score(self):
        cfg = rate_limit._config_for(_meta_api.ADS_BUCKET)
        # Over any 300 s window the bucket admits at most burst + 300 * rate reads: keep it under 60.
        assert cfg.burst + 300 * cfg.rate_per_sec < 60
        n = 80
        elapsed = self._calls(n, ads=True)
        assert elapsed >= (n - cfg.burst) / cfg.rate_per_sec - 1e-6

    def test_non_ads_calls_keep_the_fast_meta_pace(self):
        assert self._calls(40, ads=False) < 15

    def test_pacing_context_is_restored(self):
        with _meta_api.ads_api_pacing():
            assert _meta_api.current_pacing_bucket() == _meta_api.ADS_BUCKET
        assert _meta_api.current_pacing_bucket() == "meta"


class TestAdapterRoutesAdsCallsToAdsBucket:
    @pytest.mark.parametrize("call", [
        lambda a: a.list_ad_campaigns("1"),
        lambda a: a.list_ad_sets("1"),
        lambda a: a.list_ads("1"),
        lambda a: a.list_ad_accounts(),
        lambda a: a.ad_account_insights("1"),
        lambda a: a.list_activities("1", 1764547200, 1764633600),
    ])
    def test_every_ads_method_paces_on_meta_ads(self, call):
        seen: list[str] = []

        def _get(url, **kw):
            seen.append(_meta_api.current_pacing_bucket())
            return _OK

        with patch.object(httpx, "get", side_effect=_get):
            call(MetaOAuthAdapter(system_user_token="X"))
        assert seen and set(seen) == {_meta_api.ADS_BUCKET}

    def test_instagram_reads_stay_on_meta(self):
        seen: list[str] = []

        def _get(url, **kw):
            seen.append(_meta_api.current_pacing_bucket())
            return _Resp({"id": "1", "name": "n"})

        with patch.object(httpx, "get", side_effect=_get):
            MetaOAuthAdapter(system_user_token="X").me()
        assert seen == ["meta"]


class TestAdsMethodCensus:
    """Backstop: a NEW Ads API method that forgets `@_meta_api.ads_api_call` would pace on the fast
    "meta" bucket and walk into the score block again. Every adapter method named like an Ads API
    read (campaign / ad set / ad / activities / ad insights) must carry the marker."""

    _ADS_NAME = __import__("re").compile(r"(^|_)(ads?|ad_sets?|campaigns?|activities)(_|$)")

    def test_every_ads_named_method_is_paced_on_the_ads_bucket(self):
        names = [n for n in dir(MetaOAuthAdapter) if not n.startswith("_") and self._ADS_NAME.search(n)
                 and callable(getattr(MetaOAuthAdapter, n))]
        assert len(names) >= 8, names
        missing = [n for n in names if not getattr(getattr(MetaOAuthAdapter, n), "__meta_ads_api__", False)]
        assert not missing, f"Ads API methods not paced on {_meta_api.ADS_BUCKET!r}: {missing}"
