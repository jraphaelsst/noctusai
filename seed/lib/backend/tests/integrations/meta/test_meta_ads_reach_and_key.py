"""`ads_kpis` v1.2: (1) unique-reach PERIOD frequency kept apart from the average daily one;
(2) NO client key baked into the seed - the grouping key is injected.

Born 2026-12-03 (Meta Ads Intelligence F1-B): the agency's rotation rule (alert 1.8 / red 2.0) reads
Ads Manager's frequency = impressions / UNIQUE reach over the period. The engine only had
sum(impr) / sum(DAILY reach) (1.0-1.3 in lead ads: the rotation signal would stay green forever), and
`PROPERTY_CODE_RE = ONE\\d{3,6}` hard-coded one client's convention.
"""
from __future__ import annotations

import re

import pytest

from noctusai_lib.integrations.meta import ads_kpis as K
from tests.integrations.meta._one_key import ONE_KEY

DAYS = ["2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"]
WINDOW = ("2026-11-27", "2026-12-03")


def _row(day, ad, name, *, impr=1000, reach=900, spend=10.0, adset="s1", camp="c1"):
    return {"ad_id": ad, "ad_name": name, "adset_id": adset, "campaign_id": camp,
            "date_start": day, "date_stop": day, "spend": str(spend), "impressions": str(impr),
            "reach": str(reach), "inline_link_clicks": "10", "actions": []}


def _life(ad, name, *, impr=7000, reach=2000):
    r = _row("2026-11-01", ad, name, impr=impr, reach=reach, spend=70)
    r["date_stop"] = "2026-12-03"
    return r


def _world():
    # Two ads of ONE10001, each 1000 impressions / 900 reach per day (daily-average frequency ~1.11).
    daily = [_row(d, a, n) for d in DAYS for a, n in (("a1", "ONE10001 A"), ("a2", "ONE10001 B"))]
    life = [_life("a1", "ONE10001 A"), _life("a2", "ONE10001 B")]
    return life, daily


def _report(**kw):
    life, daily = _world()
    args = dict(key_of=ONE_KEY, property_code="ONE10001", window_since=WINDOW[0], window_until=WINDOW[1])
    args.update(kw)
    return K.build_property_report(life, daily, **args).to_dict()


A1 = {"id": "a1", "level": "ad", "since": WINDOW[0], "until": WINDOW[1],
      "reach": 3500, "impressions": 7000, "frequency": 2.0}
A2 = {"id": "a2", "level": "ad", "since": WINDOW[0], "until": WINDOW[1],
      "reach": 4000, "impressions": 7000, "frequency": 1.75}
SCOPE = {"id": "act_1", "level": "account", "since": WINDOW[0], "until": WINDOW[1],
         "reach": 6000, "impressions": 14000, "frequency": 14000 / 6000}


class TestFrequencyKinds:
    def test_daily_average_is_named_and_is_not_the_unique_one(self):
        ad = _report()["ads"][0]
        assert ad["frequency_daily_avg"] == pytest.approx(7000 / 6300)  # sum(impr)/sum(daily reach)
        assert ad["frequency_daily_avg"] < 1.8, "the number that can never trip a 1.8 rotation alert"
        assert ad["frequency_period"] is None and ad["reach_period"] is None, "not supplied = null, never faked"

    def test_supplied_period_reach_gives_the_unique_reach_frequency_per_ad(self):
        ads = {a["ad_id"]: a for a in _report(period_reach=[A1, A2, SCOPE])["ads"]}
        assert ads["a1"]["frequency_period"] == pytest.approx(2.0) and ads["a1"]["reach_period"] == 3500
        assert ads["a2"]["frequency_period"] == pytest.approx(1.75)
        assert ads["a1"]["frequency_daily_avg"] == pytest.approx(7000 / 6300), "both kinds, own names"

    def test_scope_unique_reach_is_the_account_level_row_never_a_sum_of_ads(self):
        d = _report(period_reach=[A1, A2, SCOPE])
        assert d["frequency"]["period"]["reach"] == 6000
        assert d["frequency"]["period"]["reach"] != A1["reach"] + A2["reach"]  # 7500 would double count people
        assert d["frequency"]["period"]["frequency"] == pytest.approx(14000 / 6000)
        assert d["frequency"]["window"] == {"since": WINDOW[0], "until": WINDOW[1]}

    def test_without_period_reach_the_scope_has_no_unique_frequency(self):
        assert _report()["frequency"]["period"] is None

    def test_rows_of_another_window_are_ignored(self):
        other = dict(A1, since="2026-11-20", until="2026-11-26")
        d = _report(period_reach=[other, dict(SCOPE, since="2026-11-20", until="2026-11-26")])
        assert d["frequency"]["period"] is None
        assert all(a["frequency_period"] is None for a in d["ads"])

    def test_no_aggregate_carries_a_summed_reach(self):
        """Fitness function: reach / frequency / retention are not additive; only per-ad (row) and the
        explicit scope-level unique row may exist. Funnels, by_property and daily never carry them."""
        d = _report(period_reach=[A1, A2, SCOPE])
        for block in (d["objectives_lifetime"] + d["objectives_window"] + d["by_property"] + d["daily"]):
            assert not ({"reach", "frequency", "frequency_period", "reach_period"} & set(block)), block

    def test_fatigue_period_frequency_only_from_a_matching_period_row(self):
        life, daily = _world()
        base = K.fatigue(daily, baseline_days=3, recent_days=3)
        assert base and base[0].baseline.frequency_period is None
        p = base[0].baseline
        assert p.frequency == p.frequency_daily_avg, "deprecated alias keeps the daily-average value"
        row = {"id": "a1", "level": "ad", "since": p.start, "until": p.end, "reach": 1500, "impressions": 3000,
               "frequency": 2.0}
        got = {f.ad_id: f for f in K.fatigue(daily, baseline_days=3, recent_days=3, period_reach=[row])}
        assert got["a1"].baseline.frequency_period == pytest.approx(2.0)
        assert got["a1"].recent.frequency_period is None
        assert got["a2"].baseline.frequency_period is None
        d = got["a1"].to_dict()["baseline"]
        assert {"frequency", "frequency_daily_avg", "frequency_period"} <= set(d)

    def test_schema_minor_is_1_2(self):
        assert K.SCHEMA == "noctus.meta-ads-kpis/v1.2" and _report()["schema"] == K.SCHEMA


class TestInjectedKey:
    def test_the_seed_ships_no_client_convention(self):
        assert not hasattr(K, "PROPERTY_CODE_RE")
        assert not hasattr(K, "parse_property") and not hasattr(K, "parse_property_code")

    def test_without_a_key_ads_have_no_property_code(self):
        life, daily = _world()
        rep = K.build_property_report(life, daily).to_dict()
        assert {a["property_code"] for a in rep["ads"]} == {None}
        assert K.ad_kpis(life[0]).property_code is None

    def test_the_property_scope_refuses_to_guess_a_key(self):
        life, daily = _world()
        with pytest.raises(ValueError, match="key_of"):
            K.build_property_report(life, daily, property_code="ONE10001")

    def test_the_account_report_requires_a_key(self):
        life, daily = _world()
        with pytest.raises(TypeError):
            K.build_account_report(life, daily, window_since=WINDOW[0], window_until=WINDOW[1])  # type: ignore[call-arg]

    def test_regex_helper_key_variant_and_flags(self):
        k = K.key_extractor_from_regex(r"\b(ONE\d{3,6})\b\s*(.*)$", flags=re.IGNORECASE)
        assert k.parse("ONE10449 Larissa v2") == ("ONE10449", "Larissa v2")
        assert k.parse("one10647") == ("ONE10647", None)
        assert k(K.AdRef("1", "ONE104490 x")) == "ONE104490" and k(K.AdRef("1", "Publico One")) is None
        assert K.key_extractor_from_regex(r"\b(ONE\d+)\b").parse("one1") == (None, None), "flags are explicit"
        with pytest.raises(ValueError):
            K.key_extractor_from_regex(r"ONE\d+")

    def test_another_clients_convention_drives_every_grouping(self):
        sku = K.key_extractor_from_regex(r"^(SKU-\d+)\b\s*(.*)$")
        life = [_life("a1", "SKU-77 hero"), _life("a2", "SKU-77 alt"), _life("a3", "SKU-9 x"), _life("a4", "ONE10001 A")]
        daily = [_row(d, a, n) for d in DAYS for a, n in
                 (("a1", "SKU-77 hero"), ("a2", "SKU-77 alt"), ("a3", "SKU-9 x"), ("a4", "ONE10001 A"))]
        rep = K.build_property_report(life, daily, key_of=sku, property_code="sku-77", window_since=WINDOW[0],
                                      window_until=WINDOW[1],
                                      adset_siblings={"s1": [{"id": "a1", "name": "SKU-77 hero"},
                                                             {"id": "a9", "name": "SKU-9 other"}]}).to_dict()
        assert {a["ad_id"] for a in rep["ads"]} == {"a1", "a2"} and rep["property_code"] == "SKU-77"
        assert rep["pools"]["s1"]["kind"] == "shared"
        acc = K.build_account_report(life, daily, key_of=sku, key_label="SKU", window_since=WINDOW[0],
                                     window_until=WINDOW[1])
        assert [p["property_code"] for p in acc["properties"]] == ["SKU-77", "SKU-9"]
        assert [a["ad_id"] for a in acc["uncoded"]["ads"]] == ["a4"]

    def test_a_resolved_ad_id_map_is_a_valid_extractor(self):
        """The product injects its own resolution (e.g. ad -> campaign link), never a name parse."""
        resolved = {"a1": "IMV-1", "a2": "IMV-1"}
        life, daily = _world()
        rep = K.build_property_report(life, daily, key_of=lambda ad: resolved.get(ad.ad_id),
                                      property_code="IMV-1").to_dict()
        assert {a["ad_id"] for a in rep["ads"]} == {"a1", "a2"}
        assert K.filter_property_rows(life, "imv-1", key_of=lambda ad: resolved.get(ad.ad_id))[0].ad_id == "a1"
