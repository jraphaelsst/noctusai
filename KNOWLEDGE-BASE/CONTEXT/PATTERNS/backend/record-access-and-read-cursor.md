# Record access + read cursor: who may see ONE record, and what is new for ME

> Seed organs `noctusai_lib.domain.record_access` and `noctusai_lib.domain.read_cursor` (2026-12-05, wave 1a of the
> ONE "processos de venda" build). Self-contained. Both ride the schema's event store
> (`KB § PATTERNS/backend/event-store.md`); both are registered organs (`requires event_store`), rendered with
> `noctus.dev.render_organ_migration`.

## 1. Record access: participants of a stream, event-sourced

A record (a stream such as `processo_venda/<id>`) is visible only to its active participants.

- **Events** (in the record's own stream): `acesso_concedido{user_id, papel}`, `acesso_revogado{user_id}`; metadata
  `actor_id`/`actor_kind`. `papel` is a machine name (`^[a-z][a-z0-9_]{0,40}$`), never free text (events are immutable: LGPD).
- **Truth = the log.** `RecordAccess.participants()` folds the stream; the SYNC projection
  `record_access_participantes` (`es_register_projection ... 'sync'`) is written INSIDE `es_append`, so a revoke is effective
  in the same commit. Authorization never reads an async projection. A malformed grant makes the append refuse
  (`projection_failed`), never half-apply.
- **RLS helper:** `<schema>.has_record_access(stream_type, stream_id)`: SECURITY DEFINER, bound to `auth.uid()`
  (no user argument, so it cannot probe someone else). Policies: `USING (<schema>.has_record_access('processo_venda', processo_id))`.
  The projection table has RLS on and no `authenticated`/`anon` privilege (never PostgREST-exposed).
- **Idempotent commands:** re-granting the same papel appends nothing; `command_id` derives the event id, so a retried request answers
  `replayed`. Revoking a stranger is a no-op.
- **Wiring:** `record_access_migration(schema)` (organ) + `record_access_projection_sql(cfg)` (the product's migration binds
  its stream types) + `register_projection(store, cfg)` at startup (Fake: Python twin `apply_access_events`; Real: the SQL handler).
  A PGlite test applies the SAME events to the SQL handler and the twin and compares the rows.
- **N=2 with `agents.thread_participantes`:** that table holds an AGENT's state per thread (active/paused/...) with its own
  `_eventos` audit, written by the agents product's RPCs. Different noun, same shape (per-stream participants + audit);
  converging it onto this organ is not in scope: the agents' state machine is not a grant.

## 2. Read cursor: "what is new for me"

- `read_cursors(user_id, stream_type, stream_id) -> ultima_versao_vista`, mutable on purpose: it is NOT a domain event
  (an open-the-record click must not compete for the stream's `expected_version`).
- `read_cursor_avancos`: append-only, one row per ADVANCE (`de_versao -> para_versao`, when): "time until seen" is
  measurable. UPDATE/DELETE/TRUNCATE refused (guard probes registered on the organ).
- **Rules (Fake == SQL, one conformance suite):** advance is monotonic and clamped to the stream's current version; an
  unknown stream (or another org's) is refused; unread = events with `version > cursor`, written by someone other than
  the user, and, when the caller passes `event_types`, of a type the user's AUDIENCE can see (the role -> types mapping is pack data).
- `read_cursor_unread_counts` is the bulk call for a list page (bounded: 200 streams).
- The RPCs are service-role only and trust their caller: ask `RecordAccess.can_access` first.
- **Second consumer:** the WhatsApp inbox keeps a TIMESTAMP cursor (`last_read_at`). Convergence needs a migration
  (`whatsapp_chats` -> this organ); it is the named marker `NOC-REMEDIATE[inbox-read-cursor-convergence]` in `integrations/whatsapp/inbox/store.py`.

## 3. The `processo_venda` pack (`domain/real_estate/processo_venda.py`)

The proposal phase + five parallel tracks (documents, contract, down payment, financing OR deed, closing) declared once as
state-machine DATA: one process machine + one machine per track, edges named by event (the creation edges use the new
named-creation support: `proposta_registrada`, `imported_initial_state`). Cross-track dependencies are named guards (`facts=`),
roles are grants (`minuta.aprovar`). Derived/permissive rules live as pure functions (`etapa_principal`, `correcao_valida`,
`estado_importado_valido`) because a machine edge is `(source, event) -> one target`. Fields are typed and have NO free-text type: money is integer cents, dates ISO (`validar_campo`).
Proposal phase = repeatable negotiation ROUNDS (`contraproposta_do_vendedor_registrada` / `..._do_comprador_...`, any count), `proposta_expirada` -> `proposta_renovada`, and competing proposals on one imovel as separate processes (`concorrentes_a_preterir` -> `proposta_preterida`). ITBI is a sub-stage of T4 (financing and deed share its events; the registry's `registro_protocolado` is guarded by `itbi_pago`), its legal term is per-municipality pack data (`REGRAS_ITBI`, empty by default). Track order (D31): sinal, documentos, contrato, financiamento|escritura, registro (own track, with `data_entrada_cartorio`), encerramento (seller payment, keys, invoice). The sinal carries a `vencimento` kind; installments (`entradas`) are checked by `validar_entradas` (a marco each, none after the financing signing, sum == proposed value in cents); contract versions carry number + `instante` (date and hour). Adjusting the process = editing this data, not code.

## 4. Keepers (fitness functions)

Declared on the organs, not hand-written per product: `check_migration_guard_has_probe` + `verify_db_guards` derive the
append-only probes of `read_cursor`; the secdef keeper accepts the helper only because a policy in the same render references
it; the pack's tests pin: every machine exhaustive and reachable, every event name valid for the store and unique across
tracks, no free-text field type, the whole SPEC §7 vocabulary present.
NOC-REMEDIATE[pack-events-keeper]: a repo-wide keeper that fails any event type a product appends but its pack does not declare (and any `jsonb` list standing in for a participants table) is deferred to wave 1b, when the SW aggregate exists to be checked — 2026-12-05
