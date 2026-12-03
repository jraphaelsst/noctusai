"""Meta Graph HTTP plumbing — httpx-only, no SDK dependency.

Lifted verbatim-in-spirit from the live-validated workspace
`_meta_api.py`. Carries:

- `graph_get` / `graph_paged` — typed GET helpers (paged follows
  every `paging.next`; past `MAX_PAGES_SAFETY` it raises
  `MetaPagingTruncated`, never a silently truncated list).
- `MetaGraphError` — typed exception with `is_auth_error` /
  `is_rate_limited` classifiers (consumers branch on these, never on
  raw codes).
- `_raise_for_graph_error` — Graph returns errors in a consistent
  envelope **even on `200 OK`**, so every response body is inspected.
- OAuth token-chain helpers: `exchange_code_for_token` (code →
  short-lived) + `exchange_for_long_lived` (short → ~60d).
- Scope auto-discovery: `META_KITCHEN_SINK_SCOPES`,
  `app_access_token`, `discover_app_permissions`,
  `resolve_oauth_scopes`.

Underscore-prefixed module: it's the adapter's private transport
layer, not part of the package's public surface.
"""

from __future__ import annotations

import contextlib
import contextvars
import functools
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterator, TypeVar
from urllib.parse import urlencode

import httpx

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.meta.types import TokenBundle

_T = TypeVar("_T")

# ─── Ads API pacing (the ad-account SCORE limit) ─────────────────────────────
#
# Meta's Marketing API "Ad Account Level API-Level Limits" are score-based and
# PER AD ACCOUNT: a read is 1 point, a write 3; the score decays over 300 s;
# at the development (now "limited") tier the maximum score is 60 and reaching
# it blocks the account for 300 s (full tier: 9000, blocked 60 s). The error is
# code 17 / subcode 2446079, "User request limit reached".
#
# Ads calls therefore pace on their own bucket, `ADS_BUCKET`, sized to the
# dev-tier score (rate_limit._DEFAULTS["meta_ads"]); every other Graph call
# (Pages, Instagram, Lead Gen) keeps the faster shared "meta" bucket. The
# adapter's Ads API methods enter `ads_api_pacing()` (via `ads_api_call`).
# 2026-12-03: a 5-property live report batch hit the block after the first
# property: on the "meta" bucket (3 req/s) 60 reads take ~20 s.
ADS_BUCKET = "meta_ads"
_PACING_BUCKET: contextvars.ContextVar[str] = contextvars.ContextVar("meta_pacing_bucket", default="meta")

# Code 17 / subcode 2446079 = the ad-account score block (see above).
_ACCOUNT_SCORE_BLOCK = (17, 2446079)
# The documented block length per access tier, in seconds. Unknown tier ⇒ the
# longer dev-tier block: retrying early is scored and extends the block.
_ACCOUNT_SCORE_BLOCK_SECONDS = {"development_access": 300.0, "limited_access": 300.0}
_ACCOUNT_SCORE_BLOCK_DEFAULT = 300.0
_ACCOUNT_SCORE_BLOCK_FULL = 60.0


def current_pacing_bucket() -> str:
    """The rate-limit bucket the next Graph call in this context paces on."""
    return _PACING_BUCKET.get()


@contextlib.contextmanager
def ads_api_pacing() -> Iterator[None]:
    """Pace every Graph call inside the block on `ADS_BUCKET` (the ad-account
    score), restoring the previous bucket on exit."""
    token = _PACING_BUCKET.set(ADS_BUCKET)
    try:
        yield
    finally:
        _PACING_BUCKET.reset(token)


def ads_api_call(fn: Callable[..., _T]) -> Callable[..., _T]:
    """Decorator for an adapter method that reads/writes the Ads API: its Graph
    calls pace on `ADS_BUCKET`."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> _T:
        with ads_api_pacing():
            return fn(*args, **kwargs)

    wrapper.__meta_ads_api__ = True  # type: ignore[attr-defined] — read by the census test
    return wrapper



def parse_buc_regain_seconds(header_value: Any) -> float | None:
    """Seconds until Meta lifts a Business Use Case throttle, from the
    `X-Business-Use-Case-Usage` header (JSON `{<id>: [{type, call_count,
    total_time, total_cputime, estimated_time_to_regain_access}]}`;
    `estimated_time_to_regain_access` is in MINUTES per Meta "Rate limits").
    Returns the longest positive regain time across entries, or None when
    the header is absent / unparseable / carries no active throttle."""
    if not header_value:
        return None
    try:
        data = json.loads(header_value)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    worst = 0.0
    for entries in data.values():
        for entry in entries if isinstance(entries, list) else []:
            if not isinstance(entry, dict):
                continue
            try:
                minutes = float(entry.get("estimated_time_to_regain_access") or 0)
            except (TypeError, ValueError):
                continue
            worst = max(worst, minutes * 60.0)
    return worst or None


def _meta_retry_after(exc: BaseException) -> float | None:
    """`retry_after=` extractor for `@_meta_paced_retry`: the exception's
    Retry-After / BUC regain hint (None ⇒ jittered exponential backoff)."""
    return getattr(exc, "retry_after", None)


def _is_meta_rate_limited(exc: BaseException) -> bool:
    """A Graph rate-limit signal (429 or a rate-limit error code) — the
    ONLY thing `@_meta_paced_retry` retries. A rate-limit error means Meta
    REJECTED the request (didn't process it), so retrying is safe even for
    writes; timeouts (which might have landed) are NOT is_rate_limited and
    so never auto-retried here."""
    return isinstance(exc, MetaGraphError) and exc.is_rate_limited


def _meta_paced_retry(fn: Callable[..., _T]) -> Callable[..., _T]:
    """Wrap a `graph_*` function with backoff-on-throttle: on a Meta
    rate-limit error, wait (exponential backoff + jitter, bounded) and
    retry, up to the pacing bucket's `max_retries` (`current_pacing_bucket()`:
    "meta", or `ADS_BUCKET` inside `ads_api_pacing()`). Pacing itself lives in
    `_graph_request` (acquired on every attempt, including retries)."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> _T:
        return rate_limit.retry_with_backoff(
            lambda: fn(*args, **kwargs),
            bucket=_PACING_BUCKET.get(),
            is_retryable=_is_meta_rate_limited,
            retry_after=_meta_retry_after,
            retry_later_factory=_meta_retry_later,
        )

    return wrapper

logger = logging.getLogger(__name__)

# Pinned Graph version. v25.0 since 2026-11-26: Meta already served our v21/v22
# calls as v25 (an expired version is silently upgraded to the oldest live one),
# so this pin is behaviour-preserving. Next: v27 (roadmap
# meta-ads-analytics-2026-11, phase 2). Expiry calendar: KB § INTEGRATIONS/meta.md.
DEFAULT_GRAPH_VERSION = "v25.0"
GRAPH_BASE = "https://graph.facebook.com"
# Instagram-Login model host — the Instagram API with Instagram Login serves
# from graph.instagram.com (NOT graph.facebook.com) with a per-client IG User
# access token. Used by `InstagramLoginAdapter`; pass as `base=` to the graph_*
# helpers. See roadmap ig-login-messaging-migration-2026-07.
IG_GRAPH_BASE = "https://graph.instagram.com"
# Instagram Business Login — the browser-facing consent dialog + the
# code→token exchange host, DISTINCT from both `GRAPH_BASE` (Facebook
# Login's `/oauth/access_token`) and `IG_GRAPH_BASE` (the per-token Graph
# read/write host used post-auth). Meta's Instagram-Login model splits
# these three hosts; see `build_ig_authorize_url` / `exchange_ig_code_for_token`.
IG_AUTHORIZE_BASE = "https://www.instagram.com"
IG_CODE_EXCHANGE_BASE = "https://api.instagram.com"
# Graph calls from the prod container run 3–18s (observed egress latency to
# graph.facebook.com); 15s was tipping the IG-Direct `/conversations` call
# into httpx.ReadTimeout. 30s covers the observed range with headroom — and a
# genuine hang past 30s now surfaces as a clean MetaGraphError (see
# `_graph_request`), never a raw 500.
DEFAULT_TIMEOUT_SECONDS = 30.0
# `graph_paged` follows EVERY page; this is only the safety valve against a
# runaway cursor (1000 pages = 100k listing rows at limit=100, 500k insights
# rows at limit=500). Hitting it raises `MetaPagingTruncated`, never a silent
# cut. `DEFAULT_MAX_PAGES` (the old silent 5-page cap) is kept as a name only
# for callers that loop themselves (`InstagramLoginAdapter.list_stories`).
MAX_PAGES_SAFETY = 1000
DEFAULT_MAX_PAGES = 5

# Auth-error Graph codes — token expired / revoked / wrong scope.
_AUTH_ERROR_CODES = {102, 190, 467}
# Rate-limit Graph codes — per-app / per-user / per-page throttles.
_RATE_LIMIT_CODES = {4, 17, 32, 613}
# Business Use Case (BUC) rate-limit codes — Pages / Instagram / Ads / Lead
# Gen / Messenger / WhatsApp Business Mgmt / Catalog throttles on system-user
# or Page tokens (our production path). Meta "Rate limits" documents
# 80000-80014 (80000 ads insights, 80001 pages, 80002 instagram, 80003 custom
# audience, 80004 ads management, 80005 lead gen, 80006 messenger, 80008 WABA
# mgmt, 80009 catalog mgmt, 80014 catalog batch). The request was REJECTED, so
# retry is safe; the wait comes from `estimated_time_to_regain_access`.
_BUC_RATE_LIMIT_CODES = frozenset(range(80000, 80015))
_RATE_LIMIT_CODES = _RATE_LIMIT_CODES | _BUC_RATE_LIMIT_CODES
# Permission Graph codes — the token / app lacks the capability for a
# write or ads call. `10` = application does not have permission for
# this action; `200` = permissions error (scope not granted). On a
# write/ads path this almost always means the requested scope is gated
# behind Meta App Review and has not been approved for the app. The
# adapter surfaces this as `MetaGraphError.requires_app_review` so the
# consumer can tell "needs App-Review-approved scope" apart from
# "token expired" (`is_auth_error`) — never a silent or faked success.
_PERMISSION_ERROR_CODES = {10, 200}
# Capability Graph code — `3` = "Application does not have the capability
# to make this API call." DISTINCT from the permission codes above: this
# is not "a scope wasn't granted to the token" but "the APP itself lacks
# the product/capability behind this endpoint" (e.g. reading Instagram
# Direct via `/conversations` when the Messenger product / Instagram
# messaging is not set up on the app). The requested scope can be present
# in the token and this still fires. It is a Meta-side *configuration*
# gate — actionable by the app admin (add the product / finish the setup),
# never a transient error and never a code defect — so consumers surface
# it as its own structured "needs setup" state rather than a raw 502.
_CAPABILITY_ERROR_CODES = {3}
# Business Discovery "no such target" -- code 110 ("Invalid user id") and
# code 100 ("Invalid parameter": the handle is not an Instagram business /
# creator account, or does not exist). Used only by
# `MetaOAuthAdapter.get_business_discovery`, which re-raises as
# `BusinessDiscoveryNotFound`; deliberately NOT a generic MetaGraphError
# property because code 100 elsewhere means a plain bad parameter.
_BUSINESS_DISCOVERY_NOT_FOUND_CODES = {100, 110}

# Kitchen-sink scope catalog. Versioned with the adapter, NOT in env
# (env-var scope lists drift across workspaces — session-notes §A.1
# Blocker 1). `resolve_oauth_scopes` falls back to this when Graph's
# app-permissions endpoint returns empty (pure dev mode, nothing
# submitted for review yet).
META_KITCHEN_SINK_SCOPES = [
    "public_profile",
    "pages_show_list",
    "pages_read_engagement",
    "pages_manage_metadata",
    "pages_read_user_content",
    "read_insights",
    "instagram_basic",
    "instagram_manage_insights",
    "instagram_manage_comments",
    "business_management",
]


class MetaGraphError(Exception):
    """Typed wrapper around a Graph error envelope.

    Consumers branch on `is_auth_error` (re-consent / re-issue token)
    and `is_rate_limited` (back off) — never on the raw `code`.
    `fbtrace_id` is Meta's support hand-off; log it when escalating."""

    def __init__(
        self,
        message: str,
        *,
        code: int | None = None,
        error_subcode: int | None = None,
        error_type: str | None = None,
        fbtrace_id: str | None = None,
        http_status: int | None = None,
        retry_after: float | None = None,
    ) -> None:
        # Exception.__init__ directly: `MetaRetryLater` also inherits
        # `RetryLater`, and a cooperative super() would route `message` there.
        Exception.__init__(self, message)
        # Seconds the vendor asked us to wait (Retry-After header, or BUC
        # `estimated_time_to_regain_access`); None when no hint was sent.
        self.retry_after = retry_after
        self.message = message
        self.code = code
        self.error_subcode = error_subcode
        self.error_type = error_type
        self.fbtrace_id = fbtrace_id
        self.http_status = http_status

    @property
    def is_auth_error(self) -> bool:
        return self.code in _AUTH_ERROR_CODES

    @property
    def is_rate_limited(self) -> bool:
        return self.code in _RATE_LIMIT_CODES

    @property
    def is_permission(self) -> bool:
        """The token / app lacks the capability for this action.

        Distinct from `is_auth_error` (token expired / revoked — fix by
        re-issuing the token) — a permission error means the token is
        valid but the requested scope was never granted to it."""

        return self.code in _PERMISSION_ERROR_CODES

    @property
    def is_capability_missing(self) -> bool:
        """The APP lacks the product/capability behind this endpoint.

        Graph code `3` ("Application does not have the capability to make
        this API call"). Distinct from `is_permission` (a scope not
        granted to the token) and `is_auth_error` (token expired): the
        token can be valid and carry the requested scope and this still
        fires when the app has not had the underlying product wired up
        (e.g. Instagram Direct via `/conversations` with the Messenger /
        Instagram-messaging product not set up). A Meta-side
        *configuration* gate the app admin resolves in the dashboard —
        surfaced as its own structured "needs setup" state, never a raw
        server error."""

        return self.code in _CAPABILITY_ERROR_CODES

    @property
    def requires_app_review(self) -> bool:
        """A write / ads scope this call needs is gated behind Meta App
        Review and has not been approved for the app.

        Surfaced so the consumer can branch deterministically: this is
        a *production-activation* gate (submit the app for App Review,
        get the write/ads scope approved), NOT a code defect and NOT a
        transient error. Equal to `is_permission` — the permission
        codes (`10`, `200`) on a write/ads path always trace to an
        unapproved gated scope. Never raised as a silent or faked
        success — the write path fails loud with this flag set."""

        return self.is_permission

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"MetaGraphError(code={self.code}, subcode={self.error_subcode}, "
            f"type={self.error_type!r}, msg={self.message!r})"
        )


class MetaRetryLater(MetaGraphError, rate_limit.RetryLater):
    """Graph throttle whose wait exceeds the bucket's inline maximum.

    IS a `MetaGraphError` (same code / `is_rate_limited` / `retry_after`, so
    every existing `except MetaGraphError` handler keeps its contract) AND a
    `RetryLater` (the job layer reschedules at `.retry_at`)."""

    def __init__(self, original: MetaGraphError, bucket: str, delay: float) -> None:
        MetaGraphError.__init__(
            self,
            original.message,
            code=original.code,
            error_subcode=original.error_subcode,
            error_type=original.error_type,
            fbtrace_id=original.fbtrace_id,
            http_status=original.http_status,
            retry_after=delay,
        )
        self._set_retry_later(bucket, delay, original)


class MetaPagingTruncated(MetaGraphError):
    """`graph_paged` stopped at its page ceiling while Graph still had a next
    page: the result would be INCOMPLETE. Raised instead of returning a
    silently truncated list. `rows` = what was read (for a caller that wants
    to report it), `pages` = pages read, `path` = the Graph edge."""

    def __init__(self, path: str, *, pages: int, rows: list[dict[str, Any]]) -> None:
        super().__init__(
            f"Graph paging for {path!r} stopped after {pages} pages "
            f"({len(rows)} rows) with more pages available - result incomplete",
            http_status=None,
        )
        self.path = path
        self.pages = pages
        self.rows = list(rows)


def _meta_retry_later(exc: BaseException, bucket: str, delay: float) -> MetaRetryLater:
    return MetaRetryLater(exc, bucket, delay)  # type: ignore[arg-type] — only MetaGraphError is retryable here


class BusinessDiscoveryNotFound(MetaGraphError):
    """The username passed to ``business_discovery`` is unknown, private, or not
    an Instagram professional (business / creator) account."""

    @classmethod
    def from_graph_error(cls, exc: MetaGraphError) -> "BusinessDiscoveryNotFound":
        return cls(
            exc.message,
            code=exc.code,
            error_subcode=exc.error_subcode,
            error_type=exc.error_type,
            fbtrace_id=exc.fbtrace_id,
            http_status=exc.http_status,
        )


def is_business_discovery_not_found(exc: MetaGraphError) -> bool:
    return exc.code in _BUSINESS_DISCOVERY_NOT_FOUND_CODES


def _ad_account_reset_seconds(header_value: Any) -> float | None:
    """`reset_time_duration` (seconds until the ad-account score resets) from
    the `X-Ad-Account-Usage` header (JSON `{acc_id_util_pct,
    reset_time_duration, ads_api_access_tier}`); None when absent/unparseable."""
    if not header_value:
        return None
    try:
        data = json.loads(header_value)
        seconds = float(data.get("reset_time_duration") or 0) if isinstance(data, dict) else 0.0
    except (TypeError, ValueError):
        return None
    return seconds or None


def _ads_access_tier(headers: Any) -> str | None:
    """`ads_api_access_tier` from the BUC or ad-account usage header, if sent."""
    for name in ("x-business-use-case-usage", "x-ad-account-usage", "x-fb-ads-insights-throttle"):
        raw = headers.get(name) if headers is not None else None
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            continue
        entries = [data] if isinstance(data, dict) and "ads_api_access_tier" in data else [
            e for v in (data.values() if isinstance(data, dict) else []) for e in (v if isinstance(v, list) else [])
        ]
        for entry in entries:
            if isinstance(entry, dict) and entry.get("ads_api_access_tier"):
                return str(entry["ads_api_access_tier"])
    return None


def _account_score_block_seconds(headers: Any) -> float:
    """The documented block for the ad-account score at this app's tier."""
    tier = _ads_access_tier(headers)
    if tier is None:
        return _ACCOUNT_SCORE_BLOCK_DEFAULT
    return _ACCOUNT_SCORE_BLOCK_SECONDS.get(tier, _ACCOUNT_SCORE_BLOCK_FULL)


def _retry_hint(headers: Any, *, code: Any = None, subcode: Any = None) -> float | None:
    """Wait hint from response headers: BUC regain time, ad-account score
    reset time and/or Retry-After, whichever is longer (never retry before
    any says it is safe). For the ad-account score block (17/2446079) the
    documented block length is the floor: v25 sends no wait for it, and a
    retry inside the block is scored and extends it (2026-12-03)."""
    hints: list[float] = []
    if headers is not None:
        hints = [
            h for h in (
                parse_buc_regain_seconds(headers.get("x-business-use-case-usage")),
                _ad_account_reset_seconds(headers.get("x-ad-account-usage")),
                rate_limit.parse_retry_after(headers.get("retry-after")),
            ) if h is not None
        ]
    if (code, subcode) == _ACCOUNT_SCORE_BLOCK:
        hints.append(_account_score_block_seconds(headers))
    return max(hints) if hints else None


def _raise_for_graph_error(
    payload: Any, *, http_status: int | None = None, headers: Any = None
) -> None:
    """Raise `MetaGraphError` if `payload` carries a Graph error
    envelope. Graph returns errors even on 200 OK, so this runs on
    EVERY response. Non-dict / HTML bodies (e.g. a 503 gateway page)
    raise a generic `MetaGraphError` with the http status."""

    if not isinstance(payload, dict):
        if http_status is not None and http_status >= 400:
            raise MetaGraphError(
                f"Non-JSON Graph response (HTTP {http_status})",
                http_status=http_status,
            )
        return
    err = payload.get("error")
    if not isinstance(err, dict):
        return
    raise MetaGraphError(
        err.get("message", "Unknown Graph error"),
        code=err.get("code"),
        error_subcode=err.get("error_subcode"),
        error_type=err.get("type"),
        fbtrace_id=err.get("fbtrace_id"),
        http_status=http_status,
        retry_after=_retry_hint(headers, code=err.get("code"), subcode=err.get("error_subcode")),
    )


def _parse_json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except ValueError:
        return resp.text


def _graph_request(method: str, url: str, **kwargs: Any) -> httpx.Response:
    """Single Graph HTTP call with network/timeout failures normalized to
    ``MetaGraphError``.

    Every Graph HTTP call routes through here so a slow or unreachable
    Meta surfaces the SAME way as a Graph error envelope — the caller's
    ``except MetaGraphError`` catches it and maps to a structured 502,
    instead of a raw ``httpx.ReadTimeout`` bubbling up as an unhandled
    500. The IG-Direct ``/conversations`` read was doing exactly that
    when Graph ran slow (the read exceeded the HTTP timeout and crashed
    the endpoint). Timeouts and transport errors are the ONLY thing
    caught here — a Graph *error envelope* (even at HTTP 200) is still
    parsed + raised by the callers via ``_raise_for_graph_error``."""
    # Pace every outbound Graph call against its bucket (the shared "meta" one,
    # or `ADS_BUCKET` inside `ads_api_pacing()`) so a
    # loop (e.g. the ads backfill) can't burst past Meta's user-level limit
    # and get us throttled. Blocks only when we're going too fast; a single
    # call at rest returns immediately. Backoff-on-throttle is layered on the
    # `graph_*` functions via `@_meta_paced_retry`.
    rate_limit.acquire(_PACING_BUCKET.get())
    # Dispatch to the per-method httpx functions (not httpx.request) so the
    # transport stays interceptable via `patch.object(httpx, "get")` etc. —
    # the shape every existing test double relies on.
    _fn = {"GET": httpx.get, "POST": httpx.post, "DELETE": httpx.delete}[method]
    try:
        return _fn(url, **kwargs)
    except httpx.TimeoutException as exc:
        raise MetaGraphError(
            "Graph API request timed out — Meta was slow to respond. "
            "Please retry in a moment.",
            http_status=504,
        ) from exc
    except httpx.RequestError as exc:
        raise MetaGraphError(
            f"Graph API request failed ({type(exc).__name__}) — could not "
            "reach Meta.",
            http_status=502,
        ) from exc


@_meta_paced_retry
def graph_get(
    path: str,
    *,
    access_token: str,
    params: dict[str, Any] | None = None,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    base: str = GRAPH_BASE,
) -> dict[str, Any]:
    """GET `{base}/{version}/{path}` with the token appended.

    `path` is version-relative (e.g. `"me"`, `"me/accounts"`,
    `"{page_id}/posts"`). `base` defaults to the Facebook-Login host
    (`GRAPH_BASE`); pass `IG_GRAPH_BASE` for the Instagram-Login model.
    Raises `MetaGraphError` on a Graph error envelope (even at HTTP 200)
    or a non-JSON body."""

    q: dict[str, Any] = dict(params or {})
    q["access_token"] = access_token
    url = f"{base}/{version}/{path.lstrip('/')}"
    resp = _graph_request("GET", url, params=q, timeout=timeout)
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if not isinstance(body, dict):
        raise MetaGraphError(
            f"Expected JSON object from {path}, got {type(body).__name__}",
            http_status=resp.status_code,
        )
    return body


@_meta_paced_retry
def _graph_get_url(url: str, *, timeout: float) -> dict[str, Any]:
    """GET one absolute `paging.next` URL (it already carries the token and
    every query param). Its own retry layer: a throttle mid-pagination retries
    THIS page, never restarts the walk from page 1."""
    resp = _graph_request("GET", url, timeout=timeout)
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if not isinstance(body, dict):
        raise MetaGraphError(
            f"Expected JSON object from a paging.next URL, got {type(body).__name__}",
            http_status=resp.status_code,
        )
    return body


def graph_paged(
    path: str,
    *,
    access_token: str,
    params: dict[str, Any] | None = None,
    version: str = DEFAULT_GRAPH_VERSION,
    max_pages: int = MAX_PAGES_SAFETY,
    limit: int | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    base: str = GRAPH_BASE,
) -> list[dict[str, Any]]:
    """Follow `paging.next` and accumulate `data` rows until Graph has no next
    page, or `limit` rows are collected (then it stops paging; the list is cut
    to `limit`). `base` selects the host (`GRAPH_BASE` vs `IG_GRAPH_BASE`).

    Truncation is never silent: when `max_pages` pages were read and Graph
    still has a next page (and `limit` is not yet met), it raises
    `MetaPagingTruncated` (a `MetaGraphError`) carrying the rows read so far.
    `max_pages` is a safety valve against a runaway cursor, not a result
    size; default `MAX_PAGES_SAFETY`.

    One retry layer: each HTTP request (the first page via `graph_get`, every
    next page via `_graph_get_url`) is retried on a Meta throttle on its own;
    this function is NOT wrapped again (2026-12-02: it was, so a throttle
    nested two backoff loops and restarted the whole walk)."""

    q: dict[str, Any] = dict(params or {})
    rows: list[dict[str, Any]] = []
    body = graph_get(
        path, access_token=access_token, params=q, version=version,
        timeout=timeout, base=base,
    )
    rows.extend(body.get("data") or [])
    pages = 1
    next_url = (body.get("paging") or {}).get("next")
    while next_url and (limit is None or len(rows) < limit):
        if pages >= max_pages:
            raise MetaPagingTruncated(path, pages=pages, rows=rows)
        nb = _graph_get_url(next_url, timeout=timeout)
        rows.extend(nb.get("data") or [])
        next_url = (nb.get("paging") or {}).get("next")
        pages += 1
    if limit is not None:
        return rows[:limit]
    return rows


@_meta_paced_retry
def graph_post(
    path: str,
    *,
    access_token: str,
    data: dict[str, Any] | None = None,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    base: str = GRAPH_BASE,
) -> dict[str, Any]:
    """POST `{base}/{version}/{path}` with the token in the body.

    The write twin of `graph_get`. `path` is version-relative (e.g.
    `"{page_id}/feed"`, `"{ig_user_id}/media"`,
    `"{ig_user_id}/media_publish"`, `"act_{id}/campaigns"`). The
    token + form fields go in the POST body (Graph accepts
    form-encoded writes). `base` defaults to the Facebook-Login host
    (`GRAPH_BASE`); pass `IG_GRAPH_BASE` for the Instagram-Login model
    (`me/messages` on an IG User token) — same seam `graph_get` already
    carries, so the two models never need a second transport.

    Raises `MetaGraphError` on a Graph error envelope (even at HTTP
    200) or a non-JSON body. A permission / unapproved-scope failure
    surfaces as `MetaGraphError` with `is_permission` /
    `requires_app_review` true — the caller MUST NOT swallow it into a
    faked success (no-silent-errors)."""

    form: dict[str, Any] = dict(data or {})
    form["access_token"] = access_token
    url = f"{base}/{version}/{path.lstrip('/')}"
    resp = _graph_request("POST", url, data=form, timeout=timeout)
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if not isinstance(body, dict):
        raise MetaGraphError(
            f"Expected JSON object from {path}, got {type(body).__name__}",
            http_status=resp.status_code,
        )
    return body


@_meta_paced_retry
def graph_delete(
    path: str,
    *,
    access_token: str,
    params: dict[str, Any] | None = None,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """DELETE `{GRAPH_BASE}/{version}/{path}` with the token appended.

    The delete twin of `graph_get`/`graph_post` — used by the comment-
    moderation surface (`delete_instagram_comment`,
    `delete_facebook_comment`). Graph's delete endpoints take the token
    as a query param (like a GET, not a form body) and return
    `{"success": true}` on success.

    Raises `MetaGraphError` on a Graph error envelope (even at HTTP
    200) or a non-JSON body. A permission / unapproved-scope failure
    surfaces as `MetaGraphError` with `is_permission` /
    `requires_app_review` true — the caller MUST NOT swallow it into a
    faked success (no-silent-errors)."""

    q: dict[str, Any] = dict(params or {})
    q["access_token"] = access_token
    url = f"{GRAPH_BASE}/{version}/{path.lstrip('/')}"
    resp = _graph_request("DELETE", url, params=q, timeout=timeout)
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if not isinstance(body, dict):
        raise MetaGraphError(
            f"Expected JSON object from {path}, got {type(body).__name__}",
            http_status=resp.status_code,
        )
    return body


def poll_media_status(
    creation_id: str,
    *,
    access_token: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout_seconds: float = 90.0,
    poll_interval_seconds: float = 2.0,
    transient_retries: int = 3,
    sleep=time.sleep,
) -> "MediaProcessingStatus":
    """Poll a video / Reel media container until it is publish-ready.

    The IG Reel / FB video publish flow is asynchronous: the container
    create (``media_type=REELS`` / ``/video_reels``) returns a creation
    id whose ``status_code`` is ``IN_PROGRESS`` while Graph transcodes.
    This polls ``GET /{creation-id}?fields=status,status_code`` every
    ``poll_interval_seconds`` until the status is terminal:

    - ``FINISHED`` (or ``PUBLISHED``) → returns the
      ``MediaProcessingStatus`` so the caller proceeds to
      ``media_publish``.
    - ``ERROR`` / ``EXPIRED`` → raises ``MetaGraphError`` (the transcode
      failed or the upload window lapsed) — **never** a silent or faked
      ready signal (no-silent-errors).
    - timeout (``timeout_seconds`` elapsed without a terminal status) →
      raises ``MetaGraphError("video_processing_timeout", ...)`` — the
      poll loop is hard-capped and never blocks indefinitely (the same
      gated-capability-honesty discipline as the App-Review gate).

    Transient HTTP 5xx during a status read are retried up to
    ``transient_retries`` times within the overall timeout budget
    (Graph's status endpoint occasionally 5xx's mid-transcode);
    permission / auth errors are NOT retried — they re-raise immediately
    (an unapproved scope or a dead token will not recover by polling).

    ``sleep`` is injected (defaults to ``time.sleep``) so tests drive the
    loop deterministically with zero wall-clock wait. The Graph boundary
    itself (``graph_get``) is patched in tests, never this function."""

    from noctusai_lib.integrations.meta.types import MediaProcessingStatus

    deadline = time.monotonic() + timeout_seconds
    transient_left = transient_retries
    # poll-budget: poll_interval_seconds=2.0 container-status read until terminal or timeout_seconds=90; 1 calls/tick; worst 45/day per container published (90s / 2s), 43200/day ceiling if one poll never ended; idle=fixed
    while True:
        try:
            body = graph_get(
                creation_id,
                access_token=access_token,
                params={"fields": "status,status_code"},
                version=version,
            )
        except MetaGraphError as exc:
            # Permission / auth failures will not recover by polling —
            # re-raise loud so the App-Review gate / re-consent surfaces.
            if exc.is_permission or exc.is_auth_error:
                raise
            # Transient (5xx / network) — retry within the timeout budget.
            transient_left -= 1
            if transient_left < 0 or time.monotonic() >= deadline:
                raise MetaGraphError(
                    f"Media container {creation_id} status read failed "
                    f"after {transient_retries} transient retries: "
                    f"{exc.message}",
                    code=exc.code,
                    http_status=exc.http_status,
                )
            sleep(poll_interval_seconds)
            continue
        status_code = str(body.get("status_code") or "").upper()
        result = MediaProcessingStatus(
            creation_id=creation_id,
            status_code=status_code,
            status=body.get("status"),
            raw=dict(body),
        )
        if result.is_error:
            raise MetaGraphError(
                f"Media container {creation_id} processing failed "
                f"(status_code={status_code!r}, status={body.get('status')!r})",
                code=body.get("code"),
            )
        if result.is_finished:
            return result
        # Still IN_PROGRESS — wait, then re-poll if there is budget left.
        if time.monotonic() >= deadline:
            raise MetaGraphError(
                f"video_processing_timeout: media container {creation_id} "
                f"not FINISHED within {timeout_seconds:g}s "
                f"(last status_code={status_code!r})",
            )
        sleep(poll_interval_seconds)


def exchange_code_for_token(
    *,
    code: str,
    app_id: str,
    app_secret: str,
    redirect_uri: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    """Step 2 of the token chain: authorization `code` → short-lived
    (~2h) user access token.

    Returns only the token string (back-compat). Use
    `exchange_code_for_token_bundle` to also capture `expires_in` /
    `token_type`."""

    return exchange_code_for_token_bundle(
        code=code,
        app_id=app_id,
        app_secret=app_secret,
        redirect_uri=redirect_uri,
        version=version,
        timeout=timeout,
    ).access_token


def exchange_for_long_lived(
    *,
    short_token: str,
    app_id: str,
    app_secret: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    """Step 3 of the token chain: short-lived → long-lived (~60d) user
    token via `grant_type=fb_exchange_token`. Mandatory — a 2h token
    is unusable for any production workflow.

    Returns only the token string (back-compat). Use
    `exchange_for_long_lived_bundle` to also capture `expires_in` /
    `token_type`."""

    return exchange_for_long_lived_bundle(
        short_token=short_token,
        app_id=app_id,
        app_secret=app_secret,
        version=version,
        timeout=timeout,
    ).access_token


def _token_bundle_from_body(body: dict[str, Any]) -> TokenBundle:
    """Map a Graph `oauth/access_token` response body to a `TokenBundle`.

    `access_token` is required (the error envelope is raised upstream);
    `expires_in` / `token_type` are optional — the short-lived code
    exchange may omit them. `expires_in` is coerced to int when present
    (Graph returns it as a number; a string slips through as-is only if
    Graph ever changes — defensive int())."""

    expires_in = body.get("expires_in")
    if expires_in is not None:
        expires_in = int(expires_in)
    return TokenBundle(
        access_token=body["access_token"],
        expires_in=expires_in,
        token_type=body.get("token_type"),
    )


def exchange_code_for_token_bundle(
    *,
    code: str,
    app_id: str,
    app_secret: str,
    redirect_uri: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> TokenBundle:
    """Step 2 of the token chain, full-metadata variant: authorization
    `code` → short-lived (~2h) user access token, returned as a
    `TokenBundle` carrying `access_token` plus the `expires_in` /
    `token_type` Graph returns (the short-lived exchange may omit
    `expires_in`, so it is None-safe). `exchange_code_for_token`
    delegates to this and returns just `.access_token`."""

    resp = _graph_request(
        "GET",
        f"{GRAPH_BASE}/{version}/oauth/access_token",
        params={
            "client_id": app_id,
            "client_secret": app_secret,
            "redirect_uri": redirect_uri,
            "code": code,
        },
        timeout=timeout,
    )
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    return _token_bundle_from_body(body)


def exchange_for_long_lived_bundle(
    *,
    short_token: str,
    app_id: str,
    app_secret: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> TokenBundle:
    """Step 3 of the token chain, full-metadata variant: short-lived →
    long-lived (~60d) user token via `grant_type=fb_exchange_token`,
    returned as a `TokenBundle`. The long-lived response carries
    `expires_in` (~60d in seconds) + `token_type` — preserved here so
    the caller can compute a refresh deadline.
    `exchange_for_long_lived` delegates to this and returns just
    `.access_token`."""

    resp = _graph_request(
        "GET",
        f"{GRAPH_BASE}/{version}/oauth/access_token",
        params={
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": short_token,
        },
        timeout=timeout,
    )
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    return _token_bundle_from_body(body)


# ─── Instagram Business Login (Instagram-Login model) OAuth chain ────────
#
# Distinct 3-host token chain from the Facebook-Login flow above — see
# `IG_AUTHORIZE_BASE` / `IG_CODE_EXCHANGE_BASE` / `IG_GRAPH_BASE` docstrings.
# Uses the Instagram App ID/Secret (a separate app credential pair from the
# Facebook App ID/Secret the Facebook-Login flow uses).


@dataclass(frozen=True)
class IgShortToken:
    """Step 2 result: authorization `code` → short-lived (~1h) IG User
    token, via `POST https://api.instagram.com/oauth/access_token`.

    `permissions` is the comma-separated granted-scope string Graph
    returns alongside the token (present on the Instagram-Login exchange,
    absent on the Facebook-Login one — hence its own dataclass rather
    than reusing `TokenBundle`)."""

    access_token: str
    user_id: str | None = None
    permissions: str | None = None


@dataclass(frozen=True)
class IgLongToken:
    """Step 3 result: short-lived → long-lived (~60d) IG User token, via
    `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token`."""

    access_token: str
    token_type: str | None = None
    expires_in: int | None = None


def build_ig_authorize_url(
    *,
    app_id: str,
    redirect_uri: str,
    scopes: list[str] | tuple[str, ...],
    state: str,
) -> str:
    """Pure builder for the Instagram Business Login consent dialog URL.

    NOT called server-side — this is the URL the browser is redirected
    to (`https://www.instagram.com/oauth/authorize`). Distinct dialog
    host from the Facebook-Login flow's `https://www.facebook.com/{v}/
    dialog/oauth` — the Instagram-Login model has its own consent UI."""

    params = {
        "client_id": app_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": ",".join(scopes),
        "state": state,
    }
    return f"{IG_AUTHORIZE_BASE}/oauth/authorize?{urlencode(params)}"


def exchange_ig_code_for_token(
    *,
    code: str,
    app_id: str,
    app_secret: str,
    redirect_uri: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> IgShortToken:
    """Step 2: authorization `code` → short-lived (~1h) IG User token.

    `POST https://api.instagram.com/oauth/access_token`
    (`application/x-www-form-urlencoded`) — routed through
    `_graph_request` so a slow/unreachable host surfaces as the same
    `MetaGraphError` every other Graph call does. The documented
    response is a bare `{"access_token", "user_id", "permissions"}`
    object; a defensive `{"data": [{...}]}` wrapper (seen from some
    Graph API surfaces) is also tolerated."""

    resp = _graph_request(
        "POST",
        f"{IG_CODE_EXCHANGE_BASE}/oauth/access_token",
        data={
            "client_id": app_id,
            "client_secret": app_secret,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
            "code": code,
        },
        timeout=timeout,
    )
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if isinstance(body, dict) and isinstance(body.get("data"), list) and body["data"]:
        body = body["data"][0]
    if not isinstance(body, dict) or not body.get("access_token"):
        raise MetaGraphError(
            f"Expected an access_token from the IG code exchange, got "
            f"{body!r}",
            http_status=resp.status_code,
        )
    return IgShortToken(
        access_token=body["access_token"],
        user_id=(
            str(body["user_id"]) if body.get("user_id") is not None else None
        ),
        permissions=body.get("permissions"),
    )


def exchange_ig_for_long_lived(
    *,
    short_token: str,
    app_secret: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> IgLongToken:
    """Step 3: short-lived → long-lived (~60d) IG User token, via
    `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token`.

    Unlike the Facebook-Login long-lived exchange this call takes NO
    `client_id` — only `client_secret` + the short-lived `access_token`
    (per Meta's documented Instagram-Login contract)."""

    resp = _graph_request(
        "GET",
        f"{IG_GRAPH_BASE}/access_token",
        params={
            "grant_type": "ig_exchange_token",
            "client_secret": app_secret,
            "access_token": short_token,
        },
        timeout=timeout,
    )
    body = _parse_json(resp)
    _raise_for_graph_error(body, http_status=resp.status_code, headers=getattr(resp, "headers", None))
    if not isinstance(body, dict) or not body.get("access_token"):
        raise MetaGraphError(
            f"Expected an access_token from the IG long-lived exchange, "
            f"got {body!r}",
            http_status=resp.status_code,
        )
    expires_in = body.get("expires_in")
    if expires_in is not None:
        expires_in = int(expires_in)
    return IgLongToken(
        access_token=body["access_token"],
        token_type=body.get("token_type"),
        expires_in=expires_in,
    )


# ─── Scope auto-discovery ─────────────────────────────────────────────────


def app_access_token(app_id: str, app_secret: str) -> str:
    """The App Access Token is literally `{app_id}|{app_secret}` — no
    network call. Used to query the app-permissions endpoint."""

    return f"{app_id}|{app_secret}"


def discover_app_permissions(
    *,
    app_id: str,
    app_secret: str,
    version: str = DEFAULT_GRAPH_VERSION,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> list[str] | None:
    """Query `GET /{app-id}/permissions` with the App Access Token to
    discover the scopes the app is approved for.

    Returns the discovered scope list, or `None` when Graph returns an
    empty set (common in pure dev mode — nothing submitted for review)
    so the caller falls back to `META_KITCHEN_SINK_SCOPES`. Network /
    Graph failure also yields `None` (logged at WARNING) — discovery
    is best-effort, the kitchen-sink is the safety net."""

    try:
        body = graph_get(
            f"{app_id}/permissions",
            access_token=app_access_token(app_id, app_secret),
            version=version,
            timeout=timeout,
        )
    except (MetaGraphError, httpx.HTTPError) as exc:
        logger.warning("Meta app-permissions discovery failed: %s", exc)
        return None
    rows = body.get("data") or []
    scopes = [
        r["permission"]
        for r in rows
        if isinstance(r, dict)
        and r.get("permission")
        and r.get("status") in (None, "live", "approved")
    ]
    return scopes or None


def resolve_oauth_scopes(
    *,
    configured: str | None,
    app_id: str | None = None,
    app_secret: str | None = None,
    version: str = DEFAULT_GRAPH_VERSION,
) -> list[str]:
    """Resolve the OAuth scope request set.

    - Explicit comma-separated list → used verbatim.
    - Empty or `"auto"` → `discover_app_permissions(...)` when app
      creds are present, else `META_KITCHEN_SINK_SCOPES`.

    Removes the per-workspace env-var maintenance trap (session-notes
    §A.1 Blocker 1). `<PROVIDER>_OAUTH_SCOPES=auto` is the documented
    `.env.example` default."""

    raw = (configured or "").strip()
    if raw and raw.lower() != "auto":
        return [s.strip() for s in raw.split(",") if s.strip()]
    if app_id and app_secret:
        discovered = discover_app_permissions(
            app_id=app_id, app_secret=app_secret, version=version
        )
        if discovered:
            return discovered
    return list(META_KITCHEN_SINK_SCOPES)


__all__ = [
    "DEFAULT_GRAPH_VERSION",
    "DEFAULT_MAX_PAGES",
    "MAX_PAGES_SAFETY",
    "MetaPagingTruncated",
    "GRAPH_BASE",
    "IG_AUTHORIZE_BASE",
    "IG_CODE_EXCHANGE_BASE",
    "IG_GRAPH_BASE",
    "IgLongToken",
    "IgShortToken",
    "META_KITCHEN_SINK_SCOPES",
    "MetaGraphError",
    "app_access_token",
    "build_ig_authorize_url",
    "discover_app_permissions",
    "exchange_code_for_token",
    "exchange_code_for_token_bundle",
    "exchange_for_long_lived",
    "exchange_for_long_lived_bundle",
    "exchange_ig_code_for_token",
    "exchange_ig_for_long_lived",
    "graph_delete",
    "graph_get",
    "graph_paged",
    "graph_post",
    "poll_media_status", "resolve_oauth_scopes",
]
