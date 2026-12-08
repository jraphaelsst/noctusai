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

Owner decisions 2026-12-08: personal data is erased only when the person asks (the organ has NO time-based deletion or retention job, and none may be added); a switch-off does not pause the 24 h event age clock (a test pins it).

`svc.erase_subject(org, subject_key, actor=, request_ref=, reason=None) -> ErasureReport`: one transaction over `ain_erase_subject`, across every agent of the org. What it guarantees, and only that:

- `actor`, `request_ref` and `reason` are CODES (a short token; never a name, address, phone number in any format, or the subject). Checked in the service AND in the SQL function (digits-only comparison, so formatting cannot hide a phone number).
- Emptied: event payloads, source ids, correlation ids, run drafts and free-text reasons, approval summaries/drafts/decision text, timer labels and payloads, log subjects, free-text log reasons and `detail.label`. Kept: dates, outcomes, counts, actors, system reasons (`lease_expired`, `send_too_old`, `handler_error:<Type>`...). A `dead` event stays `dead` (the period report keeps counting it), content scrubbed, never requeueable.
- The inbox stays under a random per-inbox stand-in key; a new message from the same person is a new inbox. A hash of each erased source id is kept in `ain_tombstones` (no inbox, no subject) so a redelivery is not acted on again. The hash is guessable by anyone who already knows org, agent, source and id: it hides nothing from them.
- Stops everything: pending/claimed events become `erased`, a running run is fenced (a late finish or heartbeat is `LeaseLost`), timers and open approvals are closed, unsent sends are expired.
- The outbox holds a REFERENCE only (run id, agent, hop). The delivery handler asks `svc.resolve_send(org, run_id)` at the last moment; it returns None for an erased, expired or no-longer-released run, and each release writes a durable `send_resolved` event. The approvals-organ mirror carries codes and ids only. So there is nothing of the person's for the host to purge from either; the old "host purge duty" no longer exists.
- Free text after erasure: feedback and a late decision on an erased inbox store no reason.
- The log is append-only for everyone (UPDATE/DELETE/TRUNCATE revoked from service_role too); only this function sets a transaction-local flag, and a trigger limits what may change to the subject, free-text reason and label.
- `found=False` when nothing matched: nothing is written. A repeat erases whatever arrived since. One `subject_erased` event holds the reference and counts (also per agent): no row id.
- Lock order everywhere: inbox, events, approvals, timers, runs (each by id).

NOT guaranteed: the instant between `resolve_send` and the provider accepting the message (the `send_resolved` event marks it); a handler already running keeps its batch in memory until it ends; copies the host made elsewhere; another subject's payload that mentions this person; per-agent counts can identify a one-person agent.

