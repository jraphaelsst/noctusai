"""``noctus.sw.meta_ads_report`` — the per-property Meta Ads report (``ONExxxxx``), read-only, for agents.

Two sources, ONE engine (``noctusai_lib.integrations.meta.ads_kpis``), so both return the same numbers by construction:

  source="live" (default)  the seed Real ``MetaAdapter`` on the System-User token, straight from the Graph API. The tool
                           only FETCHES; every KPI comes from ``ads_kpis.build_property_report`` (never computed here).
  source="app"             ``GET {NOCTUS_SW_URL}/api/meta/ads/properties/{code}/report?since&until[&org_id]`` — the
                           social-wiring endpoint built on the same engine over the stored daily insights.

Result (both sources)::

    {"report": <PropertyReport.to_dict(), schema noctus.meta-ads-kpis/v1.1>,
     "activity": [asdict(AdActivity)], "adsets": [asdict(AdSet)], "captured_at": <iso>, "source": "live" | "app"}

``since`` / ``until`` (``YYYY-MM-DD``) are the window: the window funnel, the daily series and the breakdowns cover it;
``until`` empty = open-ended (today). Without ``since`` there is no window and the breakdowns are lifetime.

Live pulls, all on the property's exact ads (``\\bONE<digits>\\b``, never Graph's over-matching CONTAIN alone), run one
after the other (our app is on the development quota tier; the seed transport paces and backs off on 4/17/32/613/80000):
lifetime (``maximum``) · lifetime DAILY (fatigue needs the first days of delivery; the engine cuts the window itself) ·
one window pull per breakdown in ``BREAKDOWNS`` · the campaigns (objective per campaign) · the property's ad sets and
each one's ads (shared-pool check) · the account activity since the window start (default ``ACTIVITY_DEFAULT_DAYS``).

Config (env, repo-root ``.env``): live = ``META_SYSTEM_USER_TOKEN`` + ``META_AD_ACCOUNT_ID`` (``ad_account_id``
overrides); app = ``NOCTUS_SW_URL`` + ``NOCTUS_SW_SERVICE_KEY`` (fallback ``NOCTUS_SW_TOKEN``) via ``_config.sw_config``;
the org of an app read defaults to ``META_ADS_ORG_ID`` when ``org_id`` is not passed.
No secret is ever logged, returned or put in an error.
"""
from __future__ import annotations

import os
import re
import uuid
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx

from tools.noctus.dev._http import bounded_client
from tools.noctus.sw._ad_keys import one_key
from tools.noctus.sw._config import sw_config

SOURCES = ("live", "app")
#: The breakdowns the report reads (kpis.md §5), one Graph pull each over the window.
BREAKDOWNS = (
    "age,gender",
    "publisher_platform,platform_position",
    "region",
    "device_platform",
    "hourly_stats_aggregated_by_advertiser_time_zone",
)
ACTIVITY_DEFAULT_DAYS = 30
TOKEN_ENV = "META_SYSTEM_USER_TOKEN"
ACCOUNT_ENV = "META_AD_ACCOUNT_ID"
#: The org the app source reads when `org_id` is not passed (the service key carries no org; One Consultoria's).
ORG_ENV = "META_ADS_ORG_ID"
_CODE_RE = re.compile(r"^ONE\d{3,6}$")


def _error(codigo: str, mensagem: str, **extra: Any) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensagem": mensagem, **extra}}


def _jsonable(value: Any) -> Any:
    """``asdict`` output made JSON-safe: datetimes/dates as ISO strings, tuples as lists."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _parse_date(valor: str | None) -> date | None | dict[str, Any]:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return _error("data_invalida", f"{valor!r} não é uma data YYYY-MM-DD.")


def _validate_org(source: str, org_id: str | None) -> dict[str, Any] | None:
    """The `org_id` rules both report tools share: app only, and a UUID."""
    if not org_id:
        return None
    if source != "app":
        return _error("org_id_so_no_app", "org_id só vale para source=app (o live lê a conta de anúncios do token).")
    try:
        if str(uuid.UUID(org_id)) != org_id.lower():
            raise ValueError
    except ValueError:
        return _error("org_id_invalido", "org_id precisa ser um UUID.")
    return None


def _validate(code: str, since: str | None, until: str | None, source: str, org_id: str | None):
    codigo = (code or "").strip().upper()
    if not _CODE_RE.match(codigo):
        return _error("codigo_invalido", "code precisa ser um código de imóvel ONE<dígitos> (ex.: ONE10449).")
    if source not in SOURCES:
        return _error("source_invalido", f"source deve ser um de {SOURCES}.")
    d_since, d_until = _parse_date(since), _parse_date(until)
    for d in (d_since, d_until):
        if isinstance(d, dict):
            return d
    if d_until is not None and d_since is None:
        return _error("janela_invalida", "until sem since: a janela começa em since.")
    if d_since and d_until and d_until < d_since:
        return _error("janela_invalida", "until antes de since.")
    err = _validate_org(source, org_id)
    if err:
        return err
    return codigo, d_since, d_until


def default_org_id(org_id: str | None) -> tuple[str | None, dict[str, Any] | None]:
    """``(org_id, None)``: the one passed, else ``META_ADS_ORG_ID`` when set (a UUID, else an error), else ``None``."""
    if org_id:
        return org_id, None
    env = os.environ.get(ORG_ENV, "").strip()
    if not env:
        return None, None
    try:
        if str(uuid.UUID(env)) != env.lower():
            raise ValueError
    except ValueError:
        return None, _error("org_id_env_invalido", f"{ORG_ENV} precisa ser um UUID.")
    return env, None


# ─── live ───────────────────────────────────────────────────────────────────


def _graph_error(exc: Exception, token: str) -> dict[str, Any]:
    msg = str(getattr(exc, "message", "") or exc)
    if token:
        msg = msg.replace(token, "[token]")
    return _error(
        "meta_graph_error", msg[:300],
        code=getattr(exc, "code", None), error_subcode=getattr(exc, "error_subcode", None),
        http_status=getattr(exc, "http_status", None), rate_limited=bool(getattr(exc, "is_rate_limited", False)),
        auth_error=bool(getattr(exc, "is_auth_error", False)), retry_after=getattr(exc, "retry_after", None),
        fbtrace_id=getattr(exc, "fbtrace_id", None),
    )


def _live(codigo: str, d_since: date | None, d_until: date | None, ad_account_id: str | None,
          adapter: Any, now: datetime) -> dict[str, Any]:
    from noctusai_lib.integrations.meta import MetaGraphError, get_meta_adapter
    from noctusai_lib.integrations.meta import ads_kpis as K

    key_of = one_key()  # One's `ONE<digits>` convention, injected: the seed engine has none
    token = os.environ.get(TOKEN_ENV, "").strip()
    acct = (ad_account_id or os.environ.get(ACCOUNT_ENV, "")).strip()
    if adapter is None and not token:
        return _error("nao_configurado", f"{TOKEN_ENV} precisa estar no .env da raiz (token do System User, ads_read).")
    if not acct:
        return _error("nao_configurado", f"{ACCOUNT_ENV} (conta de anúncios) precisa estar no .env da raiz, ou passe ad_account_id.")
    acct = acct if acct.startswith("act_") else f"act_{acct}"
    meta = adapter if adapter is not None else get_meta_adapter(system_user_token=token)
    today = now.date()
    window = (d_since, d_until or today) if d_since else None
    try:
        life = K.filter_property_rows(meta.ad_account_insights(acct, level="ad", name_contains=codigo[3:]), codigo,
                                    key_of=key_of)
        if not life:
            return _error("sem_anuncios", f"Nenhum anúncio com {codigo} no nome na conta {acct}.")
        ad_ids = sorted({r.ad_id for r in life if r.ad_id})
        daily = meta.ad_account_insights(acct, level="ad", object_ids=ad_ids, time_increment=1)
        bds = {dims: meta.ad_account_insights(acct, level="ad", object_ids=ad_ids, breakdowns=[dims], time_range=window)
               for dims in BREAKDOWNS}
        camp_ids = {r.campaign_id for r in life if r.campaign_id}
        objectives = {c.id: c.objective for c in meta.list_ad_campaigns(acct) if c.id in camp_ids and c.objective}
        set_ids = {r.adset_id for r in life if r.adset_id}
        adsets = sorted((s for c in sorted(camp_ids) for s in meta.list_ad_sets(acct, campaign_id=c) if s.id in set_ids),
                        key=lambda s: s.id)
        siblings = {s.id: meta.list_ads(acct, adset_id=s.id) for s in adsets}
        start = d_since or (today - timedelta(days=ACTIVITY_DEFAULT_DAYS))
        stop = (d_until + timedelta(days=1)) if d_until else today + timedelta(days=1)
        to_epoch = lambda d: int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())  # noqa: E731
        ids = set(ad_ids) | camp_ids | set_ids
        activity = [a for a in meta.list_activities(acct, to_epoch(start), to_epoch(stop))
                    if str(a.object_id) in ids or key_of(K.AdRef(None, str((a.raw or {}).get("object_name") or ""))) == codigo]
    except MetaGraphError as exc:
        return _graph_error(exc, token)
    except httpx.HTTPError as exc:
        return _error("erro_de_rede", type(exc).__name__)  # never the request (the token rides in it)
    report = K.build_property_report(
        life, daily, property_code=codigo, key_of=key_of,
        window_since=d_since.isoformat() if d_since else None, window_until=d_until.isoformat() if d_until else None,
        breakdown_rows=bds, adset_siblings=siblings, campaign_objectives=objectives,
    ).to_dict()
    return {"report": report, "activity": _jsonable(activity), "adsets": _jsonable(adsets),
            "captured_at": now.isoformat(), "source": "live"}


# ─── app ────────────────────────────────────────────────────────────────────


def _app(codigo: str, since: str | None, until: str | None, org_id: str | None,
         transport: httpx.BaseTransport | None) -> dict[str, Any]:
    from noctusai_lib.integrations.meta.ads_kpis import SCHEMA

    cfg = sw_config("admin da org", servico=True)
    if isinstance(cfg, dict):
        return cfg
    base, bearer = cfg
    params = {k: v for k, v in (("since", since), ("until", until), ("org_id", org_id)) if v}
    try:
        with bounded_client(base_url=base, headers={"Authorization": f"Bearer {bearer}"}, transport=transport, deadline_s=60.0,
                            why="reads a property's Meta Ads report", call_site="sw.meta_ads_report") as c:
            resp = c.get(f"/api/meta/ads/properties/{codigo}/report", params=params or None)
    except httpx.HTTPError as exc:
        return _error("erro_de_rede", type(exc).__name__)
    try:
        dados = resp.json()
    except ValueError:
        dados = None
    if resp.status_code >= 400:
        dados = dados if isinstance(dados, dict) else {}
        err = dados.get("error") if isinstance(dados.get("error"), dict) else {}
        detalhe = dados.get("detail") if isinstance(dados.get("detail"), str) else None
        return _error(str(err.get("code") or f"http_{resp.status_code}"),
                      str(err.get("message") or detalhe or "Falha na chamada ao social-wiring.")[:300], http_status=resp.status_code)
    if isinstance(dados, dict) and "data" in dados and "report" not in dados:
        dados = dados["data"]
    chaves = ("report", "activity", "adsets", "captured_at")
    if (not isinstance(dados, dict) or any(k not in dados for k in chaves)
            or not isinstance(dados["report"], dict) or dados["report"].get("schema") != SCHEMA):
        return _error("resposta_inesperada", f"O endpoint não devolveu o formato {SCHEMA} (report/activity/adsets/captured_at).")
    dados.setdefault("source", "app")
    return dados


# ─── entry point ────────────────────────────────────────────────────────────


def meta_ads_report(
    code: str, since: str | None = None, until: str | None = None, source: str = "live", org_id: str | None = None,
    ad_account_id: str | None = None,
    *, _adapter: Any = None, _transport: httpx.BaseTransport | None = None, _now: datetime | None = None,
) -> dict[str, Any]:
    checked = _validate(code, since, until, source, org_id)
    if isinstance(checked, dict):
        return checked
    codigo, d_since, d_until = checked
    agora = _now or datetime.now(timezone.utc)
    # ONE window rule for both sources (parity): an open `until` is today (UTC), resolved HERE, so live and app
    # build the report over the same explicit dates. The app endpoint defaults `until` to today too and requires
    # `since`; a since-less (lifetime-only) report exists only live.
    if d_since is not None and d_until is None:
        d_until = agora.date()
    if source == "app":
        if ad_account_id:
            return _error("ad_account_id_so_no_live", "ad_account_id só vale para source=live (o app usa a conta da org).")
        if d_since is None:
            return _error("since_obrigatorio_no_app", "source=app precisa de since (o endpoint do app sempre tem janela).")
        org_id, org_err = default_org_id(org_id)
        if org_err:
            return org_err
        return _app(codigo, d_since.isoformat(), d_until.isoformat(), org_id, _transport)
    return _live(codigo, d_since, d_until, ad_account_id, _adapter, agora)


def register(server) -> None:
    @server.tool(
        name="noctus.sw.meta_ads_report",
        description=(
            "Read-only per-property Meta Ads report (code=ONExxxxx; the code lives in the AD name). Returns "
            "{report (schema noctus.meta-ads-kpis/v1.1: per-ad KPIs + video retention, lifetime and window funnels per "
            "objective, daily series, breakdowns, fatigue, shared-pool status), activity, adsets, captured_at, source}. "
            "since/until=YYYY-MM-DD is the window (until empty = today UTC, resolved once for both sources; no since = no "
            "window, lifetime breakdowns, live only). "
            "source=live (default): seed MetaAdapter on META_SYSTEM_USER_TOKEN + META_AD_ACCOUNT_ID (ad_account_id "
            "overrides), sequential quota-aware Graph reads; Graph errors come back as error.codigo=meta_graph_error "
            "(code, rate_limited, retry_after). source=app: GET the social-wiring endpoint (NOCTUS_SW_URL + "
            "NOCTUS_SW_SERVICE_KEY; org_id targets an org, default env META_ADS_ORG_ID). Same engine either way; KPIs are never computed by the tool."
        ),
    )
    def _meta_ads_report(code: str, since: str | None = None, until: str | None = None, source: str = "live",
                         org_id: str | None = None, ad_account_id: str | None = None) -> dict:
        return meta_ads_report(code=code, since=since, until=until, source=source, org_id=org_id,
                               ad_account_id=ad_account_id)


__all__ = ["BREAKDOWNS", "default_org_id", "meta_ads_report", "register"]
