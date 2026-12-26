# Assistant — MASTER-PROMPT

> Authoritative development guide for the Assistant product (WhatsApp shadow line, D46, that can answer through the owner's agent).

## Purpose

The Assistant reads ONE personal WhatsApp line and never writes to it. Inbound 1:1 text becomes a pending intake row;
S3 classifies it as about scheduling or not (classification only, D48: no reply, no draft, no send). Plan and council ledger: `project-history/assistant-chatbot/`
(`phase0-d46-shadow-line.md` § 6 wins). Owner decision: a small, simple noc product called Assistant.

## Hard rules

- **One sender, behind a guard (live reply, owner decision 2026-11-12, OFF by default).** This product mounts no
  send/mark-read/backfill/chat-read routes (`whatsapp_router.py`, pinned by `test_whatsapp_shadow.py`); the ONLY code that
  sends is `app/live/resposta.py` (agent turn in `agents` -> bubbles), and only after the send-seam guard re-reads the
  agent's on/off + allow-list and passes (fail closed). The seed `WahaClient` enforces the line policy (`send: enabled`
  required). Never add another send path; never construct a raw `WahaClient(`; no mark-read / typing / presence.
- **The agents credential is a PLATFORM GRANT, never env** (KB § PATTERNS/backend/platform-grants.md). `agents` mints the personal channel token and
  delivers it to `PUT /api/platform/grants/agents` (seed receiver; one-shot delivery token in `assistant.api_tokens`, `app/auth_context.py` is a
  token-only `get_auth_context`: no token or a JWT = strict 401); `app/services/agents_grant.py` stores it Fernet-encrypted in `assistant.agent_grants`
  (migration 023/026, tier:service, one row per org AND agent: `?agent_key=` + an agent-bound delivery token, `acesso_do_org(org, agent_key)` requires the key and the live line pins `assistente-pessoal`) , `DELETE` drops only that agent's row, a trigger appends `agent_grants_eventos`. The live reply, the
  owner-message forwarder and the chat eraser call `agents_grant.acesso_do_org(org)` per use: no grant = no reply (`erro_turno / sem_grant_agents`),
  never a Fake, never a boot failure. The base URL is `PRODUCT_URL_AGENTS`. Never reintroduce `ASSISTANT_AGENTS_TOKEN` / `ASSISTANT_AGENT_KEY`.
- **Webhook HMAC is required.** `create_whatsapp_inbox_router(require_webhook_hmac=True)` (full inbox, admin-gated; since 2026-11-12); no secret
  => 401 to everything and a deploy refuses to boot (`required_prod_config`).
- **Webhook base.** `webhook_base_url()` is the product URL: the personal live line (`send: enabled`; mark_online /
  full_sync / auto_repair off) has no edge and no webhook relay, so WAHA posts direct to the product.
- **Input contract before storage:** `inbound_one_to_one_only(excluded)` then `assistant.append_intake`: dedup on the
  WAHA message id, forward-only from `paired_at`, text only. Third parties are an HMAC'd `chat_ref`, never a phone.
  Never log a phone, chat id or body.
  Owner flag: `ASSISTANT_OWNER_NUMBERS` (comma-separated E.164 of the owner's other phones, normalised by the platform phone
  normalizer; empty = nobody) sets `TurnRequest.remetente` = `dono` | `contato` (enum; unknown/`@lid` sender = `contato`) and is
  recorded in each reply event's `dados`. The numbers themselves are never logged.
- **Intake + event = one transaction.** The only writers are `assistant.append_intake` / `assistant.set_intake_outcome`
  (SECURITY DEFINER, service role); the outcome enum is `pending|classified|failed|skipped_budget|skipped_excluded|skipped`.
  Only `skipped` / `skipped_excluded` clear the body and are terminal (017 redefines `set_intake_outcome`): a budget
  outage never destroys data -- `skipped_budget` keeps the text until `retain_until` and a replay can classify it.
  `intake_messages_eventos` is append-only (GUC carve-out `assistant.retention_purge` for the retention job only).
- **Classifier (S3):** prompt + model only from the registry row `assistant.classificador_agendamento`; the model sees
  the message TEXT and nothing else; strict parse, never a guess; budget refused/unverifiable => `skipped_budget`;
  one `ai_outputs` row per (message, prompt_version, model); runs on the seed jobs Worker only (poll-budget line in
  `shadow/worker.py`); no live LLM call in tests.
- **Evaluation (S4):** the owner labels BLIND on `/avaliacao` (text only, never the verdict); labels are append-only
  `assistant.ai_feedback_events` events (seed template `ai_feedback_events_table_sql`; relabel = next `rodada`);
  `shadow/avaliacao.py` turns `resumo_rotulos` into agreement (`nao_sei` outside the denominator). Contract:
  `project-history/assistant-chatbot/s4-contrato-avaliacao.md`. The page shows third-party text: keep the notice, never log it.
- **Google connection (S7, D50):** the org admin connects Google in `/configuracoes/google`. `connect/start` mints a
  server-bound single-use `state` (SHA-256 stored, 10 min, bound to org/user AND to the starting browser via the host-only
  cookie `__Host-ast_goauth`, carries the PKCE verifier Fernet-encrypted in `oauth_states`); the signed `GET /api/google/oauth/callback` consumes it (unknown/replayed/expired => 400), exchanges
  the code and writes the grant to `oauth_credentials` (seed CredentialStore, one row per org). No route returns a token.
  Scopes are least privilege: openid, userinfo.email, calendar.events, drive.readonly, drive.file (no Gmail, no full
  calendar/drive); incremental auth is off. `disconnect` revokes at Google then deletes; a dead refresh token is the
  state `needs_reconnection`, not a 500. `prova` lists 5 events + 5 Drive file names; no live Google call in tests.
- **Access tiers:** every table `tier:org`, service-role only, no browser grant; every route admin-gated or the signed
  webhook.

## Layout

```
backend/app/
  main.py                 create_product_app + line policy registration + required_prod_config
  config.py               ASSISTANT_* settings (all empty by default, fail loud)
  routers/whatsapp_router.py   connections (admin) + inbox (admin) + webhook; services/inbox_mirror.py, humano_para_agente.py
  routers/classificacao_router.py   admin replay + blind stratified sample
  routers/google_router.py   Conectar Google (admin) + the signed OAuth callback
  routers/processos_router.py  Processos de venda BFF (tier org): closed-grammar proxy to SW, JWT forward on the AAL2 step only (pasta/exportar), errors verbatim
  processos/               assertion.py (Ed25519 hop-2 signer), client.py (Real httpx + Fake behind get_sw_client)
  services/google_connection.py   scopes, stores, provider, status, Google clients (seed factories)
  shadow/classificador.py  registry call + strict parse
  shadow/avaliacao.py     agreement math (verdict x owner label)
  shadow/worker.py        seed jobs Worker handlers, replay enqueue, start/stop
  services/intake.py      IntakeChatStore (the seam the seed ingest writes into) + chat_ref HMAC
  services/pairing.py     paired_at stamp/clear from WAHA session.status
backend/migrations/       001-011 seed spine · 014/016 nav rows · 015 intake (connections, intake, events, writers) · 017 classifier (jobs, ai_outputs, enqueue trigger, record/sample RPCs) · 019 Google connection (oauth_credentials, oauth_states)
backend/app/routers/leads_router.py   BFF of the leads table + reports (`/api/leads/*` -> SW `/api/assistant/leads/*`): closed method + path list, the report export handed over as a file (`SwCall.arquivo`)
frontend/src/pages/processos + src/processos/   Processos de venda UI, rev6: three screens (list, one case, Nova proposta); api.ts is the BFF adapter (tests swap it via setProcessosApi for `testing/goldens.ts`, which answers ONLY from the backend's `__goldens__/*.json`; the tests loop over those files, so a new golden is covered with no edit; importing it pins Date to the goldens' clock via testing/relogio.ts, read from `__goldens__/relogio.txt` that the SW suite writes from its CLOCK, so a golden's relative date never rots on the real calendar), hooks.ts key factory + cache writes, components/Passos.tsx renders buttons from the server's passos_possiveis (rev7: a date the field rejects blocks the step; an offer far from the list price asks once via components/ConfirmarValor.tsx; the form of payment of a counter-proposal is asked once, inside the composition) A proposal is created WITH its lead (`caso_id`), then the lead's case is read once and written into every cached lead list (`leads/hooks.ts` `useCasoMudouNoServidor`); the case header shows the property's ad notice (`anuncio`, type `AnuncioPendente`) with its Feito step.
frontend/src/pages/       Conexao (seed WhatsAppConnectionsPage organ), Dashboard, Equipe, Configuracoes (+ the Google tab; + the owner-only Leads, Relatórios, Canais e atendentes and Processos tabs)
frontend/src/configuracoes/   the owner's module settings: Leads (team roles, closing reasons, default responsible -> /api/pre-venda/equipe + /configuracao) and Processos (default + post-sale responsible, contract approvers -> /api/processos/configuracao); api.ts seam (tests swap it via setConfiguracoesApi), hooks.ts cache writes + 409 handling
frontend/src/leads/          Leads (pre-venda) UI: api.ts BFF adapter (tests swap it via setPreVendaApi for testing/goldens.ts, SW goldens only), hooks.ts reads + cache writes; components/DocumentosLead.tsx = the lead "Documentos" tab (minimum documentation per lead stage, upload on the broker's behalf with who should have collected it / who sent it / channel)
frontend/src/leads/planilha/  the leads TABLE and reports (tabs Planilha and Relatórios of /leads, /leads/relatorios/:id): api.ts BFF adapter (tests swap it via setPlanilhaApi for testing/goldens.ts, `__goldens__` only), linhas.ts = what a saved line does to a cached page, palavras.ts = every word and period rule; the owner tabs are configuracoes/{RelatoriosLeadsConfig,CadastrosLeadsConfig}.tsx
```

## Not here (later slices)

S4 labelling page (+ append-only labels), S5 LGPD artefacts + retention job,
S6 probe/personal line instances (devops). Owner-gated: pairing the personal number, the ToS risk acceptance.

- **Leads: datas retroativas (2026-12-14).** a late process keeps its REAL moment. "Visita marcada" (`GavetaDia minimo="passado" comHora`) takes a past day up to a year back plus an optional hour (`hora`); "Sim, aconteceu" opens `GavetaVisitaAconteceu` ("Quando foi a visita?", default `momentoDaVisita`: the booked day + hour once passed, else now; a past day with no hour asks it) and sends `realizada_em`; "Novo lead" has "Chegou em" + Hora (default now, `chegou_em` sent only when changed). `leads/components/CampoMomento.tsx` composes the seed `DateField` (max today) with an hour input; `leads/datas.ts` converts the org day + hour to the instant with its offset (`instanteDe`, `momentoDe`, `erroDoMomento`: never the future, never more than a year back). The history shows "· registrado em" when the server's `registrado_em` differs from `quando`.
- **Processos: the Planilha (2026-12-26).** Staff tab `/processos/planilha` (`processos/components/PlanilhaProcessos.tsx`): every process of the list read as one table row (Etapa, Imóvel, Comprador, Corretor, Valor, Próximo passo, Com quem, Prazo, Última atividade, Ações), the ONLY list that re-sorts: most advanced stage first, ended last (`processos/planilha.ts` `ordenarPorAvanco`). Each row: "Abrir" and "Ações" = the board's move (`useMoverCartao`, shared with `Quadro.tsx`) + every `passos_possiveis` step of that process's ficha, read only when the menu opens, drawn by `ItensDeAcoes` (shared with the case header's "Mais ações").
- **Processos: documents read on confirm + generated minuta (2026-12-11).** In the Documentos tab, each confirmed identidade / CPF / certidão de estado civil / comprovante de endereço shows what social-wiring read from it (`processos/components/caso/DadosLidos.tsx`: value, confidence, "Lido no documento" when corrected); staff confirm or correct it (`POST /api/processos/{id}/partes/{parte}/dados`) and can ask for a new reading. In the contrato stage "Gerar minuta" (`GerarMinuta` in `CasoSecoes.tsx`) asks SW for a generated version (`POST .../minuta/gerar`, `origem: gerada`, no file); a 422 `dados_faltando` shows the named pt-BR list of what is still missing. BFF grammar: `documentos/{id}/extracao`, `partes/dados`, `partes/{comprador|vendedor}/dados`, `minuta/prontidao|gerar`, plus the missing `documentos/marcas` and `documentos/coleta`. Every checklist upload of the sale says who should have collected the document, with the same form as the lead's documents (`processos/components/QuemEntregou.tsx`, now shared by `leads/components/DocumentosLead.tsx` and `caso/ChecklistPorEtapa.tsx`): pre-filled with the case's broker from `GET /api/processos/{id}/documentos/coleta` (one click), or the office; optional who handed it over and how.
- **Processos: the sale's atendimento and the contract's document gate (2026-12-14).** Where the contract is prepared, `processos/components/caso/AtendimentoDaVenda.tsx` shows the social-wiring atendimento the sale is linked to and lets staff choose, change or take it off (`GET /api/processos/{id}/atendimentos?q=`, commands `atendimento_vinculado` / `vinculo_do_atendimento_corrigido`). `PreparoDaMinuta.tsx` draws SW's readiness: missing documents by stage (each leads to its checklist row), missing data as a second list, and where the sale and the atendimento disagree. Missing documents are a WARNING only (owner 2026-12-16, reversing 2026-12-14): "Gerar minuta" and "Enviar contrato" stay enabled and the list says what is still missing; SW never refuses for documents (`documentacao_completa` on the readiness read). A checklist row the atendimento already holds reads "no card do atendimento" and asks for no upload (`GET .../documentos-do-atendimento`, also in the BFF grammar).
- **Processos: each party linked to its Social Wiring lead (2026-12-16).** The sale's Documentos tab opens with "Quem compra e quem vende" (`processos/components/caso/PartesDaVenda.tsx`): each buyer/seller is linked to their SW person by choosing them in a drawer that searches the org's leads by name, phone, e-mail, CPF or RG (masked options: CPF, phone, broker, lead date tell homonyms apart); the proposal's person is suggested as buyer; Trocar/Tirar correct it. `useVinculoDaParte` fills the parties cache inside the write. `ChecklistPorEtapa` overlays `GET /documentos-dos-leads`: a row SW already holds for the linked people reads "Recebido · no Social Wiring (lead X)" with Abrir (signed link via `POST /documentos-dos-leads/{origem}/{id}/acesso`). Nobody found ⇒ "Não está na lista: cadastrar no Social Wiring" (nome + telefone ou e-mail) creates the person in SW and links in one write; options show each person's atendimento(s); "Ligar este atendimento" when the linked person has exactly one on the sale's property; "Certidões emitidas sem dono" offers consultas that match a linked person, attached only on the team's click. BFF grammar: `partes/leads`, `partes/leads/busca`, `partes/leads/cadastro`, `partes/leads/certidoes-soltas[/{uuid}/vincular]`, `documentos-dos-leads`, `documentos-dos-leads/(cliente|certidao)/{uuid}/acesso`.
- **Processos: spouses, procuradores, representantes and companies of the sale (2026-12-16).** Under "Quem compra e quem vende" the Documentos tab shows `processos/components/caso/EnvolvidosDaVenda.tsx` (reads `GET /partes/envolvidos`, writes the facts `conjuge_vinculado` / `vinculo_do_conjuge_corrigido` / `participante_vinculado` / `vinculo_do_participante_corrigido` through `useEnvolvidoDaVenda`, which re-reads the tree inside the write): the spouse IN THIS SALE with regime and wedding date, the qualification warnings (estado civil first, then the missing spouse; never a block), a spouse of another sale offered as "É o mesmo cônjuge?", an EMPRESA party (searched / created by CNPJ via `partes/empresas/busca|cadastro`) with its representante legal, procuradores, anuentes and intervenientes. The BFF grammar admits the three new routes.
- **Processos: the imóvel's owners offered as sellers (2026-12-18).** `EnvolvidosDaVenda.tsx` renders `EnvolvidosDaVenda.sugestoes_de_vendedor` (type `SugestaoDeVendedor`: SW `imovel_proprietarios` owners of the sale's imóvel not yet a party, masked, with their origem) as `sugestao-vendedor` rows; "Sim, ligar como vendedor" sends `parte_vinculada_ao_lead {lado: vendedor}` for a person (`useVinculoDaParte`, which now also refreshes `processoKeys.envolvidos` and falls back to its versao) or `participante_vinculado {papel: vendedor, tipo: empresa}` for a company. Nothing is linked by itself. The other direction lives in SW: a seller linked to a sale with an imóvel becomes its owner (origem venda, migration 436). Golden `partes_envolvidos_dono_sugerido`.
- **Processos: expired certidões (owner 2026-12-16).** SW marks a certidão older than 30 days `vencida` (checklist `situacao`, readiness `motivo`, card/lead rows `vencidas`, each with `emitida_em`/`vencida_em`); `ChecklistPorEtapa` and `PreparoDaMinuta` show "Certidão vencida em dd/mm/aaaa — refazer" (`textoVencida`) and count it as missing. A warning only: "Gerar minuta" stays enabled.
- **Processos: where each spouse of the minuta came from (2026-12-17).** `PreparoDaMinuta.tsx` exports `ConjugesDaMinuta` (rendered by `CasoSecoes.tsx` after the differences) reading SW's readiness `conjuges`: each spouse reads "Registrado nesta venda" or "Vindo do atendimento: ainda não registrado nesta venda", with regime and wedding date; any spouse from the atendimento adds a note asking to register it in the sale ("Cônjuges, procuradores, representantes e empresas"). A warning only.
- **Processos: Arquivar / Desarquivar (2026-12-10).** The owner's item in "Mais acoes" of the case page (shown when the server says `pode.arquivar` / `pode.desarquivar`, also on ended cases): a required reason, then a toast and back to the list; an archived case offers "Desarquivar" (`processo_arquivado` / `processo_desarquivado`).
