"""Credit reports — the org's usage (credits + R$ + tokens, org → product → feature)
and the platform margin report (true net margin on cash-funded usage, per org/product).

The org view NEVER exposes provider cost or margin: its R$ is the retail value
(credits × credit_unit_brl). The admin view does.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Optional

from noctusai_lib.integrations.llm.ledger_read import read_ai_usage_rows
from noctusai_lib.integrations.persistence import iter_paged_rows

from app.services.credits.pricing import Pricing

_USAGE_COLUMNS = (
    "id,created_at,org_id,product,feature,status,input_tokens,output_tokens,"
    "cache_read_tokens,cache_write_tokens,charged_credits"
)
_ENTRY_COLUMNS = (
    "id,created_at,org_id,product,kind,source,credits,brl_amount,usd_amount,provider_cost_brl,"
    "fx_rate,pricing_version"
)


def _tokens(row: dict[str, Any]) -> int:
    return sum(int(row.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"))


def _bucket() -> dict[str, Any]:
    return {"calls": 0, "input_tokens": 0, "output_tokens": 0, "tokens": 0, "credits": 0.0,
            "pending_calls": 0}


def _add(b: dict[str, Any], row: dict[str, Any]) -> None:
    b["calls"] += 1
    b["input_tokens"] += int(row.get("input_tokens") or 0)
    b["output_tokens"] += int(row.get("output_tokens") or 0)
    b["tokens"] += _tokens(row)
    charged = row.get("charged_credits")
    if charged is None:
        b["pending_calls"] += 1
    else:
        b["credits"] += float(charged)


def _finish(b: dict[str, Any], unit: float) -> dict[str, Any]:
    b["credits"] = round(b["credits"], 6)
    b["brl"] = round(b["credits"] * unit, 2)
    return b


def org_usage(
    db: Any, org_id: str, *, start: datetime, end: datetime, pricing: Pricing, product: Optional[str] = None,
) -> dict[str, Any]:
    """Org → product → feature: calls, tokens, credits, R$ (retail) + a daily series per product."""
    rows = read_ai_usage_rows(db, start=start, end=end, org_id=org_id, product=product, columns=_USAGE_COLUMNS)
    unit = float(pricing.credit_unit_brl)
    totals = _bucket()
    products: dict[str, dict[str, Any]] = {}
    daily: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for row in rows:
        prod_key = row.get("product") or "unattributed"
        _add(totals, row)
        prod = products.setdefault(prod_key, {**_bucket(), "_features": {}})
        _add(prod, row)
        feat = prod["_features"].setdefault(row.get("feature") or "(sem feature)", _bucket())
        _add(feat, row)
        day = str(row.get("created_at") or "")[:10]
        if day:
            daily[day][prod_key] += float(row.get("charged_credits") or 0)
    per_product = []
    for key, prod in products.items():
        features = [{"feature": fk, **_finish(fv, unit)} for fk, fv in prod.pop("_features").items()]
        features.sort(key=lambda f: (f["credits"], f["calls"]), reverse=True)
        per_product.append({"product": key, **_finish(prod, unit), "per_feature": features})
    per_product.sort(key=lambda p: (p["credits"], p["calls"]), reverse=True)
    series = [{"day": d, **{k: round(v, 6) for k, v in vals.items()}} for d, vals in sorted(daily.items())]
    return {
        "window": {"from": start.isoformat(), "to": end.isoformat()},
        "credit_unit_brl": unit,
        "totals": _finish(totals, unit),
        "per_product": per_product,
        "daily": series,
        "products": [p["product"] for p in per_product],
    }


def recent_entries(db: Any, org_id: str, limit: int = 50) -> list[dict[str, Any]]:
    return (
        db.table("credit_entries")
        .select("id,created_at,product,feature,kind,source,credits,balance_after,brl_amount,reason")
        .eq("org_id", org_id).neq("kind", "usage_debit")
        .order("created_at", desc=True).limit(limit).execute().data or []
    )


def _ts(value: Any) -> datetime:
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _funding_entries(db: Any, *, end: datetime, org_id: Optional[str]) -> list[dict[str, Any]]:
    """Every entry up to `end` (NOT only the window): the FIFO needs the lots bought/granted before it."""
    def fetch_page(lo: int, hi: int) -> Any:
        q = db.table("credit_entries").select(_ENTRY_COLUMNS).lte("created_at", end.isoformat())
        if org_id:
            q = q.eq("org_id", org_id)
        return q.order("id").range(lo, hi).execute().data

    return list(iter_paged_rows(fetch_page, label="credit_entries funding"))


def _pricing_versions(db: Any) -> tuple[dict[int, Pricing], Optional[Pricing]]:
    rows = db.table("credit_pricing").select("*").order("version", desc=True).limit(200).execute().data or []
    versions = {int(r["version"]): Pricing.from_row(r) for r in rows}
    return versions, (next(iter(versions.values())) if versions else None)


def _margin_bucket() -> dict[str, Any]:
    return {"revenue_paid_brl": 0.0, "provider_cost_brl": 0.0, "das_brl": 0.0, "gateway_brl": 0.0,
            "iof_fx_brl": 0.0, "courtesy_cost_brl": 0.0, "granted_usage_retail_brl": 0.0,
            "debited_credits": 0.0, "paid_credits": 0.0, "granted_credits": 0.0, "byok_calls": 0}


def margin_report(db: Any, *, start: datetime, end: datetime, org_id: Optional[str] = None) -> dict[str, Any]:
    """Per org -> per product: the TRUE margin on usage paid with cash, and the cost of usage given away.

    FIFO allocation (documented rule): inside each org the credit entries are replayed in
    order (created_at, id). A `purchase` opens a PAID lot, a `grant` (or a positive
    `adjustment`) opens a GRANTED lot; a `usage_debit` consumes the oldest lots first, so
    each debit is split into a paid share and a granted share (`f` = paid / debited). Usage
    beyond every lot (postpaid / overdraft: credit extended, no cash in) counts as granted.
    A `refund` removes paid lots; a negative `adjustment` removes the oldest lots. The replay
    starts at the org's first entry (not at the window) so a lot bought before the window is
    consumed correctly; only debits inside the window are reported.

    Per debit, with the pricing version the entry was priced at (`credit_entries.pricing_version`):
      revenue_paid   = brl_amount x f                       (cash-funded revenue)
      provider_cost  = provider_cost_brl x f                (cost_usd x PTAX)
      iof_fx         = (cost_usd x (fx + buffer) x (1 + iof + import_tax) - provider_cost) x f
      das / gateway  = revenue_paid x simples_rate / gateway_fee_rate
      gross margin   = revenue_paid - provider_cost                       (the old, optimistic number)
      selling costs  = das + gateway + iof_fx
      net margin     = gross margin - selling costs, as a share of revenue_paid
    The granted share is NOT revenue: its full cost (provider cost + IOF/FX) is reported as
    `courtesy_cost_brl` ("custo de cortesia/teste"); its retail value is informational only.
    BYOK debits carry no price and count only as `byok_calls`.
    """
    versions, latest = _pricing_versions(db)
    orgs: dict[str, dict[str, Any]] = {}
    lots: dict[str, list[list[Any]]] = {}  # org -> [[kind, remaining_credits], ...] oldest first
    fallback_entries = 0

    def org_bucket(key: str) -> dict[str, Any]:
        return orgs.setdefault(key, {**_margin_bucket(), "org_id": key, "purchased_brl": 0.0,
                                     "granted_brl": 0.0, "refunded_brl": 0.0, "_products": {}})

    def consume(org_lots: list[list[Any]], need: float, *, only: Optional[str] = None) -> tuple[float, float]:
        paid = granted = 0.0
        for lot in org_lots:
            if need <= 1e-12:
                break
            if lot[1] <= 0 or (only and lot[0] != only):
                continue
            take = min(lot[1], need)
            lot[1] -= take
            need -= take
            if lot[0] == "paid":
                paid += take
            else:
                granted += take
        return paid, granted + need  # need left over = usage with no lot behind it

    entries = sorted(_funding_entries(db, end=end, org_id=org_id), key=lambda e: (_ts(e["created_at"]), int(e["id"])))
    for e in entries:
        key = str(e["org_id"])
        org_lots = lots.setdefault(key, [])
        kind = e.get("kind")
        credits = float(e.get("credits") or 0)
        brl = float(e.get("brl_amount") or 0)
        in_window = _ts(e["created_at"]) >= start
        if kind == "purchase":
            org_lots.append(["paid", credits])
            if in_window:
                org_bucket(key)["purchased_brl"] += brl
        elif kind == "grant" or (kind == "adjustment" and credits > 0):
            org_lots.append(["granted", credits])
            if in_window and kind == "grant":
                org_bucket(key)["granted_brl"] += brl
        elif kind == "adjustment":
            consume(org_lots, -credits)
        elif kind == "refund":
            consume(org_lots, -credits, only="paid")
            if in_window:
                org_bucket(key)["refunded_brl"] += -brl
        elif kind == "usage_debit":
            if e.get("source") == "byok":
                if in_window:
                    ob = org_bucket(key)
                    pb = ob["_products"].setdefault(e.get("product") or "unattributed", _margin_bucket())
                    ob["byok_calls"] += 1
                    pb["byok_calls"] += 1
                continue
            debited = -credits
            paid_c, granted_c = consume(org_lots, debited)
            if not in_window:
                continue
            f = paid_c / debited if debited > 0 else 0.0
            version = e.get("pricing_version")
            pricing = versions.get(int(version)) if version is not None else None
            if pricing is None:
                pricing, fallback_entries = latest, fallback_entries + 1
            cost = float(e.get("provider_cost_brl") or 0)
            fx = float(e.get("fx_rate") or 0)
            real_cost = cost
            if pricing is not None and fx > 0:
                real_cost = (cost / fx) * (fx + float(pricing.fx_buffer_brl)) * (
                    1 + float(pricing.iof_rate) + float(pricing.import_tax_rate))
            iof_fx = real_cost - cost
            rev_paid = brl * f
            simples = float(pricing.simples_rate) if pricing else 0.0
            gateway = float(pricing.gateway_fee_rate) if pricing else 0.0
            ob = org_bucket(key)
            pb = ob["_products"].setdefault(e.get("product") or "unattributed", _margin_bucket())
            for b in (ob, pb):
                b["revenue_paid_brl"] += rev_paid
                b["provider_cost_brl"] += cost * f
                b["iof_fx_brl"] += iof_fx * f
                b["das_brl"] += rev_paid * simples
                b["gateway_brl"] += rev_paid * gateway
                b["courtesy_cost_brl"] += real_cost * (1 - f)
                b["granted_usage_retail_brl"] += brl * (1 - f)
                b["debited_credits"] += debited
                b["paid_credits"] += paid_c
                b["granted_credits"] += granted_c

    money = ("revenue_paid_brl", "provider_cost_brl", "das_brl", "gateway_brl", "iof_fx_brl",
             "courtesy_cost_brl", "granted_usage_retail_brl")

    def finish(b: dict[str, Any]) -> dict[str, Any]:
        rev, cost = b["revenue_paid_brl"], b["provider_cost_brl"]
        selling = b["das_brl"] + b["gateway_brl"] + b["iof_fx_brl"]
        b["selling_costs_brl"] = selling
        b["gross_margin_brl"] = rev - cost
        b["gross_margin_pct"] = round((rev - cost) / rev, 4) if rev > 0 else None
        b["net_margin_brl"] = rev - cost - selling
        b["net_margin_pct"] = round((rev - cost - selling) / rev, 4) if rev > 0 else None
        for k in (*money, "selling_costs_brl", "gross_margin_brl", "net_margin_brl",
                  "purchased_brl", "granted_brl", "refunded_brl"):
            if k in b:
                b[k] = round(b[k], 2)
        for k in ("debited_credits", "paid_credits", "granted_credits"):
            b[k] = round(b[k], 6)
        return b

    per_org = []
    totals = {k: 0.0 for k in (*money, "purchased_brl", "granted_brl")}
    for ob in orgs.values():
        products = [{"product": k, **finish(v)} for k, v in ob.pop("_products").items()]
        products.sort(key=lambda p: p["revenue_paid_brl"] + p["courtesy_cost_brl"], reverse=True)
        for k in totals:
            totals[k] += ob[k]
        per_org.append({**finish(ob), "per_product": products})
    per_org.sort(key=lambda o: o["revenue_paid_brl"] + o["courtesy_cost_brl"], reverse=True)
    return {
        "window": {"from": start.isoformat(), "to": end.isoformat()},
        "allocation": "fifo",
        "pricing_fallback_entries": fallback_entries,
        "totals": finish({**_margin_bucket(), **totals}),
        "per_org": per_org,
    }


__all__ = ["margin_report", "org_usage", "recent_entries"]
