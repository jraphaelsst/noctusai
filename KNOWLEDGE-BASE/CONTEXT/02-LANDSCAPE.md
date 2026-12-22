# 02 — Platform Landscape

> Quick orientation for any agent or developer entering this codebase.
> **Counts last verified:** 2026-04-18 (via `find` on the actual file tree).
> **Products table is hand-curated** (descriptions/status are human value) **but roster-vs-tree-parity is keeper-enforced** — `cli.py --verify-kb-sync` §4 ERRORS (commit-blocking) if any `products/<slug>/` on disk lacks a row here, so it cannot silently drift. The `## Inventory` + `## Database` blocks below ARE auto-derived (`kb-counts`, from the `start.sh` registry via `parse_products_registry()` + live schema counts).

## Products

| Product | Path | Description | BE/FE Ports | Schema |
|---------|------|-------------|-------------|--------|
| **Core** | `products/core/` | Auth, orgs, billing, licenses, SSO, admin, org brand identity (`/api/brand` — the visual identity every product of the org wears), admin Templates library (`/api/admin/templates` — versioned design-system / agent / message / document / repo templates + read-only "Fontes" discovery) | 8000/5173 | `public` |
| **ERP** | `products/erp-imobiliario/` | Real estate CRM: clients, properties, matching, sales funnel, financial, WhatsApp | 8001/8080 | `erp` |
| **PF** | `products/personal-finance/` | Finance tracker: accounts, transactions, budgets, portfolios, watchlists | 8002/8090 | `personal-finance` |
| **Therapy** | `products/therapy-platform/` | Online therapy: video sessions, scheduling, clinical AI, wallets, messaging | 8003/8095 | `therapy` |
| **Seed** | `products/seed/` | Minimal reference implementation proving the shared stack | 8004/8100 | `seed` |
| **Daily Life** | `products/daily-life/` | Personal productivity hub: tasks, goals, habits, schedule, notes | 8005/8110 | `daily_life` |
| **AdConnect** | `products/adconnect/` | B2B ad-inventory marketplace (custom JWT auth; MVP in flight on `adconnect-mvp-implementation`) | 8007/8130 | `adconnect` |
| **Dev Team** | `products/dev-team/` | agno multi-agent dev team (engine at `dev_team/`, MCP exposure `noctus.team.*`; switch-flip gated by `ANTHROPIC_API_KEY`; frontend port off-pattern — see `vite.config.ts`) | 8009/8123 | `dev_team` |
| **Social Wiring** | `products/social-wiring/` | Real-estate operations hub: leads, funil/cards, imóveis, contratos, marketing, CoreStudio — plus the WhatsApp transport + CRM of **Julia**, the SDR agent whose brain is hosted in `agents` (renamed from "Lais" 2026-10-19; `julia_*` tables, `/julia/*` pages; atendimento blocks + Maya supervision; public-number protection: org staff list, per-org limits + blocklist, structured media, log hygiene). Consolidation target of `media-scheduling`/`youtube-crawler`/`mailing`/`imobi-scheduling` (Wave 4, 2026-05-16) | 8011/8160 | `social_wiring` Serves the exclusividades showcase from its own mirror via a per-consumer scoped key (`GET /api/vitrine/exclusivos`, scope `vitrine:exclusivos:read`). Julia also takes finished property videos from the editor's "Vídeos Prontos" WhatsApp group to YouTube (`/api/julia/videos-prontos`, off per org). |
| **Knowledge Extractor** | `products/knowledge-extractor/` | Course-methodology RAG: Drive→transcribe→summarize→extract methodology→pgvector KB. Backend-only; absorbed from the sibling `knowledge-extractor` repo 2026-05-23 (seam-swap + container gate in flight, `container-first-codify-and-absorb-ke`) | 8012/8150 | `knowledge_extractor` |
| **IgIg** | `products/igig/` | Agency ERP for a communication agency: CRM/orçamentos + calculadora de escopo, Central da Marca + Cofre, planejamento editorial, esteira de produção criativa + portal de aprovação white-label, distribuição/métricas, financeiro/retainers + DRE, e **Custos** (funções + profissionais) — a tabela de custo/hora que M1/M5/M6 compartilham via `custo_hora_efetivo`. Domain data on Supabase (schema `igig`) através do seam `noctusai_lib.integrations.persistence`; RLS em todas as tabelas. Merges into `orbity` in the future | 8013/8170 | `igig` |
| **P Studio** | `products/p-studio/` | ERP for a real-estate photography/AV production studio: cadastros (clientes/imóveis/serviços/equipamentos), comercial funnel (`negocios`), shoot scheduling (`captacoes` + equipment checklist), production pipeline (`producoes`), financeiro with real bank billing. Billing goes through a `ProvedorCobranca` Protocol — Asaas is the only adapter allowed to know Asaas vocabulary, so the move to Banco do Brasil is an adapter swap. Absorbed 2026-08-13 from the sibling workspace `cadu/p-studio/` (project `p-studio-absorption-rollout`); schema + PostgREST exposure were already applied to the shared Supabase before absorption | 8014/8180 | `p_studio` |
| **Academia de Reciclagem** | `products/academia-de-reciclagem/` | Knowledge workspace of a real environmental-education project: knowledge base, decisions, open questions, roadmap/tasks in the DB with append-only revision history; scoped API consumed by the `agents` product and `academia.*` MCP. Absorbed from the sibling `academia-de-reciclagem` workspace (scaffold 2026-09-12; roadmap `julia-agents-academia-2026-09`) | 8015/8190 | `academia_de_reciclagem` |
| **Agentes** | `products/agents/` | Home of managed AI agents: Bia (Claude Agent SDK, web-only, approval-gated writes to academia via scoped API) + Julia, the SDR agent consumed by social-wiring via API (the One Chat operator bot is retired, 2026-11-04; Julia is the line) + the Julia v2 lead-qualification standard (platform-wide, versioned; deterministic scoring engine, lead identity encrypted at rest) + the shared lead thread (one thread per lead across agents, per-agent participants, hand-offs, consent) the per-agent controls ligado / drenando / desligado + a platform-wide kill switch per agent key (`plataforma_controles`, platform-admin only) + evaluation mode (replies only to allow-listed users, WhatsApp read from noc), and the Julia v2 channel runtime (turn v2 with a skill-gated, DB-described toolset; conformance + prompt-leak protection; per-chat abuse limits; JSON-Schema contract `contracts/channels.v2.json`) + DB-source dev agents (Agent Packages A11/A12: the Studio is the source, the git mirror `.claude/agents/<key>.md` is rendered at publish by `app/studio/espelho.py` through the one Claude Code renderer `app/studio/claude_surface.py`; media-analyst first) + numbered atendimentos per lead thread (2026-12-07: a lead writing after a hand-off opens a new service unless the team wrote in the last 24 h) + agent layers BASE → SDR → agent (`app/studio/camadas.py`, roadmap `agent-templates-2026-11`) + the eval-loop gate (G1-G7: loops of eval rounds that stop at 100% / after 2 rounds without improvement / at the budget, overcalls flagged, in-app stop notice; owner kinds `eval_loop_parada`/`eval_loop_checkpoint` declared, WhatsApp send pending; migration 076; 2026-11-17 migration 088: automatic loop driver that resumes after a restart, errored runs are `erro`/`parcial_com_erros` and stop the loop, preflight before booking, a layer with no qualification standard is evaluable, live run progress; 2026-11-19 migration 092: the refine step between rounds writes ONE bounded draft-row edit with its event, cost counted in the loop budget) (scaffold 2026-09-14; roadmap `julia-agents-academia-2026-09`) | 8016/8200 | `agents` |
| **Community** | `products/community/` | Management center for one paid online women's community: back office (`admin`/`moderador`) + member portal, tiered paid access (Stripe + Asaas), semi-automatic WhatsApp group management. pt-BR. Scaffolded 2026-09-16 — domain modules planned, not built | 8017/8210 | `community` |
| **Store** | `products/store/` | Public sales page for digital products (first: the generic "Contrato Blindado de Compra e Venda" kit). Asaas one-off checkout, webhook-confirmed fulfillment by email + thank-you page, owner-only `/login` admin for landing values and sales. Scaffolded 2026-10-02 (contract `products/store/projects/store-v1-CONTRACT.md`) | 8018/8220 | `store` |
| **Commerce** | `products/commerce/` | Generic e-commerce + ERP reference store for the commerce vertical seed (consumes `noctusai_lib.domain.commerce`): staff back office + host-resolved public storefront. Scaffolded 2026-10-12; `deploy_scope=dev` until owner validation (contract `projects/commerce-seed-p3/CONTRACT.md` §6) | 8019/8230 | `commerce` |
| **Assistant** | `products/assistant/` | Shadow of one personal WhatsApp line (D46) that, since 2026-11-12, can ANSWER it through the owner's agent hosted in `agents` (live reply: off-by-default switch, agent on/off + allow-list in `agents` re-checked at the send seam, append-only `assistant.respostas_eventos`): QR pairing + the HMAC-signed inbound webhook ONLY (no send route, mark-read, backfill or chat reads); each inbound 1:1 text becomes a pending intake row (HMAC'd chat reference, 90-day body retention, append-only events in the same transaction) classified as about scheduling or not by a registry-prompted Haiku worker on the seed jobs Worker (S3, classification only; admin replay + blind sample routes); blind owner labelling + agreement on `/avaliacao` (S4, append-only labels `assistant.ai_feedback_events`); leads table + reports through its own BFF (`/api/leads/*` -> social-wiring `/api/assistant/leads/*`, 2026-12-14); "Processos de venda" module (2026-12-05, contract rev5 of social-wiring's `processo_venda` aggregate): BFF `/api/processos/*` -> SW `/api/assistant/processos/*` with the platform `noc_` token + a <=30 s Ed25519 user assertion (JWT forwarded only on AAL2 steps), UI Processos / Ficha (trilhas, proposta v1..vn, documentos, contrato com versoes, comentarios, historico, status) / Registrar proposta / Acessos / Avisos, role-aware nav (corretor sees only Status), Triagem NOT here; in-app "Conectar Google" per org (S7, D50: Calendar + Drive, PKCE, least-privilege scopes, token Fernet-encrypted in `assistant.oauth_credentials`). Own WAHA instance (personal live shape: line policy `send: enabled`, presence/sync/repair off, no edge). pt-BR. Scaffolded 2026-11-10; catalog row `dev` (owner decision, plan `project-history/assistant-chatbot/`) | 8021/8250 | `assistant` |
| **Nós no Limiar** | `products/nosnolimiar/` | Home of the company Nós no Limiar: CRM/ERP of Mônica Tangerino's psychoanalysis practice (renamed from `monica` 2026-11-04; host `nosnolimiar.noctusai.com`, `monica.noctusai.com` retired), org "Nós no Limiar": WhatsApp-fed leads (funnel Lead→Atendimento→Negociação→Fechado + list), WhatsApp conversations (read + reply, QR connection), her own context (org specs of the agent `nosnolimiar-leads`), finance mounted for later; clinical tools planned (`products/nosnolimiar/projects/clinical-tools-build/`). Every screen is a seed organ (leads, WhatsApp inbox/connections, org-specs, `SectionTabsPage`); own WAHA instance `waha-nosnolimiar` (never the shared one). pt-BR. Scaffolded 2026-10-26 (`KB § GUIDES/production-deploy.md § 5a`) | 8020/8240 | `nosnolimiar` |
| **Orbity** | `products/orbity/` | Agency operating-system (absorbing `sistema-orbity`): CRM/funil, clients, contracts, financeiro, agenda, WhatsApp automation, Meta ads, notifications — built seed-first via the absorption capability-uplift loop (in flight on `feat/orbity-build`, roadmap `project-history/roadmaps/orbity-2026-06.md`, knowledge `KB § ABSORPTIONS/orbity/`) | 8010/8140 | `orbity` |

> **Retired 2026-05-16** (`social-wiring-absorption` Wave 4): `media-scheduling`, `youtube-crawler`, `mailing`, `imobi-scheduling` were consolidated into **`social-wiring`** (`products/social-wiring/`). Email-marketing → `social-wiring/app/modules/email_marketing/`; WhatsApp-scheduling → `social-wiring/app/modules/scheduling/`. Core un-registration: forward migration `products/core/backend/migrations/033_retire_consolidated_products.sql` (013/028 immutable). Durable record: `project-history/ledger.ndjson` slug `social-wiring-absorption-wave4-teardown`.

> **Port allocation table** of record: `RESERVED_RANGES` in `mcp/noctusai/tools/noctus/dev/scaffold.py`. The `noctus.dev.reserve_port_range` MCP tool consults that list when scaffolding new products; this table mirrors it.

Architecture, stack, tenant isolation, and shared packages: see `03-SEED-ARCHITECTURE.md` and the patterns under `PATTERNS/`.

## Inventory

> Auto-updated by `noctus.dev.kb_sync` on every commit (pre-commit hook). Do not edit between the markers.

<!-- kb-counts:start:inventory -->
| Product | Routers | Services | Pages | Hooks | Test files | Test fns |
|---------|---------|----------|-------|-------|-----------|---------|
| Core | 46 | 78 | 101 | 13 | 140 | 1,711 |
| Erp Imobiliario | 64 | 56 | 80 | 79 | 136 | 1,904 |
| Personal Finance | 15 | 18 | 30 | 26 | 48 | 482 |
| Therapy Platform | 40 | 46 | 65 | 36 | 85 | 1,143 |
| Seed | 2 | 1 | 12 | 1 | 9 | 34 |
| Daily Life | 6 | 8 | 11 | 9 | 19 | 230 |
| Adconnect | 9 | 10 | 16 | 5 | 26 | 238 |
| Dev Team | 0 | 2 | 6 | 0 | 3 | 46 |
| Social Wiring | 65 | 144 | 305 | 250 | 902 | 13,942 |
| Knowledge Extractor | 4 | 12 | 13 | 4 | 17 | 96 |
| Orbity | 14 | 22 | 28 | 23 | 57 | 986 |
| Igig | 23 | 26 | 33 | 27 | 44 | 978 |
| P Studio | 8 | 10 | 12 | 1 | 20 | 331 |
| Academia De Reciclagem | 10 | 0 | 28 | 10 | 25 | 191 |
| Agents | 39 | 1 | 87 | 55 | 281 | 3,853 |
| Community | 23 | 29 | 49 | 30 | 58 | 657 |
| Store | 4 | 5 | 12 | 1 | 13 | 117 |
| Commerce | 3 | 0 | 40 | 7 | 8 | 64 |
| Nosnolimiar | 2 | 2 | 23 | 2 | 12 | 87 |
| Assistant | 6 | 8 | 57 | 0 | 23 | 257 |
| **Total** | **383** | **478** | **1008** | **579** | **1926** | **27,347** |
<!-- kb-counts:end:inventory -->

## Database

<!-- kb-counts:start:database -->
- **Schemas DECLARED in migrations (21):** `public` + `academia_de_reciclagem` + `adconnect` + `agents` + `assistant` + `commerce` + `community` + `daily_life` + `dev_team` + `erp` + `igig` + `knowledge_extractor` + `monica` + `nosnolimiar` + `orbity` + `p_studio` + `personal-finance` + `seed` + `social_wiring` + `store` + `therapy`.
- **Tables: 1433** declared across those schemas.
- Counted from `products/*/backend/migrations/*.sql` — this is what the
  REPO declares, not what is provisioned on the Supabase project. A
  schema can appear here and not exist live (unapplied migrations, or
  absent from PostgREST's exposed-schema setting).
<!-- kb-counts:end:database -->

- **RLS enabled on every table** — see `PATTERNS/backend/database-rls.md` for the canonical rules.

## External Services

| Service | Used By | Purpose |
|---------|---------|---------|
| Supabase | All | Database, auth, storage |
| OpenAI | ERP, Therapy | AI descriptions, embeddings, scoring, transcription, summaries |
| Stripe | Core, Therapy | Billing, subscriptions, marketplace payments |
| WAHA | ERP, Therapy | WhatsApp messaging (self-hosted, internal-only `http://waha:3000`) |
| Meta Business API | ERP | Facebook Lead Ads + campaign sync |
| Resend | All | Email delivery |
| LiveKit | Therapy | Video sessions (self-hosted) |
| n8n | External | Workflow orchestration (`n8n.noctusai.com`) |
| ClickSign/DocuSign/D4Sign | ERP | Digital signatures |

All integrations follow a **dry-run pattern**: services log actions and return mock responses when credentials are missing. **Credential resolution chain**: `org_settings` → `platform_settings` → env vars.

## Legacy Data Migration (`migratingDB/`)

SQL scripts migrating data from the old Django permutas platform into ERP. Run manually in Supabase SQL Editor. **264 imóveis** + **13 permutas** migrated. Markers: `titulo_anuncio LIKE '[MOCK]%'` (imóveis), `observacoes LIKE '%MIGRADO%'` (clientes/condominios).

## Language Convention

- **Portuguese (Brazilian)** for business domain: clientes, metas, ativos, funil, permutas, comissoes.
- **English** for technical concepts: routers, services, hooks, stores.
- **Error messages** returned to users are in Portuguese.
