# Agent inbox organ (`noctusai_lib.domain.agent_inbox`)

> The seed organ for always-on agents: a durable inbox per (org, agent, subject), batched claims under a fencing lease, one recorded outcome per run, one-shot timers, approvals that return as events, a master switch with a send mode, an append-only lifecycle log, and a personal-data erasure path (used only when a person asks). Decision record: `project-history/decisions/2026-12/always-on-agents-adr.md`. Public source of the idea: https://claude.com/resources/articles/building-always-on-agents

## Use

```python
store = build_agent_inbox_store(AgentInboxConfig(schema="my_product"))
svc = AgentInboxService(store, cfg, approvals=approvals, decider=decider, sink=sink)
svc.set_switch(org, agent, True, actor=user, reason="go live", send_mode="approval")   # default OFF, default mode quiet
svc.receive(org, agent, subject, kind="alert", source="platform", source_id="evt-1", payload={...})
svc.tick(handler, "worker-1")   # dispatcher pass: timers, sweep, send retry, runs
```

Host duties: schedule `tick`; give the sink (outbox) and decider; call `decide_approval(org, approval_id, approve=..., actor_id=...)` from the human's action (the only door; the approvals organ is a mirror).

## Rules

- Outcomes: `send | quiet | needs_approval | failed`, each with a reason. Quiet is normal. The switch and mode are enforced at finish.
- Limits are `AgentInboxConfig` fields with conservative defaults: `max_batch_events` 10, `max_batch_bytes` 262144, `max_payload_bytes` 65536, `max_event_age_s` 24 h, `send_max_age_s` 24 h, `daily_run_cap` 20 per inbox, `agent_daily_run_cap` 200 per org+agent, 6 attempts, retry backoff 60 s x2 capped 3600 s with jitter, `read_limit` 200 / `max_read_limit` 1000, `mirror_batch` 100. The retry defaults cover 31 minutes at most, about 15 typically (`max_retry_window_s`).
- `max_payload_bytes` is baked into the table CHECKs: raising it needs a new migration. The claim only TRIES the per-agent lock (an agent another dispatcher is counting is skipped for that call, never waited on); a host must never run `claim` inside a longer transaction. Timer labels are unique per run (`lembrete_repetido`, raised by the run context on every attempt); the ledger keys a timer on every event of its batch and the label. One retry delay is drawn per run. Handlers use `ctx.set_timer` / `ctx.cancel_timer` (the context frees a label on cancel and holds none the ledger refused), never `service.set_timer(from_run=...)`; a timer older than an event's requeue never matches that event, and a reused (active) timer gains the retry's events; a timer whose fire event is in the batch, or that this run cancelled or found fired, is never matched. The match is per batch: a batch mixing requeued and non-requeued events under one label may duplicate or drop that reminder, and a fresh event that joins a retry whose timer already fired and was handled gets that fired timer back (its own reminder is dropped): key the label on the event. `events_at_risk` / `aged_out_events` show what the age limit will kill / killed.
- Leases and approval expiry use the database clock (`lease_clock="db"`); tests use `host`.
- Refusals are `AppException`s (`LeaseLost`, `SendNotAllowed`, `SwitchOff`, `PayloadTooLarge`, ...).
- A migration is rendered with `agent_inbox_migration(cfg)`; 20 SECURITY DEFINER RPCs, service role only.

## Erasing a person's data (only when they ask)

Owner decisions 2026-12-08: personal data is erased only when the person asks (the organ has NO time-based deletion or retention job, and none may be added); a switch-off does NOT pause the 24 h event age clock (a test pins it). The `source` of an event is a channel name, never a person's identifier.

`svc.erase_subject(org, subject_key, actor=..., request_ref=..., reason=None) -> ErasureReport`, one transaction over `ain_erase_subject`, across every agent of the org:

- Needs an actor and a `request_ref`, both CODES (short token, never a name, address or phone number, never the subject; `reason` defaults to `data_subject_request`). A refusal erases nothing.
- Removes: payloads, source ids, correlation ids, retry state, drafts, summaries, decision text, run reasons, timer labels and payloads, the subject key, and in the lifecycle log the subject, the free-text reason (system reasons stay) and the timer label. Keeps: dates, outcomes, counts, attempts, kinds, team actor ids, ratings.
- The inbox stays as a shell under a random stand-in `erased:<uuid>` key (not derived from the subject). A new event from the same person is a NEW inbox. The prefix `erased:` cannot be used by callers.
- Stops everything: pending/claimed/dead events become `erased`; a running run is failed and fenced (a late finish is `LeaseLost`, writes nothing, sends nothing); active timers cancelled; open approvals expire; unsent sends expire and are never handed over.
- The log is append-only for everyone else: the erase function alone sets a transaction-local flag (a second trigger freezes all but subject/reason/detail while it is on); DELETE is never allowed.
- Idempotent: a repeat finds nothing under the subject and erases whatever arrived since. Every call writes one `subject_erased` event (actor, reference, counts, ids), with no personal data.
- Serialisation: per-subject advisory lock (receive and timer set take it shared, so they never wait for a claim), then inbox rows, then approvals and timers; proven on a real Postgres against claim, finish, timer fire and receive, both orders.

HOST DUTIES after the call (the report returns the ids; they are also on the `subject_erased` event, `svc.erasure_receipts(org, request_ref)`): erase the approvals-organ mirror rows for `approval_ids` (subject kind `agent_inbox`), purge the outbox rows for `idem_keys` (`ain:<run_id>`; quiesce the outbox worker first, a send handed over at the same instant cannot be fenced here, and the organ logs `send_after_erasure` when it sees one), and erase anything else the host copied. Payloads of ANOTHER subject that mention this person are not reachable; a source that redelivers an already-erased event id creates it again.
