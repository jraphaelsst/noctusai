"""``noctus.sw.meta_ads_account_report`` — the account-level Meta Ads weekly brief, read-only, for agents.

ONE engine (``noctusai_lib.integrations.meta.ads_kpis.build_account_report``, schema ``noctus.meta-ads-account/v1``);
the tool only FETCHES, every KPI and flag comes from the engine.

  source="app" (default)  ``GET {NOCTUS_SW_URL}/api/meta/ads/account/report?since&until&org_id`` — the social-wiring
                          endpoint over the STORED daily insights (no Graph quota, seconds). ``save_run=True`` POSTs
                          ``/api/meta/ads/account/runs`` instead: the same report, kept as an immutable run (an event
                          row) and returned with ``run``. ``org_id`` defaults to env ``META_ADS_ORG_ID``.
  source="live"           the seed Real ``MetaAdapter`` on the System-User token, straight from Graph, account-wide:
                          campaigns · lifetime ad rows · daily ad rows over the window · the change log (4 reads, not
                          ~11 per property: the budget is Meta's ad-account score). The first Graph error STOPS the
                          batch and comes back as ``error`` + ``incomplete: true`` + the reads that finished — never a
                          partial report posing as a whole one.

Result (both sources)::

    {"report": <build_account_report dict>, "captured_at": <iso>, "coverage": {...}, "source": "app" | "live",
     "incomplete": false, "run": {...}  # only with save_run}

``since`` (``YYYY-MM-DD``, required) / ``until`` (empty = today UTC, resolved once) are the window.
Config: live = ``META_SYSTEM_USER_TOKEN`` + ``META_AD_ACCOUNT_ID`` (``ad_account_id`` overrides); app =
``NOCTUS_SW_URL`` + ``NOCTUS_SW_SERVICE_KEY`` (fallback ``NOCTUS_SW_TOKEN``). No secret is logged, returned or put in an error.
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone
from typing import Any

import httpx

from tools.noctus.dev._http import bounded_client
from tools.noctus.sw._ad_keys import ONE_KEY_LABEL, one_key
from tools.noctus.sw._config import sw_config
from tools.noctus.sw.meta_ads_report import (
    ACCOUNT_ENV,
    SOURCES,
    TOKEN_ENV,
    _error,
    _graph_error,
    _jsonable,
    _parse_date,
    _validate_org,
    default_org_id,
)


def _validate(since: str | None, until: str | None, source: str, org_id: str | None, save_run: bool):
    if source not in SOURCES:
        return _error("source_invalido", f"source deve ser um de {SOURCES}.")
    if not since:
        return _error("since_obrigatorio", "since (YYYY-MM-DD) é obrigatório: o relatório da conta tem sempre janela.")
    d_since, d_until = _parse_date(since), _parse_date(until)
    for d in (d_since, d_until):
        if isinstance(d, dict):
            return d
    if d_until and d_until < d_since:
        return _error("janela_invalida", "until antes de since.")
    if save_run and source != "app":
        return _error("save_run_so_no_app", "save_run só vale para source=app (a run é gravada pelo social-wiring).")
    err = _validate_org(source, org_id)
    if err:
        return err
    return d_since, d_until


# ─── live ───────────────────────────────────────────────────────────────────


def _live(d_since: date, d_until: date, ad_account_id: str | None, adapter: Any, now: datetime) -> dict[str, Any]:
    from noctusai_lib.integrations.meta import MetaGraphError, get_meta_adapter
    from noctusai_lib.integrations.meta import ads_kpis as K

    token = os.environ.get(TOKEN_ENV, "").strip()
    acct = (ad_account_id or os.environ.get(ACCOUNT_ENV, "")).strip()
    if adapter is None and not token:
        return _error("nao_configurado", f"{TOKEN_ENV} precisa estar no .env da raiz (token do System User, ads_read).")
    if not acct:
        return _error("nao_configurado", f"{ACCOUNT_ENV} (conta de anúncios) precisa estar no .env da raiz, ou passe ad_account_id.")
    acct = acct if acct.startswith("act_") else f"act_{acct}"
    meta = adapter if adapter is not None else get_meta_adapter(system_user_token=token)
    done: list[str] = []
    try:
        campaigns = meta.list_ad_campaigns(acct)
        done.append("campaigns")
        life = meta.ad_account_insights(acct, level="ad")
        done.append("lifetime_ads")
        daily = meta.ad_account_insights(acct, level="ad", time_increment=1, time_range=(d_since, d_until))
        done.append("daily_ads")
        to_epoch = lambda d: int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())  # noqa: E731
        activities = meta.list_activities(acct, to_epoch(d_since), to_epoch(d_until) + 86400)
        done.append("activities")
    except MetaGraphError as exc:
        out = _graph_error(exc, token)
        out.update(incomplete=True, reads_completed=done)
        return out
    except httpx.HTTPError as exc:
        out = _error("erro_de_rede", type(exc).__name__)  # never the request (the token rides in it)
        out.update(incomplete=True, reads_completed=done)
        return out
    report = K.build_account_report(
        life, daily, key_of=one_key(), key_label=ONE_KEY_LABEL,
        window_since=d_since.isoformat(), window_until=d_until.isoformat(),
        history_since=d_since.isoformat(),  # the live pull covers the whole window: a day without a row is a real zero
        campaign_objectives={c.id: c.objective for c in campaigns if c.objective},
        campaigns=[{"id": c.id, "name": c.name, "objective": c.objective, "effective_status": c.effective_status}
                   for c in campaigns],
        activities=_jsonable(activities),
    )
    return {"report": report, "captured_at": now.isoformat(), "coverage": report["coverage"], "source": "live",
            "incomplete": False}


# ─── app ────────────────────────────────────────────────────────────────────


def _app(since: str, until: str, org_id: str | None, save_run: bool,
         transport: httpx.BaseTransport | None) -> dict[str, Any]:
    from noctusai_lib.integrations.meta.ads_kpis import ACCOUNT_SCHEMA

    cfg = sw_config("admin da org", servico=True)
    if isinstance(cfg, dict):
        return cfg
    base, bearer = cfg
    params = {"org_id": org_id} if org_id else None
    try:
        with bounded_client(base_url=base, headers={"Authorization": f"Bearer {bearer}"}, transport=transport,
                            deadline_s=60.0, why="reads the account's Meta Ads weekly brief",
                            call_site="sw.meta_ads_account_report") as c:
            if save_run:
                resp = c.post("/api/meta/ads/account/runs", params=params, json={"since": since, "until": until})
            else:
                resp = c.get("/api/meta/ads/account/report", params={"since": since, "until": until, **(params or {})})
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
                      str(err.get("message") or detalhe or "Falha na chamada ao social-wiring.")[:300],
                      http_status=resp.status_code)
    run = None
    if save_run and isinstance(dados, dict) and isinstance(dados.get("report"), dict) and "scope_kind" in dados:
        run = {k: dados.get(k) for k in ("id", "scope_kind", "scope_key", "window_since", "window_until",
                                         "coverage_status", "created_at", "replayed") if k in dados}
        dados = dados["report"]  # the run stores the endpoint payload verbatim
    if isinstance(dados, dict) and "data" in dados and "report" not in dados:
        dados = dados["data"]
    if (not isinstance(dados, dict) or "report" not in dados or not isinstance(dados["report"], dict)
            or dados["report"].get("schema") != ACCOUNT_SCHEMA):
        return _error("resposta_inesperada", f"O endpoint não devolveu o formato {ACCOUNT_SCHEMA} (report/captured_at/coverage).")
    out = {**dados, "source": "app", "incomplete": False}
    if run is not None:
        out["run"] = run
    return out


# ─── entry point ────────────────────────────────────────────────────────────


def meta_ads_account_report(
    since: str | None = None, until: str | None = None, source: str = "app", org_id: str | None = None,
    save_run: bool = False, ad_account_id: str | None = None,
    *, _adapter: Any = None, _transport: httpx.BaseTransport | None = None, _now: datetime | None = None,
) -> dict[str, Any]:
    checked = _validate(since, until, source, org_id, save_run)
    if isinstance(checked, dict):
        return checked
    d_since, d_until = checked
    agora = _now or datetime.now(timezone.utc)
    d_until = d_until or agora.date()  # ONE window rule: an open `until` is today (UTC), resolved here
    if d_until < d_since:
        return _error("janela_invalida", "since depois de hoje (until aberto).")
    if source == "app":
        if ad_account_id:
            return _error("ad_account_id_so_no_live", "ad_account_id só vale para source=live (o app usa a conta da org).")
        org_id, org_err = default_org_id(org_id)
        if org_err:
            return org_err
        return _app(d_since.isoformat(), d_until.isoformat(), org_id, save_run, _transport)
    return _live(d_since, d_until, ad_account_id, _adapter, agora)


def register(server) -> None:
    @server.tool(
        name="noctus.sw.meta_ads_account_report",
        description=(
            "Read-only account-level Meta Ads weekly brief (schema noctus.meta-ads-account/v1): totals per objective "
            "(CPL only of the Leads objective, never blended), one row per property (spend, leads, CPL vs lifetime, link CTR, "
            "click->lead, CPM, hook 3s, coverage), uncoded-ad spend, daily series, campaign status changes (no actor) and "
            "deterministic flags that cite their numbers. since=YYYY-MM-DD required; until empty = today UTC. "
            "source=app (default): the social-wiring endpoint over stored data (NOCTUS_SW_URL + NOCTUS_SW_SERVICE_KEY; "
            "org_id defaults to env META_ADS_ORG_ID); save_run=True also keeps it as an immutable run (returned as `run`). "
            "source=live: account-wide Graph reads on the System-User token (4 reads); the first Graph error stops the batch "
            "and returns error + incomplete=true. KPIs are never computed by the tool."
        ),
    )
    def _meta_ads_account_report(since: str, until: str | None = None, source: str = "app", org_id: str | None = None,
                                 save_run: bool = False, ad_account_id: str | None = None) -> dict:
        return meta_ads_account_report(since=since, until=until, source=source, org_id=org_id, save_run=save_run,
                                       ad_account_id=ad_account_id)


__all__ = ["meta_ads_account_report", "register"]
