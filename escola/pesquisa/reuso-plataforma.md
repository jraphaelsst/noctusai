# What the NoctusAI platform already has for the school (reuse map)

> 2026-12-04, read-only survey of the repo (internal; English because it feeds engineering
> and agents). Maturity: **prod** = running in production · **built** = code exists, product
> asleep · **doc** = planned only. Awake products at survey time: core, agents, assistant,
> social-wiring, nosnolimiar, seed.

| Capability | Where | Maturity | Use in the school |
|---|---|---|---|
| Seed spine: app factories + standard routers (auth, mfa, me, team, notificações, llm, scheduler, status_paginas) | `seed/framework/`, KB `03-SEED-ARCHITECTURE.md`, skill `noc-new-product` | prod | the school's backend/frontend skeleton |
| SSO + license gate + customer role (`allow_customer`, `products.aceita_clientes`) | `noctusai_lib/api/auth`, KB `PATTERNS/backend/tenancy-license-gate.md` | prod | students as customers of the NoctusAI org |
| Public self-signup with captcha | `products/community/.../cadastro_service.py` | built | template for student signup |
| Plans, subscriptions, checkout, access resolver, member portal | `products/community/.../{planos,assinaturas,checkout,acesso,portal}_service.py` | built | closest existing "member area" |
| Payments organ (Stripe + Asaas; subscription state machine with grace) | `noctusai_lib/integrations/payments/`, `domain/payments/` | prod (core billing) | subscriptions and one-off purchases |
| Commerce organ (catalog, offers, coupons, Pix, installments, orders, privacy requests) + FE organs | `noctusai_lib/domain/commerce/`, `seed/lib/frontend/src/commerce/` | organ shipped, host asleep | course sales |
| "Course" as a sellable deliverable (modules → lessons, progress, certificate) | `project-history/roadmaps/commerce-seed-2026-10-digital-products.md` | doc | intended home of "course as product" |
| Finance organ + invoices (NFS-e, Focus) | `domain/finance/`, `integrations/invoices` | prod | revenue booking, invoices |
| Gamification/engagement organ + FE ProgressRing, RankBadge, ScorePill | `domain/engagement/`, KB `07-GAMIFICATION.md` | built | progress, streaks tied to real study actions |
| Goals/periods math | `domain/metas/` | prod | weekly study goals |
| Agents product: Studio, evals, readiness, knowledge stores, `public_ask` safety pipeline | `products/agents/`, skills `noc-new-agent`, `noc-iterate` | prod | the AI tutor, one agent per course, with evals |
| RAG organ (pgvector per namespace, semantic cache) | `noctusai_lib/integrations/retrieval/` | prod | ground the tutor in transcripts + glossary |
| Help chat organ | `domain/help_chat/` | prod | student support |
| Google Calendar adapters + AgendaApp FE + scheduling engine | `integrations/google_calendar/`, `seed/lib/frontend/src/calendar/`, `domain/scheduling/` | prod | study plan in the student's calendar |
| Notification dispatch (WhatsApp/WAHA, email, in-app, digest) | `domain/notification_dispatch/`, `integrations/{email,whatsapp}` | prod | reminders, nudges, payment notices |
| TTS (ElevenLabs, word timings, consent gate) | `integrations/tts/`, `mcp/elevenlabs` | pilot | lesson narration |
| Motion render (retime by word id, SRT, measurements) | `integrations/motion_render/` | pilot (targets −14 LUFS; school wants −16) | animated scenes per TELA block |
| Media production runner + transcription (Whisper) | `domain/media_production/`, `integrations/transcription/` | prod | production pipeline, transcripts for captions and RAG |
| Live rooms (LiveKit) | `integrations/live_rooms/` | built | optional live classes / office hours |
| DOCX/SVG render | `integrations/{docx_render,svg_render}` | prod | certificates |
| Leads organ + sales-page anatomy | `domain/leads/`, KB `PATTERNS/product/sales-page-anatomy.md` | prod | landing + waitlist |
| LGPD/consent pages (seed-mounted) + AI consent catalog | `seed/framework/frontend/src/pages/consent/`, KB `PATTERNS/security/lgpd.md` | prod | legal pages; tutor gated by AI consent |
| Event-oriented primitives (transition log, event store, outbox) | `domain/{transition_log,event_store,outbox}/` | E1 prod | enrollment, progress, subscription lifecycles |
| ResourceManager, SectionTabsPage, design system | `seed/lib/frontend/src/components/` | prod | admin course/lesson CRUD |

## Gaps (nothing exists yet)

- Course data model + interactive player: course → module → lesson → segment, enrollment, progress per segment, pause points, closed captions, chapters.
- Mid-lesson checks and optional quizzes: item bank, attempts, outcome enums.
- Student notes anchored to a lesson timestamp/segment.
- Tutor grounding per lesson: a "lesson context" tool, tutor → lesson resume handoff, per-course evals.
- Certificate issuance + public verification page (`token-link` tier).
- Study-plan generator → calendar events + reminders.
- Course commerce: the "course" deliverable type and fulfilment → enrollment.
- School analytics: completion, drop-off per segment, check accuracy, tutor deflection (a projection).
- Plumbing: integration-event outbox not yet a seed organ; engagement organ ships no migration; no "school" row in the product catalog.

## Rules a new product must follow (KB)

1. **Seed-first** (`03-SEED-ARCHITECTURE.md`, skill `noc-new-product`, `noc-verify-seed`): a missing organ is built in the seed first; customize only through named seams; BE and FE at the same maturity before the first commit.
2. **Event-oriented architecture** (`PATTERNS/architect/event-oriented-architecture.md`): every state change records an intent-named event in the same transaction; event-sourced only for money/subscriptions.
3. **Measurement by design** (`PATTERNS/architect/measurement-by-design.md`): attempts, notes, check answers, tutor questions are dated, attributed rows with enum outcomes; money in integer cents.
4. **Access tiers** (`PATTERNS/security/access-tiers.md`): every route and table declares its tier; `public` only for landing, auth, pricing-checkout, legal-consent, lead-capture, token-link.
5. **Catalog working scope** (`PATTERNS/architect/product-working-scope.md`): `ativo`/`deploy_scope` set by the owner; `live` needs predeploy check, CI green, bless, deploy, prod smoke.
