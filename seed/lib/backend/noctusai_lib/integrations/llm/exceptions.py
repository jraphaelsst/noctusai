"""
Typed exceptions for the NoctusAI LLM layer.

All three subclass `AppException`, so the framework's exception handler
auto-formats them into standardized JSON error responses with Portuguese
messages and proper HTTP status codes.
"""
from __future__ import annotations

from typing import Optional

from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.not_configured import IntegrationNotConfigured


class LLMNotConfigured(AppException, IntegrationNotConfigured):
    """The resolved API key for the requested provider is empty/missing.

    Raised when `key_provider(provider, org_id)` returns None after checking
    all three tiers (org_settings, platform_settings, env). User-facing
    Portuguese message guides the user to the Core API Keys settings page.
    """

    def __init__(self, provider: str, message: Optional[str] = None):
        super().__init__(
            code="LLM_NOT_CONFIGURED",
            message=message or (
                f"{provider.capitalize()} API Key não configurada. "
                "Acesse Configurações > Chaves de API para configurar."
            ),
            status_code=400,
            details={"provider": provider},
        )


class LLMAPIError(AppException):
    """Downstream error from an LLM provider's API (rate-limit, timeout, etc.).

    Wraps the provider's original error message. Use `status_code=502` by
    default (Bad Gateway — upstream service failed) so callers can distinguish
    "our code is broken" (500) from "the provider returned an error" (502).
    """

    #: Whether repeating the same call can succeed. Conservative default: a
    #: provider error is not retried unless the subclass says it is transient.
    retryable: bool = False

    def __init__(self, provider: str, message: str, status_code: int = 502):
        super().__init__(
            code="LLM_API_ERROR",
            message=f"Erro na API {provider.capitalize()}: {message}",
            status_code=status_code,
            details={"provider": provider},
        )


class ProviderQuotaExhausted(LLMAPIError):
    """The provider account has no credit/quota left (billing, NOT a rate limit).

    OpenAI answers this with HTTP 429 `insufficient_quota`, which looks like a
    rate limit but is permanent until someone tops up the account: retrying it
    only burns time (the 2026-10-09 incident: 119 identical failures, 271-346 s
    inside a git hook). Subclasses `LLMAPIError` so existing handlers still
    catch it, but it is NEVER retried and batch callers abort on the first one.
    Status 503: the upstream capability is unavailable, not our code.
    """

    def __init__(self, provider: str, message: str = ""):
        super().__init__(provider, message or "cota/créditos esgotados", status_code=503)
        self.code = "LLM_QUOTA_EXHAUSTED"
        self.message = (
            f"Créditos da API {provider.capitalize()} esgotados. "
            "Recarregue a conta do provedor ou troque a chave em Configurações."
        )
        self.args = (self.message,)


class ProviderSpendCapReached(ProviderQuotaExhausted):
    """Anthropic's own tier spend cap (HTTP 429 `rate_limit_error` with
    `error.details.error_code == "enforced_spend_limit_reached"`).

    Looks like a rate limit, is not: no `retry-after`, and every retry (the
    SDK's included) fails until the vendor restores access (the first of the
    next month UTC, or a tier raise). Never retried; subclasses
    `ProviderQuotaExhausted` so the existing "stop the batch" handlers apply.
    """

    retryable = False

    def __init__(self, provider: str, message: str = ""):
        super().__init__(provider, message)
        self.code = "LLM_SPEND_CAP_REACHED"
        self.message = (
            f"Limite mensal de gasto da API {provider.capitalize()} atingido (teto do plano). "
            "O acesso volta quando o provedor reabrir o ciclo ou subir o teto."
        )
        self.args = (self.message,)


class OrgSpendLimitReached(ProviderQuotaExhausted):
    """The spend limit WE set on the provider org/workspace (HTTP 400
    `invalid_request_error`, "You have reached your specified ... API usage
    limits"). Our own guard, not the vendor's cap: raise or remove the limit in
    the provider console. Never retried."""

    retryable = False

    def __init__(self, provider: str, message: str = ""):
        super().__init__(provider, message)
        self.code = "LLM_ORG_SPEND_LIMIT_REACHED"
        self.message = (
            f"Limite de gasto definido na conta {provider.capitalize()} atingido. "
            "Aumente ou remova o limite no console do provedor."
        )
        self.args = (self.message,)


class ProviderRateLimited(LLMAPIError):
    """An ordinary provider rate limit (HTTP 429, including the ramp limit):
    transient, retryable. `retry_after` is the provider's `retry-after` in
    seconds when it sent one (None = back off on your own schedule)."""

    retryable = True

    def __init__(self, provider: str, message: str = "", retry_after: Optional[float] = None):
        super().__init__(provider, message or "limite de requisições atingido", status_code=429)
        self.code = "LLM_RATE_LIMITED"
        self.retry_after = retry_after
        self.details = {"provider": provider, "retry_after": retry_after}


class ProviderOverloaded(LLMAPIError):
    """The provider is temporarily overloaded (HTTP 529 `overloaded_error`):
    transient, retryable with backoff. Status 503 — upstream capacity, not
    our code."""

    retryable = True

    def __init__(self, provider: str, message: str = ""):
        super().__init__(provider, message or "provedor sobrecarregado", status_code=503)
        self.code = "LLM_PROVIDER_OVERLOADED"


class LLMOutputExhausted(LLMAPIError):
    """The reply spent every output token and produced NO text (all of it went to reasoning/thinking).

    Current Claude models run adaptive thinking when `thinking` is omitted; thinking blocks carry no `.text`, so a
    call that burns the whole `max_tokens` budget thinking used to come back as `""` with no error. Raised by the
    provider AFTER the usage was recorded (the spend is metered), carrying the token counts so a caller can charge
    the call. Subclasses `LLMAPIError` so generic handlers still catch it; it is never retried (same input, same
    outcome) -- lower `effort` or raise `max_tokens`.
    """

    def __init__(self, provider: str, *, model: str = "", prompt_tokens: Optional[int] = None,
                 completion_tokens: Optional[int] = None):
        super().__init__(provider, "a resposta esgotou o limite de tokens no raciocínio, sem texto", status_code=502)
        self.code = "LLM_OUTPUT_EXHAUSTED"
        self.model = model
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.details = {"provider": provider, "model": model, "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens}


class LLMBudgetExceeded(AppException):
    """The org's monthly LLM budget has been exhausted.

    Raised by `noctusai_lib.llm.budget.enforce_budget` BEFORE provider
    dispatch when current-month spend ≥ 100% of the configured monthly
    budget (`org_settings` key `monthly_llm_budget_brl`). Soft-warn
    threshold (80%) only logs and does not raise.

    Status code 429 (Too Many Requests) — closest match for "rate-limited
    by your own admin policy". Service code can `except LLMBudgetExceeded`
    and degrade gracefully (return cached value, fallback string, etc.).
    """

    def __init__(self, org_id: Optional[str], spent_brl: float, budget_brl: float):
        super().__init__(
            code="LLM_BUDGET_EXCEEDED",
            message=(
                f"Orçamento mensal de IA atingido (R$ {spent_brl:.2f} / "
                f"R$ {budget_brl:.2f}). Aumente o orçamento em Configurações "
                "ou aguarde o próximo ciclo mensal."
            ),
            status_code=429,
            details={
                "org_id": org_id,
                "spent_brl": round(spent_brl, 2),
                "budget_brl": round(budget_brl, 2),
            },
        )


class LLMCreditsExhausted(AppException):
    """The org's PREPAID AI credit wallet is at/below its overdraft floor.

    Raised by `noctusai_lib.integrations.llm.budget.enforce_budget` BEFORE
    provider dispatch (core migration 093, `public.credit_wallets`). HTTP 402
    Payment Required: the org must buy credits (core `/creditos`). Orgs without
    a wallet, `byok` and `postpaid_trusted` wallets are never refused.
    """

    def __init__(self, org_id: Optional[str], balance_credits: float, overdraft_limit_credits: float):
        super().__init__(
            code="LLM_CREDITS_EXHAUSTED",
            message=(
                "Créditos de IA esgotados para esta organização. "
                "Recarregue em Créditos e uso para continuar usando a IA."
            ),
            status_code=402,
            details={
                "org_id": org_id,
                "balance_credits": round(balance_credits, 6),
                "overdraft_limit_credits": round(overdraft_limit_credits, 6),
            },
        )


class LLMCreditsUnverifiable(AppException):
    """The credit wallet of an org that is (or may be) PREPAID could not be read.

    Fail CLOSED: a prepaid org's AI is never served on an unknown balance.
    HTTP 503 — the guard is temporarily unable to verify, not "no credit".
    """

    def __init__(self, org_id: Optional[str], detail: str):
        super().__init__(
            code="LLM_CREDITS_UNVERIFIABLE",
            message=(
                "Não foi possível verificar o saldo de créditos de IA agora. "
                "Tente novamente em instantes."
            ),
            status_code=503,
            details={"org_id": org_id, "detail": detail[:300]},
        )


class SpendCeilingExceeded(AppException):
    """Reserving this spend would cross the org's shared rolling-window ceiling
    (`integrations.llm.spend_ceiling`). HTTP 429; ``details`` carries amounts only."""

    def __init__(self, ceiling_key: str, org_id: Optional[str], spent_usd: float, requested_usd: float, ceiling_usd: float):
        super().__init__(
            code="SPEND_CEILING_EXCEEDED",
            message="Limite diário de custo atingido para esta organização. Tente novamente mais tarde.",
            status_code=429,
            details={
                "ceiling_key": ceiling_key,
                "org_id": org_id,
                "spent_usd": round(spent_usd, 6),
                "requested_usd": round(requested_usd, 6),
                "ceiling_usd": round(ceiling_usd, 6),
            },
        )


class SpendCeilingUnverifiable(AppException):
    """The spend ceiling could not be checked. Fail CLOSED: no reservation is granted on an unknown total.
    HTTP 503 — the guard is temporarily unable to verify, not "limit reached"."""

    def __init__(self, ceiling_key: str, org_id: Optional[str], detail: str):
        super().__init__(
            code="SPEND_CEILING_UNVERIFIABLE",
            message="Não foi possível verificar o limite diário de custo agora. Tente novamente em instantes.",
            status_code=503,
            details={"ceiling_key": ceiling_key, "org_id": org_id, "detail": detail[:300]},
        )


class LLMBudgetUnverifiable(AppException):
    """The org's monthly budget / month-to-date spend could not be read and this process holds no usable
    last-known value (`budget._degraded_status`). Fail CLOSED and LOUD -- an unknown budget is never served as
    "no budget". HTTP 503: the guard is temporarily unable to verify, not "budget exhausted"."""

    def __init__(self, org_id: Optional[str], detail: str):
        super().__init__(
            code="LLM_BUDGET_UNVERIFIABLE",
            message=(
                "Não foi possível verificar o orçamento de IA agora. "
                "Tente novamente em instantes."
            ),
            status_code=503,
            details={"org_id": org_id, "detail": detail[:300]},
        )


class LLMBudgetNotConfigured(AppException, IntegrationNotConfigured):
    """The budget guard cannot read its own storage (`public.org_settings`).

    A CONFIGURATION error (the table is missing / not exposed through
    PostgREST), not "no budget set": treating it as the latter turned every
    LLM call into a swallowed per-call warning in prod (social-wiring,
    2026-10, PGRST205 on `social_wiring.org_settings`). Raised by
    `noctusai_lib.integrations.llm.budget` so the break is loud; the first
    occurrence per process is also logged at ERROR.
    """

    def __init__(self, detail: str):
        super().__init__(
            code="LLM_BUDGET_NOT_CONFIGURED",
            message=(
                "Guarda de orçamento de IA mal configurada: não foi possível "
                "ler public.org_settings (tabela ausente ou não exposta). "
                f"Detalhe: {detail}"
            ),
            status_code=503,
            details={"detail": detail},
        )


class ProviderNotImplemented(AppException):
    """A stub provider's method was called outside UI-development mode.

    Anthropic and Gemini providers are stubs today — they refuse to serve
    responses unless `NOCTUSAI_ALLOW_STUB_PROVIDERS=1` is set in the
    environment. This prevents a stub from accidentally handling real
    production traffic.

    Status code 501 (Not Implemented) makes the nature of the failure obvious
    in server logs and API clients.
    """

    def __init__(self, provider: str):
        super().__init__(
            code="PROVIDER_NOT_IMPLEMENTED",
            message=(
                f"{provider.capitalize()} provider is a stub and not yet wired to "
                "the real SDK. Set NOCTUSAI_ALLOW_STUB_PROVIDERS=1 for "
                "UI-development mode, or implement the real provider."
            ),
            status_code=501,
            details={"provider": provider},
        )
