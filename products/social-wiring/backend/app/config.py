"""
Social Wiring configuration.

Extends the framework's `ProductSettings` with the fields the YouTube /
SMTP / WAHA / Redis integrations need. Every value reads from `.env` so
keys never enter the repository.
"""
import os
import tempfile

from pydantic import AliasChoices, Field

from noctusai_seed import ProductSettings


def _com_legado(nome: str) -> AliasChoices:
    """The field's own name plus its pre-rename `lais_*` spelling: a deploy `.env` that still sets
    `LAIS_REENGAJAMENTO_WORKER_ENABLED=false` (a kill switch) or a `LAIS_AGENTE_*` limit keeps meaning what it meant.
    NOC-REMEDIATE[drop-lais-env-alias]: drop the legacy spelling one release after the rename (2026-10-19)."""
    return AliasChoices(nome, nome.replace("julia_", "lais_", 1))


class SocialWiringSettings(ProductSettings):
    """Social Wiring settings — domain extensions on top of the framework
    baseline.

    All fields default to empty/safe values so the app boots without
    secrets configured. Endpoints that depend on a missing credential
    return 503 with a clear message; the unrelated parts of the app stay
    functional. See `routers/settings_router.py:get_keys_status` for the
    UI surface that reports configuration health.
    """

    cors_origins: str = "@registry:own:social-wiring"

    # ─── processos de venda (ONE) -- the assistant BFF door ─────────────
    # JSON `{"<kid>": "<PEM or base64 raw Ed25519 public key>"}`: the keys the BFF signs its user assertions with (two live
    # kids = a rotation). Empty = every assertion is refused (401), i.e. the door is shut until the key is registered.
    assistant_bff_public_keys: str = ""
    # `dry_run` (default) records notices as `simulado` and sends nothing; `real` sends through the Julia staff line.
    processos_avisos_mode: str = "dry_run"

    # ─── Audit trail (request-history middleware) ──────────────────────
    # Repo-level default ON for this product only (unlike the platform's
    # default-off `ProductSettings.audit_trail_enabled` — owner directive
    # 2026-09-23: "the system should log it and record history of actions
    # for everything," piloted here first per the platform's
    # pilot-products-first refactor cadence before fanning out to the
    # rest of the fleet). `AUDIT_TRAIL_ENABLED=0` in the environment still
    # overrides, same as any other pydantic-settings field.
    audit_trail_enabled: bool = True

    # ─── LLM usage/cost tracking (Custos page) ─────────────────────────
    # Repo-level default ON for this product (unlike the platform's
    # opt-in-via-env default): social-wiring's `122_llm_usage.sql` is the
    # WIDE-shape table, so both the sink AND its extra image-token/
    # model_version/batch columns are safe to enable unconditionally here
    # rather than depending on a VPS-side `LLM_USAGE_TRACKING=1` env var
    # nobody set (see `GET /api/custos` — a page over an empty table lies).
    # `LLM_USAGE_TRACKING=0` / `LLM_USAGE_WIDE_COLUMNS=0` in the environment
    # still overrides these, same as any other pydantic-settings field.
    llm_usage_tracking: bool = True
    llm_usage_wide_columns: bool = True

    # ─── YouTube OAuth ─────────────────────────────────────────────────
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_redirect_uri: str = "http://localhost:8011/api/youtube/oauth/callback"
    # When set, derives youtube/google_oauth/meta redirect URIs from
    # this base + canonical paths — collapses 3 env vars into 1 for the
    # tunneled-dev OAuth workflow (e.g. OAUTH_REDIRECT_BASE_URL=
    # https://abc.trycloudflare.com → all 3 URIs auto-route through the
    # tunnel; matching consents must be registered in Google Cloud
    # Console). Empty (default) ⇒ falls back to `tunnel_hostname` if
    # set, else the 3 per-URI defaults stand (today's behavior).
    # Per-URI env vars (YOUTUBE_REDIRECT_URI / GOOGLE_OAUTH_REDIRECT_URI
    # / META_OAUTH_REDIRECT_URI) still override individually when the
    # base is empty. See `redirect_uri` resolution in `model_post_init`.
    oauth_redirect_base_url: str = ""
    frontend_base_url: str = ""

    # ─── Email marketing (Resend) ──────────────────────────────────────
    # Read via getattr(...) until 2026-10-10 and never declared — and the
    # seed settings are extra="ignore", so RESEND_* in .env was DROPPED:
    # every send silently dry-ran and the Resend webhook accepted unsigned
    # payloads. Declared now; the webhook is fail-closed (no secret ⇒ 401) and
    # a missing api key is a LOUD dry-run (send_service.DRY_RUN_REASON).
    resend_api_key: str = ""
    resend_webhook_secret: str = ""
    default_from_name: str = "NoctusAI"
    default_from_email: str = "noreply@noctusai.com"

    # ─── Chatbot orchestration (YouTube upload chat, web + WhatsApp) ──
    # Anthropic since 2026-10-27 (owner: OpenAI credits ran out; switch
    # the engine). Priced in the seed catalog, so the budget guard is armed.
    chatbot_llm_model: str = "claude-haiku-4-5"

    # ─── OpenAI (legacy key; embeddings / photo editing / certidoes still read it) ─
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    # (media transcription / vision moved off OpenAI 2026-10-29: see media_vision_model; voice notes go to the self-hosted Whisper with no length limit.)

    # Fernet key for refresh-token-at-rest encryption. Generate with:
    #   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    # An empty value disables OAuth persistence — the YouTube tab on
    # Settings surfaces this loudly so the operator can't silently end up
    # with plaintext tokens in the DB.
    encryption_key: str = ""

    # Fernet key (SEC-3, erp-httponly-cookie-session-2026-07 roadmap)
    # encrypting the httpOnly-cookie-session's Supabase refresh token +
    # cached access token at rest in the SHARED FLEET Redis (the same
    # instance `redis_url` below points at — also used by the LLM cache
    # + rate-limiter, so a plaintext refresh token there is a
    # single-Redis-read full-impersonation harvest). Generate the SAME
    # way as `encryption_key` above. Empty (default) is safe ONLY while
    # `redis_url` is unset/unreachable and the auth router falls back to
    # the in-memory `FakeSessionStore` — the moment `redis_url` resolves
    # to a real reachable Redis (it does by DEFAULT below), the seed's
    # `noctusai_seed.auth_router.get_session_store(settings)` (shared by
    # this product's OWN `get_auth_context` composition AND the
    # promoted `/api/auth/{login,me,logout}` router) calls
    # `make_session_store(require_encryption=True)`, which REFUSES to
    # boot a Redis-backed store without this key — fail loudly rather
    # than silently store plaintext impersonation credentials. MUST be
    # set (env var `REDIS_SESSION_ENCRYPTION_KEY`) in every real
    # deployment. Named `redis_*` (not just `session_*`) to disambiguate
    # from the sibling `encryption_key` above — the two are unrelated and
    # are routinely confused.
    redis_session_encryption_key: str = ""

    # ─── SMTP (email notifications) ────────────────────────────────────
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password: str = ""

    # ─── WAHA: PROVISIONING + webhook verification ONLY ─────────────────
    # `waha_base_url` / `waha_api_key` are what the connections router uses to CREATE a line (the QR pairing); they never
    # send a message. Every send reads the org's own `whatsapp_connections` row (`app.services.julia_linha.linha_da_org`,
    # julia-line CONTRACT A2/A3) -- there is no env sender and no session setting.
    waha_base_url: str = ""
    waha_api_key: str = ""
    waha_dashboard_url: str = "http://localhost:3000/dashboard"
    waha_webhook_url: str = ""
    waha_webhook_hmac_secret: str = ""
    #: julia-v3 (CONTRACT §12.5): per-org cap on staff WhatsApp sends (reports + alerts) per hour; over it the report is stored `limitado`.
    julia_staff_envios_por_hora: int = 30
    #: A lead who writes into a conversation owned by the team (Julia does not answer) is announced to the person in charge at most once per this many minutes per conversation.
    julia_aviso_equipe_minutos: int = 30

    # ─── WhatsApp inbox history backfill (whatsapp-realtime-inbox W4.6) ──
    # Walks every connection's chats via the WAHA NOWEB store and persists
    # history into Postgres so a reopened chat isn't empty until the next
    # live message arrives. Runs on the shared seed APScheduler
    # (`noctusai_lib.api.scheduler`), registered from
    # `app.services.whatsapp_backfill.configure()`.
    whatsapp_backfill_enabled: bool = True
    # How far back to pull, in days. Combined with
    # `whatsapp_backfill_max_messages_per_chat` below (90 days OR 500
    # messages, whichever bound is hit first per chat).
    whatsapp_backfill_days: int = 90
    whatsapp_backfill_max_messages_per_chat: int = 500
    # How many chats to scan per connection per run — bounds one run's WAHA
    # call volume; a connection with more chats than this gets the rest on
    # a later run (list_chats orders by recent activity, so the most
    # relevant chats land first).
    whatsapp_backfill_chat_limit: int = 50
    # Interval between scheduled runs. A chat already backfilled once
    # (`whatsapp_chats.synced_through IS NOT NULL`) is skipped on
    # subsequent runs — see the module docstring for why this is a
    # one-shot-per-chat backfill, not true incremental catch-up.
    whatsapp_backfill_interval_hours: int = 6

    # ─── clientes steady-state pass (lead-card-hub Phase 1) ────────────
    # `clientes_service.run_backfill` is idempotent and re-runnable by
    # design, but for its first five days in prod nothing re-ran it: new
    # intake accumulated with no `cliente_touches` row and the board
    # silently stopped showing arrivals. This job closes that (see
    # `app/services/clientes_backfill_job.py` for the measurements).
    clientes_backfill_enabled: bool = True
    # 6h matches the sibling whatsapp_backfill sweep. Drift accrues at
    # roughly nine leads/day, so a 6h interval bounds the board's lag at a
    # couple of cards; a shorter interval would re-scan ~13k source rows
    # for no practical gain.
    clientes_backfill_interval_hours: int = 6

    # ─── clientes inactivity sweep (D16, roadmap lead-card-hub-2026-08) ─
    # `048` (P1.1) added `clientes.ativo`/`inativo_em`/`arquivado_em` and a
    # manual restore path, but nothing ever SET `inativo_em` automatically
    # — the working Ativos/Inativos tabs made this look finished, which is
    # exactly why the gap stayed open five days after Phase 1 shipped. See
    # `app/services/clientes_inactivity_service.py` for the sweep this
    # closes and `058_clientes_inactivity_sweep.sql` for its schema.
    clientes_inactivity_sweep_enabled: bool = True
    # The org-level default. D16 originally shipped this at 180 days;
    # raised to 365 on 2026-08-18 after the live measurement in
    # `migrations/APPLIED.md` showed 180 would sweep 70% of the ~10 200
    # live `clientes` inactive on the very first tick (365 sweeps 46%) —
    # see `migrations/059_clientes_inactivity_default_365.sql` for the
    # matching DB-column-default change. An org's OWN configured value
    # (`clientes_inactivity_config.threshold_days`, settable via
    # `PUT /api/settings/clientes-inactivity`) always wins when present;
    # this is only the fallback for an org that has never configured one.
    # Not itself editable in the UI — the per-org override is (D16); the
    # platform default is a deploy-time constant, changed here.
    clientes_inactivity_threshold_days_default: int = 365
    # Same interval as the sibling `clientes_backfill` sweep (6h) — no
    # reason for inactivity detection to lag behind or run more often than
    # the pass that actually attaches new touches.
    clientes_inactivity_sweep_interval_hours: int = 6

    # ─── Redis (upload-job tracking, Phase 2+) ─────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ─── Conversation buffer (seed-driven, Phase 5+) ───────────────────
    # Debounce window: how long the worker waits AFTER a WhatsApp inbound
    # before firing the LLM. New inbounds within this window reset the
    # timer, letting the bot react ONCE to a multi-message intent (code
    # in msg1, drive URL in msg2 seconds later). Lifted from the seed
    # default at ``noctusai_lib.domain.chatbot.ConversationBufferService``
    # which uses 8s — keep aligned so the seed-buffer test suite stays
    # representative.
    message_debounce_seconds: int = 8
    # Julia "Vídeos Prontos" group intake (julia_videos_prontos_service): how long a submission waits after the LAST
    # relevant message (code or Drive folder link) before it is processed -- the editor posts the link and the code a
    # few seconds apart -- and how long a failed / partial submission waits before its ONE automatic retry.
    julia_youtube_upload_wait_seconds: float = Field(30.0, validation_alias=_com_legado('julia_youtube_upload_wait_seconds'))
    julia_youtube_retry_delay_seconds: float = Field(120.0, validation_alias=_com_legado('julia_youtube_retry_delay_seconds'))
    # Julia (lead agent, contract 10.1 M4): limits applied by SW BEFORE a
    # turn is sent to agents. A flood on one chat, or on one number, must not
    # become LLM spend. Over a limit the batch WAITS (re-queued until a slot frees; later messages join it): never
    # dropped -- a dropped turn left a live lead unanswered for an hour (2026-12-02). 40/h: the 30 s series pacing
    # already bounds a chat to ~120/h, so this only stops a flood.
    julia_agente_max_turns_per_chat_hour: int = Field(40, validation_alias=_com_legado('julia_agente_max_turns_per_chat_hour'))
    julia_agente_max_turns_per_connection_minute: int = Field(30, validation_alias=_com_legado('julia_agente_max_turns_per_connection_minute'))
    # One debounced batch is capped at this many characters in total (oldest
    # messages dropped first) -- agents' BATCH_MAX_CHARS is 6000 and its MESSAGE_MAX_CHARS 2000 (GUARDRAILS B5).
    julia_agente_batch_max_chars: int = Field(6000, validation_alias=_com_legado('julia_agente_batch_max_chars'))
    # Concurrent lead turns across ALL chats (one per chat key always). Lead turns run
    # off the single conversation-worker thread so they never delay operator batches.
    julia_agente_max_concurrent_turns: int = Field(4, validation_alias=_com_legado('julia_agente_max_concurrent_turns'))
    # How long a conversation's memory list lives in Redis after the last
    # touch. 1h is the seed default and matches the operator's expected
    # session duration (one property → 5-10 min conversation; idle past
    # 1h almost always means a new intent on the next contact).
    conversation_memory_ttl_seconds: int = 3600
    # Split the bot's reply on \n\n + send one WAHA message per paragraph
    # (with a brief inter-message delay) so the operator sees a chat-like
    # cadence instead of a single wall of text. Toggle off to revert to
    # the legacy single-message behavior.
    whatsapp_paragraph_split: bool = True
    # Inter-paragraph send delay in seconds. Small enough to feel snappy
    # but large enough that WAHA + WhatsApp's mobile clients render the
    # messages in order. 0.6s is the empirical sweet spot from manual
    # testing.
    whatsapp_paragraph_delay_seconds: float = 0.6
    # Julia's free-text sends to a LEAD (owner rule 2026-11-30, protects our number; `julia_ritmo_service`). Deliberately NOT
    # `whatsapp_paragraph_delay_seconds`: that one also paces staff notices, which keep their own rhythm.
    julia_intervalo_entre_blocos_s: float = Field(4.0, ge=0, le=60, validation_alias=_com_legado('julia_intervalo_entre_blocos_s'))
    julia_intervalo_entre_series_s: float = Field(30.0, ge=0, le=600, validation_alias=_com_legado('julia_intervalo_entre_series_s'))
    # Interim debug pings during long uploads ("📥 Baixando do Drive…",
    # "📤 Subindo pro YouTube…"). Useful while debugging the pipeline;
    # turn off for production where the operator doesn't need the noise.
    whatsapp_progress_pings: bool = True
    # When true, the bot prompts "Confirma upload como X? (sim/não)"
    # before triggering the upload (default, human-in-the-loop on). Flip
    # to false to auto-proceed as soon as both code + Drive URL are
    # extracted from the buffered inbound. The env name expresses what
    # the flag GATES — the confirmation message — so true keeps it on.
    youtube_auto_confirmation_message: bool = True
    # Max uploads in flight simultaneously across the whole product.
    # 1 == global single-flight (current default, safest for YT quota).
    # Bump to 2-3 when traffic grows + YT per-channel concurrent limit
    # allows. Higher values risk quotaExceeded bursts.
    upload_max_concurrent: int = 1
    # Bound of one upload's wait in the shared queue (seconds). Past it the job fails with an honest message
    # instead of waiting forever (2026-12-01 incident). Dead entries are pruned by lease, so a healthy queue only
    # waits behind live uploads.
    upload_queue_max_wait_seconds: int = 4 * 3600
    # How long a cached Drive download stays usable for retry/resume,
    # in hours. After this, the file is re-downloaded fresh. Keep modest
    # — disk fills up otherwise. Cache also evicts when the local file
    # is missing (cleanup, manual rm, etc.).
    download_cache_ttl_hours: int = 24
    # Vision model that spots the One Consultoria logo watermark in still
    # frames of exclusive-listing videos (YouTube upload folder flow). Must
    # be priced in the seed model catalog (llm/models.py) or the budget
    # guard is silently disabled.
    watermark_vision_model: str = "claude-sonnet-5"
    # Image / PDF reading for WhatsApp attachments (media_service). Sonnet reads images; Haiku
    # (`chatbot_llm_model`) handles the text-only summaries. Both must be priced in the seed catalog.
    media_vision_model: str = "claude-sonnet-5"
    # Optional listing-page URL template. ``{code}`` is substituted with
    # the property's ONE code (e.g. ``ONE7360``) when composing
    # post-upload notifications + the WhatsApp completion message.
    # Leave empty to omit the "📋 Anúncio" line.
    listing_url_template: str = ""
    # WhatsApp number the bot links to for "talk to the agent" CTAs in
    # the post-upload message. ``wa.me/<digits>`` shape; the bot strips
    # non-digits. Single number for v1; per-agent routing is a future
    # improvement (per the operator's "for now let's keep one number"
    # direction).
    default_agent_whatsapp: str = ""

    # ─── Database backend ─────────────────────────────────────────────
    # Production keeps using the seed Supabase module. Local development
    # can set DATABASE_BACKEND=sqlite to use the product-local SQLite
    # adapter and migrations instead.
    database_backend: str = "supabase"
    sqlite_path: str = "tmp/dev.sqlite3"
    local_dev_org_id: str = "00000000-0000-4000-8000-000000000001"
    local_dev_user_id: str = "00000000-0000-4000-8000-000000000001"

    # ─── Vista CRM ──────────────────────────────────────────────────────
    # Deliberately NO base_url / api_key settings: the Vista credential is PER ORG, stored encrypted in
    # `social_wiring.credentials` (provider "vista") and set from Settings (`/api/integracoes/vista`). See
    # `app/services/vista_credenciais.py`.
    # Refresh cadence of the imóveis mirror (`app/services/imoveis_sync_scheduler.py`): every run refreshes the vitrine +
    # discovery; once per `imoveis_sync_resto_intervalo_s` it also sweeps the rest of the catalog. The forward probe for NEW
    # codes stops after `imoveis_sonda_max_falhas` consecutive misses per prefix.
    imoveis_sync_intervalo_s: int = 7200
    imoveis_sync_resto_intervalo_s: int = 86400
    imoveis_sonda_max_falhas: int = 40

    # ─── Edição de Fotos (app/modules/edicao_fotos) ─────────────────────
    # The photo-editing job worker (seed `domain.jobs.Worker` over the
    # engine's handlers). Two switches, deliberately different:
    #
    # - `EDICAO_FOTOS_WORKER_ENABLED` — the HARD kill switch (env, needs a
    #   restart). Default ON since W8: the owner wants the worker built and
    #   running, ready for when OpenAI has credits. Set it false to keep the
    #   worker from even starting in a process.
    # - `fotos_platform_settings.processamento_ativo` — the LIVE pause switch
    #   (UI toggle "Processamento ativo", no redeploy). Default OFF (migration
    #   130; a pre-130 database also reads as off). While it is off the worker
    #   runs but claims nothing: batches can be created, filled and submitted,
    #   and their jobs wait in `social_wiring.jobs`.
    edicao_fotos_worker_enabled: bool = True
    edicao_fotos_worker_poll_seconds: float = 2.0
    # How long the worker trusts its last read of `processamento_ativo`
    # (a toggle reaches other processes within this many seconds).
    edicao_fotos_gate_ttl_seconds: float = 30.0
    # How often each process reloads the model-catalog overrides the platform
    # admin edits in the UI (a save refreshes its own process immediately). 600 s, not 60: the loop reads
    # `llm_model_overrides` forever, ~1.4k reads/day at 60 s (egress incident 2026-11-09,
    # KB § PATTERNS/backend/polling-request-budget.md); only a SECOND process would wait for it.
    edicao_fotos_catalog_refresh_seconds: float = 600.0
    # Per-org cap on AI edits in a rolling 24h window (C6 — cost exposure).
    # A finite default, never "unlimited by omission"; 0 blocks every edit.
    edicao_fotos_edicoes_por_dia: int = 300

    # ─── SIMEC (app/modules/simec) ───────────────────────────────────────
    # Where SIMEC readings come from. "instagram" (default) = our own daily
    # Instagram snapshots (app/modules/instagram); "fake" = the in-memory demo
    # catalog (dev/demo only — every readout records its source, so a fake
    # readout can never pass as real data). Any other value fails loudly.
    simec_metrics_source: str = "instagram"

    # ─── Minha Pesquisa — Extrair (app/modules/media_creation) ───────────
    # Async extraction job (LLM reads one of OUR posts, proposes research
    # items / viral topics). Contract: projects/core-studio-build/specs/
    # pesquisa-wave2-contract.md section 2.3. All caps are finite, never
    # "unlimited by omission".
    # Hard switch: off => the worker is not started AND submit returns 503.
    pesquisa_extracao_worker_enabled: bool = True
    pesquisa_extracao_max_posts_por_job: int = 30
    pesquisa_extracao_jobs_por_dia_usuario: int = 10
    # Counts posts x tipos per org in a rolling 24h window.
    pesquisa_extracao_posts_por_dia_org: int = 300
    pesquisa_extracao_texto_max_chars: int = 6000
    pesquisa_extracao_poll_seconds: float = 2.0
    pesquisa_extracao_lease_seconds: float = 600.0

    # ─── Voice transcription (app/modules/transcricoes) ──────────────────
    # Shared product layer over the seed `transcription` seam + the
    # `noctus-transcriber` worker (specs/transcription-contract.md). The
    # backend itself (`TRANSCRIPTION_BACKEND` / `TRANSCRIBER_URL` /
    # `TRANSCRIBER_TOKEN`) is read from the environment by the seed factory
    # `make_transcriber()`. The LIVE kill switch is the platform setting
    # `transcricao_habilitada` (DB first, then env; default OFF), not a field here.
    # Hard switch: off => the transcription worker is not started in this process.
    # email_marketing automation step worker (P1b(b)); off => enrollments are never advanced.
    email_automation_worker_enabled: bool = True
    email_automation_poll_seconds: float = 5.0
    email_automation_lease_seconds: float = 120.0
    transcricao_worker_enabled: bool = True
    transcricao_poll_seconds: float = 2.0
    transcricao_lease_seconds: float = 300.0
    # How long a process trusts its last read of `transcricao_habilitada`.
    transcricao_gate_ttl_seconds: float = 30.0

    # ─── Geração (app/modules/media_creation) ────────────────────────────
    # Dashboard / Chat / Biblioteca / Headlines / Roteiros. Contract:
    # projects/core-studio-build/specs/geracao-contract.md section 9.4. Every cap is
    # finite, never "unlimited by omission". The seed org LLM budget
    # (`enforce_budget`) applies on top. Only models registered in the seed
    # catalog (llm/models.py) may be pinned: an unregistered model is recorded
    # as costing 0 and silently disarms the budget.
    geracao_llm_model: str = "claude-opus-5"
    biblioteca_llm_model: str = "claude-haiku-4-5"
    # Ingestion source of the Biblioteca de virais (owner decision 2026-11-04, transitional): "apify"
    # (public profiles via apify/instagram-scraper) or "business_discovery" (Meta; default again after Meta
    # verification). Read DB first then env (`biblioteca_fonte`) by `biblioteca_fonte.read_biblioteca_fonte`.
    biblioteca_fonte: str = "apify"
    # Apify spend caps: posts per scrape (first sync / later syncs) and billed results per org per UTC day.
    biblioteca_apify_max_posts_primeira_sync: int = 60
    biblioteca_apify_max_posts_sync: int = 24
    biblioteca_apify_resultados_dia_org: int = 600
    # "Viral" (Apify source; owner decision 2026-11-04): views floor AND both engagement rates
    # ((likes+comments)/views and (likes+comments)/followers-at-fetch). score_viral only ranks.
    biblioteca_viral_min_views: int = 200_000
    biblioteca_viral_min_er_views: float = 0.02
    biblioteca_viral_min_er_seguidores: float = 0.03
    # LGPD data-subject channel for creators who ask not to be monitored (LIA 6). Swappable via
    # platform_settings / env BIBLIOTECA_OPTOUT_CONTATO; the privacy policy mirrors this default.
    biblioteca_optout_contato: str = "joaoraphaelsst@gmail.com"
    headline_lotes_dia_usuario: int = 30
    headline_estruturas_por_lote: int = 5
    # 5 batches of 2 headlines per marca per day.
    headlines_sugeridas_por_dia_marca: int = 5
    roteiros_dia_usuario: int = 20
    # Esteira (esteira-contract.md section 9): reel caption generations per user per day.
    legendas_dia_usuario: int = 40
    chat_mensagens_dia_usuario: int = 100
    chat_mensagens_dia_org: int = 400
    chat_contexto_max_chars: int = 60_000
    # Per-org strangler (criacao-pipeline-contract 4/8): the chat answered by the agents product's Diretor de Criacao
    # instead of the legacy direct-model stream. Default OFF; org_settings/platform_settings/env override it.
    chat_diretor_criacao: bool = False
    # Diretor de Edição trigger (project diretor-edicao-reels): approving BOTH headline and roteiro of a post whose route has
    # ``gatilho_automatico`` (only reel_dirigido) queues its production by itself. Default OFF; owner decision D1 (global vs
    # per-org) is open -- today it is one global switch.
    direcao_gatilho_ativo: bool = False
    biblioteca_max_perfis_org: int = 30
    biblioteca_classificacoes_dia_org: int = 300
    # A post is "viral" when its metric >= this x the profile median.
    biblioteca_viral_ratio: float = 3.0
    # Library transcription lane (own budget; the enforcing copy is the
    # `reservar_transcricao_biblioteca` RPC of migration 229, geracao-contract 3.4).
    biblioteca_transcricao_min_dia_global: int = 60
    biblioteca_transcricao_min_dia_org: int = 30
    biblioteca_transcricao_max_s_por_reel: int = 180
    biblioteca_transcricao_max_fila: int = 5
    # At most this many of an org's library transcriptions queued at once (L2): one org cannot fill
    # every slot of the shared lane. Enforced by the ingestion handler, not the RPC.
    biblioteca_transcricao_max_fila_org: int = 2
    # "Atualizar agora" (manual sync): per-org requests per UTC day (spend/abuse cap, section 9.4).
    biblioteca_sync_manual_dia_org: int = 20
    # LGPD retention (section 9.3, NOC-REMEDIATE closed 2026-10-10; the owner validates the number):
    # virais of a profile that is paused, or that no marca references, for this many days are purged.
    biblioteca_retencao_dias: int = 90
    # LGPD conversation retention (gap L1): chats idle for this many days and NOT tied to a card are purged by the
    # nightly job, in the mode below. 180 = the promise of the published Julia notice (`julia_aviso_service.RETENCAO_DIAS`;
    # a test pins the equality). RETENTION_PURGE_MODE = off | dry_run | delete; DEFAULT dry_run (records, deletes nothing).
    # Kept a plain string on purpose: a typo must not stop the app from booting -- the job then refuses to run (no delete).
    conversation_retention_days: int = 180
    retention_purge_mode: str = "dry_run"
    # ─── Estruturas: platform-wide library (estruturas-contract.md section 13, collision class C3) ───
    # The library tables have no org_id; ingestion, the Apify / Meta credentials, the daily caps above, the cost
    # ledger and the transcription lane are keyed on ONE org: the NoctusAI platform org (owner decision D10). Read
    # DB first (platform_settings) then env by the EST-2 resolver; empty = "not configured" -> a visible
    # `ingestao_sem_org_plataforma` failure, never a silent skip. The caps `biblioteca_apify_resultados_dia_org`,
    # `biblioteca_classificacoes_dia_org` and `biblioteca_transcricao_*` keep their names and now mean "per platform
    # ingestion org".
    corestudio_biblioteca_org_id: str = ""
    # The SYSTEM user id the library transcription lane (origem='biblioteca') and the auto-draft attribute to.
    corestudio_biblioteca_user_id: str = ""
    # Library-wide ceiling on monitored profiles (an admin write; `biblioteca_max_perfis_org` is now the per-BRAND
    # ceiling of SELECTED profiles).
    biblioteca_max_perfis_plataforma: int = 1000
    # Model of the admin / auto-draft Estrutura derivation (EST-5). Same default as `biblioteca_llm_model`; must be
    # a model registered in the seed catalog (llm/models.py): an unregistered one is recorded as costing 0 and
    # silently disarms `enforce_budget` (a test pins both).
    estruturas_ia_model: str = "claude-haiku-4-5"
    # Auto-drafts (a newly analysed video -> one DRAFT Estrutura) per UTC day, finite: the AI spend cap of that path.
    estruturas_autodraft_dia: int = 100
    # Hard switch of the `geracao` worker: off => not started AND submit returns 503
    # `geracao_indisponivel`. (The `biblioteca` worker's switch is the platform setting
    # `biblioteca_ingestao_habilitada`, DB first then env, default OFF -- not a field here.)
    geracao_worker_enabled: bool = True
    geracao_poll_seconds: float = 2.0
    geracao_lease_seconds: float = 600.0
    # Julia wave 4 (reengajamento): worker over the `julia_reengajar_*` / `julia_regua_tentativa` job types.
    julia_reengajamento_worker_enabled: bool = Field(True, validation_alias=_com_legado('julia_reengajamento_worker_enabled'))
    # kill switch of the Vídeos Prontos worker (julia_videos_prontos_worker); it also needs NOCTUS_SCHEDULERS_ENABLED
    julia_videos_prontos_worker_enabled: bool = Field(True, validation_alias=_com_legado('julia_videos_prontos_worker_enabled'))
    julia_reengajamento_poll_seconds: float = Field(5.0, validation_alias=_com_legado('julia_reengajamento_poll_seconds'))
    julia_reengajamento_lease_seconds: float = Field(600.0, validation_alias=_com_legado('julia_reengajamento_lease_seconds'))
    # CoreStudio criação (criacao-pipeline-contract.md 5): the media worker is a SEPARATE process (`worker criacao`,
    # same image) -- never started inside the API. One render slot per process; the lease covers the slowest step
    # (a motion render), the seed Worker heartbeat keeps it alive while the loop is free.
    criacao_worker_poll_seconds: float = 5.0
    criacao_worker_lease_seconds: float = 1800.0
    # Scratch dir for TTS/render files; the OS temp dir by default (CRIACAO_WORKDIR overrides, e.g. a mounted volume).
    criacao_workdir: str = Field(default_factory=lambda: os.path.join(tempfile.gettempdir(), "sw-criacao"))
    # USD per ElevenLabs credit of the org's plan. Unset => the step's cost is `nao_medido` (never an estimate); the
    # quota pre-flight then uses the conservative ceiling `CRIACAO_USD_POR_CREDITO_TETO`.
    criacao_usd_por_credito_elevenlabs: float | None = None
    biblioteca_poll_seconds: float = 5.0
    biblioteca_lease_seconds: float = 600.0
    # How long a process trusts its last read of `biblioteca_ingestao_habilitada`.
    biblioteca_gate_ttl_seconds: float = 10.0

    # ─── Cloudflare tunnel (Phase 5) ───────────────────────────────────
    # Set to the tunnel URL (e.g. https://random-words.trycloudflare.com)
    # to automatically add it to CORS allowed origins.
    tunnel_hostname: str = ""

    # ─── Google Calendar (ported from whatsapp-google-scheduling) ─────
    # OAuth path: full attendee-supporting flow. Requires a Google Cloud
    # Console OAuth client + user consent. Stored credentials live in
    # `social_wiring.credentials` keyed by (org_id, 'google_calendar').
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    # Where Google should redirect after consent. Synced by
    # `refresh_cf_tunnel.sh` to the tunnel URL + /api/calendar/oauth/callback
    # when running behind the proxy.
    google_oauth_redirect_uri: str = "http://localhost:8011/api/calendar/oauth/callback"
    # Scope resolution strategy (parallels META_OAUTH_SCOPES):
    #   "auto" (default) — use GOOGLE_KITCHEN_SINK_SCOPES (Calendar +
    #     Drive + identity, covers every adapter this product ships).
    #   "a b c" / "a,b,c" — pin to a specific space- or comma-separated
    #     list of full Google scope URLs.
    # IMPORTANT: every scope in the list must also be added to the GCP
    # Console OAuth Consent Screen — Google blocks scopes that aren't
    # configured there. See /api/google/scopes for live introspection.
    google_oauth_scopes: str = "auto"

    # Display-only — the email the OAuth consent will be granted as.
    # Matches whatsapp-scheduling's env var so the .env copies cleanly.
    google_oauth_account_email: str = ""

    # Service-account path: no attendee support on personal-Gmail
    # calendars but doesn't need the OAuth dance. Point at a readable
    # JSON file or leave blank.
    google_service_account_file: str = ""

    # Default calendar id the chatbot writes to / reads from when the
    # user doesn't specify. "primary" works for OAuth-user calendars;
    # service-account flows usually use a calendar id like
    # `<random>@group.calendar.google.com`.
    google_calendar_default_id: str = "primary"

    # Default IANA timezone for calendar events when not specified.
    google_calendar_default_timezone: str = "America/Sao_Paulo"

    # ─── Google Maps Routes API ────────────────────────────────────────
    # Plain API key (X-Goog-Api-Key header). Same key works for the
    # Routes API + Geocoding API + Places API; the chatbot's
    # `travel_estimate` tool only hits Routes.
    google_maps_api_key: str = ""

    # ─── Meta (Facebook + Instagram) read-only Graph API ──────────────
    # OAuth path:
    #   1. Operator creates a Meta app at developers.facebook.com
    #   2. Adds Facebook Login + Instagram Graph API products
    #   3. Registers META_OAUTH_REDIRECT_URI as a valid OAuth redirect
    #   4. Sets APP_ID + APP_SECRET below
    #   5. Visits /api/meta/oauth/start to consent
    # The stored credential row lives in `social_wiring.credentials`
    # keyed by (org_id, 'meta'); the same CredentialStore the
    # YouTube + Calendar OAuth flows use.
    meta_app_id: str = ""
    meta_app_secret: str = ""
    # System User Token — PRODUCTION-GRADE auth for backend automation
    # against Business Portfolio-owned assets. When set, this token is
    # used INSTEAD of the OAuth flow (which can't see BM-owned Pages in
    # modern Meta dev mode). Generate in BM Settings → Usuários do
    # sistema → [new user] → Gerar token → pick the app + scopes.
    # Long-lived (never expires while the System User has access).
    meta_system_user_token: str = ""
    # Meta Ads console (roadmap `meta-ads-console-2026-07`) — the single
    # Business-Portfolio-owned ad account the System User token above
    # reads. Bare id or `act_`-prefixed; the seed adapter normalizes
    # either form internally (see `AdAccount`'s docstring in
    # `noctusai_lib.integrations.meta.types`). Empty ⇒ every
    # `/api/meta/ads/*` route that needs an account returns a 503
    # "not configured" — never a silent zeros dashboard.
    meta_ad_account_id: str = ""
    # The SINGLE org (tenant) the workspace-global System User ad account
    # above belongs to. The token + `meta_ad_account_id` are workspace-
    # global (one Business-Portfolio account), but the ads_* tables are
    # org-scoped by RLS — so the daily sync must write into exactly ONE
    # org, not fan out across every tenant in `noctus_users` (that would
    # leak the operator's private ad spend into other tenants' RLS rows).
    # Empty ⇒ the daily scheduler SKIPS (safe-by-default — never a
    # fan-out); Phase 4 (multi-org ad accounts) replaces this single-value
    # setting with a per-org `integration_accounts` mapping.
    meta_ads_org_id: str = ""
    meta_oauth_redirect_uri: str = "http://localhost:8011/api/meta/oauth/callback"
    # Graph API version pinned per release. v21.0 is the current stable
    # as of Jan 2026; v22.0 ships in May 2026. Pin explicitly so a
    # silent upstream rollout doesn't break us.
    meta_graph_api_version: str = "v21.0"
    # Scope resolution strategy:
    #   "auto" (default) — discover from /{app-id}/permissions at OAuth
    #     start time, fall back to META_KITCHEN_SINK_SCOPES (full
    #     read+write set covering all common Use Cases) when Graph
    #     returns empty. No manual maintenance.
    #   "a,b,c,..." — pin to a specific comma-separated list.
    # The /api/meta/scopes endpoint shows what's configured, what
    # Graph reports, and (after consent) what the user granted.
    meta_oauth_scopes: str = "auto"
    # Lead-Ads webhook handshake token. Meta GETs the callback URL once,
    # synchronously, when the operator clicks "Verify and Save" in the App
    # Dashboard: `?hub.mode=subscribe&hub.verify_token=<this>&hub.challenge=<x>`.
    # We echo `hub.challenge` back as PLAIN TEXT iff this value matches.
    #
    # 🔴 THIS IS NOT THE HMAC SECRET. Two different secrets, two different
    # jobs, and conflating them has already shipped as a bug once
    # (`products/erp-imobiliario/backend/app/routers/meta_api.py:70` resolves
    # the verify token as the signing secret, so that receiver can never
    # validate real Meta traffic):
    #   • THIS token   — invented by us, used ONCE on the GET handshake,
    #                    proves to META that we own the endpoint.
    #   • meta_app_secret — issued by Meta, used on EVERY POST, signs the raw
    #                    body into `X-Hub-Signature-256`, proves to US that
    #                    the POST really came from Meta.
    # Empty ⇒ the handshake always 403s (never a permissive default: an
    # empty-token match would let anyone register our endpoint).
    meta_webhook_verify_token: str = ""

    # ─── Grupo OLX portal leads (ZAP · VivaReal · OLX · ImovelWeb) ─────
    # Dev/local fallbacks for the app-wide config in
    # `app_integration_config` (prod stores these Fernet-encrypted; see
    # `app/services/app_config_store.resolve_olx_config`).
    #
    #   • olx_webhook_secret — the per-CRM key OLX sends back as the
    #                    second half of `Basic base64("vivareal:<key>")`.
    #                    ONE per CRM, not per advertiser. Empty ⇒ the
    #                    receiver 401s everything (bypass_when_unset=False):
    #                    an open endpoint that writes leads into a CRM is
    #                    worse than a receiver that is temporarily down.
    #   • olx_leads_org_id — single-tenant fallback for org resolution.
    #                    Unset ⇒ a lead whose clientListingId matches no
    #                    imovel parks as `unresolved` rather than being
    #                    guessed into someone's CRM.
    #   • olx_api_key / olx_agent_name — OUTBOUND Gestor de Leads
    #                    (`POST /v1/addLeads`), unrelated to the inbound
    #                    secret above.
    olx_webhook_secret: str = ""
    olx_leads_org_id: str = ""
    olx_api_key: str = ""
    olx_agent_name: str = ""

    # ─── ImovelWeb / OpenNavent portal leads (Navent · Grupo QuintoAndar) ─
    # A DIFFERENT vendor from Grupo OLX above, on its own pipe. Same
    # dev/local-fallback shape; prod resolves through
    # `app/services/app_config_store.resolve_imovelweb_config`.
    #
    #   • imovelweb_webhook_secret — WE choose this one; the vendor never
    #                    issues it. Registered with them as
    #                    `Basic base64("noctusai-imovelweb:<key>")`. Empty ⇒
    #                    the receiver 401s everything, same reasoning as OLX.
    #   • imovelweb_client_id / _secret — OAuth2 client credentials for the
    #                    OpenNavent API (reconciliation, callback config,
    #                    enrichment). Unrelated to the inbound secret.
    #   • imovelweb_leads_org_id — single-tenant fallback for org resolution,
    #                    the LAST rung of the chain. Unset ⇒ a lead whose
    #                    agency code and listing code both miss parks as
    #                    `unresolved` rather than landing in a guessed org.
    #   • imovelweb_region / _sandbox — which host. `sandbox` also gates the
    #                    event simulator, which refuses a production host.
    #   • imovelweb_callback_language — the registered `lenguajeCallbackBody`.
    #                    It decides the vendor's FIELD NAMES, not just its
    #                    prose. EN2 carries `leadOrigin` (portal attribution)
    #                    but no agency code; PT carries the agency code but no
    #                    `leadOrigin`. No variant carries both — Gate 1.7
    #                    settles which trade we take, and the parser
    #                    auto-detects regardless, so this is a default rather
    #                    than an assumption.
    #   • imovelweb_public_base_url — the URL we register as the receiver.
    #                    A localhost/tunnel value is REFUSED at registration:
    #                    the callback config is integrator-wide, so an
    #                    unreachable one blackholes every agency's leads with
    #                    no error anywhere.
    #   • imovelweb_verify_by_refetch — re-fetch each lead by messageId to
    #                    verify it. Default OFF: it is an upstream round-trip,
    #                    and the vendor allows 1.5s for the whole response.
    #                    Only ever a BACKGROUND step, never in the request.
    imovelweb_webhook_secret: str = ""
    imovelweb_client_id: str = ""
    imovelweb_client_secret: str = ""
    imovelweb_leads_org_id: str = ""
    imovelweb_region: str = "br"
    imovelweb_sandbox: bool = False
    imovelweb_callback_language: str = "EN2"
    imovelweb_public_base_url: str = ""
    imovelweb_verify_by_refetch: bool = False

    # ─── Instagram Business Login (Instagram-Login model) ──────────────
    # A SEPARATE app credential pair from meta_app_id/meta_app_secret
    # above — Instagram Business Login authenticates against its OWN
    # Instagram App ID/Secret (registered under "Instagram" in the Meta
    # developer dashboard, distinct from the "Facebook Login" app used by
    # the meta_* flow), and its token chain runs through
    # api.instagram.com / graph.instagram.com rather than
    # graph.facebook.com. See
    # `noctusai_lib.integrations.meta.instagram_login_adapter` +
    # `_meta_api.build_ig_authorize_url` / `exchange_ig_code_for_token` /
    # `exchange_ig_for_long_lived`.
    instagram_app_id: str = ""
    instagram_app_secret: str = ""
    instagram_oauth_redirect_uri: str = (
        "http://localhost:8011/api/integrations/accounts/instagram/oauth/callback"
    )

    def model_post_init(self, __context) -> None:
        """Append tunnel hostname to CORS origins so the seed's CORS
        middleware picks it up without any framework changes."""
        super().model_post_init(__context)
        if self.tunnel_hostname:
            tunnel = self.tunnel_hostname.rstrip("/")
            if tunnel not in self.cors_origins:
                self.cors_origins = f"{self.cors_origins},{tunnel}"
        # OAuth redirect URIs — derive from oauth_redirect_base_url (or
        # tunnel_hostname fallback) when set; preserves today's behavior
        # otherwise (per-URI defaults / env vars). The derivation always
        # wins when an explicit base is set — predictable, no surprise
        # mix of base + per-URI overrides. Same back-compat-defaulted
        # shape as the seed seams (KB § PATTERNS/absorbed-product-seed-shape-seam.md).
        oauth_base = self.oauth_redirect_base_url or self.tunnel_hostname
        if oauth_base:
            base = oauth_base.rstrip("/")
            self.youtube_redirect_uri = f"{base}/api/youtube/oauth/callback"
            self.google_oauth_redirect_uri = f"{base}/api/calendar/oauth/callback"
            self.meta_oauth_redirect_uri = f"{base}/api/meta/oauth/callback"
            self.instagram_oauth_redirect_uri = (
                f"{base}/api/integrations/accounts/instagram/oauth/callback"
            )


settings = SocialWiringSettings()
