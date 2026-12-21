"""Vista CRM HTTP client — typed, async, audit-aware. Canonical platform implementation.

Both consumers — `mcp/vista/` (in-repo MCP server) and the ERP showcase
router/service (`products/erp-imobiliario/backend/app/{routers,services}/vista_showcase*.py`) —
import this from `noctusai_lib.integrations.vista`.

**Formalized 2026-05-03** from two parallel ports at N=2 → triage time.
See `KB § INTEGRATIONS/vista.md` § 1-3 for the full Vista contract (auth,
query convention, response shape, error model), § 5.1-5.6 for the
adapter behavior this client implements, and § 6 for the per-tenant
calibration gap addressed by `mcp/vista/calibration.py`.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from typing import Any, Awaitable, Callable, Mapping, Optional, Sequence, TypeVar

import httpx
from noctusai_lib.integrations import rate_limit

from .observacoes import OBS_CLIENTE, campo_obs, compor_campos, compor_campos_em, compor_nota, exigir_motivo
from noctusai_lib.domain.real_estate import ImovelVideo, parse_imovel_videos

from .video_destaque import (
    CAMPO_VIDEO_DESTAQUE, RELACAO_VIDEO, VIDEO_SUBCAMPOS, YOUTUBE_WATCH, PlanoVideo, compor_realinhamento, compor_remocao,
    compor_substituicao, youtube_id,
)
from noctusai_lib.primitives.not_configured import IntegrationNotConfigured

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 15.0
DEFAULT_PAGE_SIZE = 50
PAGINATION_KEYS = {"total", "paginas", "pagina", "quantidade"}

RATE_BUCKET = "vista"
#: Per-property calls see UNPUBLISHED records too (2026-12-16, live read-only probe on `oneconsu-rest`, ONE11120 = Pendente /
#: ExibirNoSite Nao): `/imoveis/detalhes` answers `[]` with neither flag, with only one of them, and the full record with BOTH
#: `showInternal=1` + `showSuspended=1` (vista.md § 4.1). The ONE seam: `VistaClient(incluir_nao_publicados=...)`, default ON,
#: applied by `_request_once` to `ENDPOINTS_POR_IMOVEL` only -- `/imoveis/listar` (the catalog sync) is deliberately untouched.
#: 🔴 Whether the WRITES (`PUT /imoveis/detalhes`, `/imoveis/videos`) honour the flags is UNPROVEN (owner attests on ONE11120).
INCLUIR_NAO_PUBLICADOS = True

#: Waits (seconds) between the re-reads of the `Video` relation after a `/imoveis/videos` write, before the write is declared not
#: applied. Vista's relation read is EVENTUALLY consistent after a write (prod 2026-12-17 18:41 UTC, ONE8048: the read right after
#: the POST did not list the new entry; a read a minute later did -- VideoCodigo 2, Destaque Sim). Bounded: 3 re-reads over 9 s.
RELEITURA_ESPERAS: tuple[float, ...] = (2.0, 3.0, 4.0)

_T = TypeVar("_T")
PARAMS_NAO_PUBLICADOS = {"showInternal": 1, "showSuspended": 1}
# NOC-REMEDIATE[vista-listar-nao-publicados]: `/imoveis/listar` stays flag-less (the catalog sync never lists pending listings); probe read-only whether the flags widen it before adding it here — 2026-12-16
ENDPOINTS_POR_IMOVEL = frozenset({"/imoveis/detalhes", "/imoveis/videos"})

#: Writes that carry `cadastro` in the form BODY, as the tenant's own spec says (`/doc/`, 2026-12-21). In the URL a long payload is cut
#: by Vista's firewall (HTML 400 from Azion) and a person's data lands in every access log on the way. The imóvel writes keep the
#: query-string shape they are proven with in production (videos, prices): move one only together with a live proof.
ENDPOINTS_CADASTRO_NO_CORPO = frozenset({"/clientes/detalhes", "/lead"})
#: Families whose error bodies quote a person's phone or name: the body is never logged.
PREFIXOS_COM_PESSOA = ("/clientes", "/lead", "/proprietarios")

KEY_REDACTION_PLACEHOLDER = "<VISTA_API_KEY:redacted>"


def redact_api_key(text: str, api_key: str) -> str:
    """Strip the tenant API key out of any text bound for an exception or log.

    Vista echoes the key **verbatim** in its 401 body — confirmed live
    2026-08-05 against `oneconsu-rest.vistahost.com.br`::

        {"status":401,"message":"Permissão Negada: \\"<key>\\" Método: clientes/listar"}

    and the key also rides in the query string of any URL that httpx
    surfaces inside a transport error. Both paths end up in
    `VistaUpstreamError.body` / `str(exc)`, and from there in the MCP's
    `typed_error.message` — which is read straight into an AI agent's
    context. Redact at the boundary, so no downstream consumer has to
    remember to.

    Applied at every point where upstream text enters our error/log model;
    see `KB § INTEGRATIONS/vista.md § 3` (Credential echo).
    """
    if not api_key or not text:
        return text
    return text.replace(api_key, KEY_REDACTION_PLACEHOLDER)


# ─── Endpoint baseline (vista.md § 4) ─────────────────────────────────────

# Probe-status vocabulary. The permission_gated/absent split is the
# actionable one: only the former is unlocked by a Vista support request.
ENDPOINT_LIVE = "live_probed"            # reachable
ENDPOINT_PERMISSION_GATED = "permission_gated"  # route exists, key lacks grant (401)
ENDPOINT_WRITE_ONLY = "write_only"       # route exists, rejects GET (405)
ENDPOINT_ABSENT = "absent"               # no such route on this tenant (404)

# Canonical for BOTH consumers — `mcp/vista/tools/diagnostics.py` and the ERP
# showcase service (`products/erp-imobiliario/.../vista_showcase_service.py`).
# Lifted to the seed 2026-08-05 at N=2: the identical list had been hand-copied
# into both, and both carried the same two stale labels — a hand-maintained
# list in two places drifts in two places.
#
# `expected_http_status` is what a HEALTHY tenant returns for a BARE GET.
# Several of these are non-200 by design, so a non-200 is not itself a fault;
# only a deviation from this baseline is.
#
# Re-probed live 2026-08-21, after Vista applied the § 9 Tier-1 grant to key
# `…644c` and cleared their cache. `/clientes/listar` and `/clientes/detalhes`
# flipped 401 → open and are now graded as LIVE; a 401 on either from here on
# is a REGRESSION (the grant was rolled back), not the standing state.
#
# Re-probed live 2026-10-26/27 after Vista's "full access" grant on `…644c`:
# `/corretores/listar` flipped 401 → 200 (and changed envelope — see
# `extract_corretores_items`). A 401 there is now a grant ROLLBACK. `/status`
# joined the baseline as the cheapest reachability row (no fields, no data).
VISTA_ENDPOINT_BASELINE: tuple[tuple[str, int, str, str], ...] = (
    ("/imoveis/listar", 200, ENDPOINT_LIVE, "reachable"),
    ("/imoveis/listarConteudo", 400, ENDPOINT_LIVE, "reachable; bare GET needs `pesquisa`"),
    ("/usuarios/listar", 200, ENDPOINT_LIVE, "reachable"),
    ("/agencias/listar", 200, ENDPOINT_LIVE, "reachable"),
    ("/clientes/listar", 200, ENDPOINT_LIVE, "granted 2026-08-21 (vista.md § 4.2); a 401 here is a grant ROLLBACK"),
    ("/clientes/detalhes", 400, ENDPOINT_LIVE, "granted 2026-08-21 (vista.md § 4.2); bare GET now reaches the missing-`cliente` 400 that the 401 used to precede"),
    ("/corretores/listar", 200, ENDPOINT_LIVE, "granted 2026-10-26 (full-access grant on …644c); a 401 here is a grant ROLLBACK. New `{items, meta}` envelope"),
    ("/imoveis/fotos", 405, ENDPOINT_WRITE_ONLY, "write-only route; GET not allowed"),
    ("/status", 200, ENDPOINT_LIVE, "health route `{status, message, ip}` — live 2026-10-26; carries no tenant data"),
)

VISTA_PROBE_PATHS: tuple[str, ...] = tuple(row[0] for row in VISTA_ENDPOINT_BASELINE)

# ─── Write-permission baseline (vista.md § 4.7) ───────────────────────────

# Verdict vocabulary for `VistaClient.probe_write_permission`.
WRITE_PERMITTED = "permitted"            # auth passed; Vista then asked for params
WRITE_DENIED = "denied"                  # 401 "Permissão Negada … Método: <m>"
WRITE_ABSENT = "absent"                  # 404 — no such route
WRITE_UNKNOWN = "unknown"                # timeout / 5xx / unrecognised body

# The three write routes this tenant exposes, with the verdict our key
# (`…644c`) actually gets. First recorded 2026-09-16 (fotos + anexos DENIED,
# `/lead` PERMITTED); re-probed 2026-10-26 after Vista's "full access" grant —
# BOTH previously-denied routes now read PERMITTED (`/imoveis/fotos` answers
# the missing-`cadastro` 401, `/clientes/anexos` the format 400 — both past the
# auth check). A `denied` verdict on any row from here on is a grant ROLLBACK.
#
# Why an empty POST is safe AND conclusive: Vista checks the per-method
# permission BEFORE it validates parameters. Proven on both sides of the gate
# 2026-09-16 — the sandbox key (write-permitted) answers an empty POST to
# `/imoveis/fotos` with the missing-`cadastro` 401, while a denied key answers
# the same request with `Permissão Negada`. With no `cadastro` there is nothing
# to create, so the probe can never write.
VISTA_WRITE_PERMISSION_BASELINE: tuple[tuple[str, str, str], ...] = (
    ("/imoveis/fotos", WRITE_PERMITTED, "photo upload — denied 2026-09-16, PERMITTED on …644c since the 2026-10-26 grant"),
    ("/lead", WRITE_PERMITTED, "lead submission — permitted on …644c (first probed 2026-09-16, re-confirmed 2026-10-26)"),
    ("/clientes/anexos", WRITE_PERMITTED, "client attachments — denied 2026-09-16, PERMITTED on …644c since the 2026-10-26 grant (no tool wraps it)"),
)

#: Vista's permission-denial marker. JSON-escaped on the wire
#: (`Permiss\u00e3o`), so match the ASCII prefix only.
_PERMISSION_DENIED_MARKER = "Permiss"


# ─── Error hierarchy (vista.md §3 typed-error model) ───────────────────────


class VistaError(Exception):
    """Base class for any Vista adapter failure."""


class VistaConfigError(VistaError, IntegrationNotConfigured):
    """Vista base URL or API key is missing/empty."""


class VistaUpstreamError(VistaError):
    """Generic upstream non-2xx wrapper."""

    def __init__(self, status: int, body: str, endpoint: str):
        super().__init__(f"Vista {endpoint} returned {status}: {body[:200]}")
        self.status = status
        self.body = body
        self.endpoint = endpoint


class VistaPermissionDenied(VistaUpstreamError):
    """The API key lacks a grant.

    Two shapes: **401** `"Permissão Negada"` (method-level — the whole route)
    and **403** (field-level — e.g. the `proprietarios` owner group on
    `/imoveis/detalhes`, vista.md § 4.7). `status` tells them apart.
    """


class VistaMissingParameter(VistaUpstreamError):
    """A 401 that is NOT a permission denial — Vista's missing-parameter reply.

    Vista answers a request that lacks a required parameter with **401**, e.g.
    `"Você deve informar os dados em json no parâmetro \"cadastro\""`, and
    reserves `"Permissão Negada: … Método: <m>"` for real denials. Reading
    the status alone produced a retracted KB claim once already (vista.md
    § 4.7, "read the MESSAGE, not the status"), so the two are separate types.

    Deliberately NOT a `VistaPermissionDenied` subclass: a caller that
    catches the denial must not swallow a request-shape bug as "ask Vista".
    """


class VistaNotFound(VistaUpstreamError):
    """Endpoint not exposed on this tenant (HTTP 404)."""


class VistaFieldNotAvailable(VistaUpstreamError):
    """Vista refused one or more fields — `400 "Campo X não está disponível"`.

    Vista reports **every** rejected field in a single 400 (`message` is an
    array, one entry per field), so `fields` carries the whole set and the
    calibration loop can drop them in one pass. `field` remains the first
    rejected name for back-compat with callers that predate `fields`.
    """

    def __init__(self, fields: list[str], body: str, endpoint: str):
        super().__init__(400, body, endpoint)
        self.fields = list(fields)
        self.field = fields[0] if fields else "<unknown>"


class VistaRecordUnpublished(VistaUpstreamError):
    """`/imoveis/detalhes` answered 200 but the body describes no property.

    **Root-caused live 2026-09-16** against `oneconsu-rest` (codes `ONE8065`,
    `ONE9615`, `ONE10194`, `AP0632`, `ONE7135`, `ONE8323`, `ONE9547`) and
    corroborated against the Vista CRM UI: this tenant's API key's grant on
    `/imoveis/listar` is scoped to `ExibirNoSite="Sim"` records ONLY — a
    request explicitly filtered on `{"ExibirNoSite": "Nao"}` returns ZERO
    rows tenant-wide, and a bare unfiltered page never contains a
    `ExibirNoSite` other than `"Sim"`. `ONE8065`'s CRM record has "Exibir no
    site" unchecked.

    `/imoveis/detalhes?imovel=<Codigo>` does NOT 404 for such a code — the
    underlying record still resolves — but every scalar/property field is
    suppressed (permission-stripped, not merely blank), leaving only the
    persistent `Corretor` relation when it is in the requested `fields`
    (`{"Corretor": {"<id>": {...}}}`) or an empty list `[]` when it is not.
    A genuinely nonexistent `Codigo` returns `[]` regardless of whether
    `Corretor` is requested — that is the discriminator that rules out
    "never existed" here.

    Distinct from `VistaNotFound` (HTTP 404 — the ENDPOINT is absent on this
    tenant): this is an HTTP 200 whose body carries no visible record,
    because the record is unpublished and this key cannot see unpublished
    property data. See `KB § INTEGRATIONS/vista.md § 4.1`.
    """

    def __init__(self, codigo: str, endpoint: str, payload_keys: list[str], payload: Optional[dict] = None):
        keys_desc = ", ".join(payload_keys) if payload_keys else "none"
        body = (
            f"no `Codigo` in body for imovel={codigo!r} (keys present: {keys_desc}) "
            "— property is unpublished (ExibirNoSite=Nao) and not visible to "
            "this API key (vista.md § 4.1)"
        )
        super().__init__(200, body, endpoint)
        self.codigo = codigo
        #: Keys the 200 body carried. EMPTY = a code that does not exist (`[]`); non-empty (e.g. `Corretor`) = a record
        #: that exists but is unpublished -- the discriminator `refresh_imovel` uses.
        self.payload_keys = list(payload_keys)
        #: The stub body itself (usually just the persistent `Corretor` relation): lets a caller still read the corretores of an
        #: unpublished record without pretending the property was visible.
        self.payload: dict = dict(payload or {})


class VistaWriteNotApplied(VistaUpstreamError):
    """Vista answered a write with success (`{"status":200,"message":"Ok"}`) but the change is NOT there when read back.

    Proven live 2026-12-16 on `/imoveis/videos` (vista.md § Video relation): a `PUT` naming a video entry that does not exist
    (`codigo_video=999999` or `abc`) answers `200 Ok`, and a `POST` whose `fields` carry no `Video`/`Videos` key (a fotos-like
    `{"video1": ...}` or a list) answers `200 Ok` with nothing created. "No error" is therefore never evidence on this route: the
    write is confirmed by reading the relation back, and this is raised when the read does not show it. `status` is the HTTP status
    of the write (200); `body` is a pt-BR reason naming the listing and the entry/video.
    """


class VistaRateLimited(VistaUpstreamError):
    """HTTP 429 -- Vista asked us to slow down. `retry_after` is its `Retry-After` in seconds (None when absent)."""

    def __init__(self, body: str, endpoint: str, retry_after: Optional[float] = None):
        super().__init__(429, body, endpoint)
        self.retry_after = retry_after


class VistaTimeout(VistaError):
    """`httpx.TimeoutException` wrapper."""

    def __init__(self, endpoint: str):
        super().__init__(f"Vista {endpoint} timed out")
        self.endpoint = endpoint


# ─── Result carrier ───────────────────────────────────────────────────────


class VistaCallResult:
    """Lightweight tuple-like carrier for a successful request.

    Carries both the parsed JSON and the raw response so the caller can
    audit-log latency + status without re-running the request. (Same shape
    as the showcase adapter — kept compatible so absorbing into seed-lib
    later is a rename, not a rewrite.)
    """

    __slots__ = ("data", "status", "latency_ms", "endpoint", "params_keys", "detalhe")

    def __init__(
        self,
        data: Any,
        status: int,
        latency_ms: int,
        endpoint: str,
        params_keys: list[str],
        detalhe: Optional[str] = None,
    ):
        self.data = data
        self.status = status
        self.latency_ms = latency_ms
        self.endpoint = endpoint
        self.params_keys = params_keys
        #: A short pt-BR note on HOW a proven write landed (e.g. which `codigo_video` key Vista matched); None = nothing to add.
        self.detalhe = detalhe


# ─── Client ───────────────────────────────────────────────────────────────


class VistaClient:
    """Async HTTP client for the Vista REST API.

    Follows the dep-factory leniency rule (vista.md § 1): __init__ never
    raises on missing config. Any request raises VistaConfigError at call
    time. This lets the MCP server start even when no Vista key is
    configured yet.
    """

    def __init__(
        self,
        base_url: Optional[str],
        api_key: Optional[str],
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        http_client: Optional[httpx.AsyncClient] = None,
        rate_bucket: str = RATE_BUCKET,
        rate_per_sec: Optional[float] = None,
        rate_burst: Optional[float] = None,
        pooled: bool = False,
        incluir_nao_publicados: bool = INCLUIR_NAO_PUBLICADOS,
        releitura_esperas: Sequence[float] = RELEITURA_ESPERAS,
        dormir: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        # Read-after-write confirmation of the `Video` relation: bounded re-reads (`RELEITURA_ESPERAS`); `dormir` is the wait seam
        # (tests inject a recorder that never sleeps).
        self._releitura_esperas = tuple(float(e) for e in releitura_esperas)
        self._dormir = dormir
        # Pacing: every call crosses `rate_limit.acquire_async(rate_bucket)`. The default bucket is the shared "vista" one
        # (5 rps / burst 10, env `NOC_RL_VISTA_RPS|BURST`). A multi-tenant product gives each org its OWN bucket
        # (`vista:<org_id>`) and, optionally, its own `rate_per_sec` -- one org's batch never starves another's.
        self._rate_bucket = rate_bucket
        if rate_per_sec is not None:
            rate_limit.configure_bucket(rate_bucket, rate_per_sec=rate_per_sec, burst=rate_burst, like=RATE_BUCKET)
        self._base_url = (base_url or "").rstrip("/")
        self._api_key = api_key or ""
        self._timeout = timeout_seconds
        self._http_client = http_client  # injected for tests; None → pooled (when `pooled`) else per-call client
        self._pooled = pooled
        self._incluir_nao_publicados = incluir_nao_publicados

    @property
    def configured(self) -> bool:
        return bool(self._base_url) and bool(self._api_key)

    @property
    def base_url(self) -> str:
        return self._base_url

    def _redact(self, text: str) -> str:
        """Scrub this client's API key from `text`. See `redact_api_key`."""
        return redact_api_key(text, self._api_key)

    # ─── Low-level request ──────────────────────────────────────────────

    async def _request(
        self,
        endpoint: str,
        *,
        method: str = "GET",
        pesquisa: Optional[dict] = None,
        extra_params: Optional[dict] = None,
        cadastro: Optional[dict] = None,
        showtotal: bool = False,
    ) -> VistaCallResult:
        """One paced, bounded-retry Vista call (KB § PATTERNS/common/outbound-rate-limiting.md).

        Pacing: a token is taken from the bucket before EVERY attempt. Backoff: HTTP 429 (honouring `Retry-After`) and,
        for READS only, 5xx are retried a bounded number of times (the bucket's `max_retries`), then re-raised; a
        `Retry-After` past the bucket's `max_retry_after` raises `rate_limit.RetryLater` for the job layer. A write
        (`cadastro`) is never retried on a 5xx -- its outcome is unknown (canon §5); a 429 means it was not processed.
        Every message that leaves here is redacted (a Vista 401 body echoes the key).
        """
        if not self.configured:
            raise VistaConfigError(
                "Vista is not configured (VISTA_BASE_URL / VISTA_API_KEY missing)"
            )
        is_write = cadastro is not None

        def _retryable(exc: BaseException) -> bool:
            if isinstance(exc, VistaRateLimited):
                return True
            return isinstance(exc, VistaUpstreamError) and exc.status >= 500 and not is_write

        async def _attempt() -> VistaCallResult:
            await rate_limit.acquire_async(self._rate_bucket)
            return await self._request_once(
                endpoint, method=method, pesquisa=pesquisa, extra_params=extra_params, cadastro=cadastro, showtotal=showtotal
            )

        return await rate_limit.retry_with_backoff_async(
            _attempt,
            bucket=self._rate_bucket,
            is_retryable=_retryable,
            retry_after=lambda e: getattr(e, "retry_after", None),
        )

    async def _request_once(
        self,
        endpoint: str,
        *,
        method: str = "GET",
        pesquisa: Optional[dict] = None,
        extra_params: Optional[dict] = None,
        cadastro: Optional[dict] = None,
        showtotal: bool = False,
    ) -> VistaCallResult:
        if not self.configured:
            raise VistaConfigError(
                "Vista is not configured (VISTA_BASE_URL / VISTA_API_KEY missing)"
            )

        params: dict[str, Any] = {"key": self._api_key}
        if extra_params:
            params.update(extra_params)
        if self._incluir_nao_publicados and endpoint in ENDPOINTS_POR_IMOVEL:
            params.update(PARAMS_NAO_PUBLICADOS)
        if pesquisa is not None:
            params["pesquisa"] = json.dumps(pesquisa, separators=(",", ":"))
        corpo: dict[str, Any] = {}
        if cadastro is not None:
            texto = json.dumps(cadastro, separators=(",", ":"))
            if endpoint in ENDPOINTS_CADASTRO_NO_CORPO:
                corpo = {"data": {"cadastro": texto}}
            else:
                params["cadastro"] = texto
        if showtotal:
            params["showtotal"] = 1

        url = f"{self._base_url}{endpoint}"
        headers = {"Accept": "application/json"}
        # Sorted, key-only — never values (LGPD: vista.md § 5.4).
        params_keys = sorted({*params, *(["cadastro"] if cadastro is not None else [])})

        started = time.perf_counter()
        try:
            shared = self._http_client
            if shared is None and self._pooled:
                from noctusai_lib.integrations import http_pool  # one keep-alive pool per loop, not a TLS handshake per call

                shared = http_pool.shared_async_client()
            if shared is not None:
                resp = await shared.request(
                    method, url, params=params, headers=headers, timeout=self._timeout, **corpo
                )
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    resp = await client.request(
                        method, url, params=params, headers=headers, **corpo
                    )
        except httpx.TimeoutException as e:
            # httpx renders the full request URL — which carries ?key=<secret>.
            logger.warning(
                "Vista %s timed out after %.1fs: %s",
                endpoint, self._timeout, self._redact(str(e)),
            )
            raise VistaTimeout(endpoint) from e
        except httpx.HTTPError as e:
            redacted = self._redact(str(e))
            logger.warning("Vista %s HTTP error: %s", endpoint, redacted)
            raise VistaUpstreamError(0, redacted, endpoint) from e

        latency_ms = int((time.perf_counter() - started) * 1000)
        # Redact ONCE, here — every error/log path below is fed from body_text,
        # so this is the single boundary the credential has to cross.
        body_text = self._redact(resp.text or "")

        # 207 = a write where some items failed (per-photo fetch errors on
        # `/imoveis/fotos`). The request itself succeeded; the per-item
        # verdicts are in the body, so it is returned, not raised.
        # 201 = created (`/proprietarios/inserir`, live 2026-12-21).
        if resp.status_code in (200, 201, 207):
            try:
                data = resp.json()
            except json.JSONDecodeError as e:
                logger.warning("Vista %s returned non-JSON 200: %s", endpoint, e)
                raise VistaUpstreamError(resp.status_code, body_text, endpoint) from e
            return VistaCallResult(
                data=data,
                status=resp.status_code,
                latency_ms=latency_ms,
                endpoint=endpoint,
                params_keys=params_keys,
            )

        if resp.status_code == 401:
            # Read the MESSAGE, not the status (vista.md § 4.7). Only an
            # explicit missing-parameter reply is reclassified; any other 401
            # stays a denial, which is what a 401 meant before this split.
            if _is_missing_parameter(body_text):
                logger.info("Vista %s rejected the request shape (401): %s", endpoint, body_text[:200])
                raise VistaMissingParameter(401, body_text, endpoint)
            logger.info("Vista %s denied (401) — tenant key lacks permission", endpoint)
            raise VistaPermissionDenied(401, body_text, endpoint)

        if resp.status_code == 403:
            logger.info("Vista %s denied (403) — key lacks a field-level grant", endpoint)
            raise VistaPermissionDenied(403, body_text, endpoint)

        if resp.status_code == 404:
            logger.info("Vista %s not found (404) — not exposed on this tenant", endpoint)
            raise VistaNotFound(404, body_text, endpoint)

        if resp.status_code == 429:
            retry_after = rate_limit.parse_retry_after(resp.headers.get("Retry-After"))
            logger.warning("Vista %s throttled (429); retry-after=%s", endpoint, retry_after)
            raise VistaRateLimited(body_text, endpoint, retry_after)

        if resp.status_code == 400:
            matched, fields = _detect_unavailable_fields(body_text)
            if matched:
                logger.info("Vista %s rejected fields %r", endpoint, fields)
                raise VistaFieldNotAvailable(fields, body_text, endpoint)

        com_pessoa = endpoint.startswith(PREFIXOS_COM_PESSOA)
        logger.warning("Vista %s returned %d: %s", endpoint, resp.status_code, "(body not logged: personal data)" if com_pessoa else body_text[:200])
        raise VistaUpstreamError(resp.status_code, body_text, endpoint)

    # ─── Domain-level helpers ───────────────────────────────────────────

    async def listar_imoveis(
        self,
        *,
        fields: list[Any],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        pesquisa: dict[str, Any] = {
            "fields": fields,
            "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
        }
        if filter_:
            pesquisa["filter"] = filter_
        if order:
            pesquisa["order"] = order
        return await self._request("/imoveis/listar", pesquisa=pesquisa, showtotal=True)

    async def detalhes_imovel(self, codigo: str, *, fields: list[Any]) -> VistaCallResult:
        result = await self._request(
            "/imoveis/detalhes",
            pesquisa={"fields": fields},
            extra_params={"imovel": codigo},
        )
        _assert_detalhes_describes_record(result, codigo)
        return result

    async def listar_conteudo_imoveis(self, *, fields: list[str]) -> VistaCallResult:
        return await self._request(
            "/imoveis/listarConteudo",
            pesquisa={"fields": fields},
        )

    async def listar_usuarios(self, *, fields: list[str]) -> VistaCallResult:
        return await self._request("/usuarios/listar", pesquisa={"fields": fields})

    async def listar_agencias(self, *, fields: list[str]) -> VistaCallResult:
        return await self._request("/agencias/listar", pesquisa={"fields": fields})

    async def listar_clientes(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        """✅ GRANTED on `oneconsu-rest` since 2026-08-21 — 42,960 clients.

        Still permission-gated on tenants that have not been granted, where
        it returns 401 → `VistaPermissionDenied`; that path is kept, not
        deleted, because it is the correct answer for an ungranted key
        (vista.md § 4.2).

        ⚠️ **LGPD — a 200 here is third-party personal data.** The eleven
        fields this tenant accepts include `Celular`, and asking for more
        reaches `DataNascimento` / `Sexo` / `EstadoCivil` / `Profissao`.
        Callers should request the MINIMUM projection they render; the ERP
        showcase splits list-vs-detail for exactly this reason
        (`ShowcaseCliente` vs `ShowcaseClienteDetalhes`).

        🔴 No `DataAtualizacao` on this family ⇒ no delta sync. A full
        refresh is 860 requests at the 50-row cap; do not design a polling
        loop over it without asking Vista for the field first.

        **Paginated like `listar_imoveis`, deliberately.** Until 2026-08-19
        this helper took no `page`/`page_size` at all while the MCP tool
        above it *declared* both — so a host asking for page 2 silently got
        page 1. A parameter a caller can set and the wire never sees is a
        silent error (CLAUDE.md §1); the two signatures are now the same
        shape, so the gated surface cannot drift from the working one again.
        """
        pesquisa: dict[str, Any] = {
            "fields": fields,
            "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
        }
        if filter_:
            pesquisa["filter"] = filter_
        if order:
            pesquisa["order"] = order
        return await self._request("/clientes/listar", pesquisa=pesquisa, showtotal=True)

    async def detalhes_cliente(self, codigo: str, *, fields: list[Any]) -> VistaCallResult:
        """Per-client detail — `/clientes/detalhes?cliente=<codigo>`.

        ✅ GRANTED alongside `listar_clientes` on 2026-08-21. The 401 that
        used to precede parameter validation is gone: a bare GET now reaches
        the missing-`cliente` 400, which is why the probe baseline expects
        400 here and a 401 would read as a grant ROLLBACK.

        ⚠️ **LGPD — this is the widest personal-data surface in the tenant.**
        Correcting the record: it does NOT return CPF, address or e-mail —
        all four are rejected fields here. It DOES return `DataNascimento`,
        `Sexo`, `EstadoCivil` and `Profissao`, i.e. a demographic profile
        rather than the identity-document set the pre-grant note assumed
        (vista.md § 4.2). Scope requests to what the caller renders.
        """
        return await self._request(
            "/clientes/detalhes",
            pesquisa={"fields": fields},
            extra_params={"cliente": codigo},
        )

    async def listar_corretores(
        self,
        *,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        fields: Optional[list[str]] = None,
    ) -> VistaCallResult:
        """Broker roster — `GET /corretores/listar?page=&limit=`.

        `fields` (optional, added 2026-11-09): when given, sent as `pesquisa={"fields": [...]}` so a tenant whose key now honours it
        returns the richer record (Nomecompleto, Email, Celular, CRECI, Equipe, ...). The 2026-10-26 finding was that `pesquisa`
        was IGNORED and items carried only `Codigo` + `Nome`; a key/tenant that still ignores it simply answers those two. There is
        NO `/corretores/listarcampos` route on `oneconsu-rest` (404), so an unknown field is learned from Vista's 400, not a catalog.

        ✅ GRANTED on `oneconsu-rest` 2026-10-26 (24 brokers). The route
        answers a DIFFERENT envelope from every other family::

            {"items": [{"Codigo": .., "Nome": ..}],
             "meta": {"currentPage", "totalItems", "itemCount",
                      "itemsPerPage", "totalPages"}}

        and pages on TOP-LEVEL `page` + `limit`. `pesquisa` (incl. its
        `paginacao`) and `fields` are IGNORED — items only ever carry
        `Codigo` + `Nome`, so this helper takes no `fields` (a parameter the
        wire silently discards is a lie to the caller). Parse the payload with
        `extract_corretores_items`, never `extract_items` — the latter reads
        the `meta` object as a row. `limit` is clamped to the fleet-wide 50
        for parity with the other families (Vista itself accepted 100).
        """
        return await self._request(
            "/corretores/listar",
            **({"pesquisa": {"fields": fields}} if fields else {}),
            extra_params={"page": page, "limit": min(page_size, DEFAULT_PAGE_SIZE)},
        )

    # ─── Pipeline / CRM surface (granted 2026-10-26) ────────────────────

    async def listar_negocios(
        self,
        *,
        fields: list[str],
        codigo_pipe: Optional[str] = None,
        codigo_cliente: Optional[str] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        """Deals — `GET /negocios/listar?codigo_pipe=N` XOR `?codigo_cliente=N`.

        Contract (live 2026-10-27):

        - the scope is a TOP-LEVEL param; inside `pesquisa` it is a 400, and a
          request with neither is a 400. Exactly one is required here
          (`validate_negocios_scope`) — Vista silently returns an EMPTY body
          when both are sent.
        - paging is `pesquisa.paginacao`, and ONLY works when `pesquisa` also
          carries `fields` (paginacao alone → 500). Top-level `page` /
          `pagina` / `limit` / `offset` are silently ignored (always page 1 of
          10). `quantidade` > 50 → 400. `fields` is validated (unknown → the
          usual field 400; `TempoDaEtapaAtualDoNegocioDias` is a row key
          Vista REJECTS as a field).
        - the envelope is the classic dict-keyed one plus a `valorTotal`
          string sibling (sum of `ValorNegocio`) next to `total`/`paginas`.
        - `pesquisa.filter` was not proven: `{"Status": "Aberto"}` returned
          an empty body, so this helper deliberately exposes no filter.
        """
        validate_negocios_scope(codigo_pipe, codigo_cliente)
        extra = (
            {"codigo_pipe": codigo_pipe}
            if codigo_pipe
            else {"codigo_cliente": codigo_cliente}
        )
        pesquisa: dict[str, Any] = {
            "fields": fields,
            "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
        }
        if order:
            pesquisa["order"] = order
        return await self._request(
            "/negocios/listar", pesquisa=pesquisa, extra_params=extra, showtotal=True
        )

    async def detalhes_negocio(
        self, codigo: str, *, fields: Optional[list[str]] = None
    ) -> VistaCallResult:
        """One deal — `/negocios/detalhes?codigo_negocio=<codigo>` (top-level).

        `fields` is optional: without `pesquisa` Vista returns its default
        projection (incl. `CodigoPipe`, `EtapaAtual`, `CorretoresNegocio`).
        """
        return await self._request(
            "/negocios/detalhes",
            pesquisa={"fields": fields} if fields else None,
            extra_params={"codigo_negocio": codigo},
        )

    async def listar_pipes(
        self, *, empresa: str = "1", fields: Optional[list[str]] = None
    ) -> VistaCallResult:
        """Sales pipelines — `/pipes/listar` with `pesquisa.filter.Empresa`.

        `Empresa` (the agency `Codigo`; `1` on `oneconsu-rest`) is mandatory
        and must ride INSIDE `pesquisa.filter` — top-level or at the
        `pesquisa` root it is a 400. Two traps, both live 2026-10-27:

        - an integer `Empresa` WITHOUT `fields` → 500; send it as a string
          with `fields` (the default here is `["Codigo", "Nome"]`).
        - `showtotal=1` turns an empty result into a **404** "Nenhum registro
          encontrado" — indistinguishable by status from an absent route — so
          this helper never sends it.

        ⚠️ Unsettled: on this tenant the call answers 200 `[]` although
        `/negocios/listar?codigo_pipe=1|2` holds 10k+ deals. Pipe codes are
        therefore known only from the deals themselves (`CodigoPipe`).
        """
        return await self._request(
            "/pipes/listar",
            pesquisa={
                "filter": {"Empresa": str(empresa)},
                "fields": fields or ["Codigo", "Nome"],
            },
        )

    async def listar_agenda(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        """Activities / visits — `/agenda/listar` (classic envelope, 3.9k rows).

        Field names come from `/agenda/listarcampos` (29). `filter` uses the
        usual Vista shape, e.g. `{"DataHora": [">=", "2026-10-01"]}` (proven
        live), `order` e.g. `{"DataHora": "desc"}`. `quantidade` > 50 → 400.

        ⚠️ LGPD: `NomeCliente`, `Texto` and `Local` can carry third-party
        personal data — request them only when the caller renders them.
        """
        pesquisa: dict[str, Any] = {
            "fields": fields,
            "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
        }
        if filter_:
            pesquisa["filter"] = filter_
        if order:
            pesquisa["order"] = order
        return await self._request("/agenda/listar", pesquisa=pesquisa, showtotal=True)

    async def detalhes_agenda(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        """One activity — `/agenda/detalhes?codigo=<codigo>` (top-level `codigo`).

        `pesquisa.fields` is REQUIRED (without it: 400 "formato dos dados"),
        and `TipoAtividade` — valid on `/agenda/listar` — is a 500 here.
        The body is keyed by the activity code — `{"<codigo>": {...}}` — not
        the flat record `/imoveis/detalhes` returns; unwrap with
        `unwrap_keyed_record`.
        """
        return await self._request(
            "/agenda/detalhes",
            pesquisa={"fields": fields},
            extra_params={"codigo": codigo},
        )

    async def listar_proprietarios(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        """Property owners — `/proprietarios/listar` (classic envelope, 8,555).

        🔴 LGPD — the widest identity-PII family on the tenant: 149 fields
        incl. `CPFCNPJ`, `RG`, `Banco`/`Agencia`/`Conta`, income and spouse
        data (catalog: the `proprietarios` relation of
        `/imoveis/listarcampos`; there is no `/proprietarios/listarcampos`).
        Callers MUST pass the minimum projection — the shared default is
        `DEFAULT_PROPRIETARIO_FIELDS` (`Codigo` + `Nome`). `fields` is
        validated (unknown → field 400).
        """
        pesquisa: dict[str, Any] = {
            "fields": fields,
            "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
        }
        if filter_:
            pesquisa["filter"] = filter_
        if order:
            pesquisa["order"] = order
        return await self._request(
            "/proprietarios/listar", pesquisa=pesquisa, showtotal=True
        )

    async def detalhes_proprietario(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        """One owner — `/proprietarios/detalhes?codigo=<codigo>`.

        The id param is `codigo` (NOT `proprietario`/`cliente` — both 400
        "O parâmetro codigo é obrigatório"), and `pesquisa.fields` is
        required. Same 🔴 LGPD posture as `listar_proprietarios`.
        """
        return await self._request(
            "/proprietarios/detalhes",
            pesquisa={"fields": fields},
            extra_params={"codigo": codigo},
        )

    async def listar_contratos(self) -> VistaCallResult:
        """Sale contracts — `/contratos/listar`. Returns a JSON **list**.

        Live 2026-10-27: 2-3 rows, all `ANO` 2024, keys UPPERCASE
        (`CODIGO`, `IMOVEL`, `VLR_VENDA`, `VLR_COMISSAO`, …) plus relation
        objects `Clientes`, `Proprietarios`, `Corretores`, `Agencias`,
        `Anexos`. `pesquisa` (fields AND paginacao) is ignored and a filter
        on `ANO` is a 500, so this helper takes no arguments and the whole
        set comes back every time.

        🔴 LGPD: the relation objects carry buyer/owner identities. The
        server cannot project them away, so the CALLER must — see
        `project_contrato` + `DEFAULT_CONTRATO_FIELDS`.
        """
        return await self._request("/contratos/listar")

    async def listar_destaques_imoveis(
        self,
        *,
        fields: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        """Featured listings — `/imoveis/destaques`.

        `pesquisa` is required (bare → 400). Body is keyed by the featured
        code: `{"<code>": {"Codigo", "CodigoImovel", ...}}` — `CodigoImovel`
        always comes back but is REJECTED as a requested field (400), so the
        default asks for `Codigo` only; extra listing fields (e.g.
        `TituloSite`) are honoured. `paginacao` is honoured but no
        `total`/`paginas` come back (10 rows on this tenant).
        """
        return await self._request(
            "/imoveis/destaques",
            pesquisa={
                "fields": fields or ["Codigo"],
                "paginacao": {"pagina": page, "quantidade": min(page_size, DEFAULT_PAGE_SIZE)},
            },
        )

    async def listar_finalidades_imoveis(self) -> VistaCallResult:
        """`/imoveis/finalidades` — a bare JSON list, e.g. `["Venda", "Aluguel"]`."""
        return await self._request("/imoveis/finalidades")

    async def historico_imovel(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        """Property HISTORY — the `prontuarios` relation on `/imoveis/detalhes`.

        There is no history ROUTE (`/imoveis/historico` is 404); history is a
        field relation. `fields` are the relation's sub-fields (catalog:
        `prontuarios` in `/imoveis/listarcampos` — `Codigo` is NOT a valid
        sub-field). Vista returns every entry at once (CA2830 → 333), keyed
        by entry id under `prontuarios`. Rides `detalhes_imovel`, so the
        unpublished-record guard applies.
        """
        return await self.detalhes_imovel(codigo, fields=["Codigo", {"prontuarios": list(fields)}])

    async def historico_cliente(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        """Client HISTORY — the `historicos` relation on `/clientes/detalhes`.

        Same shape as `historico_imovel` (`/clientes/historico` is 404).
        Quirk (live 2026-10-27): the `Data` sub-field is listed by
        `/clientes/listarcampos` but silently ABSENT from the answer; `Hora`
        comes back. The body also carries a `Numero_Historico` sibling.
        """
        return await self.detalhes_cliente(codigo, fields=["Codigo", {"historicos": list(fields)}])

    async def listar_conteudo_clientes(self, *, fields: list[str]) -> VistaCallResult:
        """Distinct values per client field — `/clientes/listarConteudo`.

        Mirrors `/imoveis/listarConteudo`: `{field: [values...]}`. Proven for
        `Status`, `Interesse`, `VeiculoCaptacao`; `Codigo` is a 400.
        """
        return await self._request("/clientes/listarConteudo", pesquisa={"fields": fields})

    async def listar_campos(self, family: str) -> VistaCallResult:
        """Field catalog — `/<family>/listarcampos` (live 2026-10-26).

        `{"<family>": [field...], "<Relation>": [sub-field...], ...}`. Only
        the families in `VISTA_LISTARCAMPOS_FAMILIES` have the route
        (negocios/contratos/corretores/proprietarios/pipes are 404 — owner
        fields live under the `proprietarios` relation of `imoveis`). This is
        the source of truth for any `fields` list and for relation sub-fields.
        """
        validate_listarcampos_family(family)
        return await self._request(f"/{family}/listarcampos")

    # ─── Writes (vista.md § 4.7) ────────────────────────────────────────

    async def cadastrar_fotos_imovel(
        self, codigo: str, fotos: Mapping[str, str]
    ) -> VistaCallResult:
        """Attach photos to a listing — `POST /imoveis/fotos`.

        Contract (proven on the sandbox, vista.md § 4.7):

        - Vista **pulls** each image from its URL and re-hosts it; no bytes
          are sent, so every URL must be publicly reachable. base64 is
          rejected.
        - `fotos` is a keyed mapping (`{"foto1": url, …}`) — Vista answers
          per key. A JSON array is rejected, hence no `list` here.
        - `imovel` is a TOP-LEVEL param, not part of `cadastro`.
        - `200` = all attached; `207` = some keys failed (their entry in
          `data["Fotos"]` is an error list) and the failed ones created
          nothing. Inspect the per-key result either way.

        Raises `VistaPermissionDenied` when the key lacks the grant — the
        state of `…644c` until the 2026-10-26 grant made it PERMITTED.
        """
        validate_fotos_payload(codigo, fotos)
        return await self._request(
            "/imoveis/fotos",
            method="POST",
            extra_params={"imovel": codigo},
            cadastro={"fields": dict(fotos)},
        )

    async def atualizar_imovel(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Update fields of an existing listing -- `PUT /imoveis/detalhes?imovel=<codigo>` with `cadastro={"fields": {...}}` -- and
        LEAVE A NOTE: returns the note line written.

        RULE (owner 2026-11-04): never edit Vista data without a reason and without leaving a note behind. `motivo` and `autor` are
        REQUIRED (refused when blank, before any call). In the SAME PUT the updated internal-observations field (`ObsVenda` /
        `ObsLocacao` by `finalidade`) carries our dated line, inserted before the first dated line of the CURRENT field (read via
        detalhes immediately before the PUT, so the team's latest lines are never lost); a failed read => NOTHING is written.
        See `observacoes`. Contract (live probe 2026-11-04, key `...644c`, NON-mutating -- vista.md § 4.8): `/imoveis/detalhes` answers
        `Allow: GET, POST, PUT, DELETE`; an EMPTY PUT on a non-existent code is `401 "Voce deve informar os dados em json no parametro
        cadastro"` (permitted). There is no `/imoveis/alterar` (404). `prontuario` (history) is GET-only.

        Raises `VistaPermissionDenied` when the key lacks the PUT grant, `VistaNotFound` for a missing code.
        """
        validate_imovel_update_payload(codigo, campos)
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", obs, *campos.keys()])
        atual = _registro_com_nota(lido.data, codigo, obs, "/imoveis/detalhes")
        a_enviar, linha = compor_campos(
            campos, atual, finalidade=finalidade, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        await self._put_detalhes("/imoveis/detalhes", {"imovel": codigo}, a_enviar)
        return linha

    async def _put_detalhes(self, endpoint: str, alvo: Mapping[str, Any], campos: Mapping[str, Any]) -> VistaCallResult:
        """`PUT <endpoint>?<alvo>` with `cadastro={"fields": campos}`; a 200 whose body carries `status >= 400` is Vista's soft
        error and raises like a real one (never read as success)."""
        escrita = await self._request(endpoint, method="PUT", extra_params=dict(alvo), cadastro={"fields": dict(campos)})
        corpo = escrita.data
        if isinstance(corpo, dict) and isinstance(corpo.get("status"), int) and corpo["status"] >= 400:  # Vista's soft error on a 200
            raise VistaUpstreamError(corpo["status"], self._redact(str(corpo.get("message")))[:200], endpoint)
        return escrita

    async def anotar_imovel(
        self, codigo: str, descricao: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None,
    ) -> str:
        """Leave ONLY a dated note on a listing (`ObsVenda`/`ObsLocacao`) for a change that is not a field edit -- e.g. photos
        attached through `/imoveis/fotos`. Same read-right-before-the-PUT rule as `atualizar_imovel` (a failed read writes nothing);
        the PUT carries the note field alone. Returns the line."""
        if not codigo or not str(codigo).strip():
            raise ValueError("anotar_imovel needs the imovel codigo")
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", obs])
        atual = _registro_com_nota(lido.data, codigo, obs, "/imoveis/detalhes")
        texto, linha = compor_nota(atual.get(obs), descricao, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url)
        await self._put_detalhes("/imoveis/detalhes", {"imovel": codigo}, {obs: texto})
        return linha

    # ─── The featured YouTube video (2026-12-15) ─────────────────────────
    async def _ler_video_destaque(self, codigo: str, obs: str) -> dict:
        lido = await self.detalhes_imovel(
            codigo, fields=["Codigo", obs, CAMPO_VIDEO_DESTAQUE, {RELACAO_VIDEO: list(VIDEO_SUBCAMPOS)}])
        return unwrap_keyed_record(lido.data, codigo) or {}

    async def substituir_video_destaque(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> PlanoVideo:
        """Set `VideoDestaque` to `video_url` and, in the SAME `PUT /imoveis/detalhes`, leave the dated note naming the OLD video it
        replaces (`escritas.compor_substituicao`: root field + the relation's featured/first entry). The current record (note,
        `VideoDestaque`, `Video` relation) is read right before the PUT; a failed read writes nothing. Returns the plan -- the
        relation work (`incluir`) is the caller's next step (`cadastrar_video_imovel`)."""
        plano = await self.planejar_substituicao(
            codigo, video_url, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        await self.gravar_plano_video(codigo, plano)
        return plano

    async def planejar_substituicao(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> PlanoVideo:
        """READ + plan of `substituir_video_destaque` (no write): the adapter PUTs the root (`gravar_plano_video`) and writes the
        relation INDEPENDENTLY, so a root refusal (duplicidade, ONE10520) never skips the relation (what the site shows)."""
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        atual = await self._ler_video_destaque(codigo, obs)
        return compor_substituicao(atual, video_url, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor)

    async def gravar_plano_video(self, codigo: str, plano: PlanoVideo) -> VistaCallResult:
        """The root `PUT /imoveis/detalhes` of a featured-video plan (`VideoDestaque` + the note). Raises the typed Vista error."""
        return await self._put_detalhes("/imoveis/detalhes", {"imovel": codigo}, plano.campos)

    async def ler_video_destaque(self, codigo: str, *, finalidade: str = "venda") -> dict:
        """READ-ONLY: the listing's note field, `VideoDestaque` and `Video` relation as Vista holds them now (the input of
        `video_destaque.diferencas_video`). Raises the typed Vista error (e.g. `VistaRecordUnpublished`)."""
        if not codigo or not str(codigo).strip():
            raise ValueError("ler_video_destaque needs the imovel codigo")
        return await self._ler_video_destaque(codigo, campo_obs(finalidade))

    async def realinhar_video_destaque(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> Optional[PlanoVideo]:
        """Re-apply the WHOLE featured-video contract for `video_url` (`video_destaque.compor_realinhamento`): a fresh read, then --
        only when Vista is out of step -- ONE PUT with `VideoDestaque` + the dated note naming every other link not noted yet.
        Returns the plan (the relation work -- `remover` / `destacar` / `incluir` -- is the caller's next step), or None when Vista
        was already in step (nothing written)."""
        plano = await self.planejar_realinhamento(
            codigo, video_url, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        if plano is not None:
            await self.gravar_plano_video(codigo, plano)
        return plano

    async def planejar_realinhamento(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> Optional[PlanoVideo]:
        """READ + plan of `realinhar_video_destaque` (no write); None = already in step."""
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        atual = await self._ler_video_destaque(codigo, obs)
        return compor_realinhamento(atual, video_url, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor)

    async def remover_video_destaque(
        self, codigo: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> PlanoVideo:
        """Undo a featured video (`escritas.compor_remocao`): `VideoDestaque` cleared or set back to `restaurar` when it still holds
        `video_url`, and a dated note saying what was removed/restored -- one PUT, after a fresh read. The relation work
        (`remover` / `incluir`) is the caller's next step."""
        plano = await self.planejar_remocao(
            codigo, video_url, restaurar=restaurar, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        await self.gravar_plano_video(codigo, plano)
        return plano

    async def planejar_remocao(
        self, codigo: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> PlanoVideo:
        """READ + plan of `remover_video_destaque` (no write)."""
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        atual = await self._ler_video_destaque(codigo, obs)
        return compor_remocao(atual, video_url, restaurar=restaurar, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor)

    async def ler_relacao_videos(self, codigo: str) -> list[ImovelVideo]:
        """The listing's `Video` relation as Vista holds it NOW -- one `GET /imoveis/detalhes` (both unpublished flags). The read
        every relation write is confirmed against (`VistaWriteNotApplied`). Raises the typed Vista error."""
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", {RELACAO_VIDEO: list(VIDEO_SUBCAMPOS)}])
        return parse_imovel_videos((unwrap_keyed_record(lido.data, codigo) or {}).get(RELACAO_VIDEO))

    async def _reler_relacao(self, codigo: str, extrair: Callable[[list[ImovelVideo]], _T],
                             aplicado: Callable[[_T], bool]) -> tuple[_T, int]:
        """Read the relation back after a write until `aplicado(extrair(relacao))`, re-reading after each wait of
        `RELEITURA_ESPERAS` (Vista's read is eventually consistent after a write -- vista.md § Video relation, read-after-write
        lag). Returns the last extracted value and how many reads it took; the caller decides what a never-applied value means.
        Bounded by construction: 1 + len(esperas) reads, never a write."""
        valor = extrair(await self.ler_relacao_videos(codigo))
        leituras = 1
        for espera in self._releitura_esperas:
            if aplicado(valor):
                break
            await self._dormir(espera)
            valor = extrair(await self.ler_relacao_videos(codigo))
            leituras += 1
        return valor, leituras

    async def cadastrar_video_imovel(self, codigo: str, video_url: str) -> VistaCallResult:
        """Add a YouTube video to the listing's `Video` relation as the featured, shown entry and PROVE it landed.

        Contract (Vista's own swagger, `sandbox-rest.vistahost.com.br/doc/` `post_rest_imoveis_videos_post`, + live probes
        2026-12-16, vista.md § Video relation): `POST /imoveis/videos?imovel=<codigo>` with
        `cadastro={"fields": {"Video": "<full URL>", "Destaque": "Sim", "ExibirNoSite": "Sim"}}`. `Video` is the FULL watch URL (a
        bare id is refused `O video 0 informado (...) não é uma URL válida.`); there is no `Tipo` in the documented payload, so none
        is sent. Vista answers `200 Ok` even when it created nothing, so the relation is read BEFORE and AFTER the POST: success
        requires a NEW entry (an `id_vista` absent before) holding this video id, else `VistaWriteNotApplied`. The read after the POST
        is a bounded RE-read (`_reler_relacao`, `RELEITURA_ESPERAS`): Vista's relation read is eventually consistent after a write
        (prod 2026-12-17, ONE8048). Idempotent: a video the relation already holds is never POSTed again (a duplicate entry) --
        its entry is promoted (`_alterar_video`), or nothing is written when it is already featured + shown."""
        vid = youtube_id(video_url)
        if not codigo or not str(codigo).strip() or not vid:
            raise ValueError("cadastrar_video_imovel needs the imovel codigo and a YouTube link")
        relacao = await self.ler_relacao_videos(codigo)
        # Idempotency: the relation already holds this video (an earlier POST whose read-back lagged, a manual add) -> never POST
        # again (that creates a DUPLICATE entry); make the existing entry featured + shown instead, proven by its read-back.
        proprias = [v for v in relacao if youtube_id(v.video) == vid and v.id_vista]
        if proprias:
            visivel = next((v for v in proprias if v.destaque and v.exibir_no_site is not False), None)
            if visivel is not None:
                return VistaCallResult(None, 200, 0, "/imoveis/videos", [],
                                       detalhe=f"já estava na lista de vídeos (código {visivel.id_vista}); nada foi enviado")
            feito = await self._alterar_video(codigo, str(proprias[0].id_vista), destaque=True, exibir=True)
            feito.detalhe = f"já estava na lista de vídeos (código {proprias[0].id_vista}); destacado, {feito.detalhe}"
            return feito
        antes = {v.id_vista for v in relacao if v.id_vista}
        escrita = await self._escrever_videos("POST", {"imovel": codigo},
                                              {"Video": YOUTUBE_WATCH + vid, "Destaque": "Sim", "ExibirNoSite": "Sim"})
        novas, leituras = await self._reler_relacao(
            codigo, lambda depois: [v for v in depois if youtube_id(v.video) == vid and v.id_vista not in antes], bool)
        if not novas:
            raise VistaWriteNotApplied(
                escrita.status,
                f"O Vista respondeu Ok, mas o vídeo {vid} não apareceu na lista de vídeos do imóvel {codigo} "
                f"({leituras} releituras em {sum(self._releitura_esperas):g} s; nada foi criado).",
                "/imoveis/videos")
        if leituras > 1:
            logger.info("Vista Video relation POST on %s: video %s listed only on read %d (read-after-write lag)", codigo, vid, leituras)
        return escrita

    async def ocultar_video_imovel(self, codigo: str, id_vista: str) -> VistaCallResult:
        """Demote + hide ONE entry of the listing's `Video` relation (never deleted: reversible in the Vista UI) --
        `PUT /imoveis/videos?imovel=<codigo>&codigo_video=<key>` with `cadastro={"fields": {"Destaque": "Nao",
        "ExibirNoSite": "Nao"}}`, confirmed by reading the entry back (`_alterar_video`). `id_vista` is the entry's tenant-wide
        `Codigo` (`ImovelVideo.id_vista`) -- how WE identify the entry; the key sent to Vista is resolved from the relation read.
        A DELETE is never used (irreversible, swagger: "não pode ser desfeita")."""
        return await self._alterar_video(codigo, id_vista, destaque=False, exibir=False)

    async def destacar_video_imovel(self, codigo: str, id_vista: str) -> VistaCallResult:
        """Promote ONE existing entry of the listing's `Video` relation to featured + shown -- the twin of `ocultar_video_imovel`
        (`fields={"Destaque": "Sim", "ExibirNoSite": "Sim"}`), confirmed by reading the entry back."""
        return await self._alterar_video(codigo, id_vista, destaque=True, exibir=True)

    async def _alterar_video(self, codigo: str, id_vista: str, *, destaque: bool, exibir: bool) -> VistaCallResult:
        """`PUT /imoveis/videos` on one entry, proven by a read-back.

        Live 2026-12-16: the entry is named by the QUERY parameter `codigo_video` (`video=` -> `400 Você deve informar o código
        do vídeo`); a `VideoCodigo` FIELD is refused (`Os campos informados: VideoCodigo são inválidos`); an entry that does not
        exist (`999999`, `abc`) still answers `200 Ok`; and (22:57 UTC, ONE8048) `codigo_video=11458` -- the entry's tenant
        `Codigo` -- also answered Ok and changed nothing. So the key is sent in this order, each attempt proven by a read-back:
        1. the entry's per-listing `VideoCodigo` (`1` on ONE8048) -- the likely key;
        2. only when (1) read back unchanged, the tenant `Codigo` (`id_vista`).
        Never more than these two, never a DELETE. An attempt whose key equals ANOTHER entry's other key in the same listing is
        skipped (under the other reading it would edit the wrong entry). An entry already in the wanted state is not written.
        The result's `detalhe` names the key that worked; none working -> `VistaWriteNotApplied` naming every attempt."""
        id_vista = str(id_vista or "").strip()
        if not codigo or not str(codigo).strip() or not id_vista.isdigit():
            raise ValueError("the Video relation write needs the imovel codigo and the entry's numeric Codigo (ImovelVideo.id_vista)")
        sim_nao = {True: "Sim", False: "Nao"}

        def _aplicado(v: Optional[ImovelVideo]) -> bool:
            return v is not None and v.destaque is destaque and (v.exibir_no_site is not False) is exibir

        def _estado(v: Optional[ImovelVideo]) -> str:
            return "ausente" if v is None else (
                f"Destaque={sim_nao[v.destaque]}, ExibirNoSite={sim_nao[v.exibir_no_site is not False]}")

        relacao = await self.ler_relacao_videos(codigo)
        entrada = next((v for v in relacao if v.id_vista == id_vista), None)
        if entrada is None:
            raise VistaWriteNotApplied(
                0, f"O vídeo de código {id_vista} não está na lista de vídeos do imóvel {codigo}; nada foi enviado.", "/imoveis/videos")
        if _aplicado(entrada):
            return VistaCallResult(None, 200, 0, "/imoveis/videos", [],
                                   detalhe=f"já estava {_estado(entrada)}; nada foi enviado")
        outras = [v for v in relacao if v.id_vista != id_vista]
        chaves: list[tuple[str, str]] = []
        video_codigo = str(entrada.codigo or "").strip()
        if video_codigo.isdigit() and video_codigo != id_vista and not any(v.id_vista == video_codigo for v in outras):
            chaves.append(("VideoCodigo", video_codigo))
        if not any(str(v.codigo or "") == id_vista for v in outras):
            chaves.append(("Codigo", id_vista))
        if not chaves:
            raise VistaWriteNotApplied(
                0, f"O vídeo de código {id_vista} do imóvel {codigo} não pode ser endereçado sem risco de alterar outra entrada "
                   f"(VideoCodigo e Codigo colidem com outras entradas); nada foi enviado.", "/imoveis/videos")
        campos = {"Destaque": sim_nao[destaque], "ExibirNoSite": sim_nao[exibir]}
        tentativas: list[str] = []
        status = 0
        for nome, chave in chaves:
            escrita = await self._escrever_videos("PUT", {"imovel": codigo, "codigo_video": chave}, campos)
            status = escrita.status
            depois, _ = await self._reler_relacao(
                codigo, lambda rel: next((v for v in rel if v.id_vista == id_vista), None), _aplicado)
            if _aplicado(depois):
                escrita.detalhe = f"endereçado por {nome} {chave}"
                logger.info("Vista Video relation PUT on %s entry %s applied with codigo_video=%s (%s)", codigo, id_vista, chave, nome)
                return escrita
            tentativas.append(f"codigo_video={chave} ({nome}): continua {_estado(depois)}")
            if depois is None:  # the entry vanished: never try another key
                break
        raise VistaWriteNotApplied(
            status,
            f"O Vista respondeu Ok, mas o vídeo de código {id_vista} do imóvel {codigo} continua {_estado(entrada)} "
            f"(esperado Destaque={sim_nao[destaque]}, ExibirNoSite={sim_nao[exibir]}; tentativas: {'; '.join(tentativas)}).",
            "/imoveis/videos")

    async def _escrever_videos(self, method: str, params: Mapping[str, Any], fields: Mapping[str, Any]) -> VistaCallResult:
        """One `/imoveis/videos` write, its body read STRICTLY: a body `status >= 400` (Vista's soft error on a 200), a `207`, or any
        per-item message list (the `/imoveis/fotos` 207 shape: `{"Fotos": {"<k>": ["Erro ..."]}}`) raises with Vista's own
        message. A clean body is NOT success on its own -- the callers confirm by reading the relation back."""
        escrita = await self._request("/imoveis/videos", method=method, extra_params=dict(params), cadastro={"fields": dict(fields)})
        corpo = escrita.data
        if isinstance(corpo, dict) and isinstance(corpo.get("status"), int) and corpo["status"] >= 400:
            raise VistaUpstreamError(corpo["status"], self._redact(str(corpo.get("message")))[:300], "/imoveis/videos")
        itens = _mensagens_por_item(corpo)
        if escrita.status == 207 or itens:
            raise VistaUpstreamError(
                escrita.status, self._redact("; ".join(itens) or json.dumps(corpo, ensure_ascii=False))[:300], "/imoveis/videos")
        return escrita

    async def atualizar_cliente(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Update fields of an existing client -- `PUT /clientes/detalhes?cliente=<codigo>` with `cadastro={"fields": {...}}` -- and
        leave a dated note in its `Observacoes` (vista.md § 4.8, client edits: PERMITTED on `...644c` by a non-mutating probe; the
        write itself is UNPROVEN live -- derive it on the sandbox tenant before the first production use). Same rule as
        `atualizar_imovel`: `motivo` + `autor` required, the current record is read right before the PUT and a failed read writes
        NOTHING. Returns the note line. Raises the typed Vista error on any refusal."""
        validate_cliente_update_payload(codigo, campos)
        exigir_motivo(motivo, autor)
        lido = await self.detalhes_cliente(codigo, fields=["Codigo", OBS_CLIENTE, *campos.keys()])
        atual = _registro_com_nota(lido.data, codigo, OBS_CLIENTE, "/clientes/detalhes")
        a_enviar, linha = compor_campos_em(
            OBS_CLIENTE, campos, atual, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        await self._put_detalhes("/clientes/detalhes", {"cliente": codigo}, a_enviar)
        return linha

    async def criar_cliente(self, campos: Mapping[str, Any]) -> VistaCallResult:
        """Create a client -- `POST /clientes/detalhes` with `cadastro={"fields": {...}}` (proven live 2026-12-21, vista.md § 4.9).

        Required: `Nome`, `FonePrincipal`, `Interesse`, `VeiculoCaptacao` (checked first). Unlike `/lead` it NEVER merges: a phone Vista
        already holds is refused with 400 `[message, {"FonePrincipal", "Cliente_codigo"}]`, so a re-send cannot duplicate or overwrite
        anybody. The new client has no broker. LGPD: writes a third party's personal data into the agency's CRM."""
        validate_cliente_novo_payload(campos)
        return await self._request("/clientes/detalhes", method="POST", cadastro={"fields": dict(campos)})

    async def enviar_lead(self, lead: Mapping[str, Any]) -> VistaCallResult:
        """Submit an inbound lead — `POST /lead` (top level, NOT `/clientes/lead`).

        Contract (derived on the sandbox 2026-09-16):

        - payload is `cadastro={"lead": {...}}`; `{"fields": ...}` is rejected.
        - required: `nome`, `mensagem`, `veiculo` (the lead source, e.g. the
          portal/site name) and one of `email` / `fone`. Checked here first so
          a bad call never costs a round-trip.
        - Vista de-duplicates: a lead matching an existing client answers
          `"O cadastro foi encontrado."` instead of `"Ok."`. Both return
          `Codigo` (the client id) and `Corretor` (the assigned broker).
        - 🔴 the match is LOOSE (a similar phone is enough) and it WRITES on
          the client it finds: `VeiculoCaptacao` is replaced and history
          entries are added (live 2026-12-21). To create a client use
          `criar_cliente`; use this only once no other client shares the
          phone's last digits.
        - `corretor` (a broker code) ADDS that broker to the client.
        - unknown keys are accepted silently, and `anuncio` (the listing code)
          is not validated — the caller owns correctness of both.

        ⚠️ LGPD: this WRITES a third party's personal data into the agency's
        CRM. The caller must hold a legal basis for that processing.
        """
        validate_lead_payload(lead)
        return await self._request(
            "/lead", method="POST", cadastro={"lead": dict(lead)}
        )

    async def probe_write_permission(
        self, endpoint: str, method: str = "POST", extra_params: Optional[Mapping[str, Any]] = None
    ) -> dict:
        """Non-mutating verdict on whether this key may write to `endpoint`.

        Sends a `method` (default POST) request with **no payload** (`extra_params` carries only a lookup key such as a
        NON-EXISTENT `imovel` code -- never a `cadastro`). Vista authorises before it
        validates, so the reply is `Permissão Negada` when the key lacks the
        method grant, and a missing-parameter/format error when it has it —
        and with no payload there is nothing to create. See
        `VISTA_WRITE_PERMISSION_BASELINE` for the evidence.

        Returns `{endpoint, verdict, http_status}`; never raises.
        """
        try:
            result = await self._request(endpoint, method=method, extra_params=dict(extra_params) if extra_params else None)
        except VistaPermissionDenied as e:
            return {"endpoint": endpoint, "verdict": WRITE_DENIED, "http_status": e.status}
        except VistaMissingParameter as e:
            return {"endpoint": endpoint, "verdict": WRITE_PERMITTED, "http_status": e.status}
        except VistaNotFound as e:
            return {"endpoint": endpoint, "verdict": WRITE_ABSENT, "http_status": e.status}
        except VistaConfigError:
            return {"endpoint": endpoint, "verdict": "not_configured", "http_status": None}
        except VistaTimeout:
            return {"endpoint": endpoint, "verdict": WRITE_UNKNOWN, "http_status": None}
        except VistaUpstreamError as e:
            # A 400 past the auth check ("O formato dos dados não está
            # correto" — `/clientes/anexos` on a permitted key) is still
            # evidence of permission. Anything else is not a verdict.
            verdict = WRITE_PERMITTED if e.status == 400 else WRITE_UNKNOWN
            return {"endpoint": endpoint, "verdict": verdict, "http_status": e.status}
        # An empty POST should never succeed; if it does, say so loudly
        # rather than guess.
        logger.warning("Vista %s accepted an EMPTY write probe (%d)", endpoint, result.status)
        return {"endpoint": endpoint, "verdict": WRITE_UNKNOWN, "http_status": result.status}

    # ─── Diagnostics ────────────────────────────────────────────────────

    async def probe(self, endpoint: str) -> dict:
        """Probe a single endpoint and return a structured status row.

        Catches typed errors and returns a JSON-friendly summary instead of
        raising. Used by `tools/diagnostics.py` and by `calibration.py`'s
        per-tenant field-set discovery.
        """
        try:
            result = await self._request(endpoint, pesquisa={"fields": ["Codigo"]})
            return {
                "endpoint": endpoint,
                "status": "ok",
                "http_status": 200,
                "latency_ms": result.latency_ms,
            }
        except VistaPermissionDenied as e:
            return {"endpoint": endpoint, "status": "permission_denied", "http_status": e.status}
        except VistaNotFound as e:
            return {"endpoint": endpoint, "status": "not_found", "http_status": e.status}
        except VistaTimeout:
            return {"endpoint": endpoint, "status": "timeout", "http_status": None}
        except VistaConfigError:
            return {"endpoint": endpoint, "status": "not_configured", "http_status": None}
        except VistaUpstreamError as e:
            return {"endpoint": endpoint, "status": "upstream_error", "http_status": e.status}


# ─── Helpers ──────────────────────────────────────────────────────────────


_LEAD_REQUIRED: tuple[str, ...] = ("nome", "mensagem", "veiculo")


def validate_fotos_payload(codigo: str, fotos: Mapping[str, str]) -> None:
    """Reject a photo write Vista would refuse. Shared by Real + Fake, so the
    Fake can never accept a call the Real rejects."""
    if not codigo:
        raise ValueError("codigo is required")
    if not fotos:
        raise ValueError("at least one photo URL is required")
    for key, url in fotos.items():
        if not key or not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise ValueError(f"photo {key!r} must map to an http(s) URL Vista can fetch")


def validate_imovel_update_payload(codigo: str, campos: Mapping[str, Any]) -> None:
    """Refuse an empty/blank update before it costs a round-trip (shared by Real and Fake)."""
    if not codigo or not str(codigo).strip():
        raise ValueError("atualizar_imovel needs the imovel codigo")
    if not campos:
        raise ValueError("atualizar_imovel needs at least one field to change")
    if any(not str(k).strip() for k in campos):
        raise ValueError("atualizar_imovel: a field name is blank")


#: Never read from an owner's record, whoever asks: site credentials, bank data and credit analysis.
PROPRIETARIO_CAMPOS_PROIBIDOS: frozenset[str] = frozenset({
    "SenhaWeb", "UsuarioWeb", "Banco", "Agencia", "Conta", "CreditoSituacao", "CreditoMensagem", "CODIGO_CREDPAGO"})


def exigir_campos_de_proprietario(fields: Sequence[str]) -> list[str]:
    """The owner projection (always with `Codigo`), or ValueError on a forbidden field. Shared by the Real and the Fake adapter."""
    proibidos = PROPRIETARIO_CAMPOS_PROIBIDOS & set(fields)
    if proibidos:
        raise ValueError(f"owner fields never read from Vista: {sorted(proibidos)}")
    return list(dict.fromkeys(["Codigo", *fields]))


def validate_cliente_update_payload(codigo: Any, campos: Mapping[str, Any]) -> None:
    """Refuse an empty/blank client update before it costs a round-trip (shared by Real and Fake)."""
    if not codigo or not str(codigo).strip():
        raise ValueError("atualizar_cliente needs the cliente codigo")
    if not campos:
        raise ValueError("atualizar_cliente needs at least one field to change")
    if any(not str(k).strip() for k in campos):
        raise ValueError("atualizar_cliente: a field name is blank")
    if OBS_CLIENTE in campos:
        raise ValueError(f"atualizar_cliente: `{OBS_CLIENTE}` is the note field -- it is written by the note rule, never set directly")


#: what `POST /clientes/detalhes` refuses to go without, plus the source label (without it nobody can tell where the client came from)
CLIENTE_NOVO_OBRIGATORIOS: tuple[str, ...] = ("Nome", "FonePrincipal", "Interesse", "VeiculoCaptacao")


def validate_cliente_novo_payload(campos: Mapping[str, Any]) -> None:
    """Refuse a client creation missing a required field before it costs a round-trip (shared by Real and Fake)."""
    faltam = [c for c in CLIENTE_NOVO_OBRIGATORIOS if not str(campos.get(c) or "").strip()]
    if faltam:
        raise ValueError(f"criar_cliente is missing required field(s): {', '.join(faltam)}")


def validate_lead_payload(lead: Mapping[str, Any]) -> None:
    """Reject a lead missing Vista's required fields (shared by Real + Fake)."""
    missing = [k for k in _LEAD_REQUIRED if not lead.get(k)]
    if not (lead.get("email") or lead.get("fone")):
        missing.append("email|fone")
    if missing:
        raise ValueError(f"lead is missing required field(s): {', '.join(missing)}")


#: Families that answer `/<family>/listarcampos` on `oneconsu-rest`
#: (live 2026-10-26). negocios / contratos / corretores / proprietarios /
#: pipes answer 404 there — owner fields are the `proprietarios` relation of
#: the `imoveis` catalog.
VISTA_LISTARCAMPOS_FAMILIES: tuple[str, ...] = (
    "imoveis", "clientes", "usuarios", "agencias", "agenda",
)


def validate_listarcampos_family(family: str) -> None:
    """Refuse a family with no `listarcampos` route (shared by Real + Fake)."""
    if family not in VISTA_LISTARCAMPOS_FAMILIES:
        raise ValueError(
            f"no /{family}/listarcampos on Vista — known families: "
            f"{', '.join(VISTA_LISTARCAMPOS_FAMILIES)}"
        )


def validate_negocios_scope(codigo_pipe: Optional[str], codigo_cliente: Optional[str]) -> None:
    """`/negocios/listar` needs exactly ONE of `codigo_pipe` / `codigo_cliente`.

    Neither → Vista 400; both → Vista answers 200 with an EMPTY body (live
    2026-10-27), which would read as "no deals". Shared by Real + Fake.
    """
    if bool(codigo_pipe) == bool(codigo_cliente):
        raise ValueError("pass exactly one of codigo_pipe / codigo_cliente")


def _is_missing_parameter(body: str) -> bool:
    """True iff a 401 body is Vista's missing-parameter reply, not a denial.

    Every such reply observed starts `"Você deve informar …"` (JSON-escaped
    on the wire as `Voc\u00ea deve informar`), so match the ASCII tail.
    """
    return _PERMISSION_DENIED_MARKER not in body and "deve informar" in body


def _detect_unavailable_fields(body: str) -> tuple[bool, list[str]]:
    """Detect the "Campo X não está disponível" pattern in a Vista 400 body.

    Vista's server JSON-escapes non-ASCII characters in the wire body
    (`"n\\u00e3o est\\u00e1 dispon\\u00edvel"` — five literal chars per
    escape, NOT pre-decoded). A naive `"não está disponível" in body`
    substring check misses every real Vista 400 because the source-code
    `não` (UTF-8 bytes) doesn't appear in the wire body.

    The fix: JSON-parse the body so unicode escapes resolve, then search
    the parsed `message` field (string or array of strings — vista.md
    § 3.3). Falls back to raw-body search for endpoints that may emit
    plain-text bodies.

    **Every** rejected field is returned, not just the first. Vista emits one
    `message` entry per rejected field, so a single 400 already names the
    whole set — reading only the first turned calibration into one HTTP
    round-trip per rejected field (13 for `/clientes/listar` on `oneconsu`,
    measured 2026-08-21). Draining the array collapses that to two.

    Returns (matched, field_names); the list is `["<unknown>"]` if the
    pattern matched but no field name could be parsed.
    """
    candidates: list[str] = [body]
    try:
        payload = json.loads(body)
        if isinstance(payload, dict):
            msg = payload.get("message")
            if isinstance(msg, str):
                candidates.append(msg)
            elif isinstance(msg, list):
                candidates.extend(s for s in msg if isinstance(s, str))
    except (json.JSONDecodeError, ValueError):
        pass

    # Preserve first-seen order and de-duplicate: Vista repeats the same field
    # across both of its two message phrasings ("Campo X…" / "O campo X…").
    found: list[str] = []
    matched = False
    for text in candidates:
        if "não está disponível" not in text:
            continue
        matched = True
        # The raw body is in `candidates` too and holds every occurrence at
        # once; skip it only if a parsed message already yielded names.
        for name in _extract_field_names(text):
            if name not in found:
                found.append(name)
    if not matched:
        return False, []
    return True, found or ["<unknown>"]


#: Vista phrases the same rejection two ways in the SAME response — "Campo X
#: não está disponível." and "O campo X não está disponível." — so the match is
#: case-insensitive on `campo` and finds every occurrence in the text, not just
#: the first. Applied to a decoded upstream *message*, never to source.
_FIELD_REJECTION_RE = re.compile(r"campo\s+(\w+)\s+não\s+está\s+disponível", re.IGNORECASE)


def _extract_field_names(text: str) -> list[str]:
    """Pull every `<X>` out of `"Campo <X> não está disponível"` in `text`."""
    return _FIELD_REJECTION_RE.findall(text)


def extract_items(payload: dict) -> tuple[list[dict], dict]:
    """Split Vista's dict-keyed-by-id response into (items, pagination).

    Vista returns `{"<id1>": {...}, "<id2>": {...}, "total": 1784, ...}`.
    Pagination siblings are `total`, `paginas`, `pagina`, `quantidade`.

    The dict key is whatever Vista uses as the primary id — alphanumeric for
    /imoveis ("CA2830"), numeric-as-string for /usuarios ("16") and
    /agencias ("1"). Don't read the key — read `Codigo` from the payload.

    Defensive: returns ([], {}) for non-dict input.
    """
    if not isinstance(payload, dict):
        return [], {}
    items: list[dict] = []
    pagination: dict = {}
    for key, value in payload.items():
        if key in PAGINATION_KEYS:
            pagination[key] = value
            continue
        if isinstance(value, dict):
            items.append(value)
    return items, pagination


def extract_corretores_items(payload: Any) -> tuple[list[dict], dict]:
    """Split `/corretores/listar`'s `{items, meta}` envelope (live 2026-10-26).

    Returns `(items, pagination)` with `pagination` mapped onto the SAME
    vocabulary `extract_items` yields — `total` / `paginas` / `pagina` /
    `quantidade` — so every list tool reports one shape. Feeding this
    envelope to `extract_items` instead is the bug this exists to prevent:
    `meta` is a dict, so it came back as a "row" and `items` was dropped.

    Falls back to `extract_items` for the classic dict-keyed envelope, so a
    tenant still on the old shape keeps working.
    """
    if isinstance(payload, dict) and isinstance(payload.get("items"), list):
        items = [i for i in payload["items"] if isinstance(i, dict)]
        meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
        mapping = {
            "totalItems": "total",
            "totalPages": "paginas",
            "currentPage": "pagina",
            "itemsPerPage": "quantidade",
        }
        pagination = {ours: meta[theirs] for theirs, ours in mapping.items() if theirs in meta}
        return items, pagination
    return extract_items(payload)


def _registro_com_nota(payload: Any, codigo: str, campo_nota: str, endpoint: str) -> dict:
    """The record read right before a PUT that rewrites its WHOLE note field. An answer without the record, or without that field, is a
    read that did not happen: composing on top of it would replace the team's dated log by our one line. Refused, nothing is written."""
    registro = unwrap_keyed_record(payload, codigo)
    if not registro or campo_nota not in registro:
        raise VistaNotFound(404, f"the read before the write did not return {campo_nota} of {codigo!r}: nothing was written", endpoint)
    return registro


def _mensagens_por_item(corpo: Any) -> list[str]:
    """Per-item messages of a relation write's body: every LIST OF STRINGS nested under a key other than `status`, `message` and
    `Codigo` -- the `/imoveis/fotos` 207 shape `{"Fotos": {"foto1": ["Erro ao resgatar imagem ..."]}}`. A created item echoed back
    as an object (`{"Foto": "<url>", "Thumbnail": "<url>"}`, the documented success) is NOT a message. Empty = none."""
    if not isinstance(corpo, dict):
        return []
    saida: list[str] = []

    def _coletar(valor: Any) -> None:
        if isinstance(valor, (list, tuple)) and valor and all(isinstance(v, str) for v in valor):
            saida.extend(v.strip() for v in valor if v.strip())
        elif isinstance(valor, Mapping):
            for v in valor.values():
                _coletar(v)
        elif isinstance(valor, (list, tuple)):
            for v in valor:
                _coletar(v)

    for chave, valor in corpo.items():
        if chave not in ("status", "message", "Codigo") and isinstance(valor, (list, tuple, Mapping)):
            _coletar(valor)
    return saida


def unwrap_keyed_record(payload: Any, codigo: str) -> Optional[dict]:
    """Return the record from a `{"<codigo>": {...}}` detail body.

    `/agenda/detalhes` keys its single record by the activity code instead
    of answering it flat. Falls back to the only dict value, then to the
    payload itself when it is already flat (has `Codigo`).
    """
    if not isinstance(payload, dict):
        return None
    if isinstance(payload.get(str(codigo)), dict):
        return payload[str(codigo)]
    if "Codigo" in payload:
        return payload
    dict_values = [v for v in payload.values() if isinstance(v, dict)]
    return dict_values[0] if len(dict_values) == 1 else None


def extract_relation(payload: Any, relation: str) -> list[dict]:
    """List the entries of a nested relation (`prontuarios`, `historicos`, …).

    Vista returns a relation as a dict keyed by entry id (occasionally a
    list); each entry is a dict. Returns `[]` when absent.
    """
    if not isinstance(payload, dict):
        return []
    rel = payload.get(relation)
    if isinstance(rel, dict):
        return [v for v in rel.values() if isinstance(v, dict)]
    if isinstance(rel, list):
        return [v for v in rel if isinstance(v, dict)]
    return []


def _assert_detalhes_describes_record(result: VistaCallResult, codigo: str) -> None:
    """Guard against Vista's unpublished-record stub (vista.md § 4.1).

    A `/imoveis/detalhes` 200 whose body carries no `Codigo` does not
    describe the requested property — it is Vista's response for a record
    this API key cannot see the property fields of (confirmed root cause:
    `ExibirNoSite=Nao`, i.e. unpublished from the site). Left unchecked,
    every caller downstream (normalizers, `vista_to_imovel`, the MCP tool)
    happily builds an "empty but successful" result from whatever survives
    — usually just the `Corretor` relation, which Vista keeps attached
    regardless of publish state. Shared by `VistaClient` and
    `FakeVistaClient` so both raise identically for the same seeded shape.
    """
    data = result.data
    if isinstance(data, dict) and data.get("Codigo"):
        return
    keys = list(data.keys()) if isinstance(data, dict) else []
    raise VistaRecordUnpublished(codigo, result.endpoint, keys, data if isinstance(data, dict) else None)


__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "DEFAULT_PAGE_SIZE",
    "PAGINATION_KEYS",
    "VistaError",
    "VistaConfigError",
    "VistaUpstreamError",
    "VistaPermissionDenied",
    "VistaNotFound",
    "VistaFieldNotAvailable",
    "VistaRecordUnpublished",
    "VistaTimeout",
    "INCLUIR_NAO_PUBLICADOS",
    "PARAMS_NAO_PUBLICADOS",
    "ENDPOINTS_POR_IMOVEL",
    "VistaCallResult",
    "VistaClient",
    "extract_items",
    "extract_corretores_items",
    "extract_relation",
    "unwrap_keyed_record",
    "validate_negocios_scope",
    "validate_listarcampos_family",
    "VISTA_LISTARCAMPOS_FAMILIES",
]
