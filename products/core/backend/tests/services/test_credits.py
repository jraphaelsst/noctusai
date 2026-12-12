"""AI credit wallet services: the pricing formula, the per-minute debit
(idempotent, BYOK, charge_from), grants on the purchase path, alerts, and the
purchase webhooks. DI only (`BillingContext.credit_ledger`)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from app.services.credits import debit, purchases, reports, wallets
from app.services.credits.pricing import Pricing, credits_for_usd_grant, gross_margin, load_pricing, price_usage
from tests.billing_fakes import NOW
from tests.credits_fakes import ADMIN_USER, ORG_ID, OTHER_ORG_ID, OWNER_USER, PRICING_V1, credits_ctx, usage_row, wallet_row


def _wallet(fakes, org=ORG_ID):
    return next(w for w in fakes.db.table("credit_wallets").select("*").execute().data if w["org_id"] == org)


def _entries(fakes):
    return fakes.db.table("credit_entries").select("*").execute().data


# ── pricing ─────────────────────────────────────────────────────────────


def test_price_formula_matches_the_owner_spec():
    p = Pricing.from_row(PRICING_V1)
    priced = price_usage("1", "5.00", p)
    # 1 × (5.00 + 0.10) × (1 + 0.035) ÷ (1 − 0.06 − 0.0399) × (1 + 1.0)
    expected = Decimal("1") * Decimal("5.10") * Decimal("1.035") / Decimal("0.9001") * 2
    assert priced.price_brl == expected.quantize(Decimal("0.000001"))
    assert priced.credits == (priced.price_brl / Decimal("0.01")).quantize(Decimal("0.000001"))
    assert priced.provider_cost_brl == Decimal("5.000000")


def test_seeded_pricing_clears_the_margin_floor_not_cost_plus_one():
    margin = gross_margin(Pricing.from_row(PRICING_V1))
    assert margin >= Decimal("0.45")  # ≈ 0.48 at PTAX 5.50 after IOF + Simples + gateway


def test_usd_grant_is_retail_value_without_markup():
    p = Pricing.from_row(PRICING_V1)
    assert credits_for_usd_grant(100, "5.00", p) == Decimal("50000")  # R$500 / R$0.01


def test_load_pricing_picks_the_latest_effective_version():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [
        dict(PRICING_V1),
        {**PRICING_V1, "id": "p2", "version": 2, "margin": "1.5", "effective_from": "2026-09-01T00:00:00+00:00"},
        {**PRICING_V1, "id": "p3", "version": 3, "margin": "9", "effective_from": "2027-01-01T00:00:00+00:00"},
    ])
    assert load_pricing(fakes.db, at=NOW).version == 2


# ── debit ───────────────────────────────────────────────────────────────


def test_debit_charges_uncharged_rows_once():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(balance_credits=100000, alert_base_credits=100000)])
    fakes.db.set_table_data("ai_usage", [usage_row(1), usage_row(2, cost_usd="0.5")])
    first = debit.run_debit(ctx)
    assert (first.applied, first.duplicates, first.errors) == (2, 0, [])
    expected = price_usage("1.0", "5", load_pricing(fakes.db)).credits + price_usage("0.5", "5", load_pricing(fakes.db)).credits
    assert Decimal(str(_wallet(fakes)["balance_credits"])) == Decimal(100000) - expected
    rows = fakes.db.table("ai_usage").select("*").execute().data
    assert all(r["charged_credits"] is not None for r in rows)
    second = debit.run_debit(ctx)  # idempotent: nothing left un-charged
    assert (second.rows, second.applied) == (0, 0)
    assert len([e for e in _entries(fakes) if e["kind"] == "usage_debit"]) == 2


def test_debit_replay_of_the_same_row_is_a_duplicate_not_a_double_charge():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(balance_credits=1000)])
    fakes.db.set_table_data("ai_usage", [usage_row(1)])
    debit.run_debit(ctx)
    # simulate a crash between the entry and the stamp: the row reads un-charged again
    fakes.db.table("ai_usage").update({"charged_credits": None}).eq("id", 1).execute()
    again = debit.run_debit(ctx)
    assert (again.applied, again.duplicates) == (0, 1)
    assert len(_entries(fakes)) == 1


def test_debit_ignores_orgs_without_a_wallet_and_rows_before_charge_from():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(charge_from="2026-09-16T10:00:00+00:00")])
    fakes.db.set_table_data("ai_usage", [
        usage_row(1, created_at="2026-09-16T09:00:00+00:00"),  # before the wallet existed
        usage_row(2, org_id=OTHER_ORG_ID),  # no wallet
        usage_row(3),
    ])
    report = debit.run_debit(ctx)
    assert report.applied == 1
    rows = {r["id"]: r for r in fakes.db.table("ai_usage").select("*").execute().data}
    assert rows[1]["charged_credits"] is None and rows[2]["charged_credits"] is None
    assert rows[3]["charged_credits"] is not None


def test_byok_org_is_stamped_zero_with_source_byok():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(mode="byok", balance_credits=0)])
    fakes.db.set_table_data("ai_usage", [usage_row(1)])
    report = debit.run_debit(ctx)
    assert (report.applied, report.byok) == (1, 1)
    (entry,) = _entries(fakes)
    assert (entry["source"], entry["credits"]) == ("byok", 0)
    assert float(fakes.db.table("ai_usage").select("*").execute().data[0]["charged_credits"]) == 0
    assert float(_wallet(fakes)["balance_credits"]) == 0


def test_debit_crossing_thresholds_alerts_org_admins_and_platform_admins():
    ctx, fakes = credits_ctx()
    wallets.grant(ctx, ORG_ID, credits=Decimal("2000"), reason="teste", actor=ADMIN_USER)
    fakes.db.set_table_data("ai_usage", [  # ≈ 1173 credits → 58% consumed
        usage_row(1, cost_usd="1.0", created_at="2026-09-16T12:00:30+00:00")])
    debit.run_debit(ctx)
    notes = fakes.db.table("notifications").select("*").execute().data
    assert {n["user_id"] for n in notes} == {OWNER_USER, ADMIN_USER}
    assert all("50%" in n["title"] for n in notes)


# ── grants ──────────────────────────────────────────────────────────────


def test_grant_goes_through_the_same_ledger_path_as_a_purchase():
    ctx, fakes = credits_ctx()
    out = wallets.grant(ctx, ORG_ID, usd=Decimal("100"), reason="US$100 de teste", actor=ADMIN_USER)
    assert out["credits"] == 50000.0
    (applied,) = ctx.credit_ledger.applied
    assert (applied.kind, applied.source, applied.usd_amount) == ("grant", "admin_grant", Decimal("100"))
    w = _wallet(fakes)
    assert float(w["balance_credits"]) == 50000 and float(w["alert_base_credits"]) == 50000


def test_grant_requires_exactly_one_amount_and_a_reason():
    ctx, _ = credits_ctx()
    with pytest.raises(wallets.CreditsError):
        wallets.grant(ctx, ORG_ID, credits=Decimal(1), usd=Decimal(1), reason="x", actor=ADMIN_USER)
    with pytest.raises(wallets.CreditsError):
        wallets.grant(ctx, ORG_ID, credits=Decimal(1), reason="  ", actor=ADMIN_USER)


def test_adjustment_is_signed_and_never_zero():
    ctx, fakes = credits_ctx()
    wallets.adjust(ctx, ORG_ID, credits=Decimal("-10"), reason="correção", actor=ADMIN_USER)
    assert float(_wallet(fakes)["balance_credits"]) == -10
    with pytest.raises(wallets.CreditsError):
        wallets.adjust(ctx, ORG_ID, credits=Decimal(0), reason="x", actor=ADMIN_USER)


def test_update_settings_validates_mode():
    ctx, _ = credits_ctx()
    with pytest.raises(wallets.CreditsError):
        wallets.update_settings(ctx, ORG_ID, mode="free")
    ctx.db.set_table_data("organizations", [{"id": ORG_ID, "is_platform": True}])
    w = wallets.update_settings(ctx, ORG_ID, mode="byok", actor=ADMIN_USER)
    assert w["mode"] == "byok"


def test_byok_wallet_is_refused_for_a_client_org():
    ctx, _ = credits_ctx()
    ctx.db.set_table_data("organizations", [{"id": ORG_ID, "is_platform": False}])
    with pytest.raises(wallets.CreditsError) as exc:
        wallets.update_settings(ctx, ORG_ID, mode="byok", actor=ADMIN_USER)
    assert exc.value.status_code == 422 and "byok" in str(exc.value)
    assert wallets.get_wallet(ctx.db, ORG_ID) is None or wallets.get_wallet(ctx.db, ORG_ID).get("mode") != "byok"


# ── purchases ───────────────────────────────────────────────────────────


def test_purchase_opens_a_one_off_pix_charge_and_credits_only_on_the_paid_webhook():
    ctx, fakes = credits_ctx()
    out = purchases.start_purchase(
        ctx, org_id=ORG_ID, amount_brl=Decimal("100"), gateway="asaas", billing_method="pix",
        payer_email="owner@a.com", tax_id="12345678909", actor=OWNER_USER,
        success_url="https://core.example.com/creditos", cancel_url="https://core.example.com/creditos",
    )
    assert out["credits"] == 10000.0
    (req,) = [arg for name, arg in fakes.checkouts["asaas"].calls if name == "create_checkout"]
    assert req.billing_cycle is None and req.external_reference == f"credits:{out['purchase_id']}"
    assert _entries(fakes) == []  # nothing credited before payment

    payment = {"id": "pay_c1", "externalReference": req.external_reference, "value": 100.0,
               "paymentDate": "2026-09-16"}
    status, org = purchases.handle_asaas_payment(ctx, "PAYMENT_RECEIVED", payment)
    assert (status, org) == ("applied", ORG_ID)
    assert float(_wallet(fakes)["balance_credits"]) == 10000
    # a replay with the same payment id is a no-op
    status, _ = purchases.handle_asaas_payment(ctx, "PAYMENT_RECEIVED", payment)
    assert status == "duplicate"
    assert float(_wallet(fakes)["balance_credits"]) == 10000
    assert fakes.db.table("credit_purchases").select("*").execute().data[0]["status"] == "paid"


def test_underpaid_purchase_is_not_credited():
    ctx, fakes = credits_ctx()
    out = purchases.start_purchase(
        ctx, org_id=ORG_ID, amount_brl=Decimal("100"), gateway="asaas", billing_method="boleto",
        payer_email="o@a.com", tax_id="12345678909", actor=OWNER_USER,
        success_url="https://x/", cancel_url="https://x/",
    )
    status, _ = purchases.handle_asaas_payment(ctx, "PAYMENT_RECEIVED", {
        "id": "pay_low", "externalReference": f"credits:{out['purchase_id']}", "value": 50.0})
    assert status == "underpaid" and _entries(fakes) == []


def test_byok_org_cannot_buy_credits():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(mode="byok")])
    with pytest.raises(wallets.CreditsError) as exc:
        purchases.start_purchase(
            ctx, org_id=ORG_ID, amount_brl=Decimal("100"), gateway="asaas", billing_method="pix",
            payer_email="o@a.com", tax_id="12345678909", actor=OWNER_USER,
            success_url="https://x/", cancel_url="https://x/",
        )
    assert exc.value.status_code == 409


def test_non_credit_payments_are_not_ours():
    ctx, _ = credits_ctx()
    assert purchases.handle_asaas_payment(ctx, "PAYMENT_RECEIVED", {"id": "p", "subscription": "s"}) is None
    assert purchases.handle_stripe_checkout(ctx, {"id": "cs", "metadata": {"subscription_id": "x"}}) is None


# ── reports ─────────────────────────────────────────────────────────────


def test_org_usage_breaks_down_product_then_feature_and_hides_cost():
    ctx, fakes = credits_ctx()
    fakes.db.set_table_data("credit_wallets", [wallet_row(balance_credits=100000)])
    fakes.db.set_table_data("ai_usage", [
        usage_row(1, product="erp-imobiliario", feature="chat"),
        usage_row(2, product="erp-imobiliario", feature="resumo"),
        usage_row(3, product="social-wiring", feature="legenda"),
        usage_row(4, org_id=OTHER_ORG_ID),
    ])
    debit.run_debit(ctx)
    pricing = load_pricing(fakes.db)
    data = reports.org_usage(fakes.db, ORG_ID, start=NOW.replace(day=1), end=NOW, pricing=pricing)
    assert data["totals"]["calls"] == 3
    erp = next(p for p in data["per_product"] if p["product"] == "erp-imobiliario")
    assert {f["feature"] for f in erp["per_feature"]} == {"chat", "resumo"}
    assert erp["brl"] == round(erp["credits"] * 0.01, 2)
    assert "provider_cost_brl" not in str(data)


def _entry(i, kind, credits, brl, *, created, org=ORG_ID, product="erp-imobiliario", source="usage", cost=None,
           fx=None, version=3):
    return {"id": i, "created_at": created, "org_id": org, "product": product, "kind": kind, "source": source,
            "credits": str(credits), "brl_amount": str(brl), "usd_amount": None,
            "provider_cost_brl": None if cost is None else str(cost), "fx_rate": None if fx is None else str(fx),
            "pricing_version": version}


PRICING_V3 = {**PRICING_V1, "id": "p3", "version": 3, "margin": "0.5", "fx_buffer_brl": "0.25", "iof_rate": "0.035",
              "simples_rate": "0.06", "gateway_fee_rate": "0.0299", "effective_from": "2026-09-01T00:00:00+00:00"}
MARGIN_WINDOW = (NOW.replace(year=2026, month=9, day=1), NOW.replace(year=2030))


def _priced_usage_entry(i, *, created, cost_usd="1", fx="5.5", **kw):
    priced = price_usage(cost_usd, fx, Pricing.from_row(PRICING_V3))
    return _entry(i, "usage_debit", -priced.credits, priced.price_brl, created=created,
                  cost=priced.provider_cost_brl, fx=fx, **kw), priced


def test_margin_report_is_the_true_net_margin_on_paid_revenue():
    """margin 0.5, IOF 3.5%, DAS 6%, gateway 2.99%, FX buffer R$0.25: net ~30%, gross ~44%."""
    _, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [dict(PRICING_V1), dict(PRICING_V3)])
    usage, priced = _priced_usage_entry(2, created="2026-09-20T10:00:00+00:00")
    fakes.db.set_table_data("credit_entries", [
        _entry(1, "purchase", 100000, 1000, created="2026-09-19T10:00:00+00:00", source="asaas"),
        usage,
    ])
    rep = reports.margin_report(fakes.db, start=MARGIN_WINDOW[0], end=MARGIN_WINDOW[1])
    (org,) = rep["per_org"]
    price = float(priced.price_brl)
    assert org["revenue_paid_brl"] == round(price, 2) == 9.81
    assert org["provider_cost_brl"] == 5.5
    assert org["iof_fx_brl"] == round(5.75 * 1.035 - 5.5, 2)  # 0.45
    assert org["das_brl"] == round(price * 0.06, 2) and org["gateway_brl"] == round(price * 0.0299, 2)
    assert org["selling_costs_brl"] == round(price * 0.0899 + 0.45125, 2)
    assert org["gross_margin_pct"] == pytest.approx(0.4393, abs=1e-3)
    assert org["net_margin_pct"] == pytest.approx(0.3034, abs=1e-3)
    assert org["courtesy_cost_brl"] == 0
    (prod,) = org["per_product"]
    assert prod["net_margin_pct"] == org["net_margin_pct"]


def test_granted_usage_is_courtesy_cost_never_revenue():
    _, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [dict(PRICING_V1), dict(PRICING_V3)])
    usage, _ = _priced_usage_entry(2, created="2026-09-20T10:00:00+00:00")
    fakes.db.set_table_data("credit_entries", [
        _entry(1, "grant", 7000, 70, created="2026-09-19T10:00:00+00:00", source="admin"), usage,
    ])
    (org,) = reports.margin_report(fakes.db, start=MARGIN_WINDOW[0], end=MARGIN_WINDOW[1])["per_org"]
    assert org["revenue_paid_brl"] == 0 and org["net_margin_pct"] is None
    assert org["courtesy_cost_brl"] == round(5.5 + 0.45125, 2)
    assert org["granted_usage_retail_brl"] == 9.81
    assert org["granted_credits"] == org["debited_credits"] > 0


def test_fifo_splits_a_debit_across_the_oldest_lots_and_unfunded_usage_is_granted():
    _, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [dict(PRICING_V1), dict(PRICING_V3)])
    usage, priced = _priced_usage_entry(3, created="2026-09-21T10:00:00+00:00")
    need = float(priced.credits)
    fakes.db.set_table_data("credit_entries", [
        _entry(1, "grant", need / 4, 1, created="2026-08-01T10:00:00+00:00", source="admin"),  # before the window
        _entry(2, "purchase", need / 4, 1, created="2026-09-01T10:00:00+00:00", source="asaas"),
        usage,  # needs `need`: 1/4 granted, 1/4 paid, 1/2 beyond any lot (postpaid) -> granted
    ])
    (org,) = reports.margin_report(fakes.db, start=MARGIN_WINDOW[0], end=MARGIN_WINDOW[1])["per_org"]
    assert org["paid_credits"] == pytest.approx(need / 4, abs=1e-5)
    assert org["revenue_paid_brl"] == pytest.approx(float(priced.price_brl) / 4, abs=0.01)
    assert org["granted_credits"] == pytest.approx(need * 3 / 4, abs=1e-5)


def test_each_entry_uses_the_pricing_version_it_was_priced_at():
    _, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [dict(PRICING_V1), dict(PRICING_V3)])
    v1 = price_usage("1", "5", Pricing.from_row(PRICING_V1))
    old = _entry(2, "usage_debit", -v1.credits, v1.price_brl, created="2026-09-20T10:00:00+00:00",
                 cost=v1.provider_cost_brl, fx="5", version=1)
    fakes.db.set_table_data("credit_entries", [
        _entry(1, "purchase", 100000, 1000, created="2026-09-19T10:00:00+00:00", source="asaas"), old,
    ])
    (org,) = reports.margin_report(fakes.db, start=MARGIN_WINDOW[0], end=MARGIN_WINDOW[1])["per_org"]
    assert org["das_brl"] == round(float(v1.price_brl) * 0.06, 2)  # v1: simples 6%
    assert org["gateway_brl"] == round(float(v1.price_brl) * 0.0399, 2)  # v1: gateway 3.99%, not v3's 2.99%
    assert org["iof_fx_brl"] == round(5.10 * 1.035 - 5, 2)  # v1 buffer R$0.10


def test_byok_is_counted_not_priced():
    _, fakes = credits_ctx()
    fakes.db.set_table_data("credit_pricing", [dict(PRICING_V3)])
    fakes.db.set_table_data("credit_entries", [
        _entry(1, "usage_debit", 0, 0, created="2026-09-20T10:00:00+00:00", source="byok")])
    (org,) = reports.margin_report(fakes.db, start=MARGIN_WINDOW[0], end=MARGIN_WINDOW[1])["per_org"]
    assert org["byok_calls"] == 1 and org["revenue_paid_brl"] == 0
