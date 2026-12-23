# Nós no Limiar — MASTER-PROMPT

> Authoritative development guide for Nós no Limiar, the CRM of Mônica Tangerino's psychoanalysis practice.

## Purpose

Monica Tangerino is a psychoanalyst who talks about life's important matters through psychoanalysis (Instagram `@psimonicatangerino` professional, `@monicatangerino` personal). Nós no Limiar (the product) is her practice CRM — today leads, WhatsApp conversations and her own context; later an ERP (finance already mounted, hidden behind `status_pagina`). First product of the org "Mônica Tangerino" (`fa80a1e0-1bcd-4c65-8a37-2162e8ffa688`). pt-BR UI; the audience is deliberately NOT narrowed in copy.

**Seed-first, strictly.** Every screen and every backend surface is a seed organ; the product only wires them (config, auth, the two seams below). If an organ lacks something, add a named seam IN THE SEED (the way `on_message` was added to the inbox), never a product fork.

## Architecture

### Backend

```
products/nosnolimiar/backend/app/
  main.py                      → create_product_app + mount_leads + mount_clients + mount_finance + the routers below + the daily session-materialization job (scheduler.py)
  config.py                    → SeedSettings: ENCRYPTION_KEY, NOSNOLIMIAR_WAHA_*, REDIS_URL, AGENTS_*, NOSNOLIMIAR_AGENT_KEY
  crm.py                       → LEADS_CONFIG: stages lead/atendimento/negociacao/fechado (colour + tag Lead/Em atendimento/Paciente), origins whatsapp/instagram/indicacao/outro; CLIENTS_CONFIG (Paciente/Pacientes, America/Sao_Paulo); on_stage_entered: fechado -> ClientsService.ensure_from_lead
  routers/whatsapp_router.py   → seed connections router (admin via make_organ_auth) + seed inbox router
  routers/contexto_router.py   → /api/contexto: proxy to agents org specs, forwards the USER's bearer
  services/whatsapp_leads.py   → on_new_chat -> LeadsService.upsert_from_whatsapp; on_message -> touch_last_message; on_purge -> LeadsService.purge_from_whatsapp; on_delete_chat -> drops the chat's untouched automatic lead / detaches an edited one (per-conversation LGPD erasure, admin)
```

- **inbox → leads**: `on_new_chat` fires once per chat first created by an inbound non-group message (atomic claim on the chat row); a deleted lead is NOT recreated (intended — the chat row persists). `on_message` (seed seam, added with this product) fires for every newly stored message, inbound and outbound.
- **WAHA**: Nós no Limiar's own instance via `NOSNOLIMIAR_WAHA_BASE_URL`; no default; unset ⇒ 503. Never the shared CORE-tier instance (single session, the number of social-wiring's Julia line, legacy WAHA name "One Chat"). Realtime: Redis if `REDIS_URL`, else an explicit single-worker declaration, else the boot refuses.
- **Contexto**: org specs of the agent definition `nosnolimiar-leads` (agents `agent_version_specs` declare the fields, `agent_org_specs` hold the values). The agent itself is later; the definition is not activated on any channel.
- Errors: agents' 422 is re-emitted flat `{detail, code, **fields}`; refused token 403; no agents link 503; agent not created for the org 404.

### Frontend

```
products/nosnolimiar/frontend/src/
  App.tsx                 → nav groups Principal / Leads / Pacientes / Gestão / Configurações (status_pagina route keys)
  lib/crm.ts              → the hooks, built once: createLeadsHooks, createWhatsAppInboxHooks, createWhatsAppConnectionsHooks, createOrgSpecsHooks, createClientsHooks
  pages/Leads.tsx         → /leads/* Funil + Lista sharing one filter state
  lib/portalAdmin.ts      → /api/portal-admin wire types, query keys, refusals in plain words, diary labels
  lib/agenda.ts           → calendar events -> grid items (clinic zone) + each write's effect on a cached range
  hooks/usePortalAdmin.ts → access, entries, reschedule requests, calendar, who may read
  pages/Pacientes.tsx     → /pacientes/* seed ClientsList / ClientDetailPage (tab in ?aba=, + pages/paciente/ Acesso and Anotacoes), ?lead= resolves a converted lead
  pages/Agenda.tsx        → /pacientes/agenda calendar (seed TimeGrid / MonthView / ScheduleView; phone: day, list, MiniMonth with marks; drawers in pages/agenda/)
  pages/Remarcacoes.tsx   → /pacientes/remarcacoes reschedule requests
  pages/Conversas.tsx     → seed WhatsAppInbox, ?chat= deep link, "Ver lead" header slot, `allowDeleteChat` ("Apagar dados", admin; the agent-pause switch is NOT enabled: no agent answers on this inbox)
  pages/Contexto.tsx      → seed OrgSpecsForm
  pages/Configuracoes.tsx → seed SectionTabsPage (sub-routes), sections Conexões and "Quem lê as anotações" (pages/Leitura.tsx), admin only
```

### Database (schema `nosnolimiar`)

`status_pagina`, `invitations`, finance (`fin_*`, 012), `leads` (014), `whatsapp_connections|chats|messages` (015), CRM `status_pagina` rows (016), per-app switch `app_enabled`/`session_role` + `leads.edited_at` (017), pacientes `clients|client_schedules|client_sessions|client_payments` (018 — session receivables go through the finance `FinanceBooking` seam, source `external`, ref `clients:session:<id>`), `pacientes`/`pacientes_agenda` status_pagina rows (019), finance rev2 (020 — the seed organ's `fin_ledger_signed_sum` balance RPC; `fin_*` become service-role only), finance service-only (021), WhatsApp chat agent-pause columns (022, seed DDL), schema rename `monica` → `nosnolimiar` (023; 001–022 stay FROZEN under the old name — they were applied before the rename), index rename `idx_monica_*` → `idx_nosnolimiar_*` (024 — monica was absorbed by nosnolimiar, so nothing keeps the old product's name). Weekly care: clients organ rev2 (025 — `client_events` append-only intent log, `client_session_notes` therapist-only clinical note (service role only, LGPD art. 11), `charge_absences`/`charge_absence`, `tier:org` comments) and `cancelada` → `cancelada_paciente` (026). Slots materialize ONE week ahead (`app/scheduler.py`: daily 00:10 + startup catch-up; `horizon_weeks=1`, first session never today). RLS org-scoped on `public.current_org_id_for('nosnolimiar')`; browser roles read (except `fin_*`, served only through the API), the backend writes with the service role.

## Rules

- No product-local re-implementation of an organ; no `isLoading`; every write is a `useCacheWriteMutation` (the organs already are).
- Auth tests assert strict `== 401`.
- LGPD: conversations are health-adjacent personal data — never log message bodies, never put them in audit payloads.
- The WAHA base URL / session / HMAC come from env; a missing one fails loud, never a Fake.
- First go-live follows `KB § GUIDES/production-deploy.md § 5a` (serve first, flip `deploy_scope='live'` in core admin LAST).

## Testing

```bash
cd products/nosnolimiar/backend && pytest
cd products/nosnolimiar/frontend && npx vitest run && npx vite build
```

## Dependencies

- Backend: `noctusai_lib` + `noctusai_seed`; Frontend: `@noctusai/lib` + `@noctusai/seed`.

## Entre Sessões (app da paciente)

`app.portal_main:app` é um SEGUNDO app: só `/api/portal/*` + health, boot falha se houver rota a mais. Nunca montar um router da equipe nele, nem um router dele em `app.main`. Paciente/organização vêm da conta (`require_patient`), nunca do pedido; id de outra paciente responde 404. Nada escrito pela paciente vai para log, evento, aviso ou URL. Toda coluna com texto ou escolha dela é cifrada (`ClientSealer`) e declarada em `backend/campos_sensiveis.json`. Ocupar um horário passa sempre por `CalendarService` (versão da agenda na mesma transação). Para a equipe o produto é "Nós no Limiar"; para a paciente é "Entre Sessões". Contrato: `projects/entre-sessoes/CONTRACT.md`. O diário é do produto (`app/portal/diary.py`; as funções SQL de gravar e apagar saem de `diary_sql.py`, nunca edite a `030` à mão) e a equipe só recebe `DiaryService.published(...)`, que não traz a edição pendente. O app da paciente só grava o aviso em `portal_notices`; quem entrega (sino e WhatsApp, sem nome nem conteúdo) é o job `nosnolimiar_avisos_portal` do app da equipe.

Em produção roda em contêiner próprio, na mesma imagem, com lista nomeada de variáveis: `app/portal/container.py` recusa o boot se chegar uma da equipe (`ENCRYPTION_KEY`, `*WAHA*`, `NOCTUS_SCHEDULERS_ENABLED`). Variável nova no portal = decisão no compose E no teste `test_nosnolimiar_portal_container.py`. A chave dos textos é criada, conferida e recuperada só por `app/portal/key_ops.py`; sem o arquivo, o app sobe e as rotas com texto respondem 503. Publicação e volta: `projects/entre-sessoes/RELEASE.md`.
