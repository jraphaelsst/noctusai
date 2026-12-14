"""The dev toolkit's seam into the central AI-cost ledger ``public.ai_usage``.

THE GAP. Every product's LLM calls land in ``public.ai_usage`` (attributed + priced) through the seed's
``UsageSink`` (``noctusai_lib.integrations.llm.ledger.CentralUsageSink``). The dev toolkit is not a product app,
so its own paid calls (cache refreshes, search-time query embeds, ``vector_embed``, the ai_brain chat helpers,
scaffold rewrite, vision/audio) were billed to nobody the owner could see; their cost reached only
``vector-costs.ndjson``.

THE SEAM (one, no fork). ``_llm_bootstrap.ensure_llm_configured`` -- the funnel EVERY toolkit LLM caller already
goes through -- installs ``make_dev_toolkit_usage_sink()`` as ``LLMConfig.usage_sink`` and stamps
``product="dev-toolkit"``. The seed provider already emits one ``UsageEvent`` per vendor call (a batched embed
is ONE event, which is what the vendor bills), priced at write time; this module only decides WHERE it goes and
WHICH ``feature`` it is billed to. ``vector-costs.ndjson`` stays (it carries the estimate-vs-actual calibration
signal) -- the two ledgers are complementary, not duplicated.

* Fake = the seed's ``InMemoryUsageSink``; Real = ``DevToolkitUsageSink``; factory = ``make_dev_toolkit_usage_sink``
  (returns ``None`` under pytest / when disabled / without credentials -- a test or a credential-less clone
  never writes the production ledger).
* FAIL-OPEN: a ledger outage is logged and dropped; a dev command never fails or stalls on bookkeeping
  (hard ``wait_for`` deadline on top of the short httpx timeouts).
* ``org_id`` is NULL (``public.ai_usage.org_id`` is nullable; core migration 091) -- toolkit cost belongs to the
  platform, not an org.

FEATURE ATTRIBUTION. ``usage_feature("dev.kb_embeddings_refresh")`` names the process for the calls inside it
(a ContextVar, read by the embed funnel in the CALLING thread -- ``run_coro_blocking`` runs the coroutine in a
worker thread that does not inherit contextvars, so the label is re-entered INSIDE the coroutine via
``attributed``). Calls with no explicit label land under ``DEFAULT_FEATURE``.

KB § PATTERNS/common/vector-cost-tracking.md § AI-cost ledger.
"""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import logging
import os
import sys
from typing import Any, Awaitable, Callable, Iterator, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

DEV_PRODUCT = "dev-toolkit"
DEFAULT_FEATURE = "dev.query_embed"
#: Hard ceiling on one ledger write; the call that is being billed has already succeeded.
RECORD_DEADLINE_S = 5.0
#: Set to 0/off/false to disable the toolkit sink (offline work, ledger maintenance).
ENV_SWITCH = "NOC_AI_USAGE_SINK"

_FEATURE: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("noc_dev_usage_feature", default=None)


# ── feature attribution ────────────────────────────────────────────────────
def current_feature() -> str:
    return _FEATURE.get() or DEFAULT_FEATURE


@contextlib.contextmanager
def usage_feature(feature: str) -> Iterator[str]:
    """Name the process every LLM call inside this block is billed to (``ai_usage.feature``)."""
    token = _FEATURE.set(feature)
    try:
        yield feature
    finally:
        try:
            _FEATURE.reset(token)
        except ValueError:  # reset from another context (e.g. a restore fn invoked in a worker)
            _FEATURE.set(None)


def feature_for_namespace(namespace: str) -> str:
    """``kb-embeddings`` -> ``dev.kb_embeddings_refresh`` (the cache-refresh feature name)."""
    return f"dev.{namespace.replace('-', '_')}_refresh"


async def attributed(feature: str, coro: Awaitable[T]) -> T:
    """Await ``coro`` with the seed attribution scope entered INSIDE the running task/thread."""
    from noctusai_lib.integrations.llm.attribution import llm_usage_context

    with llm_usage_context(product=DEV_PRODUCT, feature=feature):
        return await coro


# ── the Real sink ──────────────────────────────────────────────────────────
class DevToolkitUsageSink:
    """Real `UsageSink`: one ``public.ai_usage`` row per event, fail-open and deadline-bound."""

    def __init__(self, inner: Any, *, deadline_s: float = RECORD_DEADLINE_S) -> None:
        self._inner = inner
        self._deadline_s = deadline_s

    async def record(self, event: Any) -> None:
        try:
            await asyncio.wait_for(self._inner.record(event), timeout=self._deadline_s)
        except Exception as exc:  # noqa: BLE001 -- bookkeeping must never fail the paid call it observes
            logger.warning("dev-toolkit ai_usage: row dropped (%s: %s)", type(exc).__name__, exc)


def _sink_enabled() -> bool:
    return os.environ.get(ENV_SWITCH, "").strip().lower() not in {"0", "off", "false", "no"}


def _default_client_factory() -> Optional[Callable[[], Any]]:
    """A service-role, ``public``-schema client factory from the platform `.env`, or ``None`` without credentials."""
    from ._llm_bootstrap import _registry_credentials
    from ._http import supabase_client

    url, key = _registry_credentials()
    if not url or not key:
        return None
    holder: dict[str, Any] = {}

    def _factory() -> Any:
        if "c" not in holder:
            holder["c"] = supabase_client(url, key, call_site="ai_usage_sink", read=RECORD_DEADLINE_S)
        return holder["c"]

    return _factory


def make_dev_toolkit_usage_sink(
    client_factory: Optional[Callable[[], Any]] = None, *, force_real: bool = False
) -> Optional[DevToolkitUsageSink]:
    """The Real sink, or ``None`` (disabled / under pytest / no credentials / seed lib missing)."""
    if not _sink_enabled():
        return None
    if "pytest" in sys.modules and not force_real:
        return None
    from noctusai_lib.config.settings import NO_ENV_FILE_VAR

    if client_factory is None and os.environ.get(NO_ENV_FILE_VAR, "").strip().lower() in {"1", "true", "yes", "on"}:
        return None
    try:
        from noctusai_lib.integrations.llm.ledger import CentralUsageSink
    except ImportError:
        return None
    factory = client_factory or _default_client_factory()
    if factory is None:
        return None
    return DevToolkitUsageSink(CentralUsageSink(factory))


__all__ = [
    "DEFAULT_FEATURE", "DEV_PRODUCT", "DevToolkitUsageSink", "ENV_SWITCH", "attributed", "current_feature",
    "feature_for_namespace", "make_dev_toolkit_usage_sink", "usage_feature",
]
