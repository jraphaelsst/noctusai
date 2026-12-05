"""
Base application settings shared by all NoctusAI backends.

Each product extends BaseAppSettings with product-specific fields
(e.g., openai_api_key for ERP, stripe keys for Core). The base
contains only the fields that every backend needs.
"""
from __future__ import annotations

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import SecretStr, field_validator


NO_ENV_FILE_VAR = "NOCTUS_SETTINGS_NO_ENV_FILE"
_TRUTHY = {"1", "true", "yes", "on"}


class BaseAppSettings(BaseSettings):
    """
    Shared settings base for all NoctusAI backends.

    Product backends create their own Settings(BaseAppSettings) and
    add product-specific fields. The env_file path and Config class
    must be set by the product since each backend resolves the root
    .env from a different __file__ location.
    """

    @classmethod
    def settings_customise_sources(
        cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings,
    ):
        """Declared seam: ``NOCTUS_SETTINGS_NO_ENV_FILE=1`` drops the ``.env``
        source so settings resolve from the process env + explicit kwargs only.

        The seed pytest plugin sets it for every test session: a hermetic test
        must never inherit credentials from a tree-root ``.env`` (2026-10-09
        incident: a primary ``.env`` with prod creds reached settings via the
        file even though ``os.environ`` was clean). An env_file passed
        EXPLICITLY (``Settings(_env_file=tmp)``) differs from the class
        ``model_config`` one and is kept.
        """
        sources = [init_settings, env_settings, dotenv_settings, file_secret_settings]
        if os.environ.get(NO_ENV_FILE_VAR, "").strip().lower() in _TRUTHY:
            declared = settings_cls.model_config.get("env_file")
            if getattr(dotenv_settings, "env_file", declared) == declared:
                sources.remove(dotenv_settings)
        return tuple(sources)

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    # Seconds a VERIFIED Supabase access token is trusted without re-asking
    # Supabase Auth (default 30; 0 disables). A session revoked in Supabase can
    # keep working up to this long on a process that already cached it — the
    # owner-accepted trade-off (2026-10-21). KB § PATTERNS/backend/request-path-latency.md
    auth_token_cache_ttl_seconds: int = 30
    # SSO lifecycle S2: product-session registry mode, off|observe|enforce (env
    # SSO_PRODUCT_SESSION_MODE). `enforce` is refused at startup until slice S8.
    # See noctusai_lib.api.auth.session_audience.
    sso_product_session_mode: str = "observe"

    # JWT / SSO
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    # Key for the audit trail's HASH of phone-derived path params (a WhatsApp `chat_id`): `audit_logs.path_params` stores
    # `chat:<hmac>` instead of the number (data-retention gap L5). Empty -> derived from `jwt_secret` under a fixed label.
    audit_pii_hash_key: str = ""
    # Optional dedicated signing secret for SSO bridge tokens (core-only).
    # When set, SSO tokens are signed with this secret instead of jwt_secret,
    # decoupling bridge-token signing from per-product session signing.
    # A leaked product jwt_secret cannot forge SSO identities when this is set.
    # Empty default → falls back to jwt_secret (zero-config back-compat).
    sso_jwt_secret: str = ""

    # App
    cors_origins: str = "http://localhost:5173,http://localhost:8080,http://localhost:3000"
    debug: bool = False

    # Observability (optional — graceful degradation if not set)
    sentry_dsn: Optional[str] = None
    redis_url: Optional[str] = None
    # Redis auth (seed seam: `noctusai_lib.integrations.redis`). Declared here
    # for discoverability/validation; the seam itself resolves REDIS_USERNAME /
    # REDIS_PASSWORD / REDIS_REQUIRE_AUTH from the process env (creds embedded
    # in `redis_url` win). `redis_require_auth=True` => fail-closed when no
    # credentials resolve (turn on in prod after the Redis ACL rollout).
    redis_username: Optional[str] = None
    redis_password: Optional[SecretStr] = None
    redis_require_auth: bool = False

    # App-held Fernet key (44 url-safe-base64 chars, from `generate_key()`)
    # used to encrypt auth-session tokens AT REST in the shared fleet Redis
    # (SEC-3 of the httpOnly-cookie-session roadmap). The Supabase refresh
    # token is a long-lived full-impersonation credential; storing it
    # plaintext in a Redis shared with the LLM cache + rate-limiter means a
    # single Redis read harvests every user's credential. When set, the
    # RedisSessionStore encrypts `refresh_token` + cached `access_token`
    # before write and decrypts on read; when empty, tokens are stored
    # plaintext (acceptable ONLY for the in-memory FakeSessionStore / local
    # dev with no real refresh tokens — the factory refuses a Redis store
    # without a key when `require_encryption` is set). Store OUT-OF-BAND
    # from Redis (env var `REDIS_SESSION_ENCRYPTION_KEY` / secret manager);
    # rotate via `MultiKeyDecryptor`. Named `redis_*` (not just
    # `session_*`) to disambiguate from the sibling app-config/credential
    # at-rest `ENCRYPTION_KEY` in `security/app_config.py` — the two are
    # unrelated and are routinely confused.
    redis_session_encryption_key: str = ""

    # LEGACY per-schema LLM usage copy (Phase 15). Since D25 every product
    # writes the central `public.ai_usage` ledger unconditionally; this flag
    # only keeps the old `<schema>.llm_usage` copy alongside it.
    # (retirement tracked at the marker in noctusai_seed/llm_defaults.py).
    # LLM usage tracking (Phase 15) — opt-in per product via env var.
    # When true, create_product_app() constructs a SupabaseUsageSink that
    # writes every `UsageEvent` to `<schema>.llm_usage`.
    llm_usage_tracking: bool = False
    # Set True ONLY when this product's `<schema>.llm_usage` table was
    # created from the WIDE `llm_usage.sql.template` shape (image_input_
    # tokens / image_output_tokens / model_version / batch columns present
    # — social-wiring's `122_llm_usage.sql` is the first instance). No-op
    # when `llm_usage_tracking` is False. See `SupabaseUsageSink.
    # supports_image_columns` docstring for the narrow-vs-wide history.
    llm_usage_wide_columns: bool = False

    # ONE rolling-24h spend ceiling (USD, per org) shared by every mechanism that spends on an org's behalf
    # (eval runs, mecanismo runs, the improver loop...) -- `integrations/llm/spend_ceiling.py`. Owner 2026-11-09: $10.
    # `DAILY_SPEND_CEILING_USD` env override.
    daily_spend_ceiling_usd: float = 10.0

    # Pagination defaults
    default_page_size: int = 50
    max_page_size: int = 200

    @property
    def cors_origins_list(self) -> list[str]:
        """Resolve `cors_origins` into a concrete list of origin strings.

        Recognized forms (checked in order):

        - ``"*"``                          → ``["*"]`` (legacy; only valid
          when ``allow_credentials`` is OFF — see MDN auth-replay
          anti-pattern).
        - ``"@registry:all"``              → every product frontend from
          ``start.sh PRODUCTS`` + localhost alts. SSO-bridge shape.
        - ``"@registry:own:<slug>"``       → that product's frontend +
          localhost alts. Single-product shape.
        - plain comma-separated string     → ``[s.strip() for s in split(",")]``.
          NOTE: this keeps empty items (``"a,"`` → ``["a", ""]``) — this is
          NOT the shared :func:`noctusai_lib.config.csv_settings.
          parse_csv_setting` helper (which drops empties), by deliberate
          choice: CORS is a fleet-wide, live surface, and switching this
          branch onto the drop-empties helper would be a silent behaviour
          change here, not a pure extraction. See
          :mod:`noctusai_lib.config.csv_settings` for the shared idiom
          every OTHER comma-separated setting should use instead.

        See :mod:`noctusai_lib.config.cors_registry`.
        """
        raw = self.cors_origins
        if raw == "*":
            return ["*"]
        if raw.startswith("@registry:"):
            # Lazy import — keeps the public surface of `noctusai_lib.config`
            # narrow and avoids a circular hop during settings bootstrap.
            from noctusai_lib.config.cors_registry import derive_cors_origins

            spec = raw.split(":", 2)  # ["@registry", "<mode>", "<slug?>"]
            mode = spec[1] if len(spec) >= 2 else ""
            if mode == "all":
                return derive_cors_origins(include_all_frontends=True)
            if mode == "own" and len(spec) == 3 and spec[2]:
                return derive_cors_origins(
                    include_all_frontends=False,
                    own_slug=spec[2],
                )
            # Unknown sentinel — fall back to localhost alts only (no crash).
            return derive_cors_origins(
                include_all_frontends=False,
                own_slug=None,
            )
        return [origin.strip() for origin in raw.split(",")]

    @property
    def is_production(self) -> bool:
        return not self.debug
