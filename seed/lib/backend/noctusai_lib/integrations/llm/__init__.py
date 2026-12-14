"""
NoctusAI shared LLM client.

All products access LLMs exclusively through this module. No product code
imports `openai`, `anthropic`, or `google-genai` directly — those
live behind the `LLMProvider` Protocol in
`noctusai_lib.integrations.llm.providers`.

Usage at product startup (main.py):

    from noctusai_lib.config.credentials import configure_credentials, resolve_credential
    from noctusai_lib.integrations.llm import LLMConfig

    configure_credentials(
        supabase_url=settings.supabase_url,
        supabase_anon_key=settings.supabase_anon_key,
        supabase_service_role_key=settings.supabase_service_role_key,
    )

    llm_config = LLMConfig(
        key_provider=lambda provider, org_id=None: resolve_credential(
            f"{provider}_api_key", org_id
        ),
        default_provider="openai",
        default_chat_model="gpt-4o-mini",
    )

    app = create_product_app(..., llm_config=llm_config)

Usage in services (Phase 4 wires these entry points):

    from . import chat_completion, generate_embedding, build_cached_messages

    summary = await chat_completion(
        messages=build_cached_messages(SYSTEM_PROMPT, user_text),
        model="gpt-4o",
        org_id=user.org_id,
    )
"""
from .audio import transcribe_audio
from .cache import (
    CacheBackend,
    InMemoryCacheBackend,
    build_cache_key,
)
from .chat import (
    build_cached_messages,
    chat_completion,
    chat_completion_stream,
)
from .chat_usage import ChatCompletionResult, ChatUsage, chat_completion_with_usage
from .client import (
    configure_llm,
    get_llm_config,
    get_provider,
    resolve_api_key,
    shutdown_llm,
)
from .config import KeyProvider, LLMConfig
from .tool_calling import (
    ChatMessage,
    ChatToolsResponse,
    LLMUsage,
    ToolCall,
    ToolCallingNotImplemented,
    ToolResult,
    ToolSpec,
    chat_with_tools,
)
from .tool_loop import ToolLoopResult, run_tool_loop, run_tool_loop_sync
from .embeddings import generate_embedding, generate_embeddings_batch
from .provider_choice import resolve_llm_provider
from .vision import analyze_image, analyze_images
from .vision_types import VisionResult
from .stream_types import StreamOutcome
from .refusal import analyze_image_with_refusal_retry, looks_like_refusal
from .budget import (
    compute_spend_usd,
    compute_status as compute_budget_status,
    configure_budget_module,
    enforce_budget,
    enforce_credits,
    fetch_budget_brl,
    is_configured as is_budget_configured,
)
from .spend_ceiling import (
    InMemorySpendCeiling,
    SpendCeiling,
    SupabaseSpendCeiling,
    make_spend_ceiling,
)
from .spend_guard import (
    InMemorySpendWindowReader,
    SpendWindowReader,
    SupabaseSpendWindowReader,
    SurfaceLimit,
    configure_spend_guard,
    enforce_spend_guard,
    make_spend_window_reader,
)
from .model_policy import PURPOSES, resolve_model
from .tracing import (
    InMemorySpanSink,
    SpanSink,
    SupabaseSpanSink,
    configure_span_sink,
    make_span_sink,
    read_trace,
    record_guardrail_verdict,
    span,
)
from .exceptions import (
    LLMAPIError,
    ProviderQuotaExhausted,
    ProviderSpendCapReached,
    OrgSpendLimitReached,
    ProviderRateLimited,
    ProviderOverloaded,
    LLMOutputExhausted,
    LLMBudgetExceeded,
    LLMBudgetNotConfigured,
    LLMBudgetUnverifiable,
    LLMCreditsExhausted,
    LLMCreditsUnverifiable,
    SpendCeilingExceeded,
    SpendCeilingUnverifiable,
    LLMNotConfigured,
    ProviderNotImplemented,
)
from .models import (
    MODELS,
    ModelEntry,
    ModelKind,
    all_providers,
    base_models_for,
    is_priced,
    is_stub_model,
    models_for,
)
from .catalog_overrides import (
    InMemoryModelCatalogStore,
    ModelCatalogStore,
    ModelOverride,
    ModelOverrideConflict,
    SupabaseModelCatalogStore,
    clear_model_overrides,
    get_model_override,
    get_model_overrides,
    make_model_catalog_store,
    refresh_model_overrides,
    set_model_overrides,
)
from .credit_probe import (
    CreditProbe,
    CreditProbeResult,
    FakeCreditProbe,
    OpenAICreditProbe,
    classify_provider_failure,
    make_credit_probe,
)

# Side-effect import: populates the provider registry with openai, anthropic,
# and gemini. FakeProvider is available via `from .providers
# import FakeProvider` but NOT auto-registered (tests own the instance).
from . import providers as _providers  # noqa: F401
from .providers import FakeProvider
from .providers.base import LLMProvider
from .registry import (
    get_provider_class,
    list_providers,
    register,
)
from .usage import (
    InMemoryUsageSink,
    SupabaseUsageSink,
    UsageEvent,
    UsageSink,
    estimate_cost_usd,
    price_usage,
    record_usage,
    record_usage_sync,
)
from .attribution import (
    UsageAttribution,
    UsageAttributionMiddleware,
    current_attribution,
    llm_usage_context,
    set_default_product,
)
from .ledger import (
    CentralUsageSink,
    FanOutUsageSink,
    build_ai_usage_row,
    make_central_usage_sink,
)
from .ledger_read import AiUsageWindowTooLarge, aggregate_ai_usage, read_ai_usage_rows
from .inputs import (
    audio_bytes_to_named_buffer,
    image_bytes_to_data_url,
)

__all__ = [
    # Configuration
    "LLMConfig",
    "KeyProvider",
    "configure_llm",
    "get_llm_config",
    "get_provider",
    "resolve_api_key",
    "shutdown_llm",
    # Exceptions
    "LLMAPIError",
    "ProviderQuotaExhausted",
    "ProviderSpendCapReached",
    "OrgSpendLimitReached",
    "ProviderRateLimited",
    "ProviderOverloaded",
    "LLMOutputExhausted",
    "LLMBudgetExceeded",
    "LLMBudgetNotConfigured",
    "LLMBudgetUnverifiable",
    "LLMCreditsExhausted",
    "LLMCreditsUnverifiable",
    "SpendCeilingExceeded",
    "InMemorySpendCeiling",
    "SpendCeiling",
    "SupabaseSpendCeiling",
    "make_spend_ceiling",
    "InMemorySpendWindowReader",
    "SpendWindowReader",
    "SupabaseSpendWindowReader",
    "SurfaceLimit",
    "configure_spend_guard",
    "enforce_spend_guard",
    "make_spend_window_reader",
    "PURPOSES",
    "resolve_model",
    "InMemorySpanSink",
    "SpanSink",
    "SupabaseSpanSink",
    "configure_span_sink",
    "make_span_sink",
    "read_trace",
    "record_guardrail_verdict",
    "span",
    "SpendCeilingUnverifiable",
    "LLMNotConfigured",
    "ProviderNotImplemented",
    # Budget guardrails (Phase 18 X4)
    "compute_spend_usd",
    "compute_budget_status",
    "configure_budget_module",
    "enforce_budget",
    "enforce_credits",
    "fetch_budget_brl",
    "is_budget_configured",
    # Model catalog
    "MODELS",
    "ModelEntry",
    "ModelKind",
    "all_providers",
    "base_models_for",
    "is_priced",
    "is_stub_model",
    "models_for",
    # Operator overlay over the catalog (edicao-fotos W8)
    "InMemoryModelCatalogStore",
    "ModelCatalogStore",
    "ModelOverride",
    "ModelOverrideConflict",
    "SupabaseModelCatalogStore",
    "clear_model_overrides",
    "get_model_override",
    "get_model_overrides",
    "make_model_catalog_store",
    "refresh_model_overrides",
    "set_model_overrides",
    # Credential + credit probe (edicao-fotos W8)
    "CreditProbe",
    "CreditProbeResult",
    "FakeCreditProbe",
    "OpenAICreditProbe",
    "classify_provider_failure",
    "make_credit_probe",
    # Providers & registry
    "LLMProvider",
    "FakeProvider",
    "get_provider_class",
    "list_providers",
    "register",
    # High-level entry points (what product services call)
    "chat_completion",
    "chat_completion_stream",
    "chat_completion_with_usage",
    "ChatCompletionResult",
    "ChatUsage",
    # Provider-neutral tool calling (Lais S0)
    "chat_with_tools",
    "run_tool_loop",
    "run_tool_loop_sync",
    "ChatMessage",
    "ToolSpec",
    "ToolCall",
    "ToolResult",
    "LLMUsage",
    "ChatToolsResponse",
    "ToolLoopResult",
    "ToolCallingNotImplemented",
    "StreamOutcome",
    "build_cached_messages",
    "generate_embedding",
    "generate_embeddings_batch",
    "transcribe_audio",
    "analyze_image",
    "analyze_images",
    "VisionResult",
    "looks_like_refusal",
    "analyze_image_with_refusal_retry",
    "resolve_llm_provider",
    # Response cache (Phase 8)
    "CacheBackend",
    "InMemoryCacheBackend",
    "build_cache_key",
    # Usage accounting (Phase 15)
    "UsageEvent",
    "UsageSink",
    "InMemoryUsageSink",
    "SupabaseUsageSink",
    "estimate_cost_usd",
    "price_usage",
    "record_usage",
    "record_usage_sync",
    # Central AI-usage ledger + attribution (D25 — public.ai_usage)
    "UsageAttribution",
    "UsageAttributionMiddleware",
    "current_attribution",
    "llm_usage_context",
    "set_default_product",
    "CentralUsageSink",
    "FanOutUsageSink",
    "build_ai_usage_row",
    "make_central_usage_sink",
    "AiUsageWindowTooLarge",
    "aggregate_ai_usage",
    "read_ai_usage_rows",
    # Input-shape helpers (vision data URLs, audio buffers)
    "image_bytes_to_data_url",
    "audio_bytes_to_named_buffer",
]
