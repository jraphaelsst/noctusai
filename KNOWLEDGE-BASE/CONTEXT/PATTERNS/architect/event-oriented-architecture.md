# Event-Oriented Architecture (EOA) — noc's official architecture

> **Declared 2026-11-08 by the owner:** "declare it as official noc's architecture, so seed and all products behave as" event-oriented. This renames the "event-sourcing program" (P0–P5, owner decisions 2026-11-05/07) to **Event-Oriented Architecture**. Owned by architect. The program's phase state lives in `project-history/roadmaps/event-oriented-architecture-2026-11.md`.

## 1. The rule

**Every state change a noc product makes is recorded as an immutable, intent-named event, in the same transaction as the change.**

- History, reports, reactions, integrations and agents read those events.
- They never diff rows, and they never rebuild the past from today's rows.
- The seed and every product follow this through the seed primitives, never by hand.

**Companion rule (2026-11-09): measurement by design.** EOA says how a change is recorded; `KB § PATTERNS/architect/measurement-by-design.md` says what every feature must record so it can be measured (entities as dated rows, outcome enums, one metric derivation) and gates it (`check_measurable_by_design`). Its interim `scaffold_migration with_eventos` table is the hand-written shape §5.1 forbids. The E1 primitive is on `dev`, but on 2026-12-05 the scaffold still emits the hand-written table (§7); until it switches, render E1 through `transition_log_migration`, not `with_eventos`.

## 2. Why "event-oriented" and not "event-driven" or "event sourcing"

"Event-oriented architecture" is **our name, not an industry standard term**. A search on 2026-11-08 found no reliable source defining it. That is why we chose it: the two standard names each say something we do not mean.

- **"Event-driven" means four different things** (Fowler, 2017):
  - event notification;
  - event-carried state transfer;
  - event sourcing;
  - CQRS.

  Saying "we are event-driven" does not say which one, and Fowler warns that confusing them makes it hard to tell which one caused a problem.
- **"Event sourcing" is one specific storage choice**: the event log, not the row, is the system of record. Specialists consistently warn against applying it to a whole system:
  - **Greg Young:** event-sourcing everything is the biggest mistake he saw in a decade; it produces an "event sourced monolith". CQRS and event sourcing "are not top-level architectures"; the system should be event-*driven*, event-*sourced* only in places.
  - **Oskar Dudycz:** event sourcing "is not a system-wide architecture concept", it is chosen per module, and a well-done CRUD beats a poorly done event-sourced one.
  - **Microsoft Azure Architecture Center:** for most systems and most parts of a system, traditional data management is sufficient. Apply event sourcing selectively, e.g. a payment ledger, not user profiles or configuration.
  - **Udi Dahan:** most teams that adopted CQRS/ES should not have; an audit log alone does not justify it.

**EOA states both halves as one rule:**
- Event-*first* everywhere: every product, every lifecycle, every change.
- Event-*sourced* only where it pays (§4).

This is how "all products behave as event-oriented" holds without building the system-wide event-sourced monolith that every source above warns against.

## 3. The building blocks (all seed-owned)

| Block | What it is | When | Seed mechanism |
|---|---|---|---|
| **E1 · Transition log** — the DEFAULT | The state row stays the truth; an immutable event is appended in the SAME locked transaction. | Every entity with a lifecycle or a history: funnel stage moves, statuses, assignments, opt-outs, sessions, approvals… | `transition_log_migration(TransitionLogConfig(...))` in `noctusai_lib.domain.transition_log` (on `dev`) → `KB § PATTERNS/backend/transition-log.md` |
| **E2 · Event-sourced** — chosen per module | The event stream IS the system of record; state is a projection of it. | Only where §4's test passes: money, subscriptions, ledgers, clinical records. | Postgres event store `es_streams` / `es_events` / `es_checkpoints`, expected-version concurrency, idempotent replay, upcasting; `noctusai_lib.domain.event_store` (on `dev`) → `KB § PATTERNS/backend/event-store.md` |
| **Projection** | A read model built from ordered events, rebuildable at any time. | Reports, dashboards, "what was true at time T", cross-module feeds. | Sync, in the writing transaction, or async with a checkpoint; drift caught by `noctus.dev.projection_reconcile` → `KB § PATTERNS/backend/projection-reconcile.md` |
| **Integration event** | A fact published to ANOTHER module or product, after commit, through an outbox. | Crossing a bounded context (agents → SW, ERP → CRM). | Outbox, delivered at least once; consumers are idempotent. The seed outbox organ `noctusai_lib.domain.outbox` (on `dev` since 2026-11-30) queues, retries, dead-letters and audits writes to systems we do not own, Vista first (`KB § INTEGRATIONS/vista.md`); a product-to-product integration event reuses its queue and its `DeliveryHandler` seam. |

**Internal vs integration events.** A domain event is internal to its module and may change with it. An integration event is a published contract: versioned, and only as rich as the consumer needs (Verraes, Microsoft). Never expose a module's internal event table to another product.

## 3a. The event specification (normative)

EOA writes its events to open standards. It does not invent an envelope of its own.

**Normative words.** MUST, SHOULD and MAY are used as in RFC 2119.

### Envelope: CloudEvents 1.0 (CNCF)

Every noc event, in E1, E2 or an integration event, carries the CloudEvents 1.0 context attributes. Inside the database they use our column names; on the wire they use the CloudEvents names.

| CloudEvents attribute | Rule (CloudEvents 1.0) | E2 `es_events` | E1 `<agg>_events` |
|---|---|---|---|
| `id` | REQUIRED. `source`+`id` is unique per distinct event; a redelivered duplicate keeps its id. | `event_id` (UNIQUE; the idempotency key) | `id` (client event id) |
| `source` | REQUIRED URI-reference: where it happened | `metadata.source` | product/schema of the table |
| `specversion` | REQUIRED, `1.0` | implicit | implicit |
| `type` | REQUIRED; SHOULD be reverse-DNS prefixed | `event_type`, snake_case past tense; on the wire `ai.noctus.<product>.<aggregate>.<event_type>` | `event_type` |
| `subject` | OPTIONAL: the entity within the source | `stream_type`/`stream_id` | the key column(s) |
| `time` | OPTIONAL, RFC 3339 | `occurred_at` (when it happened; `recorded_at` is when it was stored) | `occurred_at` |
| `dataschema` | OPTIONAL; an incompatible change uses a NEW URI | `schema_version` (≥ 1) | `data` shape per `event_type` |
| `datacontenttype` | OPTIONAL; JSON implied | `application/json` (`data` is a JSON object) | same |
| extensions (lowercase alphanumerics, ≤ 20 chars) | e.g. `correlationid`, `causationid`, `actorid`, `actorkind`, `orgid` | `metadata` (closed key set) plus `org_id` | `actor_id`, `actor_kind`, `correlation_id`, `org_id` |

Rules:
- Integration events leave a module as **CloudEvents 1.0 structured JSON** (`application/cloudevents+json`). That way any consumer, including n8n, WAHA hooks or a future broker, reads them without a noc-specific adapter.
- `orgid` travels on every integration event. Tenancy is never inferred.
- Payloads reference people by id; see §5.6 for personal data.

### Contracts: AsyncAPI 3.0 for integration events

- An integration event is a public API. It is declared once in an **AsyncAPI 3.0** document: channel, message, and an operation `send` or `receive`. The document lives beside the producing organ.
- That is the same role OpenAPI plays for our HTTP routes, so the contract-first rule (`noc-contract-first`) applies to events too.
- Internal E1/E2 events need no AsyncAPI document. Their contract is the organ's `event_type` and `schema_version`.

### Delivery: transactional outbox plus idempotent consumer

- **Producer.** The integration event is written to an outbox table **in the same transaction** as the state change and its E1/E2 event. A relay (polling publisher, or log tailing) publishes it after commit. Never dual-write the row and the message (Richardson).
- **Consumer.** At-least-once delivery means duplicates WILL arrive. The consumer records the processed `(subscriber, source, id)` **in the same transaction as its own changes**. A duplicate hits the unique key and is a no-op (Richardson, *Idempotent Consumer*). E2's `es_append` already returns `replayed` for a repeated `event_id`.
- **Ordering.** Ordering is guaranteed per stream or aggregate only. The global feed pages by `(tx_id, global_position)`, so a late-committing transaction is never skipped.

### Versioning

Versioning follows the strategies in Microsoft's Event Sourcing pattern, in this order of preference:
1. **Tolerant reader:** ignore unknown fields and default the missing ones. Use this for additive changes.
2. **Version field:** `schema_version`, or a new `dataschema` URI for a breaking change.
3. **Upcasting on read:** `Upcasters().register(event_type, from_version, fn)`, chained v1→v2→…
4. **In-place rewrite:** the last resort. It breaks immutability and the audit trail, and needs an owner decision.

## 4. When a module is event-SOURCED (E2) and not only logged (E1)

Choose E2 only when **at least one** of these holds:

1. The business needs to know **what was true at a past time T** and that cannot be derived from E1.
   - Example: MRR on a past date — core `/analytics/revenue` rewrote the past from current rows.
2. **Money or legal record**, where corrections must be compensating events, never edits.
   - Examples: ledger, subscription billing, clinical record.
3. **Concurrent writers contend** on one aggregate, and expected-version append is the simplest correct answer.
4. The **intent** of each change matters more than the resulting value.

Stay on E1 when the entity is:
- CRUD reference data, settings, catalogs or lookup tables;
- static data;
- short-lived, or a prototype.

These still log changes (E1) if they carry history. **No events at all** is allowed only for data with no lifecycle and no audit need (pure configuration). If such data later needs an audit trail, it gets E1.

Current E2 picks (owner decisions 2026-11-07):
- core `public.subscriptions`: one stream per subscription, direct cutover, an imported-state event at cutover;
- the finance ledger: stays SQL-summed until a stored projection is MEASURED slow.

## 5. Event rules (every block)

1. **No new hand-written history, movement or `*_eventos` tables.** Use the primitive. Keeper `check_transition_log_hand_written` ratchets the 15-table baseline down; it lands with E1.
2. **Name events by business intent, in the past tense**, e.g. `etapa_alterada`, `opt_out_registrado`, `sessao_realizada`. Never `row_updated`. "Two seats were reserved" beats "seats changed to 42" (Microsoft).
3. **Events are immutable.**
   - A wrong event is corrected by a compensating event.
   - A schema change is handled by a version field plus upcasting on read, never an in-place rewrite.
4. **Legacy rows enter with one `imported_initial_state` event.** History is exact from cutover only, and the docs say so.
5. **Consumers are idempotent** (at-least-once delivery). Projections are rebuildable. A projection that drifts from its events is a bug, which `projection_reconcile` reports.
6. **Personal data (LGPD).**
   - Keep personal data out of event payloads where possible: reference the subject by id.
   - Erasure uses the ONE gated delete-by-subject path (GUC carve-out, owner decision 2026-11-07).
   - Crypto-shredding is not our mechanism. Its legal standing is contested (e.g. treated as insufficient in Germany), and ANPD has not ruled. Anything new here goes to `legal-advisor`.
7. **Events are not async by default.** EOA requires neither a broker nor eventual consistency (Fowler). The default is the same Postgres transaction. Kafka or another stream is never an event store (Dudycz, Microsoft).
8. **Per market, per org.** Events key on canonical roles and slugs (e.g. stage `papel`), never on a market's labels. A role an org's funnel lacks is a declared no-op (`KB § PATTERNS/architect/vertical-seed.md`).

9. **Projections and caches: decisions read the source of truth.** A projection, a cache entry
   or a lock is an optimisation. Any decision that must be right (money, permission, "is this
   slot taken", "may this transition happen") reads the authoritative rows, not the read model.
   Losing a cache key, a stale projection or an expired lock may cost latency or a repeated
   screen; it must never cost correctness. If a design only works when the cache is fresh, the
   cache has become the source of truth and needs the §4 treatment instead.
10. **Names model the trigger, not the producer.** An event is named for what happened in the
    business (`visita_agendada`), not for the component that emitted it (`julia_enviou`) or the
    column that changed. The producer can change (a bot, a form, an import) while the fact stays
    the same; consumers subscribe to the fact. Extends rule 2.

## 5a. Event tables as a change feed

An append-only event table is already an ordered log of every change. A client that must catch
up (an offline-tolerant screen, an agent resuming a conversation, a projection in another
product) reads that log; it never diffs rows or re-downloads a table.

- **The server owns the cursor.** `GET /changes?after=<cursor>&limit=N` returns events after the
  cursor and the next cursor. The client stores it and sends it back; it never computes one.
  E2 already pages by `(tx_id, global_position)` (§3a Ordering). An E1 table keyed by an
  identity column is NOT commit-ordered: a transaction that started earlier can commit a lower
  id after a reader has passed it. Read E1 only up to the oldest open transaction
  (`pg_snapshot_xmin(pg_current_snapshot())`, PostgreSQL docs, *System information functions*)
  or feed it through the outbox, which is ordered at enqueue.
- **Deletions are events (tombstones).** A removal appends `<entidade>_removida` with the id; a
  hard delete the feed cannot see leaves every replica holding a ghost. LGPD erasure still runs
  through the one gated delete-by-subject path (§5.6); the tombstone carries the id only.
- **Org scope on the feed.** The endpoint filters by the caller's org like any read (RLS or
  `current_org_id_for`); the cursor is not a capability.
- **Too far behind ⇒ resnapshot.** If the cursor is older than the retention of the table, the
  server answers "resync" and the client reloads the current state plus a fresh cursor.

## 5b. Flows across modules: choreography or a process manager

A business flow that spans modules (agents → social-wiring, ERP → CRM) runs one of two ways.

| | Choreography | Process manager (orchestration) |
|---|---|---|
| Shape | each module reacts to the facts it subscribes to; nobody owns the whole flow | one component holds the flow's state, sends commands, reacts to replies (Hohpe and Woolf, *Process Manager*; microservices.io, *Saga*) |
| Fits when | 2-3 steps, each reaction local, no flow-wide deadline, adding a consumer must not touch the producer | a deadline or timeout, a compensation, more than 3 participants, or a person must see "where is this flow now" |
| House build | integration events through the outbox + idempotent consumers (§3a) | a row whose status is a `state_machine` (`KB § PATTERNS/backend/state-machine.md`) with an E1 log, a correlation id, and timeouts as scheduled jobs that append events |

Rules:
- **Every choreographed flow ships a saga map beside its contract** (the AsyncAPI document, or the
  `noc-contract-first` contract): one table or diagram listing each event, its emitter, its
  consumers, and the compensation for each step. Choreography hides the flow in the code; the
  map is how a reviewer sees it. Step classification and ordering are in
  `KB § PATTERNS/backend/backend-craft-canon.md` §6.6.
- A choreographed flow that grows a deadline, a compensation or a fourth participant moves to a
  process manager. That move is a T2 decision (`KB § PATTERNS/architect/architecture-craft-canon.md` §2).
- The order of facts encodes business rules: a consumer reacts to the fact that makes its action
  legal (a dispatch reacts to "invoice issued", not to "order created"). Event Storming the flow
  before writing consumers is how those rules are found.

## 5c. Agents as event policies

An LLM agent (Julia and every agent after her) is, in EOA terms, a **policy**: "when this event
happens, maybe issue that command". It is a non-deterministic policy, so it gets less trust than
code, never more.

1. **Agent output is a command, never a write.** The agent proposes `agendar_visita(...)`; the
   owning module's service validates it against the aggregate (state machine edge, permission,
   invariants, org) and then appends the event or records the refusal as an event. An agent never
   writes tables directly and never holds a service-role client for domain writes. OWASP's LLM
   Top 10 names unchecked model output and excessive agency as top risks; the aggregate is the check.
2. **Side effects go through the outbox.** A WhatsApp send (WAHA), an email or a CRM write is
   enqueued in the same transaction as the decision event, with an idempotency key, and delivered
   by a handler. A retry or a crash never sends twice and never loses the send.
3. **Correlation and causation ids on every event.** `causationid` = the event that triggered the
   agent; `correlationid` = the conversation or flow; `actorkind` = `agent` (§3a extensions). With
   them, any reply can be traced to what caused it, and cost can be summed per flow.
4. **Hop limit.** Each agent-caused event carries the hop count of its causation chain. Past a
   fixed limit (start at 5) the policy stops and appends `limite_de_saltos_atingido` for a human.
   An agent never reacts to an event its own actor caused. This stops agent ↔ agent and
   agent ↔ webhook-echo loops.
5. **Per-org cost cap before the model call.** The policy checks the org's spend ceiling
   (`KB § PATTERNS/backend/llm-usage.md` §0.3) before it calls the model. Over the cap it appends
   `orcamento_esgotado` and routes the work to a human queue; it never fails silently and never
   lets one org's loop spend another org's budget.
6. **Human approval is an event.** A command above its risk class produces
   `aprovacao_solicitada`; the person's decision is `aprovacao_concedida` / `aprovacao_negada`
   (the seed `approvals` organ already records `submitted` / `approved` / `rejected` this way). The
   command runs only on the approval event; an expiry is an event too.
7. **Recorded events are the eval set.** The events an agent saw, the command it issued and the
   outcome are a replayable case. Replay them against a new prompt or model with Fake adapters and
   the outbox's Fake handler (nothing sent) and compare commands. A regression is a changed
   command on a case that had a good outcome. Personal data is referenced by id (§5.6), so the
   set carries no copies of it.

## 6. What this means for each layer

- **Seed:**
  - Every stateful organ ships its E1 log, or E2 stream, as part of the organ: Fake + Real + migration, never "history later".
  - New CRM, ERP and CMS vertical-seed organs are born event-oriented.
  - The seed FUNNEL organ's hand-written `pipeline_movimentos` is the first conversion. It is converted at seed level, never per product.
- **Products:** consume the organ's events. A product-local history table is a fork.
- **Agents (Julia and after):** read state changes as events, never by polling rows; act as policies that issue commands (§5c). The P5 agents → SW feed is the first integration event.
- **Reviews:**
  - `architect` asks "which block, and why?" for every new table with a status or lifecycle column.
  - `compliance-reviewer` checks §5.

## 7. Enforcement (the build triad)

State verified on `origin/dev` on 2026-12-05 (`seed/lib/backend/noctusai_lib/domain/`, the
keepers in `compliance.py`, the pre-commit hook). The earlier table said these were queued; they
have landed.

| Leg | Mechanism | State 2026-12-05 |
|---|---|---|
| Construction | E1 `noctusai_lib.domain.transition_log` | On `dev`. Used by social-wiring (WhatsApp chat, video upload, Meta Ads report runs, imobshotai, Julia videos) and the seed `activities` organ |
| Construction | E2 `noctusai_lib.domain.event_store` (streams, projections, upcasting) | On `dev`; registered in `noctusai_seed.organs`; `noctus.dev.projection_rebuild` reads it. No product stream yet: the core `subscriptions` cutover (P4) has not started |
| Construction | Outbox `noctusai_lib.domain.outbox` + Vista `DeliveryHandler` | On `dev` (2026-11-30); no product has rendered it; organ registration open as `NOC-REMEDIATE[outbox-organ-registration]` |
| Construction | `noctusai_lib.domain.state_machine` (edges named by past-tense event type, `assert_machine_exhaustive`) | On `dev` (2026-12-04); no organ adopted yet |
| Construction | `scaffold_migration with_eventos` | Still emits the hand-written `<table>_eventos`; switching it to `transition_log_migration` is open (EOA roadmap, Adoption row) |
| Backstop | `check_transition_log_hand_written` | On `dev`, WARN-first shadow in pre-commit; legacy baseline of 28 tables, ratchet never grows |
| Backstop | `verify_db_guards` transition-log probes | On `dev` (erasure probe per rendered E1 table) |
| Backstop | state-machine fitness keeper | Not built: `NOC-REMEDIATE[state-machine-hand-written-table]` |
| Telemetry | `noctus.dev.projection_reconcile`, `noctus.dev.projection_rebuild` | On `dev` |

The construction leg is complete for E1, E2, outbox and state machine; adoption is not. The
hand-written-table keeper still warns rather than blocks, so §5.1 is enforced by review until it
is promoted.

## 8. Sources (read 2026-11-08)

- Martin Fowler, *What do you mean by "Event-Driven"?* (2017): https://martinfowler.com/articles/201701-event-driven.html
- Microsoft Azure Architecture Center, *Event Sourcing pattern* (updated 2026): https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing
- Oskar Dudycz, *When not to use Event Sourcing?*: https://event-driven.io/en/when_not_to_use_event_sourcing/ · *Event Streaming is not Event Sourcing*: https://event-driven.io/en/event_streaming_is_not_event_sourcing/
- Greg Young, *A Decade of DDD, CQRS, Event Sourcing* (DDD Europe 2016), reported by InfoQ: https://www.infoq.com/news/2016/04/event-sourcing-anti-pattern
- Arkency, *Event-sourcing whole app — opinions* (Young, Dahan, Pacana): https://blog.arkency.com/event-sourcing-whole-app-opinions/
- Chris Richardson, *Transactional outbox*: https://microservices.io/patterns/data/transactional-outbox
- CNCF, *CloudEvents 1.0 specification*: https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md
- *AsyncAPI 3.0.0 specification*: https://www.asyncapi.com/docs/reference/specification/v3.0.0
- Chris Richardson, *Idempotent Consumer*: https://microservices.io/patterns/communication-style/idempotent-consumer.html
- RFC 2119 (normative keywords) and RFC 3339 (timestamps)
- Chris Richardson, *Saga* (choreography and orchestration): https://microservices.io/patterns/data/saga.html
- Gregor Hohpe and Bobby Woolf, *Enterprise Integration Patterns*, *Process Manager*: https://www.enterpriseintegrationpatterns.com/patterns/messaging/ProcessManager.html
- PostgreSQL docs, *System Information Functions* (`pg_current_snapshot`, `pg_snapshot_xmin`): https://www.postgresql.org/docs/current/functions-info.html
- OWASP, *Top 10 for LLM Applications* (improper output handling, excessive agency): https://genai.owasp.org/llm-top-10/
- Martin Kleppmann, *Designing Data-Intensive Applications* (O'Reilly, 2017), ch. 11: change data capture and log-based feeds
- Mathias Verraes, *Crypto-Shredding* and *Forgettable Payloads* (2019): https://verraes.net/2019/05/eventsourcing-patterns-throw-away-the-key/ · https://verraes.net/2019/05/eventsourcing-patterns-forgettable-payloads/
