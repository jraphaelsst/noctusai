# Agent inbox organ (`noctusai_lib.domain.agent_inbox`)

> The seed organ for always-on agents: a durable inbox per (org, agent, subject), batched claims under a fencing lease, one recorded outcome per run, one-shot timers, approvals that return as events, a master switch with a send mode, and an append-only lifecycle log. Decision record: `project-history/decisions/2026-12/always-on-agents-adr.md`. Public source of the idea: https://claude.com/resources/articles/building-always-on-agents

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
- A migration is rendered with `agent_inbox_migration(cfg)`; 19 SECURITY DEFINER RPCs, service role only.
