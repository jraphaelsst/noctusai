# CONTRACT — `processo_venda` aggregate (ONE sales processes) · SW command/read API for the assistant BFF

Status: **contract only** (Wave 1b step 1, `noc-contract-first`). No implementation in this slice. Built to by (BE) social-wiring
Wave 1b and (FE) assistant Wave 1c in parallel; both sides' tests assert against THIS file (AC ids in § 12).
Spec: `project-history/one-processos-venda/SPEC.md` (branch `docs/one-processos-venda`; D1-D17, §3 roles, §4 tracks, §5 minuta,
§6 screens, §7 events, §8 notices, §13a allocation). UI: `.../mockup/index.html` (its controls and states are the FE contract).
Owner authorized building to prod (D17). Scope = Processos + Ficha/Trilhas + Status + Registrar proposta + Contrato (minuta,
apontamentos, histórico de versões) + Acessos + Avisos + Documentos. **Out of scope: Triagem (WhatsApp/Gmail)** — a separate,
closed module (Gilson + Raphael only); nothing here reads, links or names it, and no response carries a triage field
(a "há conversa ligada" badge is a Wave 2 addition to the ficha, and only for holders of `triagem.ler`).

Revision 2 (2026-12-05) applies owner answers/decisions D18-D24 (coordinator message; the SPEC rows were not yet on `docs/one-processos-venda` when this was written — SPEC must be updated to match).

Prose is English; identifiers, enum values and user-facing messages are pt-BR (house habit).

## 0. Shape of the system

```
browser ──► assistant FRONT ──► assistant BFF (backend) ──► SW  /api/assistant/processos/**  ──► event store (es_*) + projections
                                   │ hop 1: platform `noc_` token (scope processos:*)               └─► notices via Julia staff-line seam
                                   └ hop 2: signed user assertion (+ user JWT for AAL2 steps)       └─► Vista (read-only in phase 1)
```

* The assistant FRONT never talks to SW. The BFF never stores SW's service key in the browser and never sends a role: SW derives
  role + participation itself from `noctus_users` (+ grants) and `processo_participantes` (sync projection), never from
  `user_metadata`, never from anything the BFF asserts besides the user's identity.
* The aggregate lives in SW (D2): stream `processo_venda/<uuid>` (one per negotiation) and `minuta/<uuid>` (SPEC §7). The
  assistant holds no aggregate logic.

## 1. Transport & conventions

* Base path **`/api/assistant/processos`** (new; deliberately NOT under `/api/processos-venda`, which is the legacy 8-stage board
  and keeps working until the Wave 1d cut — § 10). All routes are tier **`service`** (§ 2.5).
* JSON, UTF-8. Ids: uuid v4 (never sequential). Instants: ISO-8601 UTC `2026-12-05T14:03:00Z`. Dates: `YYYY-MM-DD` (org tz
  `America/Sao_Paulo` applies only to the computed `prazo_situacao`). Money: **integer centavos**, field suffix `_centavos`.
* **Envelope** = house `success_response`: `{"data": <obj|list>, "total"?: int}`; list reads add `"meta": {...}` (§ 5.1). Writes
  return `{"data": {...}}`. Errors are the seed "flat dict" shape: `{"detail": "<pt-BR message>", "code": "<machine_code>", ...extra}`
  (`HTTPException(detail={"detail":..., "code":...})`; passed through verbatim by `http_exception_handler`). Framework body
  validation failures stay FastAPI's 422 list shape (`{"detail":[{loc,msg,type}]}`); see § 7.
* **Request bodies are strict** (`StrictHttpModel`, `extra="forbid"`): an unknown/misspelt field is 422, never ignored.
  **Responses are additive**: the BFF must ignore fields it does not know.
* **Idempotency:** every command (`POST .../comandos/*`, create, upload-init/confirm, exportar, visto excluded) REQUIRES header
  `Idempotency-Key: <uuid>`. Same key + same body (hash) within 24 h ⇒ the ORIGINAL response is replayed with
  `Idempotent-Replayed: true` and NO new event; same key + different body ⇒ 422 `idempotency_key_reuse`; missing ⇒ 422
  `idempotency_key_obrigatoria`. Event ids derive from `(org, key)` so a crash-retry cannot duplicate an event.
* **Optimistic concurrency:** `processo.versao` = the stream version (int, +1 per appended event; the create command yields 1).
  Commands carry `expected_version` in the body. **Required** on every command that changes process state; **optional**
  (`ANY`) only on the commutative ones marked `ev=opt` below (`comentario_adicionado`, `documento_anexado`, `apontamento_registrado`, `apontamento_decidido`); next-action and field edits are NOT commutative and stay `req`. Stale ⇒ **409 `versao_desatualizada`** `{versao_atual}` (nothing written). The
  minuta has its own `versao_minuta` (stream `minuta/<uuid>`) used by the minuta commands. Reads return `versao` /
  `versao_minuta` so the client always has the value to send back.
* **Read-your-writes:** all projections the reads use are **synchronous** (written inside the append); a read issued after a
  command's 2xx reflects it. Mirror/async projections are never used by this API (authorization MUST read the source of truth,
  SPEC §7).
* Command response (all commands): `{"data": {"processo_id", "versao", "eventos": [{"seq", "nome", "em"}], "visao": "ficha"|"status", "ficha"|"status": {...}}}` —
  the refreshed view the CALLER is allowed (staff ⇒ the `ficha` of § 5.2; corretor ⇒ the `status` of § 5.3), so the BFF refreshes
  every cache entry the write touches from one response (rule: a write fills every entry it touches). Minuta/doc commands
  additionally return their own object (`minuta`, `documento`).
* Pagination: `limit` (default 30, max 100) + opaque `cursor`; response `meta.proximo_cursor` (null at the end).
* All writes record the **actor** (`user_id` from the assertion) on the event; machine actors (policies) are recorded as
  `sistema:<policy>` (never accepted from the BFF).

### 1a. Tipos e formatos (D24 — apply to every request AND response field)

| Kind | Format | Validation / 422 |
|---|---|---|
| Money | **integer centavos** (`*_centavos`), JSON number, never float/string/decimal | non-integer or string ⇒ 422 `campo_invalido`; `>= 0` (`> 0` where stated) |
| Date | ISO `YYYY-MM-DD` (`date`) | invalid calendar date ⇒ 422 |
| Instant | ISO-8601 UTC `timestamptz` (`...Z`) | naive timestamps refused |
| Phone | **E.164** `+5511999998888` | else 422 `telefone_invalido` |
| CPF / CNPJ | digits only (11 / 14), **check digits validated** server-side | else 422 `documento_invalido`; echoed digits-only; never in events/notices/logs |
| Ids | uuid v4 | |
| Enums | lower-snake codes from `GET /catalogo` | unknown ⇒ 422 `campo_invalido` |
| Ratio | integer basis points (`*_bps`) | |

The same rules hold for the typed `campos` of every trilha (catalog `tipo` also includes `phone|cpf|cnpj`).

## 2. Authentication & identity (two hops, both required)

### 2.1 Hop 1 — BFF → SW: platform service token
`Authorization: Bearer noc_…` — a seed `noc_` product token (hash-only), **issuer `noctus-platform`**, scope `processos:*`
(umbrella; narrower `processos:read` / `processos:write` are also minted so the BFF can run a read-only instance). Minted only by the
operator tool `noctus.dev.platform_service_key` (the HTTP mint route refuses the reserved `processos:*` scopes, 422). The
token names the org (`org_id` of the token) — the BFF never sends an org. Seed gate `require_platform_service_token(ctx, scope)`:
unknown/revoked secret ⇒ **401**; valid but wrong scope ⇒ **403 `scope_missing`**; wrong issuer ⇒ **403 `issuer_not_allowed`**.
`GET` routes need `processos:read` (or `*`); commands need `processos:write` (or `*`).

### 2.2 Hop 2 — user assertion (anti confused-deputy)
Header `X-Noctus-User-Assertion: <compact JWS>`, `alg=EdDSA` (Ed25519), `kid` header; the BFF signs, SW verifies with the
public key registered for that `kid` (rotation = two live kids). Claims (all required):

| claim | meaning |
|---|---|
| `iss` | `"assistant-bff"` |
| `aud` | `"social-wiring"` |
| `sub` | the user's Supabase `user_id` (uuid) |
| `org` | org uuid — MUST equal the token's org, else 401 `assertion_invalida` |
| `iat` / `exp` | `exp - iat <= 60 s`; clock skew tolerance 5 s |
| `jti` | uuid; SW rejects a reused `jti` within its TTL (replay) — 401 `assertion_replay` |
| `req` | `sha256(METHOD "\n" path-with-query "\n" sha256(body))` (hex) — binds the assertion to ONE request; mismatch ⇒ 401 `assertion_invalida`. Prevents a leaked assertion being replayed against another route/body. |
| `aal` | `1` or `2` (informational; **never trusted for step-up** — § 2.4) |

SW then resolves, per request and itself: the user's org role (`noctus_users`, trusted row — `owner`⇒`dono`, `admin`⇒`admin`,
`member`⇒`corretor`; **assumption A1**, § 13), the grants (`minuta.aprovar`, held by Marina), `ativo` flag, and — for a
corretor — `processo_participantes(ativo)` for the `{id}` in the path. A deactivated/unknown user ⇒ 403 `usuario_inativo`.
Missing/malformed/expired/bad-signature assertion ⇒ **401** (`assertion_ausente` | `assertion_invalida` | `assertion_expirada` |
`assertion_replay`). A valid token with NO assertion is 401 (there is no "service-only" mode on these routes).

### 2.3 Role capabilities (resolved by SW, server side; § 3 matrix is the per-route view)
`dono` = Gilson; `admin` = Josi, Tami, Marina, Cindy (all do everything, logged); capability `minuta.aprovar` = Gilson + Marina
(Marina may approve a minuta she drafted — no second review); `corretor` = own cases only, Status + proposals only.

### 2.4 Step-up (AAL2) — verified by SW, not asserted by the BFF
AAL2-gated commands (§ 3, marked **A2**: `pasta/exportar`, `papel` changes if exposed; **NOT `minuta_aprovada`** since 2026-12-08, see the decision log) require header
`X-Noctus-User-Jwt: <the user's Supabase access token>` in addition to the assertion. SW verifies its signature (JWKS), that
`sub` equals the assertion's `sub`, `aal == "aal2"` and that the session's AAL2 was achieved within **10 minutes**. Missing ⇒
403 `aal2_obrigatorio` `{step_up: true}` (the front runs the MFA challenge, then retries with a fresh JWT). The forwarded JWT is
never stored or logged. A claimed `aal=2` in the assertion alone does NOT satisfy the gate.

### 2.5 Access tier (`KB § PATTERNS/security/access-tiers.md`)
Every route here: dependency `require_assistant_bff(scope)` (new, SW `dependencies.py`; composes `get_auth_context` +
`require_platform_service_token` + assertion verify) declared `@access_tier("service")` via `make_router(tier="service", guard=...)`.
Nothing here is `public`, nothing is reachable with a person cookie/JWT alone (a person JWT without hop 1 ⇒ 401). Tables added
(§ 8): all `tier:org`, RLS on, service-role only, `REVOKE ALL FROM PUBLIC, anon, authenticated`; projections never exposed
through PostgREST. (The P0 RLS-by-participation fix for the EXISTING org-wide `FOR ALL` policies on legacy tables is a Wave 1b
migration owned by the same slice, SPEC §3 — it is not an endpoint, but AC27 proves it.)

## 3. Authorization matrix

Legend: ✔ allowed · ✖ 403 · P = only on a case where the caller is an active participant (`sem_acesso` otherwise) ·
M = needs capability `minuta.aprovar` (Dono, Marina; else 403 `papel_insuficiente`) · A2 = AAL2 step-up (§ 2.4; contract approval is no longer one).
Strict assertions: no token / bad token / no or bad assertion ⇒ `== 401`; wrong scope ⇒ `== 403`; below-role ⇒ `== 403` (never 404/422).
A corretor addressing a case id that does not exist gets `403 sem_acesso` (no existence oracle); staff get `404 processo_nao_encontrado`.

| Endpoint | Dono | Admin | Corretor | Notes |
|---|---|---|---|---|
| `GET /catalogo` | ✔ | ✔ | ✔ | labels/fields; corretor gets the Proposta + public labels only (`visao`), no internal field catalog |
| `GET /imoveis?q=` | ✔ | ✔ | ✔ | Vista-mirror property search for "Registrar proposta" |
| `GET /equipe` | ✔ | ✔ | ✖ | pickers (corretores, responsáveis) |
| `GET /` (lista) | ✔ all | ✔ all | P (own cases, restricted DTO) | filters differ by role (§ 5.1) |
| `GET /{id}` (ficha) | ✔ | ✔ | ✖ `papel_insuficiente` if participant · `sem_acesso` if not | corretor never gets the ficha |
| `GET /{id}/status` | ✔ | ✔ | P | the ONLY corretor read of a case |
| `GET /{id}/historico` | ✔ | ✔ | ✖ | auditoria with before/after |
| `GET /{id}/comentarios` | ✔ | ✔ | ✖ | corretor sees public comments inside `/status` |
| `POST /{id}/visto` | ✔ | ✔ | P | advances the reading cursor (not a domain event) |
| `POST /` (proposta_registrada) | ✔ | ✔ | ✔ (becomes participant) | corretor can only register as himself |
| proposta commands: `contraproposta_do_vendedor_registrada`, `contraproposta_do_comprador_registrada` | ✔ | ✔ | P | corretor registers the counterparty's return |
| other proposta commands (`proposta_avaliada`, `proposta_devolvida_ao_corretor`, `negociacao_com_vendedor_iniciada`, `proposta_aceita`, `proposta_recusada`, `proposta_desistida`, `proposta_expirada`, `proposta_renovada`) | ✔ | ✔ | ✖ | |
| trilha commands (`definir_subetapa` edges, `campos_da_trilha_atualizados`, `proxima_acao_definida`, `proxima_acao_removida`, `subetapa_corrigida`, `documentos_solicitados`, `certidao_positiva_analisada`) | ✔ | ✔ | ✖ | |
| `etapa_movida_manualmente` (drag of the card on the board) | ✔ | ✔ | ✖ | measure: moves per stage pair, back-moves with their reason, how long a hold lasts before the real stage catches up |
| `comentario_adicionado` | ✔ | ✔ | P (`visibilidade` `status`\|`equipe`, D21) | |
| `processo_encerrado`, `processo_cancelado`, `processo_reaberto` | ✔ | ✔ | ✖ | reabrir = Dono only |
| minuta: `minuta_redigida`, `minuta_enviada_para_aprovacao`, `minuta_enviada_as_partes`, `ccv_enviado_para_assinatura`, `ccv_assinado`, `apontamento_registrado`, `apontamento_decidido` | ✔ | ✔ | ✖ | |
| minuta: `minuta_aprovada` | ✔ M | ✔ only Marina (M); other admins ✖ | ✖ | author may approve own draft |
| minuta: `minuta_devolvida` | ✔ M | ✔ only Marina (M) | ✖ | no AAL2 (not a gate in SPEC §3) — see Q2 |
| `GET /{id}/minuta`, `/versoes`, `/versoes/{n}`, `/comparar`, `/apontamentos`; `POST /{id}/minuta/versoes/{n}/pdf` | ✔ | ✔ | ✖ | |
| documents: `GET /{id}/documentos` | ✔ | ✔ | ✖ | |
| `POST /{id}/documentos/uploads` + `.../{doc}/confirmar` (`documento_anexado`) | ✔ | ✔ | ✖ | |
| `POST /{id}/documentos/{doc}/acesso` (signed URL) | ✔ | ✔ | ✖ | logged |
| `POST /{id}/documentos/{doc}/vincular` | ✔ | ✔ | ✖ | D26 |
| `DELETE /{id}/documentos/{doc}` (apagar a pedido) | ✔ | ✔ | ✖ | personal-type docs only |
| `POST /{id}/pasta/exportar`, `GET /{id}/pasta/{x}`, `POST /{id}/pasta/{x}/acesso` | ✔ **A2** | ✔ **A2** | ✖ | only when encerrado |
| `GET/PUT /{id}/financeiro` | ✔ **Dono only** | ✖ `papel_insuficiente` (incl. Marina) | ✖ | D30 |
| `GET /{id}/propostas`, `/propostas/{n}` | ✔ | ✔ | ✖ | D28 |
| `GET /{id}/participantes` | ✔ | ✔ | ✖ | |
| `acesso_concedido`, `acesso_revogado` | ✔ | ✔ | ✖ | only a `corretor`-role user can be added as participant |
| `GET/PUT /avisos/preferencias` | own | own | own | one's own silenced kinds only |
| `PUT /avisos/resumo-diario` | ✔ | ✖ | ✖ | Gilson's digest time |

## 4. Vocabulary (served by `GET /catalogo`; the FE hard-codes none of it)

The lists below are the SPEC §4 table made addressable. They live as DATA in the real-estate pack (`domain/real_estate`, never
`if org == One`); `GET /catalogo` is the single source for labels, subetapas, fields and edge names, so Gilson/Marina's
validation changes data, not code. Codes are stable snake_case; labels are pt-BR.

* **Fase** `fase`: `proposta` | `em_andamento` | `encerrado` | `cancelado`. The process is born in `proposta` (D5/D6);
  `proposta_aceita` moves it to `em_andamento` and **opens the five parallel trilhas** (D8: `modalidade` ∈ `financiado` | `a_vista`
  picks `fin` vs `esc`).
* **Trilhas** `trilha`: in the D31 order: `sinal` (Sinal) · `docs` (Documentos e certidões) · `ccv` (Contrato de compra e venda) · `fin` (Financiamento,
  financiado) **or** `esc` (Escritura, à vista) — **D27: ITBI lives here** (after the banco contract / escritura steps) · `registro` (**T6 Registro, own track**, D31) · `encerramento` (**T7 Encerramento**: Pagamento ao vendedor → Chaves → Nota fiscal). Order Proposta → Sinal → Documentos → Contrato → Financiamento|Escritura → Registro → Encerramento (the old `fech` track is split into the last two; there is no `fech`).
  Phase `proposta` is addressed as `trilha="proposta"`.
* **Subetapas** (`subetapa`, code → each has an `evento`, its edge name, and a `rotulo`; `terminal=true` marks "done"):
  * `proposta`: `recebida`, `em_avaliacao`, `devolvida_ao_corretor`, `em_negociacao_com_vendedor`, `contraproposta`, `aceita`✓, `recusada`✓, `desistencia`✓
  * `docs`: `solicitados`, `recebidos_parcialmente`, `completos`, `certidoes_emitidas`, `certidao_positiva_em_analise`, `aprovado_pelo_juridico`✓
  * `ccv`: `em_redacao`, `aguardando_aprovacao`, `devolvido_para_ajuste`, `aprovado_vigente`, `enviado_as_partes`, `em_revisao_pelas_partes`, `aguardando_assinatura`, `assinado`✓
  * `sinal`: `aguardando_pagamento`, `pago`✓
  * `fin`: `documentacao_comprador`, `simulacao`, `credito_em_analise`, `credito_aprovado`, `credito_reprovado`, `vistoria_agendada`, `laudo_emitido`, `analise_juridica`, `contrato_banco_em_confeccao`, `contrato_banco_enviado`, `contrato_banco_em_analise`, `contrato_banco_aprovado`, `contrato_banco_reprovado`, `assinatura_banco_agendada`, `assinado`✓ — then D27 ITBI substeps: `itbi_guia_emitida`, `itbi_pago` (the track's terminal remains `assinado`; ITBI substeps are tracked as part of T4 and are advisory-ordered)
  * `esc`: `documentos_da_escritura`, `minuta_com_escrevente`, `data_agendada`, `escritura_assinada`✓ — D27 ITBI substeps after it: `itbi_guia_emitida`, `itbi_pago`
  * `registro` (T6): `registro_protocolado`, `registro_em_exigencia`, `registro_emolumentos_pagos`, `registro_concluido`✓
  * `encerramento` (T7): `pagamento_vendedor_aguardando`, `pagamento_vendedor_pago`, `chaves_agendada`, `chaves_entregues`, `nf_a_emitir`, `nf_emitida`✓
* **Edge/event names** are snake_case past tense (the `es_append` rule) and equal the machine edges (`credito_aprovado`, `laudo_emitido`,
  `contrato_banco_aprovado`, `escritura_assinada`, `registro_concluido`, `vendedor_pago`, `chaves_entregues`,
  `nota_fiscal_emitida`, `sinal_pago`, `ccv_assinado`, … — SPEC §7 list). Where the SPEC does not name an edge, the catalog names it by the same rule
  (`evento` per subetapa); the final list is validated by Gilson (mockup) and Marina.
* **Etapa principal** (list + Status) is DERIVED, never written: the first trilha in order `sinal → docs → ccv → fin|esc → registro → encerramento` whose
  `terminal` subetapa is not reached; ties → earliest `prazo` of its `proxima_acao`; while `fase=proposta` it is `proposta`; `encerrado`/`cancelado`
  are their own. Returned as `etapa_principal: {trilha, rotulo, subetapa: {codigo, rotulo}}`.
* **Guards** (a command refused with 409 `guarda_nao_satisfeita` `{guarda, faltando[]}` when unmet; inside one trilha moving subetapa is permissive —
  it may skip forward/back where reality does): `registro_protocolado`+ needs `ccv=assinado` ∧ (`fin=contrato_banco_*assinado` | `esc=escritura_assinada`) ∧ **`itbi_pago`** (D27) ;
  `pagamento_vendedor_*` (financiado) needs `registro_concluido`; `chaves_*` needs `pagamento_vendedor_pago` (financiado) or `escritura_assinada` (à vista);
  `minuta_aprovada` needs minuta `aguardando_aprovacao` ∧ caller holds `minuta.aprovar` (no second factor); `processo_encerrado` needs `nf_emitida`
  (D19: Dono may close without it, with a written `motivo`); `proposta_aceita` needs `fase=proposta`.
* **Fields** (`campos`): per trilha, typed `{chave, rotulo, tipo, opcoes?}` with `tipo ∈ money|date|datetime|text|select|number|boolean|checklist`
  (SPEC §4 "campos de status próprios"; the checklist for `docs` carries the parte-grouped items). `text` values are stored in a mutable table; the event
  carries only ids (§ 8, LGPD: no free text in events).

## 5. Endpoints

Paths are relative to `/api/assistant/processos`. `{id}` = processo uuid. Every endpoint of § 5 requires hop 1 + hop 2.

### 5.1 `GET /` — processos_lista (staff: complete; corretor: restricted)
Query: `filtro` ∈ `decisao` (Aguardando minha decisão; only for holders of `minuta.aprovar` and Dono) | `comigo` | `atrasados` | `nao_vistos` | `todos` (default);
`etapa` (trilha code, see § 4; `proposta`, `encerrado`); `q` (≤80 chars; imóvel título/código and — staff only — comprador/corretor name); `limit`, `cursor`.
Corretor: only `todos` and `nao_vistos` (other filters ⇒ 422 `filtro_invalido`).
`meta`: `{contadores: {decisao?, comigo?, atrasados?, nao_vistos, todos}, nao_vistos_total, proximo_cursor}` — counters are computed over the
caller's whole visible set, independent of `filtro` (so the tab badges don't move when a filter is applied); `nao_vistos_total` feeds the app icon badge.
Staff item (`visao:"completa"`): `{processo_id, versao, fase, modalidade|null, imovel:{codigo, titulo}, comprador_nome, corretor:{user_id,nome}, etapa_principal, com_quem:{user_id,nome,papel}|null, proxima_acao:{texto, responsavel:{user_id,nome}, prazo|null, trilha}|null, prazo_situacao ("sem_prazo"|"no_prazo"|"vence_hoje"|"atrasado"), nao_vistos:int, ultima_atividade_em}`.
`proxima_acao` shown is the most urgent across open trilhas. "Atrasado" = any open `proxima_acao.prazo < today`. "Comigo" = caller is `responsavel` of any open proxima_acao.
"Decisão" = minuta `aguardando_aprovacao`, or phase `proposta` with next action on Gilson in `{recebida, em_avaliacao, contraproposta}`.
Corretor item (`visao:"status"`): `{processo_id, imovel:{codigo, titulo}, etapa_didatica:{rotulo}, nao_vistos:int, atualizado_em}` — no comprador name, values, responsible names or internal next action.
Sort: `nao_vistos>0` first, then `ultima_atividade_em` desc. `total` = size of the filtered set.

### 5.2 `GET /{id}` — processo_ficha (staff only)
`data`: `{processo_id, versao, versao_minuta|null, fase, modalidade|null, cancelamento:{motivo, em, por}|null, imovel:{codigo, titulo, valor_tabela_centavos}, comprador:{nome}, vendedor:{nome}|null, corretor:{user_id,nome}, valor_proposto_centavos, etapa_principal, regua:[{trilha, rotulo, estado:"nao_iniciada"|"em_andamento"|"concluida", subetapa:{codigo,rotulo}|null}],
trilhas:{<trilha>: {estado, subetapa:{codigo,rotulo}|null, campos:{<chave>: <valor|null>}, proxima_acao:{texto, responsavel:{user_id,nome}, prazo|null}|null, prazo_situacao, bloqueios:[{guarda, faltando:[...]}], acoes_permitidas:["definir_subetapa","campos_da_trilha_atualizados",...]}},
proposta:{rodada_atual, ultima, rodadas:[...], forma, validade, condicoes, composicao, motivo}`, `concorrentes:[...], participantes_total, nao_vistos, pode:{aprovar_minuta, exportar_pasta, conceder_acesso, encerrar}}`.
`acoes_permitidas` and `pode.*` are the server's computed permissions for THIS caller (the FE disables controls from them; it never re-derives roles).
Unknown processo: staff 404 `processo_nao_encontrado`.

### 5.3 `GET /{id}/status` — processo_status_didatico (staff and participant corretor)
A separate, narrower projection with deterministic pt-BR templates; never carries CPF/RG, documents, minuta, internal values, internal comments, or party NAMES
(parties appear as "comprador"/"vendedor"). `data`: `{processo_id, versao, imovel:{codigo, titulo}, etapa_didatica:{rotulo, explicacao}, passos:[{trilha, rotulo_leigo, estado, subetapa_didatica|null, explicacao}], proximos_passos:[{texto_publico, responsavel_rotulo, prazo|null}], o_que_falta:[texto], previsao:{texto, data|null}, linha_do_tempo:[{seq, quando, quem:{nome, papel}, texto_publico}], nao_vistos}`.
`linha_do_tempo` only lists events/comments flagged public (`visibilidade`) and is the audience-filtered projection used for the corretor's unread count. `quem` is the staff/corretor actor (never a party).
Order: newest first; `limit/cursor` apply to `linha_do_tempo` only.

### 5.4 `POST /{id}/visto` — advance the reading cursor (D12)
Body `{ate_versao?: int}` (default: current version of the caller's audience view). Writes `processo_leitura(user_id, processo_id, ultima_versao_vista)` (monotonic: never moves back)
and appends a `transition_log` row (measures "tempo até visto"). NOT a domain event, NOT versioned, no `expected_version`, no Idempotency-Key (idempotent by nature).
`data`: `{processo_id, ultima_versao_vista, nao_vistos:0, nao_vistos_total}`. Opening the ficha (staff) or the Status tab (corretor) is when the BFF calls it. "Não visto" = an event in the
**caller's audience** (staff: all; corretor: public only) with `seq > cursor` whose actor ≠ caller.

### 5.5 `GET /{id}/historico` — auditoria (staff)
Query `trilha?`, `limit`, `cursor`. Item: `{seq, quando, ator:{user_id|null, nome, papel}|{sistema:"<policy>"}, evento, trilha|null, titulo, antes:string|null, depois:string|null, motivo|null, correlation_id}`.
Append-only, never edited. Text bodies are NOT here (ids only); comments are read from § 5.6.

### 5.6 `GET /{id}/comentarios` (staff) · command `comentario_adicionado`
Item `{comentario_id, trilha|null, texto, autor:{user_id,nome,papel}, em, visibilidade:"status"|"equipe"}`; query `trilha?`, `visibilidade?`, `limit`, `cursor`.

### 5.7 Commands — `POST /{id}/comandos/{evento}` and `POST /`
Body always includes `expected_version` (`req` unless `opt`) plus the payload below. Path `{evento}` is a literal event name from the table (unknown name ⇒ 404
`comando_desconhecido`; known name wrong for the current state ⇒ 409 `transicao_invalida` `{de, para}`). `visao` of the response follows § 1. "Side effects/state after" is the
stateful-leg contract: after a 2xx, every listed fact is already true.

| Command (`evento`) | Body payload | `ev` | State after / side effects | Notice (§ 9) |
|---|---|---|---|---|
| **`POST /`** `proposta_registrada` | `imovel_codigo?` (absent/null = a partner sale registered WITHOUT a property; the event records `sem_imovel`), `comprador_nome` (≤120), `forma` ∈ `a_vista`\|`financiado`\|`fgts`\|`permuta`\|`parcelado`, `validade` (date ≥ today)`?`, `condicoes?` (text ≤2000), `corretor_user_id?` (staff only — D18: an admin registers on behalf of a corretor, who becomes participant AT ONCE in the same append; a corretor naming another id ⇒ 403 `papel_insuficiente`), `composicao` (§ 5.7a), `comprador_telefone?` (E.164), `comprador_documento?` (CPF/CNPJ digits) | n/a (creates, `versao=1`) | stream `processo_venda/<new uuid>` created, `fase=proposta`, subetapa `recebida`, rodada 1, `quem_propos=comprador`; registering corretor is `participante` (sync projection); next action = Gilson "avaliar proposta" (prazo = today+1); comprador_nome + condições in mutable tables; 201 | `proposta_registrada` → Gilson |
| `proposta_avaliada` | `decisao`: `em_avaliacao`\|`em_negociacao_com_vendedor`, `nota?` | req | subetapa moves; next action cleared unless set in the same call | — |
| `proposta_devolvida_ao_corretor` | `motivo` (text, required) | req | subetapa `devolvida_ao_corretor`; next action → corretor "ajustar proposta"; motivo in mutable table, public status line "Proposta devolvida para ajuste" | `etapa_mudou` → corretor |
| `negociacao_com_vendedor_iniciada` | `valor_ofertado_centavos?` | req | subetapa `em_negociacao_com_vendedor`; rodada unchanged | — |
| `contraproposta_do_vendedor_registrada` / `contraproposta_do_comprador_registrada` | `composicao` (§ 5.7a), `lado?` (`gilson` allowed on the vendedor event), `validade?`, `condicoes?` | req | new round appended (previous round `resposta=contraproposta`), subetapa `contraproposta`; next action → Gilson "avaliar contraproposta" | `proposta_atualizada` → Gilson |
| `proposta_expirada` / `proposta_renovada` | expirada: `rodada_n?`; renovada: `nova_validade`, `composicao?` | req | round `resposta=expirada` / new round; `fase` stays `proposta` | `proposta_atualizada` → Gilson |
| `proposta_aceita` | `modalidade`: `financiado`\|`a_vista`, `composicao` (final, § 5.7a) | req | `fase=em_andamento`; last round `resposta=aceita`; competing proposals auto-recused (§ 5.7a); `modalidade` set (immutable afterwards except via `subetapa_corrigida`); trilhas `sinal`,`docs`,`ccv`,`fin`\|`esc`,`registro`,`encerramento` OPENED (estado `nao_iniciada`, no subetapa); the minuta stream `minuta/<uuid>` is created (`versao_minuta=1`, estado `em_redacao`); T2 next action = Marina "redigir minuta" | `etapa_mudou` → corretor |
| `proposta_recusada` | `motivo` (select + text) | req | `fase=cancelado` (`encerrado` is only for completed sales), subetapa `recusada`, `cancelamento.motivo` | `etapa_mudou` |
| `proposta_desistida` | `motivo` | req | as `proposta_recusada`, subetapa `desistencia` | `etapa_mudou` |
| `documentos_solicitados` | `partes`: `["comprador","vendedor","imovel","venda"]`, `prazo?` | req | trilha `docs` → `solicitados`; checklist marks requested | — |
| `certidao_positiva_analisada` | `resultado`: `aprovada`\|`reprovada`, `nota?` | req | trilha `docs` leaves `certidao_positiva_em_analise` (→ `aprovado_pelo_juridico` on `aprovada`, else stays + pendência) | — |
| **D27 ITBI (T4: `fin` or `esc`)** `guia_itbi_emitida` | `municipio` (code from the pack's município list), `valor_centavos` (>0), `emitida_em` (date), `prazo_legal` (date) — `prazo_legal` is **derived by the server from the per-município pack config** (rule: dias + contagem) and returned; a client-supplied value is accepted only as an override with `motivo` (never hard-coded in code) | req | T4 subetapa `itbi_guia_emitida`; fields `itbi_municipio`, `itbi_valor_centavos`, `itbi_emitida_em`, `itbi_prazo_legal`; derived flag `itbi_vencido` = `prazo_legal < today ∧ not itbi_pago` (computed, never written), exposed in ficha/list (`flags:["itbi_vencido"]`) and driving notice `itbi_vencido` | `itbi_vencido` → responsável + Gilson (scheduled) |
| `itbi_pago` (T4) | `pago_em` (date ≤ today), `comprovante_documento_id?` | req | T4 subetapa `itbi_pago`; releases the Registro guard; clears `itbi_vencido` | — |
| `registro_protocolado` (T6) | `data_entrada_cartorio` (date; protocolo/prenotação), `protocolo_numero` (≤40), `cartorio?` | req | T6 subetapa `registro_protocolado`; guard incl. `itbi_pago`; fields stored; 409 `guarda_nao_satisfeita{guarda:"itbi_pago"}` otherwise | — |
| `registro_em_exigencia` (T6) | `exigencia` (text → mutable table; event holds id), `prazo?` | req | subetapa `registro_em_exigencia`; | — |
| `registro_concluido` (T6) | `registrado_em` (date) | req | subetapa `registro_concluido`; unlocks Pagamento ao vendedor (financiado) | `etapa_mudou` |
| **table-driven edges** (`credito_aprovado`, `laudo_emitido`, `contrato_banco_aprovado`, `escritura_assinada`, `sinal_pago`, `itbi_pago`, `registro_concluido`, `vendedor_pago`, `chaves_entregues`, `nota_fiscal_emitida`, and every other `evento` of the § 4 catalog) | `trilha`, `data?` (the edge's own typed fields, e.g. `{pago_em, comprovante_documento_id}`), `nota?` | req | trilha's subetapa = the edge's target; guards of § 4 enforced; `etapa_principal` re-derived in the same append; the matching `campos` written | `etapa_mudou` when `etapa_principal` changes (corretor) |
| `subetapa_corrigida` | `trilha`, `subetapa` (any code of that trilha), `motivo` (required) | req | manual correction (backwards/out-of-edge); logged with motivo; guards NOT bypassed for forward edges that have named events | — |
| `etapa_movida_manualmente` | `etapa` (a track key of the sale), `motivo` (required when going back, optional forward) | req | `fase=em_andamento`, staff only (corretor 403 `papel_insuficiente`). Payload `{de_etapa, para_etapa, por, motivo_texto_id?}`. **Moves ONLY the shown stage** (`etapa_exibida`): tracks, tasks, notices, rulers and deadlines keep reading the real stage. The position HOLDS while the real stage is the one it was at move time; it is released when the real stage changes by itself, the sale ends, or the card is moved again. Refused 422: `etapa_so_por_comando` (closing/cancelling: names `processo_encerrado` / `processo_cancelado`), `etapa_indisponivel` (a stage the sale has not, e.g. financing on a cash sale), `etapa_ja_atual`, `motivo_obrigatorio` | — (internal: hidden from the corretor) |
| `campos_da_trilha_atualizados` | `trilha`, `campos`: `{chave: valor|null}` (RFC 7396 merge: absent = untouched, `null` = clear), `texto_publico?` (non-null ⇒ line goes on the Status timeline) | req | typed validation per catalog (422 `campo_invalido {chave}`); text-typed values go to the mutable table, event holds ids + structured values; versioned payload (`schema_v`) | — |
| `proxima_acao_definida` | `trilha`, `responsavel_user_id`, `prazo` (date ≥ today)`?`, `texto` (≤300) | req | replaces the trilha's next action (one per trilha); `com_quem` re-derived; `prazo_situacao` recomputed | `responsavel_mudou` → new responsável (if ≠ caller) |
| `escrevente_definido` | `codigo` (`dorival`\|`antonio`\|`do_cliente`\|`outro`, null = tirar), `nome` (≤120, só com `outro`) | opt | who handles the deed for a CASH sale (`forma` = `a_vista`); also accepted as `escrevente` on `POST /` (proposta). Optional, set or changed any time before the sale ends. A financed sale refuses it: 422 `escrevente_so_a_vista`. Folded into `escrevente` of the ficha (`{codigo, rotulo, nome}`) and dropped when the form turns financed. Options served by `GET /catalogo` → `escreventes` | none |
| `imovel_vinculado` | `imovel_codigo` | corretor_p | attaches a property to a sale registered without one. 409 `imovel_ja_vinculado` if it already has one; 422 `imovel_nao_encontrado`; 409 `imovel_ja_com_proposta_aceita` when this sale already holds its place and another sale holds the property. `pode.vincular_imovel` offers it. The manual-property registration the picker uses is `POST /imoveis/manuais` | none |
| `atendimento_vinculado` | `atendimento_id`, `contrato_id?` | req | staff links the sale to ONE card_hub atendimento of the org (also appended by the system, `como: automatico`, with `proposta_registrada` / `imovel_vinculado` / `proposta_aceita` when exactly one open atendimento of the lead is about the property). 409 `atendimento_ja_vinculado`; 422 `atendimento_nao_encontrado` (unknown or of another org, same answer), `atendimento_unificado`, `atendimento_de_outro_imovel`, `contrato_fora_do_atendimento`. Event holds ids/enums only | none |
| `vinculo_do_atendimento_corrigido` | `atendimento_id` (null = take the link off), `contrato_id?` | req | staff corrects the link; the event names the previous one. 409 `atendimento_sem_vinculo` when there is none; same 422 as above | none |
| `parte_vinculada_ao_lead` | `lado` (comprador\|vendedor), `cliente_id`; the event also records `lead_id` (the person's most recent lead at link time, server-derived) | req | staff links ONE person of a side to their Social Wiring person (`social_wiring.clientes`, the lead's person; owner 2026-12-16). A side holds up to 10 people; a person is on one side at most. 409 `parte_ja_vinculada`; 422 `lead_nao_encontrado` (unknown or of another org, same answer), `lead_unificado` (merged: pick the surviving one), `partes_demais`. Event holds ids/enums only (`como: escolha_da_equipe`); never appended by the system | none |
| `vinculo_da_parte_corrigido` | `lado`, `cliente_id` (the person linked now), `novo_cliente_id?` (null = take the person off) | req | staff swaps or takes off one party's SW person. 409 `parte_sem_vinculo` when that person is not on that side, `parte_ja_vinculada`; 422 as above | none |
| `proxima_acao_removida` | `trilha` | req | clears it | — |
| `comentario_adicionado` | `trilha|null`, `texto` (1..2000), `visibilidade`: `status`\|`equipe` (D21, replaces the old boolean). Corretor may choose either: `status` = on the Status timeline (corretor + staff), `equipe` = staff only (never in `/status`); staff default `equipe` | opt | row in `processo_comentarios`; event has `comentario_id` only | — |
| `acesso_concedido` | `user_id` (must be a `corretor`-role user of the org) | req | `processo_participantes(ativo=true)` upserted **synchronously**; the corretor sees the case in the next list read | — |
| `acesso_revogado` | `user_id`, `motivo?` | req | participant `ativo=false` **synchronously**; that user's very next read of the case ⇒ 403 `sem_acesso`; the registering corretor can be revoked | — |
| `processo_encerrado` | `nota?`, `sem_nota_fiscal?: bool`, `motivo?` | req | `fase=encerrado`; requires `nf_emitida`; **D19:** only the Dono may close without NF (`sem_nota_fiscal=true` + written `motivo` ≥10 chars; an admin ⇒ 409 `guarda_nao_satisfeita`; missing motivo ⇒ 422 `motivo_obrigatorio`); the exception is recorded on the event and in the histórico; "Baixar pasta" becomes available | — |
| `processo_cancelado` | `motivo` (required; select + text) | req | `fase=cancelado`, from any phase | `etapa_mudou` |
| `processo_reaberto` (Dono) | `motivo` | req | terminal → previous `em_andamento`; | — |

Notes: (a) `proposta_recusada`/`desistida` end in `cancelado` with their own subetapa so reports distinguish them; (b) proposals are never edited in place — each round is
an event (`contraproposta_do_*_registrada`), the last values are the projection; (c) a terminal process (`encerrado`/`cancelado`) refuses every command but
`comentario_adicionado`, `processo_reaberto`, `pasta/*`, `documentos` reads: 409 `processo_encerrado` | `processo_cancelado`.

### 5.7a Negotiation rounds and payment composition (D22, D23)

**Composição de pagamento** (object `composicao`; used by `proposta_registrada`, every round, `proposta_aceita`; all integer centavos):
`{valor_tabela_centavos (read-only, Vista mirror), valor_proposto_centavos (>0), sinal:{valor_centavos, vencimento: "na_assinatura"|"ate_24h"|"ate_48h"|"data", data?}, entradas:[{valor_centavos, marco: "na_assinatura"|"entrega_certidoes_vendedores"|"assinatura_contrato_financiamento"|"data", data?}] (0..n, splittable, "+ entrada"), fgts_centavos, usa_fgts? (bool, optional, backward compatible: `true` = "FGTS: Sim" with the amount still blank; stored only when `fgts_centavos` = 0, omitted otherwise and on every older event; read as "uses FGTS" when `true` or `fgts_centavos` > 0), saldo:{valor_centavos, via: "financiamento_bancario"|"escritura"}, banco?, banco_texto?, origem_financiamento?}` (D29). `data` is required exactly when `vencimento`/`marco` = `data`, forbidden otherwise.
Server rules: (1) `sinal.valor + sum(entradas.valor) + fgts + saldo.valor == valor_proposto`, else **422 `composicao_nao_confere`** `{esperado, soma, diferenca_centavos}`; negative parts refused. (2) **No entrada after the financing-contract signing** (the banco contract has the force of an escritura; nothing is paid after it): when `saldo.via = financiamento_bancario`, every entrada's `marco` must be ≤ `assinatura_contrato_financiamento` (a `data` entrada must not fall after the scheduled signing date when one is known) — else **422 `entrada_apos_financiamento`** `{entrada_indice}`. (3) `saldo.via=financiamento_bancario` ⇔ modalidade `financiado` (banco/origem required); `saldo.via=escritura` ⇔ `a_vista`.
When `saldo.via = financiamento_bancario` (financiado): `banco` ∈ `itau|bradesco|santander|caixa|banco_do_brasil|c6|inter|outro` required (`outro` ⇒ `banco_texto` required) and `origem_financiamento` ∈ `ja_aprovado_fora|vai_fazer_com_a_one` optional (rev8: nothing reads it; when sent it is validated against the catalogue, else 422 `campo_invalido`); both are stored as structured values on the round when present. No financing ⇒ banco/origem must be absent.

**Rodadas = numbered versions of the proposal (D28): Proposta v1, v2, v3… with NO maximum (6+ back-and-forths happen); each round is its own immutable version, nothing deleted; the ficha returns every version (the "Todas" tab = the whole ladder in one read, `GET /{id}` `proposta.rodadas` and `GET /{id}/propostas` paginated, newest first, mobile-sized items).** `GET /{id}/propostas` → `{versao_n, lado, composicao, criado_em, criado_por, resposta, respondida_em}`; `GET /{id}/propostas/{n}` one version. Only versions actually created exist (the "+ contraproposta" command creates v(n+1); no gaps pre-created).

**Rodadas (first-class ladder).** Each round = a dated row `processo_financeiro` (owner-only, D30), `processo_rodadas` + its event: `{rodada_n (= proposal version number), lado: "comprador"|"vendedor"|"gilson", valor_centavos (= composicao.valor_proposto), composicao, criado_em, criado_por, resposta: null|"aceita"|"recusada"|"contraproposta"|"expirada"|"desistiu", respondida_em}`. A round's `resposta` is set when the next event answers it (a counter ⇒ `contraproposta`).
Events: `proposta_registrada` (round 1, lado comprador) · `contraproposta_do_vendedor_registrada` (payload `lado?: "vendedor"|"gilson"`) · `contraproposta_do_comprador_registrada` (these two replace the generic `contraproposta_registrada`) · `proposta_aceita` · `proposta_recusada` · `proposta_desistida` · `proposta_expirada` (staff, or system policy when `validade` passes unanswered; `resposta=expirada`) · `proposta_renovada` (`nova_validade` ≥ today, optional new `composicao`; appends a new round). Only `fase=proposta` accepts them (409 `transicao_invalida` otherwise).
`ficha.proposta` returns the **full ladder** `{rodada_atual, ultima, rodadas:[{rodada_n, lado, composicao, criado_em, criado_por:{nome}, resposta, respondida_em}]}`. `/status` (corretor) shows only `{rodada_n, lado, criado_em, resposta}` + a didactic sentence, no values.

**Competing proposals on one imóvel.** Several processes in `fase=proposta` may exist for one `imovel_codigo`; list item and ficha carry `concorrentes:[{processo_id, lado_atual, valor_proposto_centavos}]` (staff only). `proposta_aceita` on one **auto-recusa the others in the same business operation**: a policy appends `proposta_recusada{motivo:"outra_proposta_aceita", processo_ref}` on each competitor's stream (idempotent by the accepting event id; each competitor's corretor gets `etapa_mudou`). The accepting response lists `recusadas_automaticamente:[processo_id]`. A second concurrent accept for the same imóvel ⇒ 409 `imovel_ja_com_proposta_aceita`.

### 5.7b Financeiro (D30) — owner-only resource

`GET /{id}/financeiro` and `PUT /{id}/financeiro` — **Dono only** (tier `service`, capability `financeiro.dono`). Every other caller — admins **including Marina**, corretores, non-participants — gets **strictly `403 papel_insuficiente`** (`exige:"dono"`); no hide-as-404, and the resource is absent from `ficha`, lists, historico payloads, status and exports.
Body/response: `{comissao_venda:{valor_centavos, pct_bps}, comissao_financiamento:{valor_centavos} (no tax), imposto_comissao_venda:{valor_centavos, pct_bps}, liquido_centavos (DERIVED = comissao_venda + comissao_financiamento − imposto_comissao_venda; never accepted from the client, 422 `campo_invalido` if sent), atualizado_em, atualizado_por, versao_financeiro}`. `PUT` is a full replace with `expected_version` = `versao_financeiro` (409 `versao_desatualizada`, `versao_atual`), Idempotency-Key, integer centavos / basis points (D24); `valor` and `pct_bps` must be consistent when both given (else 422 `campo_invalido`).
Storage: a SEPARATE owner-only table `processo_financeiro` (+ append-only `processo_financeiro_historico`: who/when/before-after hashes), `tier:org`, RLS on, service-role only, `REVOKE` from PUBLIC/anon/authenticated, never in a projection others read. **Events carry only ids/amount-free markers**: `financeiro_atualizado{processo_id, versao_financeiro}` is appended to the processo stream (visible in the historico to staff only as the line "Financeiro atualizado", no values, no actor name leakage beyond the Dono). Exports (.zip) never include it. Basis for the future finance organ / accountant.

### 5.8 Minuta — contract with versions (stream `minuta/<uuid>`, SPEC §5/D10)
The minuta's TEXT lives in `atendimento_contrato_versoes` + the working copy table; events carry ids/metadata only (never the text). Reads staff-only.

* `GET /{id}/minuta` → `{minuta_id, versao_minuta, estado:"em_redacao"|"aguardando_aprovacao"|"devolvida", vigente:{versao_n, aprovada_por:{user_id,nome}, aprovada_em, redigida_por:{...}}|null, copia_de_trabalho:{versao_n, estado, clausulas_alteradas:[numero], redigida_por, atualizada_em}, rodada, assinada:bool, d4sign:{estado, link?}|null, clausulas:[{numero, titulo, texto, alterada:bool}], apontamentos_abertos:int, apontamentos_reincidentes:int, pode:{redigir, enviar_para_aprovacao, aprovar, devolver, enviar_as_partes, enviar_para_assinatura, marcar_assinada}}` (`clausulas` = the working copy when `?copia=true`, else the vigente).
* `GET /{id}/minuta/versoes` (D25) → `{versao_n, estado:"vigente"|"substituida"|"devolvida", assinada:bool, redigida_por:{user_id,nome}, redigida_em (full timestamptz, UTC), criada_em (timestamptz — several versions can exist on the same day; list ordered by `versao_n`, then `criada_em`), aprovada_por:{user_id,nome}|null, aprovada_em|null, devolvida_por|null, devolvida_em|null, pdf_disponivel:bool}` list, newest first (every version since v01; `devolvida` = a copy returned with apontamentos and never made vigente; the version that was signed carries `assinada=true`, shown flagged in the UI).
* `GET /{id}/minuta/versoes/{n}` → that version's `clausulas` + the same metadata (404 `minuta_versao_nao_encontrada`).
* `GET /{id}/minuta/apontamentos?estado=aberto|decidido|todos` → `{apontamento_id, clausula:{numero,titulo}, quem_pediu:"comprador"|"vendedor"|"advogado_comprador"|"advogado_vendedor"|"interno", pedido, decide:{user_id,nome}, decisao:null|"aceito"|"recusado"|"ajustado", justificativa|null, decidido_por|null, decidido_em|null, versao_n_entrada, reincidente:bool, reincidencia_de:apontamento_id|null, criado_por, criado_em}`; `meta`: `{abertos, reincidentes, total}`.
* `GET /{id}/minuta/comparar?de=N&para=M` (D25) → compare ANY two versions (`N != M`, either order; unknown ⇒ 404 `minuta_versao_nao_encontrada`, equal ⇒ 422 `campo_invalido`): `{de, para, clausulas:[{numero, titulo, alterada:bool, texto_de, texto_para, diff:[{op:"igual"|"inserido"|"removido", texto}]}], resumo:{clausulas_alteradas:int, adicionadas:[numero], removidas:[numero]}}`. Deterministic text diff, NO AI (the plain-language AI summary `comparar` of SPEC §5 and `.../clausulas-a-revisar` remain **Wave 2**, reserved under `/minuta/ia/*`).
* `POST /{id}/minuta/versoes/{n}/pdf` (D25) → `{url, expires_at, nome_arquivo, versao_n, assinada}` — PDF of that version via short-TTL signed URL (**TTL ≤ 60 s**, same rules/limits/access log as § 5.9 documents; role check server-side; rate-limited 429 `limite_de_taxa`). POST because it writes the access log. The signed version's PDF is the executed one (flagged `assinada`).

* `GET /{id}/atendimentos?q=` → `{vinculo:{atendimento_id, contrato_id, como, em, por, cliente_nome}|null, total, candidatos:[{atendimento_id, cliente_nome, imovel_codigo, imoveis, criado_em, arquivado, do_lead, do_imovel, pode_escolher, contratos:[{contrato_id, titulo, criado_em}]}]}`. `q` (3+ letters) searches the org by the client's name.
* `GET /{id}/documentos-do-atendimento` → `{atendimento:{atendimento_id, cliente_nome, contrato_id}|null, linhas:[{chave, rotulo, parte, completo, documento_ids, falta_de:[nome]}]}`: the checklist rows the linked atendimento already holds.
* `GET /{id}/partes/leads` → `{comprador:[P & {encontrado, como, em, por}], vendedor:[...], sugestao_comprador:P|null, versao}` where `P = {cliente_id, nome, telefone, email, cpf, rg, lead_status, corretor, lead_em, lead_id}` (the person's most recent lead), each linked row also carrying `lead_vinculado_id` (the lead recorded with the link) with telefone/email/cpf/rg MASKED (LGPD: `•••• 4321`, `f•••@dominio`, `***.982.247-**`, `•••789`). `sugestao_comprador` = the proposal's person while no buyer is linked (a suggestion; never linked by itself). `atendimento_sugerido` = `{atendimento_id, cliente_id, cliente_nome, imoveis, criado_em}` when the sale has no atendimento and the linked people have exactly ONE open atendimento about its property (the team links it with `atendimento_vinculado`), else null. Staff only.
* `POST /{id}/partes/leads/cadastro` `{nome, telefone?, email?}` (a phone or an e-mail required) → 201 `P & {lado_nesta_venda}`: nobody found, the person is created IN Social Wiring through its own manual-lead entry (`lead_entrada.criar_lead_manual`, a lead about the sale's property; SW resolves/dedupes the person by contact), then linked with `parte_vinculada_ao_lead`. 422 `cadastro_sem_contato`, `venda_sem_imovel`. No copy is kept in the Assistant. Staff only.
* `GET /{id}/partes/leads/certidoes-soltas` → `{consultas:[{consulta_id, nome, documento (masked), tipo_documento, criado_em, certidoes, motivo: documento|nome, para:{cliente_id, nome, lado}}]}`: certidão consultas of the last 30 days attached to NOBODY (no person, party or company, not deleted) whose CPF/CNPJ or folded name matches a linked person. Offered, never attached by itself. Staff only.
* `POST /{id}/partes/leads/certidoes-soltas/{consulta_id}/vincular` `{cliente_id}` → `{consulta_id, cliente_id}`: the team confirms one offer; attached through SW's own link (`certidoes.routers.certidoes.vincular_consulta_ao_cliente`, the same as the certidões screen). Anything not currently offered is 404 `certidao_solta_nao_encontrada`. Staff only.
* `GET /{id}/partes/leads/busca?q=` → `{candidatos:[P & {lado_nesta_venda, atendimentos:[{atendimento_id, imoveis, criado_em, do_imovel}] (open, newest first, ≤3), atendimento_do_imovel}]}`: up to 10 people of the org whose name (accents/case ignored), phone (typed any way), e-mail, CPF or RG matches `q` (3+ characters; shorter = `[]`); merged people are left out. Masked as above. Staff only.
* `GET /{id}/documentos-dos-leads` → `{linhas:[{chave, rotulo, parte, completo, documento_ids, falta_de, documentos:[{origem: cliente|certidao, documento_id, cliente_id, pessoa, tipo, nome, criado_em}]}]}`: the checklist rows the files SW holds for the linked people (their uploads, the stored file of each certidão) answer. Every linked person of a side must hold the file (`falta_de` names who does not). These rows COUNT exactly like the linked atendimento's (readiness, `documentos_faltando`). Staff only.
* `POST /{id}/documentos-dos-leads/{origem}/{documento_id}/acesso` → `{url, expires_at}`: a short-lived signed link to one of those files, logged like on SW's own screens. A file of a person not linked to THIS sale, or an unknown `origem`, is 404 `documento_do_lead_nao_encontrado`. Staff only.
* **Everyone of the sale and their role (owner, 2026-12-16).** Facts on the sale's stream, folded into ONE participant list (`envolvidos`); the legacy `parte_vinculada_ao_lead` / `vinculo_da_parte_corrigido` read as comprador / vendedor:
  * `conjuge_vinculado` `{conjuge_de, cliente_id, regime_de_bens?, data_casamento? (YYYY-MM-DD)}` / `vinculo_do_conjuge_corrigido` `{conjuge_de, cliente_id, novo_cliente_id|null, regime_de_bens?, data_casamento?}`: the spouse of a PERSON party IN THIS SALE (one per party; a person can be married to X in one sale and to Y in another; `clientes.conjuge_cliente_id` is never read by the sale). `regime_de_bens` ∈ comunhao_parcial | comunhao_universal | separacao_total | separacao_obrigatoria | participacao_final_aquestos. Refusals: `conjuge_de_fora_da_venda`, `conjuge_ja_vinculado`, `conjuge_sem_vinculo`, `conjuge_e_a_propria_pessoa`, `conjuge_de_outra_parte`, `pessoa_nao_encontrada`.
  * `participante_vinculado` `{papel, tipo: pessoa|empresa, id, de_tipo?, de_id?, lado?}` / `vinculo_do_participante_corrigido` `{… , novo_id|null}`: `papel` ∈ comprador | vendedor (an EMPRESA party; a person party stays `parte_vinculada_ao_lead`), procurador (of a party: `de_tipo`+`de_id`), representante_legal (of an EMPRESA party only), anuente | interveniente (on their own). Refusals: `pessoa_na_parte_usa_parte_vinculada`, `participante_sem_principal`, `representante_so_de_empresa`, `principal_fora_da_venda`, `participante_ja_vinculado`, `participante_sem_vinculo`, `participante_e_o_principal`, `empresa_nao_encontrada`. Taking a party off takes its spouse, procuradores and representantes off.
  * `GET /{id}/partes/envolvidos` → `{lados:{comprador:[N & {conjuge:N|null, procuradores:[N], representantes:[N]}], vendedor:[...]}, outros:[N], qualificacao:{aberta, trilha:"documentos", pendencias:[{cliente_id, nome, lado, trilha, codigo: estado_civil_desconhecido|conjuge_faltando, estado_civil?}]}, sugestoes_de_conjuge:[{cliente_id, nome, lado, conjuge:P, processo_id, regime_de_bens, data_casamento}], versao}` where `N = (P | {empresa_id, nome, razao_social, nome_fantasia, cnpj (masked)}) & {tipo, id, papel, encontrado, lado, regime_de_bens, data_casamento, em, por}`. The qualification opens after the accept (`estado = em_andamento`); its warnings never block. A spouse seen in another sale is a suggestion only. Since 2026-12-21 the spouse on the person's OWN record is offered too, with `processo_id: null` (and no regime or date), and each person in `sugestoes_de_vendedor` carries `conjuge: P|null`; an owner's `origem` may be `vista`.
  * `GET /{id}/partes/empresas/busca?q=` → `{candidatos:[E & {lado_nesta_venda}]}` (≤10, razão social / nome fantasia / CNPJ, 3+ characters); `POST /{id}/partes/empresas/cadastro` `{cnpj, razao_social}` → 201 `E`: created IN Social Wiring (`empresas.dados_service.obter_ou_criar_por_cnpj`); an invalid CNPJ is 422 `cnpj_invalido`, an existing one answers that company.
  * Checklist: track `documentos` gains `identidade_conjuge_{comprador|vendedor}` only while the sale has that spouse (read from the spouse's own box); a seller's spouse is certified like the seller. Projection `processo_envolvidos` (migration 434) answers "which sales is this person / company in".
  * The generated minuta qualifies the parties from these facts (`qualificacao_minuta`, 2026-12-17): the spouse of the sale (with its regime and date when the fact has them) replaces the card's, a procurador, an EMPRESA party (CNPJ, NIRE, certidões from its box) and its representante legal join the contract; with no spouse fact yet the card's spouse stays and `prontidao.conjuges[].origem` says `atendimento`; someone the sale names that cannot be read stops it (`ENVOLVIDO_NAO_ENCONTRADO`).
* NOC-REMEDIATE[processo-partes-lead-obrigatorio]: blocking a negotiation from opening without both sides linked is NOT enforced yet (owner: not now) — 2026-12-16
* NOC-REMEDIATE[processo-partes-lead-trazer]: "trazer para a venda" (copying an SW file into the sale) is not offered; the files are read in place and count where they are — 2026-12-16
* `GET /{id}/minuta/prontidao` → `{pronto, faltando, bloqueios, confirmacoes_pendentes, documentos_faltando:[{chave, rotulo, parte, etapa, etapa_rotulo, motivo:"sem_arquivo"|"marcado_sem_arquivo"|"sem_informacao", falta_de}], diferencas:[{parte, campo, rotulo, venda, atendimento}], a_conferir:[rotulo], atendimento, conjuges:[{lado, cliente_id, nome, conjuge_cliente_id, conjuge_nome, origem: venda|atendimento, regime_de_bens, data_casamento}]}`. `pronto` = documents AND data complete. `conjuges` = where each party's spouse in the contract came from (`atendimento` = the card's record, no spouse fact on the sale yet: the screen warns); a sale spouse that differs from the card's is also a `diferencas` row (`campo: conjuge`).
* `POST /{id}/minuta/gerar` `{expected_version}` → the next version (`origem: gerada`), or 422 `documentos_faltando` / `dados_faltando` carrying the body of `prontidao`, nothing written.
* **Document gate (owner, 2026-12-14).** A contract only enters the system with every required checklist document up to the `contrato` stage in it, on the sale or on the linked atendimento. It covers `minuta/gerar`, `POST /{id}/minuta/versoes` (an uploaded contract) and a `minuta_redigida` that writes the FIRST version; editing an existing version stays open.

Minuta commands — `POST /{id}/minuta/comandos/{evento}`; body includes `expected_version` = **`versao_minuta`** (`req`); responses as § 1 plus `minuta` (the object above):

| `evento` | Payload | State after / side effects |
|---|---|---|
| `minuta_redigida` | `clausulas`: `[{numero, texto}]` (only changed ones; 1..200 000 chars each) | working copy updated; ONLY allowed when estado ≠ `aguardando_aprovacao` (409 `minuta_travada` — the copy is with the approver) and not assinada; `ccv` subetapa `em_redacao` if first draft; event has clause numbers + hash, not text |
| `minuta_enviada_para_aprovacao` | `nota?` | estado `aguardando_aprovacao`; copy LOCKED for editing; `ccv` → `aguardando_aprovacao`; next action → Gilson/Marina "revisar e aprovar" (prazo today+1) → notice |
| `minuta_aprovada` | `versao_n` (the copy being approved) | **M** (no second factor); allowed even when the caller drafted it; requires estado `aguardando_aprovacao` **or** `em_redacao` with changes (direct approve — D10 revised); 409 `minuta_versao_desatualizada` if `versao_n` ≠ current copy; the copy becomes the **vigente** `vN` (previous vigente → `substituida`, immutable); actor recorded; policy emits to the processo stream and `ccv` → `aprovado_vigente` (idempotent by event id); notice to Gilson+Marina+Raphael |
| `minuta_devolvida` | `apontamentos`: `[{clausula, pedido}]` (≥1) | **M**; estado `devolvida`; one `apontamento_registrado` per item (`quem_pediu=interno`); `ccv` → `devolvido_para_ajuste`; next action → drafter ("ajustar conforme apontamentos") |
| `minuta_enviada_as_partes` | `nota?` | requires a vigente; `rodada += 1`; `ccv` → `enviado_as_partes`; no new version; next action → Marina "recolher os pedidos das partes" (prazo today+3) |
| `apontamento_registrado` | `clausula`, `quem_pediu` (enum above), `pedido` (≤2000), `decide_user_id?` (default Gilson) | `ev=opt`; `reincidente=true` + `reincidencia_de` when an apontamento for the same clause exists in an earlier version (server detects; not client-supplied); `ccv` → `em_revisao_pelas_partes` if it was `enviado_as_partes`; `pedido` text in mutable table, event has id |
| `apontamento_decidido` | `apontamento_id`, `decisao`: `aceito`\|`recusado`\|`ajustado`, `justificativa?` | `ev=opt`; 409 `apontamento_ja_decidido`; `decisao=ajustado` expects a following `minuta_redigida` |
| `ccv_enviado_para_assinatura` | `modalidade_assinatura`: `d4sign`\|`presencial` | requires a vigente; `ccv` → `aguardando_assinatura`; for `d4sign` the existing signature seam is called (idempotent by `(minuta, versao_n)`); response carries `d4sign.estado` |
| `ccv_assinado` | `assinado_em?` | `ccv` → `assinado`, minuta frozen (`assinada=true`); also set by the D4Sign webhook policy (`sistema:d4sign`); guard source for Registro |

### 5.9 Documents (SPEC §3 "Documentos", D14) — private bucket, never public
* `GET /{id}/documentos` → `{documento_id, parte:"comprador"|"vendedor"|"imovel"|"venda", categoria (D26, catalog `categorias_documento`), trilha|null, subetapa|null, evidencia|null, nome, tipo:"pessoal"|"certidao", tamanho_bytes, mime, enviado_por, enviado_em, trilha|null}` list (no URL).
* **D26 — one document row, two views.** A document may be linked to a trilha (`trilha`, optional `subetapa` of that trilha) and flagged as the **evidência** of a step: `evidencia` ∈ `sinal_comprovante`\|`laudo`\|`contrato_banco`\|`itbi_comprovante`\|`matricula_registrada`\|`nota_fiscal` (catalog `evidencias`, each bound to a trilha+subetapa; mismatch ⇒ 422 `campo_invalido`). The same row is shown (a) in the trilha card (`ficha.trilhas.<t>.documentos:[{documento_id, evidencia, nome}]`) and (b) in `GET /{id}/documentos` with its `categoria`; there is never a second copy. `GET /{id}/documentos?trilha=&evidencia=&categoria=` filters. **Upload from the track command flow:** any table-driven edge command (§ 5.7) and `campos_da_trilha_atualizados` accept `documento_ids:[uuid]` (documents already confirmed, or created in the same flow via `uploads` + `confirmar` with `trilha/subetapa/evidencia` set); on success they link/replace evidence atomically with the edge (e.g. `sinal_pago` with the comprovante; `nota_fiscal_emitida` with the NF) and `documento_anexado` carries `trilha`/`evidencia`. A required evidência missing for an edge is NOT a guard (permissive), it shows in `faltando` as advisory. Linking an existing document later: `POST /{id}/documentos/{documento_id}/vincular` `{trilha, subetapa?, evidencia?}` (Idempotency-Key, `expected_version?`) ⇒ event `documento_vinculado{documento_id, trilha, evidencia}`.
* `POST /{id}/documentos/uploads` `{parte, tipo, nome (≤200), mime, tamanho_bytes (≤ 50 MB; larger ⇒ 413 `arquivo_grande`), trilha?, subetapa?, evidencia?, categoria?}` (Idempotency-Key) → `{documento_id, upload:{url, method:"PUT", headers, expires_at}}`; path `org/processo/<documento_id>`; mime allow-list (pdf, jpeg, png, heic, docx) else 415 `tipo_nao_permitido`; no `list` on the bucket; the URL TTL ≤ 60 s.
* `POST /{id}/documentos/{documento_id}/confirmar` `{expected_version?}` → size/hash verified server-side (409 `upload_nao_confirmado` if the object is absent), event `documento_anexado{documento_id}` appended (`ev=opt`), checklist/`campos` unchanged (the user marks the checklist via `campos_da_trilha_atualizados`).
* `POST /{id}/documentos/{documento_id}/acesso` → `{url, expires_at}` — **TTL ≤ 60 s**, issued only after server-side role+participation check; EVERY issuance appends a row to `processo_documento_acessos` (who, when, doc, IP-hash); rate limit 30/min/user ⇒ 429 `limite_de_taxa`. (POST because it writes the access log.)
* `DELETE /{id}/documentos/{documento_id}` `{motivo}` (apagar a pedido — D20: Dono + admins, motivo required, logged, **no AAL2**; `tipo=pessoal` only, certidões da venda stay ⇒ 409 `documento_nao_apagavel`) → object deleted, row tombstoned (metadata kept: who/when/motivo), event `documento_removido_a_pedido{documento_id}`.
* **Pasta (.zip)** — only when `fase=encerrado` (else 409 `processo_nao_encerrado`): `POST /{id}/pasta/exportar` `{motivo (≥10 chars)}` (**A2**, Dono/admin, rate-limit 3/h/user) → 202 `{exportacao_id, estado:"gerando"}`; `GET /{id}/pasta/{exportacao_id}` → `{estado:"gerando"|"pronta"|"falhou", n_arquivos, hash_pacote_sha256, expires_at}`; `POST /{id}/pasta/{exportacao_id}/acesso` → `{url, expires_at}` (TTL ≤ 60 s, logged). Event `pasta_exportada{exportacao_id, n_arquivos, hash_pacote}` (motivo in the mutable row). The package manifest lists the sha256 of every file.

### 5.10 Acessos (D11, SPEC §3)
* `GET /{id}/participantes` → `[{user_id, nome, papel:"corretor"|"admin"|"dono", registrou_proposta:bool, desde, ativo}]` (staff always appear implicitly as `papel` rows with `implicito:true`; only corretor rows are editable). `total`.
* `GET /equipe` → `[{user_id, nome, papel, ativo, corretor:bool}]` for pickers (members of the caller's org; no e-mail/phone).
* Grant/revoke = commands `acesso_concedido` / `acesso_revogado` (§ 5.7). Global role changes (Dono-only, AAL2) are **not** exposed by this API — see Q4.

### 5.11 Catalogs & search
* `GET /catalogo` → `{versao_catalogo, fases:[...], trilhas:[{chave, rotulo, rotulo_leigo, explicacao, ordem, condicao:"sempre"|"financiado"|"a_vista", subetapas:[{codigo, rotulo, rotulo_leigo, evento, terminal}], campos:[{chave, rotulo, tipo, opcoes?}], guardas:[...]}], formas_pagamento:[...], quem_pediu:[...], tipos_aviso:[{chave, rotulo, canais, quem_pode_silenciar}]}`. Cache key = `versao_catalogo`.
* `GET /imoveis?q=&limit=` (≤20) → `[{codigo, titulo, bairro, valor_tabela_centavos|null, corretor_principal:{nome}|null}]` read from the Vista MIRROR (phase 1 is read-only; no live Vista call, no writes to Vista). Empty `q` ⇒ 422.

### 5.12 Avisos (preferences only; sending is server-side policy, § 9)
* `GET /avisos/preferencias` → `{tipos:[{chave, rotulo, canais, silenciado:bool, aplica_ao_papel:bool}]}` (own).
* `PUT /avisos/preferencias` `{silenciados:[chave]}` (replace-set; unknown chave 422 `tipo_aviso_invalido`) → same shape.
* `GET /avisos/resumo-diario` (Dono) / `PUT /avisos/resumo-diario` `{horario:"HH:MM", ativo:bool}` (Dono; others 403 `papel_insuficiente`) → `{horario, ativo, previa:string}` (the preview is the real PII-free template).

**D33:** minuta versions are identified by number (`versao_n`: v1, v2, v3…) and ALWAYS expose their full `criada_em` timestamp (date AND time) in lists, details, compare and the historico; the front shows `v4 · 05/12 14:32`.

## 6. Strictness, deprecations
* **Strictness:** requests reject unknown fields (422); responses additive. `expected_version` omitted on a `req` command ⇒ 422 `expected_version_obrigatorio`.
* **Does not change:** `/api/processos-venda` (legacy board, `processos_venda.etapa_id`, the 8 SW etapas) and `atendimento_propostas` keep working, untouched, until the Wave 1d cut.
* **Made vestigial by the cut (not by this slice):** the 8-stage `etapa_id` as the source of process status (becomes a derived legacy mirror, then dropped by contract migration), `atendimento_propostas.status` as proposal state (→ `proposta`
  trilha), the legacy board's manual `move_card`. Tables get `processo_id` ADDED (nullable), never renamed (expand → migrate → contract).

## 7. Error taxonomy (`status → code → cause → message`)

All errors: `{"detail": "<message>", "code": "<code>", ...extra}`. Messages pt-BR, user-presentable; `code` is what the BFF/FE branch on.

| Status | `code` | Cause | Message (pt-BR) | Extra |
|---|---|---|---|---|
| 401 | `token_invalido` | missing/unknown/revoked `noc_` token | "Credencial inválida." | |
| 401 | `assertion_ausente` | no `X-Noctus-User-Assertion` | "Identidade do usuário não informada." | |
| 401 | `assertion_invalida` | bad signature/kid/aud/iss, `org` ≠ token org, `req` hash mismatch, `exp-iat>60s` | "Identidade do usuário inválida." | |
| 401 | `assertion_expirada` | `exp` past | "Identidade do usuário expirada." | |
| 401 | `assertion_replay` | `jti` reused | "Identidade já utilizada." | |
| 403 | `scope_missing` | token lacks `processos:*`/`:read`/`:write` | "Credencial sem permissão para esta rota." | |
| 403 | `issuer_not_allowed` | token not issued by `noctus-platform` | "Emissor da credencial não permitido." | |
| 403 | `usuario_inativo` | user unknown/deactivated/not in the token's org | "Usuário sem acesso." | |
| 403 | `papel_insuficiente` | role/capability below the route (admin approving, corretor on staff route) | "Você não tem permissão para esta ação." | `exige` |
| 403 | `sem_acesso` | corretor not an active participant (or revoked), or unknown id for a corretor | "Você não tem acesso a este processo." | |
| 403 | `aal2_obrigatorio` | step-up missing/stale/not AAL2 | "Confirme com o código do celular para continuar." | `step_up:true` |
| 404 | `processo_nao_encontrado` | staff, unknown id | "Processo não encontrado." | |
| 404 | `documento_nao_encontrado` · `minuta_versao_nao_encontrada` · `apontamento_nao_encontrado` · `usuario_nao_encontrado` · `exportacao_nao_encontrada` · `comando_desconhecido` | unknown sub-resource / unknown event name | "Não encontrado." | |
| 409 | `versao_desatualizada` | `expected_version` ≠ stream version | "Este processo mudou enquanto você editava. Atualize e tente de novo." | `versao_atual` |
| 409 | `minuta_versao_desatualizada` | `expected_version`/`versao_n` stale on the minuta | "A minuta mudou. Releia antes de aprovar." | `versao_minuta_atual` |
| 409 | `transicao_invalida` | command not valid from the current state | "Esta ação não é possível neste momento." | `de`, `para` |
| 409 | `guarda_nao_satisfeita` | a § 4 guard unmet | "Falta concluir uma etapa anterior." | `guarda`, `faltando[]` |
| 409 | `minuta_travada` · `minuta_assinada` | edit while with the approver / after signing | "A minuta está com o aprovador." / "A minuta já foi assinada." | |
| 422 | `documentos_faltando` · `dados_faltando` | a contract (generated, uploaded or first written) without the complete documentation · a generated one without the data; both carry the lists | "Faltam documentos para o contrato." | |
| 409 | `apontamento_ja_decidido` | deciding twice | "Este apontamento já foi decidido." | |
| 409 | `participante_ja_existe` | grant to an active participant | "Esta pessoa já acompanha o processo." | |
| 409 | `processo_encerrado` · `processo_cancelado` | write on a terminal process | "Este processo está encerrado/cancelado." | |
| 409 | `processo_nao_encerrado` | pasta before encerramento | "A pasta só pode ser baixada depois do encerramento." | |
| 409 | `documento_nao_apagavel` · `upload_nao_confirmado` | delete a certidão · confirm without object | "…" | |
| 413 | `arquivo_grande` | > 50 MB | "Arquivo grande demais." | `max_bytes` |
| 415 | `tipo_nao_permitido` | mime not allowed | "Tipo de arquivo não permitido." | |
| 422 | `idempotency_key_obrigatoria` · `idempotency_key_reuse` · `expected_version_obrigatorio` | header/body contract | "…" | |
| 422 | `imovel_nao_encontrado` | code not in the Vista mirror | "Imóvel não encontrado." | |
| 422 | `campo_invalido` | typed field validation | "Valor inválido para <campo>." | `chave` |
| 422 | `entrada_apos_financiamento` | an entrada scheduled after the financing-contract signing | "Nenhuma entrada pode ficar para depois da assinatura do financiamento." | `entrada_indice` |
| 422 | `composicao_nao_confere` | `sinal+entradas+fgts+saldo ≠ valor_proposto` | "A soma da composição não confere com o valor proposto." | `esperado`, `soma`, `diferenca_centavos` |
| 422 | `telefone_invalido` · `documento_invalido` | E.164 / CPF-CNPJ check digits | "Telefone/documento inválido." | |
| 409 | `imovel_ja_com_proposta_aceita` | another proposal on the imóvel already accepted | "Já existe proposta aceita para este imóvel." | |
| 422 | `filtro_invalido` · `tipo_aviso_invalido` · `participante_invalido` · `motivo_obrigatorio` · `prazo_no_passado` | | "…" | |
| 422 | (framework) | unknown/missing/mistyped body field | FastAPI list shape | |
| 429 | `limite_de_taxa` | doc access / zip / commands rate limit | "Muitas tentativas. Tente em instantes." | `Retry-After` header |
| 503 | `servico_indisponivel` | event store / bucket down | "Serviço indisponível. Tente novamente." | `Retry-After` |

Never 404/422 where a 401/403 applies (auth is evaluated before validation, and before existence for corretores).

## 8. Records / Metrics (measurement-by-design)

**Events (immutable, intent-named, actor on every one; stream `processo_venda`/`minuta`):** every command of § 5.7/5.8 appends exactly its named event(s)
(`proposta_registrada` … `processo_reaberto`, `minuta_*`, `minuta_pdf_acessado` (log row only), `apontamento_*`, `ccv_*`, `documento_vinculado`, `acesso_*`, `documento_anexado`, `documento_removido_a_pedido`, `pasta_exportada`, `comentario_adicionado`, `proxima_acao_*`,
`campos_da_trilha_atualizados`, `subetapa_corrigida`, `etapa_movida_manualmente`, plus the edge events). **No free text, no CPF/RG, no minuta/comment text in any payload** (schema test, AC24); structured values (valor, banco, previsão) allowed.
Policies add `sistema:*` events (e.g. T2 move on `minuta_aprovada`, D4Sign `ccv_assinado`) with `correlation_id`/`causation_id`.

**First-class dated tables (all `tier:org`; RLS on; service-role only; `REVOKE` from PUBLIC/anon/authenticated):** `processo_participantes` (sync projection),
`processos_lista`, `processo_ficha`, `processo_status_didatico`, `processo_linha_do_tempo` (audience-tagged), `pendencias_gilson` (projections — written only inside `es_append`);
`processo_rodadas` (D22 ladder: lado, composicao, resposta, banco, origem_financiamento), `processo_comentarios`, `processo_comentario_texto`-style mutable bodies, `processo_pendencias_texto`, `processo_proxima_acao_texto`, `processo_partes` (comprador/vendedor names), `processo_documentos` (+tombstones),
`processo_documento_acessos` (append-only: who/when/doc), `processo_pastas_exportacoes` (motivo, hash, n_arquivos), `processo_leitura` (cursor), `minuta_versoes`, `minuta_copia_trabalho`, `minuta_apontamentos`,
`aviso_preferencias`, `aviso_envios` (append-only dispatch ledger: kind, recipient, channel, status, no text), `transition_log` rows for every cursor advance and every state change (seed organ, never hand-written).

**Metrics this enables (each derived in ONE place, from the event timestamps/log):** tempo por etapa e subetapa (event diffs per trilha) · rodadas de minuta por processo = `rodada`, reincidência = `apontamentos.reincidente / total` ·
tempo aguardando o Gilson (`minuta_enviada_para_aprovacao`→`minuta_aprovada|devolvida`; proposta `recebida`→`proposta_avaliada`) · tempo até visto (`transition_log` cursor advance − event time, per user) ·
processos atrasados por responsável (`proxima_acao.prazo` vs today) · taxa de aceite de propostas (`proposta_aceita / proposta_registrada`; rodadas até o aceite; expiradas/renovadas; recusas automáticas por concorrência; **receita de correspondente**: financiados por `origem_financiamento` × `banco`; recusada/desistência by motivo) · avisos enviados/silenciados (`aviso_envios`, `aviso_preferencias`) ·
acessos a documentos por pessoa (`processo_documento_acessos`) · exportações (`pasta_exportada`). (Acerto da triagem P1 is the triage module's metric — out of scope.)

## 9. Notices (SPEC §8, D13) — server policies, not endpoints

Triggered inside the SW by events (a handler never writes two streams; sends are idempotent by event id). **Channel WhatsApp = the Julia staff line**: the SW
promotes the private `julia_relatorio_service._enviar_texto` to a public seam function (`julia_linha_equipe.enviar_aviso`, Wave 1b — no copy, no new sender), recipients resolved by the
existing team list (`/api/julia/equipe-whatsapp`: `user_id` ↔ phone), outbound lock `interno`, pacing and hourly team cap preserved; in-app via `write_in_app`; e-mail via the seam's mailer. A recipient with no phone gets in-app + e-mail only and an
`aviso_envios` row `status=sem_telefone` (never a silent drop). Muted kinds (§ 5.12) are skipped and logged as `silenciado`.

| Kind (`chave`) | Event | Recipients | Channels |
|---|---|---|---|
| `responsavel_mudou` | `proxima_acao_definida` with a new responsável | that user | WhatsApp + e-mail |
| `prazo_vence` | scheduled (daily, today/overdue); Gilson also when overdue ≥ 2 days | responsável (+ Gilson) | WhatsApp + e-mail |
| `minuta_enviada` / `minuta_aprovada` | `minuta_enviada_para_aprovacao` / `minuta_aprovada` | Gilson, Marina, Raphael (org config `avisos_minuta_destinatarios`, **Q5**) | WhatsApp |
| `proposta_registrada` | `proposta_registrada` | Gilson | WhatsApp |
| `itbi_vencido` | derived flag turns true (daily schedule; once per guia) | responsável + Gilson | WhatsApp + e-mail |
| `etapa_mudou` | `etapa_principal` changed | participant corretores of that case | WhatsApp |
| `resumo_diario` | schedule at `horario` (§ 5.12) | Gilson | WhatsApp + e-mail |

Templates carry ONLY `{codigo_imovel, etapa rotulo_leigo, link}`; the link requires login; the text never includes names, CPF, valor, comprador/vendedor, or comment/minuta text (snapshot test vs a PII regex, AC25).

## 10. Coexistence with the legacy board (until Wave 1d)
New and old coexist: nothing in this API writes the legacy tables; the Wave 1d cut emits one `imported_initial_state` per `processos_venda.id` (stream_id = that id, `origem_ids`, per-trilha state inferred from detail tables)
and puts the legacy board read-only. Until then a case exists in exactly one of the two systems (no dual-write).

## 11. Additions vs SPEC §7 event list (names proposed here; SPEC to be updated in the same slice)
`negociacao_com_vendedor_iniciada`, `contraproposta_do_vendedor_registrada`, `contraproposta_do_comprador_registrada` (replace `contraproposta_registrada`), `proposta_expirada`, `proposta_renovada`, `proposta_desistida`, `proxima_acao_removida`, `processo_reaberto`, `ccv_enviado_para_assinatura`, `documento_removido_a_pedido`, `pasta_exportada`, `subetapa` edges not named in the SPEC (derived by the § 4 rule).
Rationale: every state change needs its own edge-named event (EOA); the SPEC list named the main ones only.

## 12. Acceptance criteria (each names its proving test; commits carry `Spec:` + `AC:`; audit with `noctus.dev.ac_matrix`)

Backend (`products/social-wiring/backend/tests/modules/processos_venda/`), assistant BFF contract test against a Fake SW generated from this file (`products/assistant/backend/tests/contract/`):

| AC | Statement | Test |
|---|---|---|
| AC1 | Any route without a token ⇒ strictly 401 `token_invalido`; valid token, no assertion ⇒ 401 `assertion_ausente` | `test_ac1_no_token_and_no_assertion_are_401` |
| AC2 | Bad/expired/replayed assertion, wrong `req` hash, wrong `org` ⇒ 401 with the § 7 code each | `test_ac2_assertion_failures_are_401_typed` |
| AC3 | Token without `processos:*`/scope ⇒ 403 `scope_missing`; wrong issuer ⇒ 403 `issuer_not_allowed` | `test_ac3_scope_and_issuer_are_403` |
| AC4 | Role is resolved from `noctus_users`; a `user_metadata.role=admin` on a member grants nothing | `test_ac4_role_never_from_user_metadata` |
| AC5 | Corretor B reading corretor A's case: list excludes it, `/status` ⇒ 403 `sem_acesso`, `/{id}` ⇒ 403; unknown id for a corretor ⇒ 403 (no oracle); staff unknown id ⇒ 404 | `test_ac5_corretor_isolation_by_participation` |
| AC6 | After `acesso_revogado` the revoked corretor's NEXT read ⇒ 403 (sync projection, no staleness) | `test_ac6_revocation_is_immediate` |
| AC7 | Corretor never receives CPF/RG, documents, minuta, values, comprador name, internal comments, or `ficha` fields in list/status (schema-level allow-list test) | `test_ac7_corretor_dto_is_minimal` |
| AC8 | `POST /` creates stream `processo_venda`, `versao=1`, registering corretor is participant, `proposta_registrada` recorded, Gilson notified | `test_ac8_register_proposal_creates_case` |
| AC9 | `expected_version` stale ⇒ 409 `versao_desatualizada` with `versao_atual`; nothing written | `test_ac9_stale_version_409_writes_nothing` |
| AC10 | Same Idempotency-Key+body replays the original response, no new event; different body ⇒ 422 `idempotency_key_reuse` | `test_ac10_idempotency_replay_and_reuse` |
| AC11 | `proposta_aceita` opens the 6 trilhas by modalidade and creates the minuta stream; corretor ⇒ 403 | `test_ac11_accept_opens_parallel_tracks` |
| AC12 | `etapa_principal` is derived by the § 4 rule (incl. tie → nearest prazo) and never written | `test_ac12_etapa_principal_is_derived` |
| AC13 | Guards: Registro / Pagamento / Chaves refuse with 409 `guarda_nao_satisfeita` + `faltando` until predecessors are met | `test_ac13_dependency_guards` |
| AC14 | `minuta_aprovada`: Dono ✔, Marina ✔ (own draft), other admin ⇒ 403 `papel_insuficiente`; approving needs no second factor (decision log 2026-12-08); the item carries no `aal2` key | `test_ac14_minuta_approval_matrix` |
| AC15 | Approval makes the copy the vigente, supersedes the previous, moves `ccv` → `aprovado_vigente` exactly once (policy idempotent) | `test_ac15_approval_sets_vigente_and_moves_track_once` |
| AC16 | Editing while `aguardando_aprovacao` ⇒ 409 `minuta_travada`; stale `versao_n` ⇒ 409 `minuta_versao_desatualizada` | `test_ac16_minuta_lock_and_stale_version` |
| AC17 | Apontamento recurrence on the same clause across versions sets `reincidente` + `reincidencia_de` server-side | `test_ac17_apontamento_recurrence_detected` |
| AC18 | Every version since v01 is readable with who/when; vigente immutable | `test_ac18_version_history_readable` |
| AC19 | Reading cursor is monotonic, not an event, not versioned; "não visto" counts only audience-visible events by others; list counters correct per filter | `test_ac19_unread_semantics` |
| AC20 | Document signed URL: only after role+participation check, TTL ≤ 60 s, path `org/processo/uuid`, every issuance logged, no bucket list | `test_ac20_document_access_signed_ttl_and_log` |
| AC21 | Zip: `fase=encerrado` only, Dono/admin only, AAL2 + motivo, event with package hash, rate-limited (429 + Retry-After) | `test_ac21_pasta_export_gates` |
| AC22 | `acesso_concedido` accepts only corretor-role org users; duplicate ⇒ 409 | `test_ac22_grant_validation` |
| AC23 | Tier: every route resolves to tier `service`, every new table carries `COMMENT 'tier:org'` and no `authenticated`/`anon` grant (`assert_tier_contract`, keepers) | `test_ac23_tier_declarations` |
| AC24 | No event payload contains free text/PII (schema test over every event type) | `test_ac24_event_payloads_have_no_free_text` |
| AC25 | Notices: recipient mapping per § 9, muted kinds skipped, missing phone ⇒ `aviso_envios.status=sem_telefone`, templates pass the PII regex snapshot; uses the Julia staff-line seam (no new sender) | `test_ac25_notice_policies_and_templates` |
| AC26 | Command response includes the caller's refreshed view (`ficha` for staff, `status` for corretor) and all projections are read-your-writes | `test_ac26_command_returns_refreshed_view` |
| AC27 | P0 RLS: corretor JWT via PostgREST reads 0 rows of ficha/detalhes/timeline/documentos of any case (also right after revocation) | `test_ac27_postgrest_rls_by_participation` |
| AC28 | Strict body: unknown field ⇒ 422; missing `expected_version` on a `req` command ⇒ 422 `expected_version_obrigatorio` | `test_ac28_strict_bodies` |
| AC29 | Unknown event ⇒ 404 `comando_desconhecido`; known event from a wrong state ⇒ 409 `transicao_invalida` | `test_ac29_unknown_and_invalid_transition` |
| AC31 | Admin registers on behalf of a corretor: that corretor is participant at once; a corretor naming another ⇒ 403 | `test_ac31_register_on_behalf_makes_participant` |
| AC32 | Encerrar sem NF: admin refused, Dono with motivo ok and recorded; with NF both ok | `test_ac32_close_without_invoice_dono_only` |
| AC33 | Delete personal doc: Dono+admin, motivo required, logged, no AAL2 required; certidão ⇒ 409 | `test_ac33_delete_personal_document_no_aal2` |
| AC34 | Corretor comment `equipe` never appears in `/status`; `status` does; staff sees both | `test_ac34_comment_visibility` |
| AC35 | Rounds ladder: each counter appends a round and answers the previous; expirada/renovada; full ladder in ficha, values hidden in status | `test_ac35_negotiation_rounds_ladder` |
| AC36 | Composition sum ⇒ 422 `composicao_nao_confere`; financiado requires banco+origem, all-cash forbids; integer cents | `test_ac36_composition_validation` |
| AC37 | Accepting one proposal auto-recuses competitors with motivo, idempotently; double accept ⇒ 409 | `test_ac37_competing_proposals_auto_recused` |
| AC38 | Float/string money, bad dates, non-E.164 phone, invalid CPF/CNPJ ⇒ 422; documents never in events/notices | `test_ac38_types_and_formats` |
| AC39 | Versions list shows vigente/substituida/devolvida + who/when + `assinada`; any version readable; compare any two (either order) returns clause diffs; PDF only via signed URL TTL ≤ 60 s, logged | `test_ac39_minuta_versions_compare_pdf` |
| AC40 | A document with `trilha`/`evidencia` appears once in `/documentos` (with categoria) and in its trilha card; track-flow upload links evidence atomically with the edge; mismatched evidência/trilha ⇒ 422 | `test_ac40_document_one_row_two_views` |
| AC41 | ITBI in T4: `guia_itbi_emitida` derives `prazo_legal` from the município pack config (no hard-coded value), `itbi_vencido` is computed and notifies once; `registro_protocolado` refused without `itbi_pago`; registro stores `data_entrada_cartorio`, protocolo, exigência, `registrado_em` | `test_ac41_itbi_in_t4_and_registro_fields` |
| AC42 | Trilhas order and split: Registro (T6) and Encerramento (T7) are separate; `etapa_principal` follows `sinal → docs → ccv → fin|esc → registro → encerramento` | `test_ac42_track_order_registro_encerramento_split` |
| AC43 | Proposal versions v1..n unbounded; each counter creates the next version only; full ladder readable | `test_ac43_proposal_versions_unbounded` |
| AC44 | Composition D29: sinal vencimento / entradas marco typing, `data` required iff `data`; sum rule; `entrada_apos_financiamento` 422; bank enum includes `c6` | `test_ac44_composicao_d29_rules` |
| AC45 | Financeiro: Dono reads/writes; admin (incl. Marina) and corretor strictly 403 on GET and PUT; liquido derived; stored in the owner-only table; no amounts in any event payload or export | `test_ac45_financeiro_owner_only` |
| AC46 | Minuta versions expose full `criada_em` timestamp; several versions on one day ordered correctly | `test_ac46_minuta_version_timestamps` |
| AC30 | BFF consumer contract: the assistant's real client against SW's real routes/guards (Fake store) reads the exact § 5 shapes and surfaces every § 7 code (E2E-shape check, noc-contract-first step 6) | `test_ac30_bff_client_vs_sw_routes` |

## 13. Open questions

**Assumptions the BE slice makes unless corrected (technical, tech-lead/architect):**
A1 `owner`⇒Dono, `admin`⇒admin, `member`⇒corretor in `noctus_users`; Marina's `minuta.aprovar` is a row in `permission_grants`. A2 Assertion = Ed25519 JWS; keys per `kid` in SW config. A3 AAL2 proven by the forwarded Supabase JWT (§ 2.4), not by the BFF's word.
A4 Prefix `/api/assistant/processos` (the legacy `/api/processos-venda` stays). A5 The § 11 event additions are accepted.

**Decision log**
* **2026-12-14, owner:** (1) the sale is linked to its card_hub atendimento and the contract reads from it what the sale lacks; (2) a contract only exists with the complete documentation in the system, generated or made outside; (3) one place for the data: a document held by the linked atendimento counts for the sale and is not asked again. Details: `backend/app/modules/processos/NOTES-extracao-minuta.md` § 6 to § 8.
* **2026-12-08, owner:** contract approval (`minuta_aprovada`) no longer asks for the second factor (the 6-digit code). Reason: the owner was told what it exposes (an approver's logged-in session alone can approve) and chose speed of approval. Unchanged: login and `pasta/exportar` keep theirs; the approver check stays as strict (the dono, or a holder of `minuta.aprovar`; anyone else is 403 `papel_insuficiente`); the `minuta_aprovada` event still records who approved which `versao_n` and when. The generic step-up machinery (`verificar_aal2`, the BFF `mfa_required` rename, the seed MFA retry) stays for `pasta/exportar`.
  **Deploy order (mandatory): social-wiring BEFORE assistant.** The new BFF no longer forwards the user JWT for `minuta_aprovada`; an old server would still demand AAL2, never see it, and refuse every approval (the MFA dialog could not succeed). The reverse (new server, old BFF/screen) is safe.

**Product questions for the owner (not decided here):**
* ~~Q1~~ **Answered (D20):** Dono + admins delete personal docs on request, motivo + log, no AAL2.
* ~~Q3~~ **Answered (D21):** corretor comment carries `visibilidade: status|equipe`.
* ~~Q7~~ **Answered (D18):** admin may register on behalf of a corretor; corretor becomes participant at once.
* ~~Q8~~ **Answered (D19):** NF required to close; Dono may close without NF with a written motivo.
* *(original wording of Q1/Q3/Q7/Q8 kept for the record)* **Q1** Documents: is "Apagar a pedido" (personal docs) allowed to every admin, or Dono-only / needing step-up (AAL2)? The contract currently lets Dono + admin, no AAL2.
* **Q2 (STILL OPEN; default kept)** `minuta_devolvida` (Gilson or Marina returning the minuta with apontamentos): any step-up, or approve-only AAL2 as written in SPEC §3?
* **Q3** Corretor comments: may a corretor add a comment visible to other staff only (not shown in Status), or are all his comments public on the Status timeline (contract forces public)? And should the corretor see the staff comments flagged "visível no Status" (contract: yes)?
* **Q4 (STILL OPEN; default kept)** Global role changes (Acessos → "Papéis no sistema", Dono-only, AAL2): confirmed to stay on the existing core team-management endpoint (assistant calls core) — i.e. this API exposes no role mutation? (Contract assumes yes.)
* **Q5 (STILL OPEN; default kept)** Raphael's identity for minuta notices: which user/role does he have in the ONE org (only receives notices, no data access)? Needed for `avisos_minuta_destinatarios` and the DPA note (SPEC §14).
* **Q6 (STILL OPEN; default kept)** `proposta_recusada` and `proposta_desistida` end as `cancelado` (own subetapa, with motivo). Should "recusada" instead be a distinct closed state for sales reporting?
* **Q7** Can an admin/corretora (Cindy) register a proposal on behalf of another corretor, and should that corretor become participant automatically (contract: yes, `corretor_user_id`)?
* **Q8** Encerramento requires nota fiscal emitida (Dono may override with motivo). Is the override wanted, or is it strictly "nota emitida → encerrado"?
* **Q9 (STILL OPEN; default kept)** Zip export is only after encerramento (SPEC: "nada de exportação em lote fora do encerramento"); confirm there is no need for an on-demand per-case export of an OPEN case.

---

## Appendix — rev6 (implementation of Wave 1b, 2026-12-05): SPEC D34-D37 applied + divergences

Implemented in `products/social-wiring/backend/app/modules/processos/` (migrations 394-397; tier `service`).

**D34-D37 (supersede the rev5 text where they differ)**
- NF fields = `nota_fiscal_numero` + `nota_fiscal_data_emissao` (a date). No valor. (`nota_fiscal_comissao` is gone from the pack.)
- The corretor of a process sees values and dates on his own Status (`GET /{pid}/status`); a future date is labelled "previsao".
- Financeiro is OWNER-ONLY (403 `papel_insuficiente` for admin/corretor, on every method): `GET|PUT /{pid}/financeiro` (comissao de venda as R$ OR bps, comissao de financiamento per deal, optional `outros_custos`, optimistic `expected_version`), `GET /{pid}/financeiro/historico` (who/what/when, owner-only), `GET|PUT /financeiro/aliquota` (ONE monthly org-level `aliquota_bps`, applied to every open deal's liquido at read time; no rate history). Emitting the NF freezes the rate in force on that deal. The deal's own event log carries only an amount-free `financeiro_atualizado` marker.
- A "desistida" proposal: pack state `desistida` + edge `proposta_desistida`.

**Divergences / deferrals (each NOC-REMEDIATE with a destination in the router)**
- Typed `501 nao_implementado` for staff (403 for corretor): documentos, minuta text/versions/pdf/apontamentos, pasta/zip export, resumo-diario. The contrato-track edges still work via `/comandos`.
- Vista write-back, AI minuta, D4Sign wiring beyond status, cutover import of legacy `processos_venda`: not built.
- List folds up to 200 streams per request: `NOC-REMEDIATE[lista-projection]`.
- Hop 2 keys come from the product setting `ASSISTANT_BFF_PUBLIC_KEYS` (JSON `{kid: key}`); empty = door shut (401). Notices: `PROCESSOS_AVISOS_MODE=dry_run` (default, ledger only) or `real` (Julia staff line).
- Migration numbers 394-397 may need renumbering at merge.

**rev6 additions after the first slice (frontend gaps + gaps closed):**
- List: staff items carry `regua` (same shape as the ficha's); `meta.financeiro = {comissao_total_centavos, imposto_nf_centavos, liquido_centavos, processos_com_financeiro}` for the Dono ONLY (open deals of the current selection); `?corretor=<user_id>` filters staff lists (422 `filtro_invalido` for a corretor or a non-uuid).
- Status: `propostas[].valor_centavos` (alias of `valor_proposto_centavos`, D35).
- Financeiro: `outros_custos` accepted as an alias of `outros_custos_centavos` (both at once = 422); both echoed in the response.
- Assertion `req`: sha256(METHOD "\n" exact request target as received, path + `?query`, trailing slash included "\n" sha256(body)); the collection answers on `/api/assistant/processos` AND `/api/assistant/processos/`.
- Documents (5.9, staff only): `POST /documentos/uploads` -> `PUT /documentos/{id}/conteudo` (bytes through SW; the storage seam has no signed-upload verb) -> `POST /documentos/{id}/confirmar` (event `documento_anexado`, once) -> `GET /documentos` -> `POST /documentos/{id}/acesso` (<= 60 s URL, every issuance logged). DELETE / vincular stay 501.
- Minuta (5.8, staff only): `GET /minuta`, `/minuta/versoes`, `/minuta/versoes/{n}`, `/minuta/comparar`, `POST /minuta/comandos/minuta_redigida`; `minuta_aprovada` carries `versao_n` (latest only; 409 `minuta_versao_desatualizada`). Apontamentos / pdf stay 501.
- Notices: outbox (`aviso_envios.status=pendente`, cron consumer `processos_avisos_drenar`, 60 s).
- Security review F1-F8: idempotency keys are per user (ledger PK `(org_id, user_id, chave)`, effective key `uuid5(uuid5(org,user), key)`, 24 h window, nightly purge); `minuta.aprovar` is org-scoped (`processo_permissoes`); search is quoted; scopes split (`processos:read|*` reads, `processos:write|*` writes); empty `ASSISTANT_BFF_PUBLIC_KEYS` logs an ERROR; financeiro updates org-filtered; a replayed append sends no notices; jti memory stays per-process (1 worker) with `NOC-REMEDIATE[jti-redis-seam]`.

---

## Appendix — rev9 (feat/venda-etapas-documentos): credit comes before the proposal; the post-proposal stages as the operation runs them

**The one field another branch (the lead board, `feat/lead-aprovacao-credito`) prefills — exact name and values (fixed here, in the first commit):**

- `composicao.credito_aprovado_origem` — OPTIONAL string in the payment composition (`POST /` `proposta_registrada` and every round), values **`app_do_banco`** (credit approved in the bank's own app) | **`com_a_one`** (approved with us). Served by `GET /catalogo` as `origens_credito: [{valor, rotulo}]` (`app_do_banco` = "No aplicativo do banco", `com_a_one` = "Pela One").
- Rule: a **financed** proposal (`saldo.via = financiamento_bancario`) is never registered without it. `POST /` and a counter-offer without it answer **422 `credito_aprovado_obrigatorio`** ("Financiamento só entra como proposta com o crédito já aprovado. Informe se foi no aplicativo do banco ou pela One."); a counter inherits the value from the previous round when it carries none. A cash composition must NOT carry it (422 `campo_invalido`, key `credito_aprovado_origem`).
- Old events are never re-validated: the fold reads `proposta_registrada` / `proposta_aceita` / rounds exactly as stored, with or without the key. `origem_financiamento` (rev6) is untouched and unrelated.

**rev10 — the stages as the operation runs them (pack `processo_venda.py`, server `processos/`):**

- Stage names and the kanban do not change. Inside them:
  - **Documentos** covers both parties and the property; the certidoes moved to Contrato. New state `documentos_conferidos` (event `documentos_conferidos`); the positive-certidao analysis and the legal check stay reachable through the old edges.
  - **Contrato** opens on `certidoes_a_emitir`: `certidoes_do_contrato_emitidas` (or the positive-certidao analysis) then `certidoes_do_contrato_aprovadas`; internal approval stays; then `minuta_enviada_as_partes`, the visible adjust loop (`minuta_devolvida` / `partes_de_acordo`, any number of rounds), `ccv_enviado_para_assinatura`, `ccv_assinado`, and the new last step `certificado_de_assinatura_enviado`.
  - **Financiamento** opens on `credito_aprovado`; `credito_reprovado` stays as a correction (`documentos_do_comprador_pedidos` goes back). The bank contract is signed (`assinatura_banco_agendada`, `contrato_banco_assinado`) BEFORE the ITBI (`itbi_guia_emitida` ... `itbi_pago`); there is no document for the bank appraisal.
  - **Escritura** (cash): after the deed is signed, `escritura_devolvida_pelo_cartorio` then `compradores_avisados_da_escritura` (the system sends nothing: the button records it was done). The notary's clerk arranges the registry, so there is no registry track in a cash sale.
  - **Registro** (financed only): `registro_retirado_do_cartorio` then `compradores_avisados_do_registro`. Field `registro_via` (`fisico` | `digital`) is asked only for Caixa and Itau: Itau digital = the bank does everything after the signature (`itbi_e_registro_com_o_banco`, `registro_feito_pelo_banco`); Caixa digital follows the same process as physical. Other banks: physical path.
  - **Encerramento**: `contrato_devolvido_ao_banco` (after pick-up, before the bank pays the seller; only where the bank takes it back), `vendedor_pago` (optional `chaves_prazo_dias`, typed, never defaulted), keys, then many invoices (`nota_fiscal_solicitada` / `nota_fiscal_emitida` loop) closed by `notas_fiscais_concluidas`.
- Applicability guards (`registro_pela_one`, `registro_pelo_banco`, `itbi_a_fazer`, `itbi_ja_pago`, ...) HIDE a step (no button); precondition guards still block it with a sentence. `trilhas_para` is unchanged; a new initial state affects only sales opened after this change (the event carries `trilhas`). Old streams fold as stored; replay tests cover them. Side effect: states that used to be final (contract `assinado`, `registro_concluido`, `escritura_assinada`, `nota_fiscal_emitida`) now have a next step, so a sale that already finished shows one more step on that track.
- **Documents per stage** (`documentos_etapas.py`): `GET /{pid}` (ficha) carries `documentos_por_etapa: [{etapa, rotulo, trilha, itens: [{chave, rotulo, parte, tipo, situacao: recebido|falta|nao_se_aplica, documento_ids, opcional, dado, trilha, etapa}], faltando}]`. `POST /{pid}/documentos/marcas {categoria, parte, situacao}` appends `documento_marcado` (ids and enums only) for "not applicable", "received" of a data row (e-mail) and undo. A step whose stage still lacks documents carries `documentos_faltando` and a sentence in `confirmar`: it WARNS and never blocks. Upload is the existing three-call flow with `categoria` = the row key.
- Catalog `versao 2026-12-08.1`.

---

## Appendix — rev11 (2026-12-21, owner + Marina): the documents of each case, the notary's return term, the title, the partner broker

**Documents per case** (`documentos_etapas.CasoDosDocumentos`, one catalog for lead and sale; a missing one still only warns):

| Case | The buyer owes |
|---|---|
| any deal, with the proposal | e-mail, identity, marriage certificate (birth certificate only when not married), proof of residence of the current month |
| cash; financing NOT made with the agency; financing at another bank without FGTS | nothing more |
| financing with the agency at Caixa | + income tax and its receipt, work card, 3 last payslips (CLT only), proof of residence of 12 months ago |
| financing with the agency using FGTS (any bank) | the Caixa list + FGTS statement |

The seller owes the basic papers (`em_negociacao`) and the certidões (`contrato`). A swap: the buyer owes the certidões too (`<certidão>_comprador`), the property
given in exchange its own `matricula_permuta`, `iptu_permuta`, `cnd_iptu_permuta`, `cnd_condominio_permuta`, and there are two ITBI (`guia_itbi_permuta`, `comprovante_itbi_permuta`).
Until an answer is known, the row that hangs on it comes with `opcional: true`. New keys: `imposto_renda_comprador`, `carteira_trabalho_comprador`, `holerites_comprador`,
`extrato_bancario_comprador` (always optional), `comprovante_endereco_12m_comprador`. The retired `comprovante_renda_comprador` stays valid and answers the payslips.
**Where each file goes** (`fontes.TIPO_DO_CHECKLIST`): the new buyer papers go to the person's box (`holerites`/`extrato_bancario` as `comprovante_renda`,
`imposto_renda_com_recibo`, `carteira_trabalho`, `comprovante_residencia_1ano`), and so do the buyer's swap certidões. The rows of the property given in exchange are
`parte: "venda"` and stay on the sale: that property is not the advertised one, so the imóvel box (and its matrícula) must never answer them.
A married person's `certidao_nascimento` answers nothing (`SO_DE_SOLTEIRO`); a single person's does.

**Composition**, all optional: `comprador_clt` (bool, financed only), `tem_permuta` (bool, "yes, value to be defined"), `permuta_centavos` (int, enters the sum check and
becomes a `permuta` installment of the contract). Who runs the financing is read from `origem_financiamento`, else `credito_aprovado_origem`.

**`escritura_assinada`** accepts `escritura_prazo_devolucao_dias` (1..365, optional, never defaulted): stored on the track and turned into its deadline (`proxima_acao_definida`,
signing day + days). **`POST /`** accepts `corretor_parceiro_nome` (<= 120; the event carries only the text id); the ficha returns `corretor_parceiro` (name or null).
**`imovel.titulo`** is `<reference> - <condomínio>` everywhere (sale, lead, board, search); without a condomínio, `<reference> - <ad title>`.

Metrics enabled: deals with a swap, FGTS and CLT share, what is missing per case, days the notary really takes against the typed term.
