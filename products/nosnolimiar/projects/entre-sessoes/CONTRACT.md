# Entre Sessões — build contract (patient door of `nosnolimiar`)

Owner go: 2026-12-22. Target: 2027-01-01, 2–3 patients. Live spec: https://claude.ai/artifact/MGsDaukTHe3tA3Tk3PM31F
Cut date 2026-12-30, cut order: WhatsApp → photo → finance → reschedule. Never cut: isolation, consent, urgency text.
This file is the single contract. BE builds TO it, FE consumes TO it. A change here is announced to every slice.

## 1 · Shape

- NOT a new product. Same repo product, same image, same DB schema `nosnolimiar`.
- **Two ASGI apps.** Staff = `app.main:app` (unchanged host). Patient = `app.portal_main:app`, which mounts ONLY
  `/api/portal/*` + health and serves its own SPA bundle. Staff routers (clients, leads, finance, whatsapp, contexto,
  team) are NOT importable routes there: a test asserts the exact route allowlist.
- **Two SPA bundles.** `frontend/portal/` (own `index.html`, `vite.portal.config.ts` → `dist-portal/`). It may import
  the seed design system, never `frontend/src/pages/*`; a test asserts no staff route string is in the built bundle.
- Host: `entresessoes.noctusai.com` (published only after Mônica's review + the owner's confirmation).
- Seed organ `noctusai_lib.domain.client_portal` (Fake + Supabase store + factory, migration renderer, guard probes):
  accounts, invites, consents, availability, reschedule requests. Product-local: diary, texts, notices wiring.

### Names (owner, 2026-12-22)

- **Nós no Limiar** = the company, and the product name Mônica and the admins see: logo area, page title, notices, e-mails to staff.
- **Entre Sessões** = the patients' app name: logo area, page title, manifest/home-screen name, Google consent screen,
  invite page, e-mails to patients. The company may appear there only as a discreet credit ("um app da Nós no Limiar").
- Staff screens never use "Entre Sessões" as a brand or menu title: the patient-page section is "Acesso da paciente"
  and "Anotações da paciente". `Me.clinic_name` = "Nós no Limiar".

## 2 · Identity and access (floors, not trade-offs)

- A patient is a Supabase Auth user linked by `portal_accounts.user_id` to ONE client row of ONE org. Never an org
  member, never a `noctus_users` org row created by us, never a staff role.
- `require_patient` = valid JWT → active `portal_accounts` row → `(user_id, org_id, client_id)`. No JWT/invalid: 401.
  Valid JWT without an active link: 403 `SEM_VINCULO`. Without current consent: 403 `TERMO_PENDENTE` on every route
  except `/me`, `/consent`, `/invites/*`, `/logout`.
- `client_id`/`org_id` NEVER come from the request. An id that belongs to someone else answers 404, same as absent.
- All new tables: RLS enabled, NO policy or grant for `anon`/`authenticated`, service role only, `tier:org` comment.
- Staff routes keep `get_current_user_org`; reading diary entries needs the therapist gate used by the clinical note.
  A patient JWT on any staff route is refused (test, strict status).
- No entry text, name or token in logs, events, notifications, URLs or page titles. `Cache-Control: no-store` on
  every `/api/portal/*` response. Rate limits on invite and reschedule writes. No AI reads an entry.

## 3 · Tables (schema `nosnolimiar`; next free migration = 027)

| Table | Columns (besides id, org_id, created_at, updated_at) |
|---|---|
| `portal_accounts` | client_id FK cascade · user_id · status `ativa|suspensa` · photo_path · linked_at · last_seen_at · UNIQUE(client_id) · UNIQUE(user_id) |
| `portal_invites` | client_id FK cascade · token_hash UNIQUE · status `pendente|usado|revogado` · expires_at (7 days) · used_at · used_by · created_by · one `pendente` per client |
| `portal_consents` | client_id FK cascade · user_id · version · text_sha256 · accepted_at (append-only) |
| `availability_windows` | weekday 0–6 (Monday = 0, same as `client_schedules`) · start_time · end_time (> start) |
| `availability_blocks` | starts_at · ends_at (> starts) · reason (staff only) |
| `reschedule_requests` | client_id · session_id FK · status (§6) · requested_starts_at null · preference_text null · proposed_starts_at null · reply_text null · new_session_id null · resolved_at · one OPEN per session |
| `diary_entries` | client_id FK cascade · session_id null (next session at conclusion) · status `rascunho|concluida` · happened · mind · emotions text[] · did · question_id · question_text · answer · awakened_ids text[] · extra · bring · concluded_at · edited_at |
| `portal_events` | append-only (INSERT/SELECT only): client_id · actor_kind `paciente|equipe|sistema` · actor · kind · ref_id · data jsonb (ids, enums, dates; NEVER text) · occurred_at |

Event kinds: `convite_criado convite_revogado convite_usado termo_aceito conta_suspensa conta_reativada perfil_alterado
foto_alterada anotacao_concluida anotacao_editada anotacao_apagada remarcacao_pedida remarcacao_contraproposta
remarcacao_confirmada remarcacao_recusada remarcacao_cancelada disponibilidade_alterada`.
Metrics: invite→account rate · days from invite to first entry · concluded entries per patient/week · reschedule
outcome share and time to answer.

## 4 · Envelope and errors

Success `{"data": …}`. Error `{"detail": {"code", "message"}}`, message in pt-BR (match the clients organ's error shape
exactly; if it differs from this line, the organ wins and this line is corrected). Datetimes ISO-8601 with offset,
America/Sao_Paulo. Request models reject unknown fields (422).

## 5 · Patient API (`/api/portal`, portal app only)

| Route | Auth | Body → data |
|---|---|---|
| `POST /invites/inspect` | public, token-link helper | `{token}` → `{status:"valido"}`; expired/used/revoked/unknown all 404 `CONVITE_INVALIDO` |
| `POST /invites/claim` | JWT, verified e-mail | `{token}` → `Me`. Atomic. 404 `CONVITE_INVALIDO`; 409 `CONTA_JA_VINCULADA`. Repeat by the same user on the same invite is idempotent |
| `GET /me` | JWT + link | `Me` |
| `PATCH /me` | patient | `{name?, phone?, birth_date?}` → `Me`. `email` is not a field (422) |
| `PUT /me/photo` · `DELETE /me/photo` | patient | multipart `file` (jpeg/png/webp, ≤ 5 MB, re-encoded, metadata stripped, private bucket) → `Me` |
| `GET /consent` | JWT + link | `{version, title, body_md, accepted_at|null}` |
| `POST /consent` | JWT + link | `{version}` → `Me`; 409 `TERMO_DESATUALIZADO` |
| `GET /sessions` | patient | `{next: Session|null, past: [Session]}` (past desc) |
| `GET /reschedule/slots?session_id=` | patient | `[{starts_at, duration_min}]`, next 14 days, ≥ 24 h ahead |
| `POST /reschedule` | patient | `{session_id, starts_at}` XOR `{session_id, preference_text}` (≤ 500) → 201 `Request`; 409 `PEDIDO_ABERTO`, `HORARIO_INDISPONIVEL`, `SESSAO_NAO_REMARCAVEL` |
| `GET /reschedule` | patient | `[Request]` |
| `POST /reschedule/{id}/accept` · `/reply` · `/cancel` | patient | `{}` · `{starts_at}` XOR `{preference_text}` · `{}` → `Request`; 409 `ESTADO_INVALIDO` |
| `GET /diary` | patient | `[Entry]` own, drafts included, newest first |
| `POST /diary` | patient | `EntryInput` partial → 201 draft `Entry` |
| `GET·PATCH·DELETE /diary/{id}` | patient | `Entry` · partial → `Entry` · 204 (hard delete) |
| `POST /diary/{id}/conclude` | patient | `{}` → `Entry`; 422 `ANOTACAO_INCOMPLETA` with `fields` (happened, question_id, bring required) |
| `GET /finance` | patient | `{paid_cents, open_cents, overdue_cents, entries:[{session_starts_at, amount_cents, settled_cents, due_date, status, overdue}]}` |

```
Me      {name, email, phone, birth_date, photo_url (signed, short)|null, consent_pending: bool, clinic_name}
Session {id, starts_at, duration_min, status, status_label, open_request_id|null, entries_count}
Request {id, session_id, session_starts_at, status, requested_starts_at, preference_text, proposed_starts_at, reply_text, created_at, updated_at}
Entry   {id, status, session_id, happened, mind, emotions[], did, question_id, question_text, answer, awakened_ids[], extra, bring, created_at, updated_at, concluded_at, edited_at}
```
Never in a patient response: `sessions.notes`, clinical note (not even its existence), prices of future sessions,
other patients, block reasons, internal ids beyond the ones above.

Diary limits and catalogs = `projects/app/entre-sessoes/guia-diario-entre-sessoes/` (`registro.v2.schema.json`,
`04-textos-oficiais.md`), ids fixed, texts VERBATIM. Exceptions pending Mônica's approval, kept in one file
(`portal/src/textos/pendentes.ts`) so she can review them together: step 7's hint (the official one says nothing is
sent unless she decides, false in this design), "Como usar", the consent text, and every new string.

## 6 · Reschedule state machine

```
pedido → aguardando_clinica ─ confirmar ─→ confirmada
                            ─ recusar ───→ recusada
                            ─ contraproposta → aguardando_paciente ─ accept → confirmada
                                                                   ─ reply  → aguardando_clinica
open (either) ─ cancel (patient) → cancelada
```
- Only a FUTURE `agendada` session can be requested. The session keeps its time until `confirmada`.
- Confirming (either side) re-checks the slot, moves the state by compare-and-set, then calls the clients organ's
  `reschedule_session`. If that call fails the request returns to its previous open state and the error is raised;
  never a `confirmada` without `new_session_id`, never two new sessions for one request (test both).
- Staff may confirm/propose outside the availability windows, never over another live session (409).
- **Free slot** = inside a window, minus blocks, minus every live session of any client, minus every ACTIVE weekly
  schedule's future occurrences (sessions are only created one week ahead, so sessions alone would offer another
  patient's fixed hour). A schedule occurrence already moved/cancelled as a session does not block.

## 7 · Staff API (`/api/portal-admin`, staff app only)

| Route | Gate | Body → data |
|---|---|---|
| `GET /clients/{client_id}/access` | staff | `{state:"sem_acesso|convidada|ativa|suspensa", invite_expires_at, linked_at, email, last_seen_at}` |
| `POST /clients/{client_id}/invite` | admin | `{}` → 201 `{url, expires_at}`. URL = `https://<portal>/convite#<token>` (fragment, never a query); shown once; revokes the previous pending one |
| `DELETE /clients/{client_id}/invite` | admin | 204 |
| `POST /clients/{client_id}/suspend` · `/reactivate` | admin | `{}` → access |
| `GET /clients/{client_id}/diary` | therapist | `{entries:[Entry (concluded only)], changes:[{kind:"editada|apagada", entry_id, occurred_at}]}` |
| `GET·PUT /availability` | staff · admin | `{windows:[{weekday,start_time,end_time}]}` (PUT replaces all; overlap 422) |
| `GET·POST /availability/blocks` · `DELETE /availability/blocks/{id}` | staff · admin | `{starts_at, ends_at, reason?}` |
| `GET /reschedule?status=open|all` | staff | `[Request + {client_id, client_name}]` |
| `POST /reschedule/{id}/confirm` · `/propose` · `/decline` | admin | `{starts_at?}` (required for a free-text request) · `{starts_at, reply_text?}` · `{reply_text?}` → Request |

## 8 · Notices to Mônica

- Bell + WhatsApp for every kind of notice (owner, 2026-12-22: everything on both, balance later): entry concluded, edited
  or deleted; reschedule asked, answered, accepted or cancelled; account waiting, profile changed, closure asked.
- WhatsApp text has no name and no content: "Há uma novidade no Nós no Limiar. Entre no sistema para ver."
- A notice failure never fails the patient's action, and is recorded as failed (no silent error). Today the clinic
  line has no WhatsApp session, so "not connected" is a normal, visible state.
- The patient sees outcomes inside the app. The staff request card offers "Avisar no WhatsApp" (`wa.me` link, neutral
  text, Mônica presses send).

## 9 · Screens

Patient, mobile-first (360 px → tablet → desktop; targets ≥ 44 px; WCAG 2.2 AA; design system v2.1 tokens):
`/convite` (create account: Google | e-mail + password) · `/entrar` · `/recuperar-senha` · `/termo` · `/` (next
session, open request, "Escrever") · `/diario`, `/diario/novo` (7 steps, draft autosaved), `/diario/:id` · `/sessoes`
(past, with each one's entries) · `/remarcar/:sessionId` (free slots + "Outro") · `/financeiro` · `/perfil` (photo,
data, e-mail locked, password, how to save to the home screen, sign out). Urgency text + 192/188 `tel:` links on
every screen. Web manifest + icons, `display: standalone`. No service worker, no entry text in localStorage.
Before the first entry the screen says plainly that Mônica reads what is concluded. Google sign-in must work from the
iPhone home-screen icon: use a full-page redirect, never a popup.

Staff: patient page gains "Acesso da paciente" (access + invite link to copy) and "Anotações da paciente" (concluded entries + changes) · "Pedidos de
remarcação" list · "Horários de atendimento" (week editor + blocks). New nav rows need a `status_pagina` row.

Seed header (all products): avatar menu opens by TAP as well as hover, and offers a photo upload when the host passes
`onUploadPhoto`. Additive props only.

## 10 · Acceptance criteria (each named in its test)

- AC1 patient A gets 404 on every id of patient B (sessions, requests, entries) and never sees B in any list or slot.
- AC2 the portal app exposes exactly the §5 routes + health; a patient JWT is refused on every staff route.
- AC3 no JWT → strict 401 on every non-public portal route.
- AC4 an invite works once, expires, is revocable, is stored only as a hash; two concurrent claims → one winner.
- AC5 nothing but `/me`, `/consent`, `/invites/*` answers before the current consent version is accepted.
- AC6 a draft is invisible to staff; conclusion makes it visible; edit shows the current text plus "editada"; delete
  removes the row and leaves only "apagada" with its date.
- AC7 a slot held by another patient's weekly schedule three weeks ahead is never offered.
- AC8 the §6 machine: every illegal transition 409; no duplicate session; no confirmed request without a new session.
- AC9 finance shows only the patient's own entries and no write route exists.
- AC10 a WhatsApp failure leaves the patient's action saved and a recorded failed notice.
- AC11 no response, log or event carries clinical notes, administrative notes or entry text outside its own route.

## 11 · Security amendments (review of 2026-12-22) — these WIN over any section above

**S1 Clinic confirms the account (all).** `portal_accounts.status` = `aguardando_confirmacao | ativa | suspensa`. A claim
creates `aguardando_confirmacao`. In that state `GET /me` returns only `{status}`, and every other route 403
`AGUARDANDO_CONFIRMACAO`; nothing from the client record leaks, not even the name. `Me` gains `status`. Staff: access
state gains `aguardando_confirmacao` + `claimed_email`, `claimed_at`; routes `POST /clients/{id}/access/confirm` and
`/access/reject` (admin; reject removes the link and allows a new invite). UI prompt: "Confirme com a paciente por
outro canal que esta conta é dela". A claim notifies the bell. Token ≥ 256 bits; validity **72 h**, not 7 days.
Events + `conta_confirmada`, `conta_rejeitada`.

**S2 Old accounts (BE, FE).** "Verified e-mail" is NOT proof: core sign-up confirms any address. If the auth user
predates the invite, claim removes every identity except the one used now, randomizes the password, revokes all
sessions and answers 409 `REAUTENTICAR` (with the link kept in `aguardando_confirmacao`); FE sends her to Google or to
password recovery. EXCEPTION: an auth user with a `noctus_users` row is NoctusAI/clinic staff — never touch its
credentials; refuse with 409 `CONTA_DE_EQUIPE`. Google button ships OFF until core stops confirming unproven e-mails.

**S3 Portal container (BE; compose at release).** Own container, same image, `uvicorn app.portal_main:app`; NO root
`env_file`, only a named allowlist; no scheduler; no WAHA/connector key. Notices: the portal writes an outbox row, the
STAFF app sends. `serve_spa` passed explicitly (the image's `SERVE_SPA_DIR` is the staff bundle).

**S4 Who reads (BE, FE staff).** Diary needs `require_clinician` = explicit per-user grant in this org (new table
`clinician_grants`, granted by an org admin, evented). Admin role alone, and any org-picker/acting session (NoctusAI
support included), gets 403 `SOMENTE_TERAPEUTA`. Each read writes `anotacao_lida` (actor, entry ids, time) BEFORE
answering; audit write fails → read fails. `preference_text` field label: "não escreva nada íntimo aqui".
The existing clinical-note route keeps its present gate in this slice; moving it is a separate owner decision.

**S5 Exact routes (BE).** `create_product_app` always adds `mfa`, `me`, `supabase_breaker`: add an additive seed
opt-out; portal boot FAILS if its route table ≠ allowlist. `require_patient` uses the license-ungated identity
dependency (keeper entry with reason) and reads account status from the DB on every request.

**S6 Grants (BE).** Verified live: the schema's DEFAULT PRIVILEGES give `authenticated` read/write on every new table.
027 does `REVOKE ALL … FROM PUBLIC, anon, authenticated` on each new table and revokes that default (tables and
sequences); new functions lose EXECUTE for those roles. Test with `has_table_privilege` after replay.

**S7 Object scope (BE).** Every id from the patient is loaded by `(org_id, client_id, id)`; one identical 404 body.
Responses are strict models built field by field, never organ dicts. Consent exemptions are exactly `GET /me`,
`GET/POST /consent`, `POST /invites/claim`, `POST /logout` (204, revokes this session, `Clear-Site-Data`). `PATCH /me`
records which fields changed and notifies the clinic. The account binds to `user_id`; e-mail is display only.

**S8 Reschedule is one transaction (BE).** Confirm/accept call ONE service-role-only SQL function: per-org lock →
request state → session still `agendada` and future → slot free → old session `remarcada` → new session →
`new_session_id` + events. Booking follows and is retryable. A staff change to the session closes its open request.
Slots: max 6, max 2 per day; "outside", "busy" and "blocked" give one identical 409. Per account: 5 requests/day.

**S9 Session on a shared phone (FE portal, BE headers).** Idle logout after 15 min (config), also on resume; max 7
days, server-enforced. "Sair" on every screen = this device + cache cleared; "Sair de todos os aparelhos" in profile.
Quick exit on every diary step: neutral site at once, signed out. PKCE. Invite token: sessionStorage only, deleted
after claim, never in `redirect_to`; if it is missing after an e-mail round trip, ask her to open the invite again.
CSP ENFORCED on the portal host (no inline script; connect-src self + our Supabase), `Referrer-Policy: no-referrer`,
no third-party script. Entries always render as plain text, on both sides.

**S10 Data at rest and erasure (BE, FE).** Encrypt `happened, mind, did, answer, extra` and `preference_text,
reply_text` with `noctusai_lib.security.field_crypto`, bound to table+row+column, own key. Staff action "Apagar
anotações e acesso": real DELETE of entries, photo, link, consents' personal refs — works even when finance exists;
finance stays; `portal_events` refs nulled through one sanctioned function. Patient can ask for closure in the profile.

**S11 Cap.** Config `max_active_accounts = 3`; the 4th confirm is 409 `LIMITE_PILOTO` until a lawyer-approved consent
version is recorded.

Additional criteria: AC12 stranger claims a valid link → no data before confirm, none after reject. AC13 pre-registered
password and old refresh token are dead after claim; a staff account is untouched. AC14 org admin without grant and
acting support get 403; a clinician read leaves exactly one audit row. AC15 raw rows hold only ciphertext; swapped
ciphertext fails. AC16 erasing a client that has finance leaves no entry, photo or link.

Go-live list: core sign-up fix + Google flag · exact redirect URLs in Supabase (no wildcard) · core OAuth callback
refuses patients · backup decided + one restore drill · field-crypto key escrow · RIPD · iPhone home-screen login
tested on a real device.

## 12 · Mônica's calendar (owner, 2026-12-22) — REPLACES the window/block editor of §3, §7 and §9

Google-Calendar-like: she sees EVERY hour that is hers, taken or free, and clicking an event opens it. A free hour is an
event she publishes; filling it means putting a patient inside that event. A patient sees only her own sessions, plus
the free hours offered when she asks to reschedule.

**Tables.** `availability_windows` and `availability_blocks` are DROPPED from the design. Instead:
- `availability_slots`: recurrence `semanal|unica` · weekday (semanal) or slot_date (unica) · start_time · duration_min
  · starts_on · ends_on null · status `aberto|preenchido|encerrado` · filled_schedule_id/filled_session_id null
- `availability_slot_exceptions`: slot_id · occurrence_date · UNIQUE(slot_id, occurrence_date) ("not this week")

Patients stay in the EXISTING `clients` table (Pacientes list/detail); no second patient table is created.

**Free slot (replaces §6's definition).** An occurrence of an `aberto` slot, without exception, that overlaps no live
session of any client and no future occurrence of an active weekly schedule. AC7 still holds. A one-off reschedule into
a weekly free slot takes only that date. The hour the patient leaves is NOT published automatically.

**Staff API (`/api/portal-admin/calendar`).**

| Route | Gate | Body → data |
|---|---|---|
| `GET ?from=&to=` (≤ 62 days) | staff | `[Event]` |
| `POST /slots` | admin | `{recurrence, date, start_time, duration_min, ends_on?}` → 201 slot; overlap 409 `HORARIO_OCUPADO` |
| `PATCH /slots/{id}` | admin | `{start_time?, duration_min?, date?, ends_on?, scope}` |
| `DELETE /slots/{id}?scope=&date=` | admin | 204 |
| `POST /slots/{id}/fill` | admin | `{client_id, mode:"semanal"|"unica", date, price_cents?}` → `{schedule_id|null, session_id|null}` |
| `POST /events` | admin | `{client_id, recurrence, date, start_time, duration_min, price_cents?}` — a taken hour created directly |

`scope` = `esta | esta_e_seguintes | todas`.
`Event {key, kind:"sessao|previsto|livre", starts_at, duration_min, recurring, client_id, client_name, session_id, schedule_id, slot_id, status, status_label, open_request_id}`
`previsto` = a future occurrence of a patient's weekly schedule whose session is not created yet (sessions exist only
one week ahead), so the panorama is complete. Fill `semanal` on a weekly slot creates the client's weekly schedule and
marks the slot `preenchido`; `unica` creates one session and leaves the weekly slot open on other dates. Fill is one
transaction or fully compensated: never a schedule with the slot still open, never two patients in one occurrence.

**Screen.** One calendar (week on desktop, day/agenda on phone; month as overview): taken, forecast and free are told
apart by more than colour. Click an empty hour → create: free hour or a patient's hour, once or weekly. Click a free
event → details + "Colocar paciente" (search existing or "Nova paciente" inline, which uses the existing create) + edit
+ remove. Click a taken event → the existing session detail (status, reschedule, notes, payment). Drag is optional and
never the only way. Start from the seed `calendar` organ (`seed/lib/frontend/src/calendar`) and the clients agenda;
extend by declared additive seams, do not fork.

AC17 patient B never sees A's sessions, nor that an hour is taken, by whom or why. AC18 two concurrent fills of one
occurrence → one 200, one 409. AC19 the calendar shows a weekly patient three weeks ahead as `previsto`.

## 13 · Gaps closed after the first patient screens (2026-12-22)

- **Editing a concluded entry is private until she publishes it.** `PATCH /diary/{id}` on a concluded entry stores an
  encrypted pending edit; Mônica keeps reading the published text. `POST /diary/{id}/conclude` publishes it (that is
  when `edited_at` and `anotacao_editada` happen); `DELETE /diary/{id}/pending` discards it → Entry. `Entry` gains
  `pending: {any of happened, mind, emotions, did, question_id, answer, awakened_ids, extra, bring} | null`,
  patient API only; the `DELETE` also succeeds when nothing is pending. Idle logout and quick exit never publish. AC20.
- **Account closure.** `POST /me/closure-request` `{}` → 204, idempotent while open; event `encerramento_pedido`, bell +
  WhatsApp notice; staff access state and the patient's `/me` gain `closure_requested_at` (ISO or null). Replaces the WhatsApp link in the profile.
- **Why there is no access.** 403 codes: `SEM_VINCULO` (never linked, rejected or erased) and `CONTA_SUSPENSA`.
- **Finance totals.** The organ's `open_cents` INCLUDES overdue. Portal shows two figures, "Pago" and "Em aberto", and
  when `overdue_cents > 0` a line inside "Em aberto": "sendo R$ X em atraso". Never two cards adding the same debt.
- **Header.** The avatar circle (photo or initials) sits beside "Sair" and opens the profile (owner asked for it).
- **Home.** "Escrever um registro" is visible without scrolling at 360×640.

## 14 · Fixes from the code security review (2026-12-22, before day 1)

- **Claim needs a password login (F1).** With the e-mail identity, `POST /invites/claim` accepts only a session whose sign-in
  method is `password`. Any other method (confirmation link, recovery link, magic link) → 409 `ENTRE_COM_SENHA`, and the
  invite stays usable. Someone may have planted a password on her address first; a password login proves the stored one is
  hers. Portal: after the confirmation or recovery link she types her password once, then the claim runs. The Google
  path keeps its rule. AC21.
- **The credential reset leaves nothing behind (F2, F3, F9).** Password replaced before AND after the sessions go; one-time
  tokens, second factors and pending e-mail/phone changes are cleared too; the function re-counts and raises if anything
  remains. The privilege pre-check of migration 027 covers every `auth` table it touches. AC22.
- **Support cannot open the door (F4).** Invite, revoke, confirm, reject, suspend and reactivate require an admin of the
  clinic itself, like erase and grant. AC23.
- **Deleting a patient (F5).** The ordinary client delete → 409 `TEM_DADOS_NO_PORTAL` while she has an account, entries, a
  photo or a key vault; the message sends the staff to "Apagar anotações e acesso" first. AC24.
- **Granting the reading right rings (F6).** Bell + WhatsApp notice kind `leitura_autorizada`, no names; opens
  `/configuracoes/leitura`.
- **Everything she answers is sealed (F7).** `emotions`, `question_id`, `awakened_ids` and `bring` are encrypted like the
  texts, in drafts, published entries and pending edits. AC25.
- **Functions (F8).** No function of the schema is executable by `anon` or `authenticated`: tested over the whole schema.
  `portal_identity` alone may guard only claim and logout (F11).
- **Erasure and her login.** Erasing ends her access and removes what she wrote; the login itself (e-mail, password) stays,
  because the address may be used by another NoctusAI product. The staff screen says so.
