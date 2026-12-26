# Assistant

A small, simple noc product around **one personal WhatsApp line**. It pairs the line (QR), receives inbound 1:1 text
messages through a signed webhook, appends each as a pending **intake** row and classifies it as about scheduling or
not (S3, classification only - D48). Since 2026-11-12 it can also **answer** (live reply, below): the owner's assistant
agent, hosted in the `agents` product, replies on the same line. It never marks as read, shows typing or presence.

## Stack

- **Backend**: FastAPI via `create_product_app()` (port 8021), schema `assistant`.
- **Frontend**: `createProductApp()` + the seed `WhatsAppConnectionsPage` organ (port 8250), pt-BR.
- **Catalog**: `deploy_scope = 'dev'` (core migration 119). Prod exposure is the owner's decision.

## What is mounted

- `/api/whatsapp/connections*` (admin) - QR pairing, status, start/restart/logout/recover.
- `POST /api/whatsapp/webhook/{token}` - the inbound webhook. **HMAC required**: no `ASSISTANT_WAHA_WEBHOOK_HMAC_SECRET`
  means every call is a 401 and a deploy refuses to boot.
  The line is the owner's personal live line (`send: enabled`, no edge, no `webhook_relay`): WAHA posts DIRECT to the
  product URL (`webhook_base_url`, pinned by `test_webhook_relay_base.py`).
- `POST /api/classificacao/replay` (admin) - re-classify chosen rows under the registry's current prompt/model
  (new `ai_outputs` rows only).
- `GET /api/classificacao/amostra` (admin) - stratified sample for labelling; `modo=cego` (default) hides the
  model's verdict and skips messages the caller already labelled.
- `POST /api/classificacao/rotulos` (admin) - one owner label (`agendamento|nao_agendamento|nao_sei`, `rodada`) as an
  append-only event (`ai_feedback_events`, migration 018); a relabel is a new `rodada`, never an update.
- `GET /api/classificacao/rotulos/progresso` and `.../rotulos/concordancia` (admin) - own progress; model verdict vs
  owner label as counts (the only place the verdict is shown). UI: page `/avaliacao` (blind, keyboard 1/2/3).
- `POST /api/google/connect/start`, `GET /api/google/status`, `POST /api/google/disconnect`, `GET /api/google/prova`
  (admin) - the in-app "Conectar Google" (S7, D50); `GET /api/google/oauth/callback` - the signed redirect target.
- `GET .../connections/{id}/chats`, `.../chats/{chat}/messages` (GET read / POST send), `.../chats/{chat}/read`,
  `POST .../backfill`, `GET .../events` (SSE) (admin; tier `org`) - the owner's **conversations** (seed
  `WhatsAppInbox` organ; UI page `/conversas`), see below. Mark-read is local only: it never shows blue ticks.

## Processos de venda (BFF + UI, 2026-12-05)

The module of the ONE sales processes (stream `processo_venda` in social-wiring; contract rev5, branch `feat/sw-processos-venda-contract`).
The browser only calls this product: `/api/processos/*` (tier `org`, user JWT, strict 401) is proxied to SW
`/api/assistant/processos/*` with hop 1 = the platform `noc_` token (`ASSISTANT_SW_PROCESSOS_TOKEN`, scope `processos:*`) and hop 2 = a
<=30 s Ed25519 assertion bound to the request (`ASSISTANT_SW_ASSERTION_PRIVATE_KEY` + `ASSISTANT_SW_ASSERTION_KID`; base URL
`ASSISTANT_SW_BASE_URL`). The user's JWT is forwarded only for AAL2 steps (the folder export; contract approval asks for none); SW's `aal2_obrigatorio` is renamed `mfa_required` so the
seed api client runs the MFA dialog. Any of the four empty => a declared 503. UI (rev6, three screens): `/processos` (list), `/processos/:id` (one page, no tabs; a
corretor reads the same page from `/status`), `/processos/novo`; `/processos/acessos` and `/processos/avisos` redirect to the list. Buttons come only from
`passos_possiveis`, the role only from `GET /eu`. rev7 (screens): list filters read "Para eu fazer" / "Em andamento" / "Encerrados"; a typed date the field rejects blocks the submit (seed `DateField.onValidityChange`); an offer below half or above 1.5x the property's list price is confirmed once (`ConfirmarValor`), never blocked; a new case enters the cached lists the moment it is registered, and a command answer moves the row in every cached list and board at once (new stage, place in the funnel order, leaving a list it no longer belongs to, counters; `processos/linhas.ts`, `leads/linhas.ts`), with the lists also refetching on window focus; a closed case reads as what it is (recusada / desistida / preterida / cancelada / concluída). Triagem is a separate closed module, not here.
Skipped in the MVP (marked `NOC-REMEDIATE`): zip export, AI panel, checklist field.

## Conversas (the owner's inbox, migration 022)

Owner decision 2026-11-12: the personal line's 1:1 conversations are kept, in both directions, so the owner can read and
answer them in the app and the assistant can be evaluated over time (this reverses 015's "no chat log" for the owner's own
line). `app/services/inbox_mirror.py` (`MirrorChatStore`) is the store behind the webhook: every 1:1 message (groups, status,
broadcast and the exclusion list are dropped) lands in the seed `whatsapp_chats` / `whatsapp_messages` (service-role only,
no browser policy), including the owner's sends and the assistant's replies; the intake queue below is fed exactly as before
(inbound only, live-only: a message older than 24h, i.e. a backfill, never reaches it). The owner's own text (`from_me`,
not API-sourced) is appended to the agent's thread as `humano` without a turn (`app/services/humano_para_agente.py`, agents'
`POST /api/channels/threads/{id}/mensagens`) so the agent does not contradict it. Per-chat agent pause: the organ stores
`agent_paused` and `guarded_on_message` skips the live reply for a paused chat (fail closed when the flag cannot be read);
the owner's own sends still reach the agent's thread. Per-chat LGPD delete (`POST .../apagar-dados`, admin): the hook
`app/services/conversa_apagar.py` erases that chat's intake rows, events, classifier verdicts and jobs
(`assistant.apagar_dados_conversa`) and the agent's thread (`delete_conversation_data`) before the organ erases the chat. Inbox realtime needs `REDIS_URL` or
`ASSISTANT_INBOX_REALTIME_IN_PROCESS=true` (a single-worker choice); a deploy with neither refuses to boot.

## Leads (pre-venda, UI)

`/leads` (tabs Minhas tarefas, Todos, Painel, Encerrados) and `/leads/:id` (Resumo, Cliente, Documentos, Histórico), on the same work-screen kit as
Processos. The browser calls `/api/pre-venda/*` (the BFF, `pre_venda_router.py`); `frontend/src/leads/api.ts` is that adapter and the tests
swap it via `setPreVendaApi` for `leads/testing/goldens.ts`, which answers only from `leads/__goldens__` (copies of
the contract's `pre-venda-goldens` folder; a test fails when that folder changes once it is in the tree). The sidebar link shows only to the staff
of the module (`papeis` of `GET /api/pre-venda/eu`). "Quer fazer proposta" asks Financiado or À vista; cash opens `/processos/novo` pre-filled, financed first asks whether the credit is already approved (in the bank's app: straight to the proposal; not yet: the lead goes to the "Aprovação de crédito" column, between "Já visitou" and "Proposta", where it is approved or refused). Every proposal comes from a lead and from a visit that happened (owner 2026-12-11): the Processos header offers "Novo lead" (opens the Leads drawer), never a loose "Nova proposta"; `/processos/novo` without a lead (`pages/processos/NovaPropostaRota.tsx`) says "Comece pelo lead" and creates nothing. A visit records its property (`marcar_visita` `imovel_codigo`), the lead exposes `visitados`, and "Fazer proposta" is offered per visited property (no property recorded: the form asks which). A lead may have several proposals at once; its page lists each (property, stage, link: `leads/components/PropostasDoLead.tsx`). The lead is linked
in the SAME command that creates the proposal (owner 2026-12-12): the form sends `caso_id` and the server writes the link in the proposal's first event; a request without a lead is refused (422 `lead_obrigatorio`), a financed lead without approved credit is refused before anything exists. The create answer is about the processo only, so the form then reads the lead's case once (`useCasoMudouNoServidor`, the same cache targets as a lead command) and the lead's card moves to "Proposta" in every cached list and board at once.

**Vendedores (2026-12-21).** The Resumo of a lead shows who sells the property: the owner(s) and each spouse (`leads/components/VendedoresDoLead.tsx`,
form in `GavetaVendedor.tsx`, own seam and cache writes in `leads/vendedores.ts`, `setVendedoresApi` in tests). They belong to the imóvel, come from Vista
by a job in social-wiring or are registered here; CPF and RG arrive masked and a form sends one only when typed. Contract: `pre-venda-CONTRACT.md` section 5d.

**Planilha and Relatórios, the server side** (`app/routers/leads_router.py`, `/api/leads/*` -> SW `/api/assistant/leads/*`, contract
`products/social-wiring/projects/leads-relatorios-CONTRACT.md`): the table of every lead that arrived, quick add, line edit, the filter options,
the reports (list, open, custom, xlsx/pdf file), the owner's report settings and the canais / atendentes. Same two-hop door as the board
(strict 401 first, closed method + path list, one SW call per request, SW's 401 becomes a 503). The export is the one answer that is a file:
`SwCall.arquivo` keeps its bytes, type and name. SW decides who is of the team (403) and who is the owner.

**Planilha and Relatórios, the screens** (`frontend/src/leads/planilha`; they replace the office's "CONTROLE LEADS" spreadsheet). Two more tabs of
`/leads`: **Planilha** is every lead that arrived, one per line (month / week / other dates, filters and the open line `?linha=` all in the address),
while Todos / Painel are the CASES in progress; the first line of the tab says so and links across. The header button follows the tab
("Adicionar à planilha", "Gerar personalizado", "Novo lead"). An edit sends only the changed fields. A canal or atendente nobody recognised is shown
as it was written. **Relatórios** lists the closings and opens one at `/leads/relatorios/:id` (frozen numbers, Excel / PDF, delivery history; a dry
run or a missing e-mail service is never said as sent). Tests answer only from `planilha/__goldens__` (copies of
`products/social-wiring/projects/leads-relatorios-goldens`, freshness gated). Not on screen: the hand-made counts of the old sheet (`payload.referencia`)
and the spreadsheet import.

**Datas retroativas** (owner 2026-12-14): a late process keeps its REAL moment. "Visita marcada" (`GavetaDia minimo="passado" comHora`) takes a past day up to a year back plus an optional hour (`hora`); "Sim, aconteceu" opens `GavetaVisitaAconteceu` ("Quando foi a visita?", default `momentoDaVisita`: the booked day + hour once passed, else now; a past day with no hour asks it) and sends `realizada_em`; "Novo lead" has "Chegou em" + Hora (default now, `chegou_em` sent only when changed). `leads/components/CampoMomento.tsx` composes the seed `DateField` (max today) with an hour input; `leads/datas.ts` converts the org day + hour to the instant with its offset (`instanteDe`, `momentoDe`, `erroDoMomento`: never the future, never more than a year back). The history shows "· registrado em" when the server's `registrado_em` differs from `quando`.

The property's ad (owner 2026-12-12, phase 1): when a proposal is accepted the case header shows "Tirar o imóvel <código> do anúncio (Vista: site e portais)." with a "Feito" button, and when the deal falls after that, "Negociação caiu — reativar o imóvel <código> no anúncio?" with "Feito" (`processos/components/caso/Cabecalho.tsx` `AvisoDoAnuncio`, from the ficha's `anuncio` + the `anuncio_retirado` / `anuncio_reativado` step the server offers; type `AnuncioPendente`). Staff only; the owners also get it on WhatsApp.

**Documentos** (owner stage map 2026-12-11; `leads/components/DocumentosLead.tsx`): the company's minimum documentation per lead stage
(Primeiro contato: nome, telefone, como paga, e-mail -- data from the record, nobody types; Antes da visita: identidade do comprador;
Depois da visita, financiado só: formulário do banco, renda, FGTS, endereço; Proposta: e-mail, matrícula, IPTU) with what is still missing,
read from `GET /api/pre-venda/{id}/documentos` (the rows come from SW's ONE catalog, `processos/documentos_etapas.py`, the same one the
sale's checklist uses). The office uploads on a broker's behalf: every upload says who SHOULD have collected it (pre-filled with the lead's
broker, or "o escritório") and, optionally, who sent it and by which channel. Upload = `POST {id}/documentos/uploads` -> raw `PUT
{id}/documentos/{doc}/conteudo` (the BFF's only <= 50 MB route, content type passed through) -> `POST .../confirmar`. A missing document
warns, it never blocks a step. Who may upload at which lead stage is SW configuration (`documentos.enviar`, default: staff always, the broker
off). When the lead becomes a proposal its files go to the sale by reference. `GET /api/pre-venda/documentos/responsabilidades` (staff only)
is the read of who should have collected what (no screen yet).

## Input contract (before anything is stored)

The INTAKE queue takes inbound only (no `from_me`, no API-sourced), 1:1 only (no groups / status / broadcast), minus
`ASSISTANT_EXCLUDED_NUMBERS`; then `assistant.append_intake` dedups on the WAHA message id, keeps text only (media
without text is `skipped`), and is forward-only from the connection's `paired_at` (stamped when WAHA reports
`WORKING`). The third party is stored as an HMAC'd `chat_ref` (`ASSISTANT_IDENTITY_HMAC_KEY`), never a phone.

## Data (migration 015)

`whatsapp_connections` (+ `paired_at`), `intake_messages` (outcome enum, `retain_until` = 90 days) and the append-only
`intake_messages_eventos` (one row per outcome change, same transaction, via `append_intake` / `set_intake_outcome`).
All tables are service-role only.

## Classifier (S3, migration 017)

An insert of a `pending` intake row enqueues `assistant.classificar_intake` (trigger, same transaction) and wakes the
in-process seed jobs `Worker` (idle backoff 1 s to 30 s). The worker sends the message TEXT only to the registry row
`assistant.classificador_agendamento` (`chamar_ia`, Haiku 5.5), parses `{is_scheduling, confidence, reason_code}`
strictly and writes it with `assistant.record_classification` into `ai_outputs` - one row per (message,
prompt_version, model). Budget refused or unverifiable => `skipped_budget` (text KEPT until `retain_until`; the replay
route can classify it later); invalid output => `failed`. The worker does
not start without an enforced `LLM_SPEND_LIMITS` entry (rows stay `pending`). Definition:
`project-history/assistant-chatbot/s3-definicao-agendamento.md`.

## Live reply (owner decision 2026-11-12, migration 021)

**Off by default** (`ASSISTANT_REPLY_ENABLED=false`): the product only shadows. When on, each admitted inbound text (the
intake contract above, 1:1 only, never a group/status/broadcast, never pre-pairing history) is handed - after the intake
row is committed, scheduled in the background so the webhook still acks WAHA at once - to `app.live.resposta.LiveReplier`:

1. **Turn**: `AgentsClient.run_turn` (seed `noctusai_lib.integrations.agents_channel`, same shape as social-wiring's lead
   path; `agent_key` = the one named by the org's platform grant (below), conversation key = the HMAC'd `chat_ref`, the number rides only in the
   request's `contact.phone_e164` so `agents` can match its own list). `agents` decides on/off and the allow-list: a
   not-served status (`agente_desligado`, `restrito_avaliacao`, limits...) means NO reply and never an error to the
   contact; a typed client error means no reply + a log + an event.
2. **Send-seam guard** (defence in depth, independent of the turn): before any send it re-reads the agent's on/off +
   allow-list from `agents` (`app/live/controles.py`, ONE adapter: `CAMPO_LISTA = "contatos_permitidos"`, parsed by the seed `ControleInfo`/`AgentStatus`; absent = unreadable = closed). Off, or a non-empty list that
   does not name this number, refuses; **unreadable (error / field absent) refuses - fail closed**. **Empty list = every
   number allowed.** The allow-list and the agent on/off live in `agents` (owner-edited there), not here.
3. **Send**: one WhatsApp message per paragraph through the seed WAHA client under the line policy (`send: enabled`),
   `ASSISTANT_REPLY_PARAGRAPH_DELAY_SECONDS` apart; no mark-read / typing / presence. A partial delivery is recorded, never
   blindly retried.
4. **Event**: every attempt appends ONE immutable event to `assistant.respostas_eventos` (migration 021, tier:service,
   INSERT-only, `UNIQUE (intake_id)`): `enviada | enviada_parcial | recusada_lista | agente_desligado |
   controle_indisponivel | sem_atendimento | erro_turno | erro_envio | mensagem_antiga`, a reason code and counts. No phone
   number, message text or reply text is stored. Silent no-ops (switch off, group, history) write nothing.

**The agents credential is a platform grant, not env** (KB § PATTERNS/backend/platform-grants.md). `agents` mints the agent's
personal channel token and DELIVERS it to `PUT /api/platform/grants/agents` (one-shot delivery token minted into
`assistant.api_tokens`, scope `platform:grant-receive`; no token = strict 401); `app/services/agents_grant.py` stores it Fernet-encrypted
in `assistant.agent_grants` (migration 023, tier:service, one row per ORG AND AGENT since migration 026: `?agent_key=` names the agent, the delivery token is bound to it; `acesso_do_org(org, agent_key)` requires the key and the WhatsApp line pins `assistente-pessoal`) and `DELETE` of the same
route (naming the agent) drops only that agent's row. Every change appends an event to `assistant.agent_grants_eventos` (concedido | rotacionado | revogado | agente_alterado; token prefix
only) from a trigger. The base URL resolves from `PRODUCT_URL_AGENTS` like social-wiring. The live reply reads the org's grant per
message: an org with **no live grant answers nobody** (one `erro_turno / sem_grant_agents` event), never a Fake, never a boot failure.
Connect it in `agents` Studio, Conexoes da plataforma: agent `assistente-pessoal` -> product `assistant` -> the owner's org.

Boot refuses (`LiveReplyConfigError`) when the switch is on and the WAHA base URL / line policy (must be `send: enabled`), the identity
key or `ENCRYPTION_KEY` is missing. Messages older than `ASSISTANT_REPLY_MAX_AGE_SECONDS` (900)
are not answered. Debounce: a conversation must be quiet for `ASSISTANT_REPLY_DEBOUNCE_SECONDS` (4 s) and its whole burst becomes ONE turn and ONE reply (one event per message, same outcome, `dados.lote`); one turn at a time per conversation (in-process lock). The attempt's event is written after the send, so a crash mid-reply can leave no row (`NOC-REMEDIATE[assistant-reply-claim-before-send]`).

## Owner settings (`/configuracoes/leads`, `/relatorios`, `/cadastros`, `/processos`)

Tabs shown only to the owner of each module (pre-venda `eu.papeis` has `dono`; processos `eu.papel == "dono"`); the server
refuses anyone else's save with 403. **Leads**: Coordenação / Gerência switches per person (PUT `/api/pre-venda/equipe/{id}`,
saved at once), closing reasons (add / rename / remove / reorder; the key is made from the label once) and the default
responsible, saved as the whole stored configuration with `versao_base` (PUT `/api/pre-venda/configuracao`). **Relatórios**: weekly / monthly /
WhatsApp / e-mail switches (each saved at once, PUT with only what changed, `/api/leads/relatorios/configuracao`) and the e-mail list (a draft until "Salvar lista");
under each delivery switch the tab says what REALLY happens (`entrega`: live, dry run, not configured). **Canais e atendentes**: add, rename, switch
off (never deleted, old leads keep the name) and "Outro jeito de escrever" (the spellings the spreadsheet used). **Processos**:
default responsible of the steps, post-sale responsible and contract approvers, active staff only (PUT
`/api/processos/configuracao`, `versao_base` = fingerprint of those grants; SW records each change in
`processo_permissoes_eventos`). A 409 is shown next to "Salvar" and the typed changes stay. The "Modo implantação" switch
waits for `feat/processos-implantacao-arquivar` (`NOC-REMEDIATE[processos-implantacao-config]`).

## Google connection (S7, migration 019)

Settings tab `/configuracoes/google` (admin): Conectar / Desconectar, the connected account, the granted scopes and a
"Testar conexao" proof (next 5 calendar events + 5 most recent Drive files, names only; each half fails on its own).

- **Flow**: `connect/start` mints a server-bound single-use `state` (10 min, SHA-256 stored, bound to the org/user AND to the
  starting browser through the host-only cookie `__Host-ast_goauth` (Secure, HttpOnly, SameSite=Lax, Max-Age=600; the
  callback must present it, else 400 and the state is burned), one flow in flight per user, 10/min on `connect/start`,
  carries the PKCE verifier Fernet-encrypted in `assistant.oauth_states`) and returns the consent URL; Google redirects the browser
  to the callback, which consumes the state (unknown / replayed / expired / other-provider => 400), exchanges the code
  with the verifier and writes the grant to `assistant.oauth_credentials` (seed `CredentialStore`, Fernet at rest, one
  row per org). No route ever returns a token. The callback re-checks the starter is still an org admin; a reconnect revokes the previous refresh token; a persist failure
  revokes the new grant. Every connect/disconnect/reconnect_needed is an append-only row of `google_conexao_eventos`
  (trigger, same transaction). `disconnect` revokes at Google, then deletes (an unreachable Google still
  deletes locally and answers `revoked: false`). A dead refresh token flags `needs_reconnection` instead of a 500.
- **Scopes (least privilege)**: `openid`, `userinfo.email`, `calendar.events`, `drive.readonly`, `drive.file`. No Gmail,
  no full `calendar`, no full `drive`. Incremental auth is off, so the token carries exactly these.
- **Google Cloud Console** (the NoctusAI project, D39; OAuth consent screen -> Scopes must list the five above; OAuth
  client -> Authorised redirect URIs):
  - prod: `https://assistant.noctusai.com/api/google/oauth/callback`
  - local dev (only if used): `http://localhost:8250/api/google/oauth/callback` (+ `GOOGLE_OAUTH_REDIRECT_URI` to match)
- **Deploy needs** (assistant container env): `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` (the app identity,
  shared by every org - the only Google values in env), `ENCRYPTION_KEY` (already required). The redirect URI is derived
  from the product URL (`PRODUCT_URL_ASSISTANT` / registry). Missing any => the routes answer 503, never a Fake.

## Config

`ENCRYPTION_KEY`, `ASSISTANT_WAHA_BASE_URL`, `ASSISTANT_WAHA_SESSION`, `ASSISTANT_WAHA_LINE_POLICY`,
`ASSISTANT_WAHA_WEBHOOK_HMAC_SECRET`, `ASSISTANT_IDENTITY_HMAC_KEY`, `ASSISTANT_EXCLUDED_NUMBERS`,
`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REDIRECT_URI` (optional), `ASSISTANT_CLASSIFIER_ENABLED`, `ASSISTANT_CLASSIFIER_MAX_CHARS`, `LLM_SPEND_LIMITS` (enforced entry required),
`NOCTUS_SCHEDULERS_ENABLED`; live reply: `ASSISTANT_REPLY_ENABLED` (kill switch, default off), `ASSISTANT_REPLY_MAX_AGE_SECONDS`, `ASSISTANT_REPLY_PARAGRAPH_DELAY_SECONDS`, `ASSISTANT_REPLY_DEBOUNCE_SECONDS`, `ASSISTANT_OWNER_NUMBERS` (optional; comma-separated E.164 of the owner's other phones: a message from one reaches agents as `remetente=dono`, every other sender as `contato`; empty = nobody is the owner; never logged).

## Running

```bash
uvicorn app.main:app --reload --port 8021 --app-dir products/assistant/backend
cd products/assistant/frontend && npm run dev
```

- **Processos: the Planilha (2026-12-26).** `/processos/planilha` (staff only; `processos/components/PlanilhaProcessos.tsx`) draws every process of the read (`GET /api/processos`, `abertos` by default, `todos` / `encerrados` via `?situacao=`, up to the server's 100) as one table row: Etapa, Imóvel, Comprador, Corretor, Valor, Próximo passo, Com quem, Prazo, Última atividade, Ações. It is the ONE list that re-sorts: most advanced stage first (`processos/planilha.ts` `ordenarPorAvanco`; financiamento = escritura; ended last). Each row's "Ações" menu offers the board's move (`useMoverCartao`, shared with `Quadro.tsx`) and every `passos_possiveis` step of that process's ficha, read only when the menu opens (warmed on hover; never one read per row), drawn by `ItensDeAcoes` (shared with the case header's "Mais ações"). Writes go through the command hooks, so the row changes in every cached list at once. No backend change: the list read already carries stage, progress, deadline and last activity; "days in the stage" is not shown because no read carries the date a stage started.
- **Processos: documents read on confirm + generated minuta (2026-12-11).** In the Documentos tab, each confirmed identidade / CPF / certidão de estado civil / comprovante de endereço shows what social-wiring read from it (`processos/components/caso/DadosLidos.tsx`: value, confidence, "Lido no documento" when corrected); staff confirm or correct it (`POST /api/processos/{id}/partes/{parte}/dados`) and can ask for a new reading. In the contrato stage "Gerar minuta" (`GerarMinuta` in `CasoSecoes.tsx`) asks SW for a generated version (`POST .../minuta/gerar`, `origem: gerada`, no file); a 422 `dados_faltando` shows the named pt-BR list of what is still missing. BFF grammar: `documentos/{id}/extracao`, `partes/dados`, `partes/{comprador|vendedor}/dados`, `minuta/prontidao|gerar`, plus the missing `documentos/marcas` and `documentos/coleta`. Every checklist upload of the sale says who should have collected the document, with the same form as the lead's documents (`processos/components/QuemEntregou.tsx`, now shared by `leads/components/DocumentosLead.tsx` and `caso/ChecklistPorEtapa.tsx`): pre-filled with the case's broker from `GET /api/processos/{id}/documentos/coleta` (one click), or the office; optional who handed it over and how.
- **Processos: the sale's atendimento and the contract's document gate (2026-12-14).** Where the contract is prepared, `processos/components/caso/AtendimentoDaVenda.tsx` shows the social-wiring atendimento the sale is linked to and lets staff choose, change or take it off (`GET /api/processos/{id}/atendimentos?q=`, commands `atendimento_vinculado` / `vinculo_do_atendimento_corrigido`). `PreparoDaMinuta.tsx` draws SW's readiness: missing documents by stage (each leads to its checklist row), missing data as a second list, and where the sale and the atendimento disagree. Missing documents are a WARNING only (owner 2026-12-16, reversing 2026-12-14): "Gerar minuta" and "Enviar contrato" stay enabled and the list says what is still missing; SW never refuses for documents (`documentacao_completa` on the readiness read). A checklist row the atendimento already holds reads "no card do atendimento" and asks for no upload (`GET .../documentos-do-atendimento`, also in the BFF grammar).
- **Processos: each party linked to its Social Wiring lead (2026-12-16).** The sale's Documentos tab opens with "Quem compra e quem vende" (`processos/components/caso/PartesDaVenda.tsx`): each buyer/seller is linked to their SW person by choosing them in a drawer that searches the org's leads by name, phone, e-mail, CPF or RG (masked options: CPF, phone, broker, lead date tell homonyms apart); the proposal's person is suggested as buyer; Trocar/Tirar correct it. `useVinculoDaParte` fills the parties cache inside the write. `ChecklistPorEtapa` overlays `GET /documentos-dos-leads`: a row SW already holds for the linked people reads "Recebido · no Social Wiring (lead X)" with Abrir (signed link via `POST /documentos-dos-leads/{origem}/{id}/acesso`). Nobody found ⇒ "Não está na lista: cadastrar no Social Wiring" (nome + telefone ou e-mail) creates the person in SW and links in one write; options show each person's atendimento(s); "Ligar este atendimento" when the linked person has exactly one on the sale's property; "Certidões emitidas sem dono" offers consultas that match a linked person, attached only on the team's click. BFF grammar: `partes/leads`, `partes/leads/busca`, `partes/leads/cadastro`, `partes/leads/certidoes-soltas[/{uuid}/vincular]`, `documentos-dos-leads`, `documentos-dos-leads/(cliente|certidao)/{uuid}/acesso`.
- **Processos: spouses, procuradores, representantes and companies of the sale (2026-12-16).** Under "Quem compra e quem vende" the Documentos tab shows `processos/components/caso/EnvolvidosDaVenda.tsx` (reads `GET /partes/envolvidos`, writes the facts `conjuge_vinculado` / `vinculo_do_conjuge_corrigido` / `participante_vinculado` / `vinculo_do_participante_corrigido` through `useEnvolvidoDaVenda`, which re-reads the tree inside the write): the spouse IN THIS SALE with regime and wedding date, the qualification warnings (estado civil first, then the missing spouse; never a block), a spouse of another sale offered as "É o mesmo cônjuge?", an EMPRESA party (searched / created by CNPJ via `partes/empresas/busca|cadastro`) with its representante legal, procuradores, anuentes and intervenientes. The BFF grammar admits the three new routes.
- **Processos: the imóvel's owners offered as sellers (2026-12-18).** `EnvolvidosDaVenda.tsx` renders `EnvolvidosDaVenda.sugestoes_de_vendedor` (type `SugestaoDeVendedor`: SW `imovel_proprietarios` owners of the sale's imóvel not yet a party, masked, with their origem) as `sugestao-vendedor` rows; "Sim, ligar como vendedor" sends `parte_vinculada_ao_lead {lado: vendedor}` for a person (`useVinculoDaParte`, which now also refreshes `processoKeys.envolvidos` and falls back to its versao) or `participante_vinculado {papel: vendedor, tipo: empresa}` for a company. Nothing is linked by itself. The other direction lives in SW: a seller linked to a sale with an imóvel becomes its owner (origem venda, migration 436). Golden `partes_envolvidos_dono_sugerido`.
- **Processos: expired certidões (owner 2026-12-16).** SW marks a certidão older than 30 days `vencida` (checklist `situacao`, readiness `motivo`, card/lead rows `vencidas`, each with `emitida_em`/`vencida_em`); `ChecklistPorEtapa` and `PreparoDaMinuta` show "Certidão vencida em dd/mm/aaaa — refazer" (`textoVencida`) and count it as missing. A warning only: "Gerar minuta" stays enabled.
- **Processos: where each spouse of the minuta came from (2026-12-17).** `PreparoDaMinuta.tsx` exports `ConjugesDaMinuta` (rendered by `CasoSecoes.tsx` after the differences) reading SW's readiness `conjuges`: each spouse reads "Registrado nesta venda" or "Vindo do atendimento: ainda não registrado nesta venda", with regime and wedding date; any spouse from the atendimento adds a note asking to register it in the sale ("Cônjuges, procuradores, representantes e empresas"). A warning only.
- **Processos: Arquivar / Desarquivar (2026-12-10).** The owner's item in "Mais acoes" of the case page (shown when the server says `pode.arquivar` / `pode.desarquivar`, also on ended cases): a required reason, then a toast and back to the list; an archived case offers "Desarquivar" (`processo_arquivado` / `processo_desarquivado`).

## Suporte (chamados)

Cada usuário pode abrir chamados de suporte (botão "Abrir chamado" no chat de ajuda ou página "Meus chamados"). Os chamados vivem no Core (`public.suporte_chamados`, migration `suporte_chamados`), e este produto monta a API `/api/suporte/*` e o chat `/api/ajuda/*` do organ seed `noctusai_lib.domain.suporte`. Contrato: `project-history/plans/suporte/CONTRACT-suporte-chamados.md`.
