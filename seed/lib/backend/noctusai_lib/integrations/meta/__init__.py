"""Meta (Facebook + Instagram) Graph API adapter — canonical
Protocol + Fake + Real(OAuth, dual-auth) + factory + introspection seam.

Lifted into seed 2026-05-16 by `projects/social-wiring-absorption/`
Wave 1.E4 from the live-validated `noctusai-youtube-crawler`
`feat/meta-integrations` + `integration/oauth-discovery` branches
(end-to-end validated against a real One Consultoria FB Page + IG
account). Sibling to `google_calendar/`, `google_maps/`,
`google_drive/`, `vista/`. First Meta-side surface in noc.

**What ships:**
- Value objects: `FacebookPage`, `InstagramAccount`, `FacebookPost`,
  `InstagramMedia`, `PostInsights`, `MetaConnectionStatus`,
  `PublishedPost`, `PublishedMedia`, `MediaProcessingStatus`,
  `AdCampaign`, `AdAccount`, `AdSet`, `Ad`, `AdCreative`, `AdInsights`,
  `AdInsightsRow`, `AdInsightsSeries`, `AdAnalyticsRow` (+ `ActionValue`,
  `AdResult`, `VideoMetrics`), `AdActivity`, `InstagramComment`,
  `FacebookComment`, `Conversation`, `DirectMessage`, `LeadgenForm`,
  `LeadgenQuestion`, `Lead`, `LeadFieldEntry`, `PageSubscription`,
  `LeadgenEvent` (the webhook-parsed shape — see `leadgen_webhook`
  below).
- Contract: `MetaAdapter` (Protocol) — read surface + ads-read surface
  (list ad accounts/campaigns/sets/ads, multi-row `ad_insights_series`
  with `actions`/`action_values` conversion metrics, account-edge
  `ad_account_insights` with the retention fields — consumed by the pure
  `ads_kpis` engine — ad-account change
  log via `list_activities`) + lead-ads read/webhook surface
  (`list_leadgen_forms` / `get_leadgen_form` / `list_leads` /
  `get_lead` / `subscribe_page_to_leadgen` /
  `list_page_subscribed_apps` / `unsubscribe_page_from_leadgen`) +
  write/ads surface (publish FB post / IG media / IG carousel / IG
  Reel / FB video+Reel / ads-management create/update graph) +
  comments/DMs/Stories surface (IG comment list/reply/hide/delete, IG
  Direct conversations/messages/send, IG Stories publish, FB comment
  list/reply/hide/delete). Video / Reel publish uses the asynchronous
  resumable-upload + processing-status poll contract
  (`poll_media_status`), distinct from the synchronous image flow but
  with the same typed error model.
- `leadgen_webhook` module — pure functions, zero IO:
  `parse_leadgen_webhook(payload) -> list[LeadgenEvent]` (batched
  `entry[]`×`changes[]`-safe) + `leadgen_challenge_response(...)` (the
  `GET /webhooks` verification handshake, constant-time compare).
- `FakeMetaAdapter` — deterministic in-memory; dev/test default.
- `MetaOAuthAdapter` — live Graph, **dual auth**: System User Token
  (production; required for Business-Portfolio-owned assets) →
  OAuth credential-store fallback (end-user path). `auth_mode`
  discriminator surfaced on `status()`.
- `MetaCredentialResolver` Protocol + `OAuthMetaCredentials` —
  product-injected per-tenant OAuth token lookup (mirrors
  `CalendarCredentialResolver`).
- Pure mappers + `parse_graph_datetime` (handles `+0000` offset).
- `MetaGraphError` (`is_auth_error` / `is_rate_limited`).
- Scope auto-discovery: `META_KITCHEN_SINK_SCOPES`,
  `resolve_oauth_scopes`, `discover_app_permissions`.
- `make_meta_router(...)` — `/api/meta/{status,scopes}` seam.

**Default factory** (`get_meta_adapter`): selection priority
`system_user` → `user_oauth` → `Fake`:
- `system_user_token` set → `MetaOAuthAdapter` (`auth_mode="system_user"`).
  No `org_id` / resolver needed (token is workspace-global).
- resolver present AND `resolver.get_credentials(org_id)` non-None →
  `MetaOAuthAdapter` (`auth_mode="user_oauth"`).
- neither → `FakeMetaAdapter` (safe dev/test fallback).

Posting (FB Page post, IG publish) and ads (campaign listing + ad
insights) **SHIP** — added additively to the Protocol + Real + Fake;
pre-existing read-only callers are unaffected. **Production needs the
write scopes (`pages_manage_posts`, `instagram_content_publish`) and
ads scopes (`ads_read`) approved through Meta App Review**: when the
active token lacks a gated scope the live adapter raises
`MetaGraphError` with `requires_app_review` true — never a silent or
faked success. The App Review is a deployment-activation gate, not a
reason to defer the code (mirrors `youtube.upload_video` shipping
real code behind a credential gate). Full ads *management* (campaign
create / update) is a separate follow-up.

Lead-ads webhook surface **SHIPS**: `leadgen_webhook.
parse_leadgen_webhook` parses a (batched) `POST /webhooks` delivery
into `LeadgenEvent`s (the webhook carries ONLY a `leadgen_id`, never
PII); `leadgen_challenge_response` answers the `GET /webhooks`
verification handshake (constant-time token compare). The receiver
then calls back via `MetaAdapter.get_lead(leadgen_id)` for the actual
record, and manages the Page-level subscription via
`subscribe_page_to_leadgen` / `list_page_subscribed_apps` /
`unsubscribe_page_from_leadgen`. TikTok is a separate future module
(`integrations/tiktok/`).

OAuth start/callback is the generic `noctusai_lib.security.oauth`
router's job (consumed as-is — this package does not duplicate the
dance; it ships only the read-only introspection seam).
"""

from noctusai_lib.integrations.meta._meta_api import (
    BusinessDiscoveryNotFound,
    IG_AUTHORIZE_BASE,
    IG_CODE_EXCHANGE_BASE,
    IG_GRAPH_BASE,
    META_KITCHEN_SINK_SCOPES,
    IgLongToken,
    IgShortToken,
    MetaGraphError,
    MetaPagingTruncated,
    build_ig_authorize_url,
    discover_app_permissions,
    exchange_code_for_token,
    exchange_code_for_token_bundle,
    exchange_for_long_lived,
    exchange_for_long_lived_bundle,
    exchange_ig_code_for_token,
    exchange_ig_for_long_lived,
    poll_media_status,
    resolve_oauth_scopes,
)
from noctusai_lib.integrations.meta.credentials import (
    MetaCredentialResolver,
    OAuthMetaCredentials,
)
from noctusai_lib.integrations.meta.fake_adapter import FakeMetaAdapter
from noctusai_lib.integrations.meta.instagram_insights import (
    IG_MEDIA_METRICS_BY_PRODUCT_TYPE,
    IG_USER_TOTAL_VALUE_METRICS,
    IgMediaItem,
    IgMediaPage,
    IgMetricsResult,
    IgProfile,
    IgUserInsights,
    effective_product_type,
    media_metrics_for,
)
from noctusai_lib.integrations.meta.instagram_login_adapter import (
    FakeInstagramLoginAdapter,
    InstagramLoginAdapter,
    InstagramLoginInsightsAdapter,
    InstagramLoginMessagingAdapter,
    InstagramLoginOAuthAdapter,
    get_instagram_login_adapter,
)
from noctusai_lib.integrations.meta.leadgen_webhook import (
    LeadgenEvent,
    LeadgenUpdateEvent,
    leadgen_challenge_response,
    parse_leadgen_update_webhook,
    parse_leadgen_webhook,
)
from noctusai_lib.integrations.meta.mappers import (
    BUSINESS_DISCOVERY_MEDIA_FIELDS,
    ad_account_from_body,
    ad_activity_from_body,
    ad_from_body,
    ad_analytics_row_from_body,
    ad_insights_row_from_body,
    ad_set_from_body,
    conversation_from_body,
    direct_message_from_body,
    facebook_comment_from_body,
    ig_account_from_body,
    ig_media_from_body,
    instagram_comment_from_body,
    insights_from_body,
    page_from_body,
    page_subscription_from_body,
    parse_graph_datetime,
    post_from_body,
)
from noctusai_lib.integrations.meta.router import make_meta_router
from noctusai_lib.integrations.meta.types import (
    BusinessDiscoveryMedia,
    BusinessDiscoveryPage,
    Ad,
    AdAccount,
    AdActivity,
    AdCampaign,
    AdCreative,
    AdCreativeSpec,
    AdInsights,
    ActionValue,
    AdAnalyticsRow,
    AdInsightsRow,
    AdInsightsSeries,
    AdResult,
    VideoMetrics,
    AdSet,
    AdSetCampaignBudget,
    AdSetSpec,
    AttributionSetting,
    AudienceSummary,
    DEFAULT_ATTRIBUTION_WINDOWS,
    LearningStageInfo,
    PlacementSummary,
    AdSpec,
    CampaignSpec,
    Conversation,
    DirectMessage,
    FacebookComment,
    FacebookPage,
    FacebookPost,
    InstagramAccount,
    InstagramComment,
    InstagramMedia,
    Lead,
    LeadFieldEntry,
    LeadgenForm,
    LeadgenQuestion,
    MediaProcessingStatus, MetaAdapter,
    MetaConnectionStatus,
    PageSubscription,
    PostInsights,
    PublishedMedia,
    PublishedPost,
    TokenBundle,
)


def get_meta_adapter(
    *,
    system_user_token: str | None = None,
    resolver: MetaCredentialResolver | None = None,
    credential_store=None,
    org_id: str | None = None,
    graph_version: str | None = None,
) -> MetaAdapter:
    """Return a Meta adapter wired per the auth-resolution priority.

    Priority: System User Token (production; workspace-global) →
    OAuth credential store (end-user) → `FakeMetaAdapter` (dev/test).

    `system_user_token` — when set, the adapter runs in `system_user`
    mode and needs no `org_id`/`resolver` (the token is workspace
    global, one System User serves every consumer).

    `resolver` + `org_id` — the user-OAuth fallback; the adapter
    resolves the stored long-lived token per tenant. The adapter is
    still constructed (so `status()` can report a useful error) but
    falls back to `FakeMetaAdapter` only when there is NEITHER a
    System User Token NOR a resolver.

    `credential_store` + `org_id` — the convenience path: pass a
    `noctusai_lib.security.token_store.CredentialStore` directly and
    the factory builds a `CredentialStoreMetaResolver` internally (no
    per-product resolver bridge). Ignored when `resolver` is given.
    """

    from noctusai_lib.integrations.meta._meta_api import DEFAULT_GRAPH_VERSION, poll_media_status
    from noctusai_lib.integrations.meta.oauth_adapter import MetaOAuthAdapter

    version = graph_version or DEFAULT_GRAPH_VERSION

    if resolver is None and credential_store is not None:
        from noctusai_lib.integrations.credential_resolvers import (
            CredentialStoreMetaResolver,
        )

        resolver = CredentialStoreMetaResolver(credential_store)

    if system_user_token:
        return MetaOAuthAdapter(
            system_user_token=system_user_token, graph_version=version
        )
    if resolver is not None:
        return MetaOAuthAdapter(
            resolver=resolver, org_id=org_id, graph_version=version
        )
    return FakeMetaAdapter()


__all__ = [
    "BUSINESS_DISCOVERY_MEDIA_FIELDS",
    "BusinessDiscoveryMedia",
    "BusinessDiscoveryNotFound",
    "BusinessDiscoveryPage",
    "Ad",
    "AdAccount",
    "AdActivity",
    "AdCampaign",
    "AdCreative",
    "AdCreativeSpec",
    "AdInsights",
    "ActionValue",
    "AdAnalyticsRow",
    "AdInsightsRow",
    "AdInsightsSeries",
    "AdResult",
    "VideoMetrics",
    "AdSet",
    "AdSetCampaignBudget",
    "AdSetSpec",
    "AttributionSetting",
    "AudienceSummary",
    "DEFAULT_ATTRIBUTION_WINDOWS",
    "LearningStageInfo",
    "MetaPagingTruncated",
    "PlacementSummary",
    "AdSpec",
    "CampaignSpec",
    "Conversation",
    "DirectMessage",
    "FacebookComment",
    "FacebookPage",
    "FacebookPost",
    "FakeInstagramLoginAdapter",
    "FakeMetaAdapter",
    "IG_AUTHORIZE_BASE",
    "IG_CODE_EXCHANGE_BASE",
    "IG_GRAPH_BASE",
    "IgLongToken",
    "IgShortToken",
    "InstagramAccount",
    "InstagramLoginAdapter",
    "InstagramLoginInsightsAdapter",
    "InstagramLoginMessagingAdapter",
    "InstagramLoginOAuthAdapter",
    "get_instagram_login_adapter",
    "IG_MEDIA_METRICS_BY_PRODUCT_TYPE",
    "IG_USER_TOTAL_VALUE_METRICS",
    "IgMediaItem",
    "IgMediaPage",
    "IgMetricsResult",
    "IgProfile",
    "IgUserInsights",
    "effective_product_type",
    "media_metrics_for",
    "InstagramComment",
    "InstagramMedia",
    "Lead",
    "LeadFieldEntry",
    "LeadgenEvent",
    "LeadgenUpdateEvent",
    "LeadgenForm",
    "LeadgenQuestion",
    "META_KITCHEN_SINK_SCOPES",
    "MediaProcessingStatus", "MetaAdapter",
    "MetaConnectionStatus",
    "MetaCredentialResolver",
    "MetaGraphError",
    "OAuthMetaCredentials",
    "PageSubscription",
    "PostInsights",
    "PublishedMedia",
    "PublishedPost",
    "TokenBundle",
    "ad_account_from_body",
    "ad_activity_from_body",
    "ad_from_body",
    "ad_analytics_row_from_body",
    "ad_insights_row_from_body",
    "ad_set_from_body",
    "build_ig_authorize_url",
    "conversation_from_body",
    "direct_message_from_body",
    "discover_app_permissions",
    "exchange_code_for_token",
    "exchange_code_for_token_bundle",
    "exchange_for_long_lived",
    "exchange_for_long_lived_bundle",
    "exchange_ig_code_for_token",
    "exchange_ig_for_long_lived",
    "facebook_comment_from_body",
    "get_meta_adapter",
    "ig_account_from_body",
    "ig_media_from_body",
    "instagram_comment_from_body",
    "insights_from_body",
    "leadgen_challenge_response",
    "make_meta_router",
    "page_from_body",
    "page_subscription_from_body",
    "parse_graph_datetime",
    "parse_leadgen_update_webhook",
    "parse_leadgen_webhook",
    "post_from_body",
    "poll_media_status", "resolve_oauth_scopes",
]
