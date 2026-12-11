"""
Credential Resolver — Single source of truth for API key / token resolution.

Resolution chain (in order):

  0. Product-local override         — OPTIONAL, off unless the product calls
                                      `register_credential_override()`. For a
                                      product that keeps its own encrypted,
                                      org-scoped store. See that function.
  1. `org_settings` table           — per-org overrides, keyed by (org_id, key)
  2. `platform_settings` table      — platform-wide NoctusAI defaults
  3. Environment variable           — last-resort fallback (key.upper())

Both tables live in the `public` schema (used by every product). This module
is product-agnostic: it takes Supabase connection config once via
`configure_credentials()` at startup, then serves `resolve_credential()` calls
for the rest of the process.

Usage:

    # In each product's main.py, before create_product_app():
    from noctusai_lib.config.credentials import configure_credentials
    configure_credentials(
        supabase_url=settings.supabase_url,
        supabase_anon_key=settings.supabase_anon_key,
        supabase_service_role_key=settings.supabase_service_role_key,
    )

    # In any service:
    from noctusai_lib.config.credentials import resolve_credential
    api_key = resolve_credential("openai_api_key", org_id=user_org_id)

LLM API KEYS ARE PLATFORM-ONLY FOR CLIENT ORGS (owner decision 2026-12-11)
--------------------------------------------------------------------------
Paying client orgs run AI on NoctusAI's own key and never connect their own
AI account (cost stays on our account and is billed at a margin; Noctus
controls model quality; clients have zero setup). So for the keys in
`LLM_API_KEY_NAMES`, tiers 0 (product-local store) and 1 (`org_settings`) are
NOT honoured for an org unless it is exempt; resolution goes straight to
`platform_settings` -> env. An org is exempt when it is a platform org
(`public.organizations.is_platform`, i.e. Noctus itself) OR carries the named
setting `ALLOW_ORG_LLM_KEYS_SETTING` = "true" in `org_settings` (default OFF;
the future explicit per-org exemption — only a platform admin may write it,
it is in no client-writable key spec). A failed exemption read FAILS CLOSED
(the org is treated as a client) and is never cached. Provider / model
selection keys (`llm_*_provider`) are NOT keys and still resolve per org.

All services needing credentials (LLM providers, Resend, ClickSign, etc.)
must use this instead of implementing their own resolution logic.
"""
from __future__ import annotations

import logging
import os
from typing import Callable, Optional

from noctusai_lib.integrations.database import make_supabase_client
from noctusai_lib.primitives.ttl_cache import TTLCache

logger = logging.getLogger(__name__)

#: How long a resolved (org, key) answer is reused before the DB tiers are read again. A credential is read per
#: LLM / vendor call, so an uncached chain cost up to 2 REST reads per call (2026-11-09: ~30k platform_settings /
#: org_settings reads in 22 h, KB § PATTERNS/backend/polling-request-budget.md). <= 60 s by that rule; a write
#: through THIS process calls `invalidate_credential_cache()` and is live at once, another process within the TTL.
CREDENTIAL_CACHE_TTL_S = 30.0
#: key -> (the client that answered, tier-0..2 value). The client identity is part of the entry so a test that
#: swaps the public client (every product suite does) can never read another test's answer.
_cache: TTLCache[tuple, tuple] = TTLCache(CREDENTIAL_CACHE_TTL_S, max_entries=512)


def invalidate_credential_cache() -> None:
    """Drop every cached answer. Call after writing `org_settings` / `platform_settings` in this process."""
    _cache.invalidate()

#: LLM vendor API keys: platform-only for client orgs (see module docstring).
LLM_API_KEY_NAMES = frozenset({"openai_api_key", "anthropic_api_key", "gemini_api_key"})
#: `org_settings` key a PLATFORM ADMIN may set to "true" to exempt ONE client org. Default off.
ALLOW_ORG_LLM_KEYS_SETTING = "allow_org_llm_keys"
_ignored_logged: set[tuple[str, str]] = set()


def is_llm_api_key(key: str) -> bool:
    return key in LLM_API_KEY_NAMES


def is_llm_platform_managed_setting(key: str) -> bool:
    """LLM vendor keys AND the `llm_<capability>_provider` selectors: client orgs may not WRITE these."""
    return is_llm_api_key(key) or (key.startswith("llm_") and key.endswith("_provider"))


def org_may_use_own_llm_keys(org_id: Optional[str]) -> bool:
    """Public, fail-closed: is this org a platform org or explicitly exempt? Used by write gates."""
    if not org_id:
        return False
    return _org_may_use_own_llm_keys(str(org_id), _get_public_client())[0]


def _org_may_use_own_llm_keys(org_id: str, db) -> tuple[bool, bool]:
    """``(allowed, cacheable)``. Fail-closed: any read failure => not allowed, not cacheable."""
    if db is None:
        return False, True
    try:
        rows = db.table("organizations").select("is_platform").eq("id", org_id).execute().data or []
        if rows and rows[0].get("is_platform"):
            return True, True
        flag = (
            db.table("org_settings").select("value")
            .eq("org_id", org_id).eq("key", ALLOW_ORG_LLM_KEYS_SETTING).execute().data or []
        )
        return bool(flag and str(flag[0].get("value")).strip().lower() == "true"), True
    except Exception as exc:
        logger.warning("LLM-key exemption read failed for org %s (%s) — treating as a client org", org_id, exc)
        return False, False


_config: Optional[dict] = None
_public_client = None
#: Optional product-local tier consulted before `org_settings`.
#: See `register_credential_override`. None => the historical 3-tier chain.
_override: Optional[Callable[[str, Optional[str]], Optional[str]]] = None


def configure_credentials(
    *,
    supabase_url: str,
    supabase_anon_key: str,
    supabase_service_role_key: str,
) -> None:
    """Configure credential resolution. Call once at product startup.

    Safe to call multiple times — the last configuration wins. Resets the
    cached public-schema client so subsequent calls pick up new config.
    """
    global _config, _public_client
    _config = {
        "url": supabase_url,
        "anon_key": supabase_anon_key,
        "service_role_key": supabase_service_role_key,
    }
    _public_client = None
    invalidate_credential_cache()
    logger.info("Credential resolution configured (url=%s)", supabase_url)


def _get_public_client():
    """Lazy-init the public-schema service-role client (singleton).

    Returns None when there is nothing to build a client FROM — which is
    not the same as "never configured". `create_product_app` calls
    `configure_credentials(...)` unconditionally at boot, passing whatever
    `settings.supabase_url` holds; with no `.env` present that is the empty
    string. `_config` is then a dict, not None, so the old `is None` test
    passed and `make_supabase_client("")` raised
    `SupabaseException: supabase_url is required` — straight out through
    `resolve_credential` to the caller.

    That contradicted this module's own documented contract ("Tier 1+2
    simply miss; Tier 3 (env) still works") and it was not hypothetical: it
    turned every `.env`-less environment into a 500 on any code path that
    resolves a credential, and it took CI red on
    `test_settings_api_keys.py::TestEncryptionKeyMissing::
    test_read_survives_a_missing_key_via_the_platform_tier` — a test whose
    entire point is that the READ path must degrade rather than fail.

    Missing URL and missing keys are both "no reachable public schema", so
    both now MISS, exactly as the docstring always promised.
    """
    if not _config or not _config.get("url"):
        return None  # Tier 1+2 simply miss; Tier 3 (env) still works.
    global _public_client
    if _public_client is None:
        _public_client = make_supabase_client(
            url=_config["url"],
            anon_key=_config["anon_key"],
            service_role_key=_config["service_role_key"],
        )
    return _public_client


def register_credential_override(
    fn: Optional[Callable[[str, Optional[str]], Optional[str]]],
) -> None:
    """Install a product-local tier consulted BEFORE `org_settings`.

    WHY THIS EXISTS
    ---------------
    A product may keep its own encrypted, org-scoped key store (social-wiring
    puts operator-entered keys in `social_wiring.credentials`, Fernet-encrypted
    via the seed `token_store`). Without this seam, only the code paths that
    call the product's own resolver see those keys — and the paths that go
    through `resolve_credential` do not. That split is a FALSE GREEN of the
    worst shape: a pre-flight check reads the product store and passes, then
    the real call resolves through this chain, finds nothing, and fails. The
    operator sees "key configured" and a failure in the same breath.

    Registering here closes it at the root instead of at each call site —
    which matters because the call sites are not enumerable: `chat_completion`
    reaches keys through `LLMConfig.key_provider`, while the document
    transcriber calls `resolve_credential` directly, and the next consumer
    will pick whichever it likes.

    CONTRACT
    --------
    - `fn(key, org_id) -> value | None`. It MUST NOT call `resolve_credential`
      (that recurses); pass a store-only reader.
    - Registering `None` removes the override — behaviour is then byte-identical
      to before this seam existed, which is what every product that does not
      opt in continues to get.
    - A raising override does NOT take resolution down: the failure is logged
      at WARNING (loud, named — an encryption-key rotation gap must not be
      mistaken for "no key configured") and the chain continues to tier 1.
    """
    global _override
    _override = fn
    invalidate_credential_cache()


def resolve_credential(key: str, org_id: Optional[str] = None) -> Optional[str]:
    """Resolve a credential value through the tier chain.

    Args:
        key: Lowercase setting key (e.g. "openai_api_key", "resend_api_key").
             Must match the `key` column in `org_settings` / `platform_settings`.
             The env-var fallback uses `key.upper()`.
        org_id: Organization ID for tier-1 lookup. If None, tier 1 is skipped
                and resolution starts at tier 2.

    Returns:
        The resolved value (first non-empty match), or None if no tier has it.

    Tiers 0-2 (override / `org_settings` / `platform_settings`) are cached for `CREDENTIAL_CACHE_TTL_S`; the
    env tier is always read live (it is free, and a cached env value would outlive a changed environment).
    A tier that FAILED to read is never cached — "unknown" must not be remembered as "unset".
    """
    db = _get_public_client()
    override = _override
    # The client and the override are part of the key (and held by the entry, so their ids cannot be reused while
    # it lives): a test that swaps either can never read another test's answer.
    cache_key = (key, org_id, id(db), id(override))

    def _load() -> tuple:
        value, cacheable = _resolve_stored(key, org_id, db, override)
        return (db, override, value, cacheable)

    entry = _cache.get(cache_key, _load)
    if not entry[3]:
        _cache.invalidate(cache_key)  # a tier failed to read: retried on the next call, never remembered
    value = entry[2]
    if value:
        return value
    # Tier 3 — environment variable
    return os.environ.get(key.upper()) or None


def _resolve_stored(key: str, org_id: Optional[str], db, override) -> tuple[Optional[str], bool]:
    """Tiers 0-2. Returns ``(value, cacheable)``; ``cacheable`` is False when any tier raised."""
    cacheable = True
    skip_org_tiers = False
    if org_id and is_llm_api_key(key):
        allowed, ok = _org_may_use_own_llm_keys(str(org_id), db)
        cacheable = cacheable and ok
        skip_org_tiers = not allowed
        if skip_org_tiers and (str(org_id), key) not in _ignored_logged:
            _ignored_logged.add((str(org_id), key))
            logger.info(
                "LLM key %s: org %s is a client org — its own key (product store / org_settings) is not "
                "honoured; resolving from the platform key (platform_settings -> env).", key, org_id,
            )
    # Tier 0 — product-local store, when one is registered. See
    # `register_credential_override`. Absent an override this is a single
    # `is None` test and the chain below is unchanged.
    if override is not None and not skip_org_tiers:
        try:
            value = override(key, org_id)
        except Exception as exc:
            cacheable = False
            logger.warning(
                "credential override failed for %s (org=%s): %s — falling "
                "through to org_settings. This is NOT the same as 'no key "
                "configured'; check ENCRYPTION_KEY and the product store.",
                key, org_id, exc,
            )
        else:
            if value:
                return value, True

    # Tier 1 — org_settings (per-org override)
    if org_id and db is not None and not skip_org_tiers:
        try:
            result = (
                db.table("org_settings")
                .select("value")
                .eq("org_id", org_id)
                .eq("key", key)
                .execute()
            )
            if result.data and result.data[0].get("value"):
                return result.data[0]["value"], cacheable
        except Exception as exc:
            cacheable = False
            logger.debug("org_settings lookup failed for %s: %s", key, exc)

    # Tier 2 — platform_settings (NoctusAI global default)
    if db is not None:
        try:
            result = (
                db.table("platform_settings")
                .select("value")
                .eq("key", key)
                .execute()
            )
            if result.data and result.data[0].get("value"):
                return result.data[0]["value"], cacheable
        except Exception as exc:
            cacheable = False
            logger.debug("platform_settings lookup failed for %s: %s", key, exc)
    return None, cacheable


def resolve_org_credential(key: str, org_id: Optional[str]) -> Optional[str]:
    """Resolve ``key`` from THIS org's ``org_settings`` row ONLY.

    The strict, fail-closed sibling of :func:`resolve_credential` for
    callers that must never spend someone else's key (B1 of the Lais
    contract: a lead turn of org A must not run on the platform's or
    another tenant's credential). It skips tier 0 (the product override),
    tier 2 (``platform_settings``) and tier 3 (env) by construction — a
    miss is ``None``, never a fallback. No ``org_id`` ⇒ ``None``.
    """
    if not org_id:
        return None
    db = _get_public_client()
    if db is None:
        return None
    if is_llm_api_key(key) and not _org_may_use_own_llm_keys(str(org_id), db)[0]:
        return None  # client orgs have no key of their own for LLM vendors (module docstring)
    try:
        result = (
            db.table("org_settings")
            .select("value")
            .eq("org_id", org_id)
            .eq("key", key)
            .execute()
        )
    except Exception as exc:
        logger.warning("org_settings lookup failed for %s (org=%s): %s", key, org_id, exc)
        return None
    if result.data and result.data[0].get("value"):
        return result.data[0]["value"]
    return None


def _reset_for_testing() -> None:
    """Test-only hook to clear module-level state between test cases."""
    global _config, _public_client, _override
    _ignored_logged.clear()
    _config = None
    _public_client = None
    _override = None
    invalidate_credential_cache()
