"""Which property does an ad belong to? -- the weekly brief's grouping key (F1-C2).

The seed engine takes its grouping key from the caller (``key_of``); One's ad-name convention (``ad_keys.ONE_KEY``) is only the
FALLBACK here. The key comes first from what the product already knows -- the campanha roster an operator registered
(``campanha_veiculacoes`` of ``canal='meta_ads'`` -> the imóvel it names, or the campanha's ``campanha_imoveis``) -- because an ad
whose name lost its code is still the same property (the roster says so) and an ad named with the wrong code is corrected there.

Resolution, MOST SPECIFIC first: ad -> ad set -> campaign. At a level:

- a veiculação carrying its own ``imovel_ref_id`` -> that imóvel;
- else the campanha's imóveis. Exactly one -> it; several -> the ad-name code when it is one of them, else AMBIGUOUS (falls
  through to the name, flagged ``roster_ambiguous``).

No roster hit -> the ad-name code with ``source='ad_name'`` (the brief flags it as a fallback); neither -> no key (unattributed).
Reads only; every table is org-scoped.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable
from uuid import UUID

from noctusai_lib.integrations.persistence import iter_paged_rows

from app.modules.meta_ads.services.ad_keys import property_code

CANAL = "meta_ads"
ROSTER, AD_NAME = "roster", "ad_name"
_IN_BATCH = 100
_PAGE = 1000


@dataclass(frozen=True)
class AdKey:
    """``code`` None = unattributed; ``source`` = ``roster`` | ``ad_name`` | None; ``ambiguous`` = the roster named several
    imóveis for this ad and the name did not pick one."""

    code: str | None
    source: str | None
    ambiguous: bool = False


def _batched(values: list[str]) -> Iterable[list[str]]:
    for i in range(0, len(values), _IN_BATCH):
        yield values[i:i + _IN_BATCH]


def _paged(build: Callable[[], Any], label: str, order: tuple[str, ...] = ("id",)) -> list[dict[str, Any]]:
    """Every row of the query. One order column = the seed ``iter_paged_rows`` (dedupes on it, so it must be unique); several
    (a composite key, e.g. ``campanha_imoveis`` has no ``id``) = plain ``range`` pages, stable under the composite order."""
    def page(a: int, b: int) -> Any:
        q = build()
        for col in order:
            q = q.order(col)
        return q.range(a, b).execute().data

    if len(order) == 1:
        return list(iter_paged_rows(page, label=label, id_key=order[0]))
    out: list[dict[str, Any]] = []
    start = 0
    while True:
        rows = list(page(start, start + _PAGE - 1) or [])
        out.extend(rows)
        if len(rows) < _PAGE:
            return out
        start += _PAGE


def _roster(sw: Any, org_id: UUID) -> dict[tuple[str, str], set[str]]:
    """``{(nivel, meta object id): {imóvel codes}}`` of every live campanha registered on the Meta Ads channel."""
    org = str(org_id)
    veic = [
        v for v in _paged(lambda: sw.table("campanha_veiculacoes").select("id,campanha_id,imovel_ref_id,nivel,ref_codigo")
                          .eq("org_id", org).eq("canal", CANAL), "campanha_veiculacoes")
        if v.get("ref_codigo") and v.get("nivel")
    ]
    if not veic:
        return {}
    camp_ids = sorted({str(v["campanha_id"]) for v in veic})
    live: set[str] = set()
    for b in _batched(camp_ids):
        live.update(str(c["id"]) for c in _paged(
            lambda b=b: sw.table("campanhas").select("id").eq("org_id", org).in_("id", b).is_("deleted_at", "null"), "campanhas"))
    ligacoes: dict[str, set[str]] = {}
    for b in _batched(sorted(live)):
        for r in _paged(lambda b=b: sw.table("campanha_imoveis").select("campanha_id,imovel_ref_id")
                        .eq("org_id", org).in_("campanha_id", b),
                        "campanha_imoveis", order=("campanha_id", "imovel_ref_id")):
            ligacoes.setdefault(str(r["campanha_id"]), set()).add(str(r["imovel_ref_id"]))
    ref_ids = {r for refs in ligacoes.values() for r in refs} | {str(v["imovel_ref_id"]) for v in veic if v.get("imovel_ref_id")}
    code_of: dict[str, str] = {}
    for b in _batched(sorted(ref_ids)):
        for r in _paged(lambda b=b: sw.table("imovel_registry").select("id,codigo_canonical").eq("org_id", org).in_("id", b),
                        "imovel_registry"):
            if r.get("codigo_canonical"):
                code_of[str(r["id"])] = str(r["codigo_canonical"]).strip().upper()
    out: dict[tuple[str, str], set[str]] = {}
    for v in veic:
        if str(v["campanha_id"]) not in live:
            continue
        own = v.get("imovel_ref_id")
        refs = {str(own)} if own else ligacoes.get(str(v["campanha_id"]), set())
        codes = {code_of[r] for r in refs if r in code_of}
        if codes:
            out.setdefault((str(v["nivel"]), str(v["ref_codigo"])), set()).update(codes)
    return out


def resolve_ad_keys(sw: Any, org_id: UUID, objects: list[dict[str, Any]]) -> dict[str, AdKey]:
    """``{ad object_id: AdKey}`` for every ad of ``objects`` (``ads_objects`` rows)."""
    by_id = {o["object_id"]: o for o in objects}
    roster = _roster(sw, org_id)
    out: dict[str, AdKey] = {}
    for ad in (o for o in objects if o.get("level") == "ad"):
        name_code = property_code(ad.get("name"))
        adset = by_id.get(ad.get("parent_id") or "")
        campaign = by_id.get((adset or {}).get("parent_id") or "")
        chain = (("ad", ad["object_id"]), ("adset", (adset or {}).get("object_id")), ("campaign", (campaign or {}).get("object_id")))
        ambiguous = False
        key: AdKey | None = None
        for nivel, ref in chain:
            codes = roster.get((nivel, str(ref))) if ref else None
            if not codes:
                continue
            if len(codes) == 1:
                key = AdKey(next(iter(codes)), ROSTER)
            elif name_code and name_code in codes:
                key = AdKey(name_code, ROSTER)
            else:
                ambiguous = True
                continue
            break
        out[ad["object_id"]] = key or AdKey(name_code, AD_NAME if name_code else None, ambiguous)
    return out


__all__ = ["AD_NAME", "AdKey", "ROSTER", "resolve_ad_keys"]
