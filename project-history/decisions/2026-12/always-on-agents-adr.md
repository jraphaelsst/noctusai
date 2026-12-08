# ADR: always-on agents run on an inbox organ with its own lease tables

Date: 2026-12-07 · Status: accepted (organ only; no product wiring yet)

## Context

We want agents that sleep until something happens: a message, an alert, a timer, an approval decision. An event wakes ONE run, and the run may end by sending nothing. The approach follows the public guidance on always-on agents (https://claude.com/resources/articles/building-always-on-agents): a durable inbox per agent and subject, a single live run at a time, explicit wake-ups, and a cost cap. Three pilots will consume it (a platform watch, agent-set reminders, draft nudges for stalled sale processes). This decision covers only the shared seed organ `noctusai_lib.domain.agent_inbox`.

## Decision

- One organ, seven `ain_*` tables (inboxes, inbox events, runs, approvals, timers, switches, an append-only lifecycle log), all `tier:org`, service-only. All state changes go through twenty SECURITY DEFINER RPCs, each writing the state and its lifecycle event in one transaction.
- An inbox is `(org, agent, subject)`. `claim` takes the next batch of the inbox's due pending events, oldest first (at most 10 events and about 256 KiB of payload; the rest wait for the next run; an approval's decision event is the exception: it is claimed alone; an event on its last attempt runs alone, after at most one fresh batch has passed it over) and increments a fencing generation; a partial unique index allows one `running` run per inbox. Finish, fail and heartbeat name the generation and are refused when stale.
- Events are idempotent on `(org, agent, source, source_id)`. Timers fire as events keyed `timer_id@due_time`, so any number of dispatchers produce one event. A decision that arrives after its approval expired creates no event, so it can never lead to a send.
- An approval is what was asked for: `needs_approval` requires a draft, and a send released by an approval carries only that stored draft (never the decider's). The approval's decision event is claimed as its own batch, so what the owner approved is never folded in with other work. In approval mode a held send is handed over only while its approval is still in time; held sends stay listed (`held_sends`). A decider that chooses a send the mode, switch or approval does not allow ends the run quiet with reason `send_not_allowed`.
- Every run ends with one outcome (send, quiet, needs_approval, failed) and a required reason. `quiet` is a normal success. The decision to send is an injected `SendDecider`, separate from the agent handler; the default stays quiet.
- The owner switching the agent off mid-run never loses the batch: the refused send raises its own error (`ain_switch_off`), the run is recorded as failed with reason `switch_off`, and its events (an approved send's decision event included) go back to pending with the attempt given back. No error at finish or at the sink escapes the dispatcher's tick: a finish error becomes a failed run, a sink error leaves the send recorded and pending for `retry_sends`; a decision without a draft cannot be built and so takes the failed-run path. In approval mode a `send` for something unapproved becomes a request for approval with that draft.
- Master switch per org and agent, default OFF, plus a send mode per org and agent (quiet, approval, auto; default quiet) that is enforced when a run finishes, with the switch read under a share lock at that moment; `receive` refuses the internal kinds and sources (timer, approval) from any caller; a daily cap on runs per inbox; a hop limit that bounds event and timer chains.
- Reuse, no reimplementation: recurring schedules stay in `routines`, delivery goes through the `outbox` (idempotency key `ain:<run_id>`), approval decisions are mirrored in `approvals`.

## Timers, hops and sources (stage 2)

- A timer set at the hop limit is refused when set (`ain_hop_limit`), so a reminder is never silently lost as a refused event later. A timer set from inside a run is fenced by the run and its generation and is scoped to that run's own inbox; the same (inbox, label, due time) while active is one timer.
- A source reusing an id for another subject is a conflict (`ain_source_conflict`), not a silent repeat.
- A batch holding a human message (hop 0) starts a new chain: the run's hop is 0; otherwise the deepest hop counts. Hop and correlation id travel from the events through the run, timers, approval events and the outbox payload.

## Limits and retries (stage 2)

Every number below is an `AgentInboxConfig` parameter with a conservative default.

- Retry: a released event waits an exponential, capped, full-jitter backoff (same shape as the jobs organ's `RetryPolicy`; the SQL cannot call Python, so the formula is mirrored) before it is claimable again (6 attempts, 60 s base, x2, 3600 s cap: five retries waiting at most 60 + 120 + 240 + 480 + 960 s = 31 minutes in all (about 15 minutes typically, since the wait is full-jitter), so an outage of about a quarter of an hour is survived on average, up to half an hour at best and less with bad luck; a longer one needs more attempts or a longer base, both parameters). An event on its last attempt is claimed alone, so a poison event cannot take a healthy batch down, and it is never starved: after at most one fresh batch it runs next. The report counts dead events.
- Batch: at most 10 events and 256 KiB per run (the first event is always taken; after it, an event is added only while the batch stays within the byte budget); payload at most 64 KiB (checked by the RPC and backed by a table CHECK); a draft is bounded to half and a summary to a quarter of it at finish, only on what is actually stored and after the switch is checked (a draft a send ignores is never size-checked; an oversized decision is retried like any failure and isolated on the last attempt, so with `max_attempts` >= 2 it cannot kill a batch), so the approval's decision event can never fail on size; a pending event older than 24 h goes dead with reason `event_too_old`, visible and requeueable (a requeue restarts its age). `max_payload_bytes` is baked into the table CHECK constraints when the migration is rendered: raising it later needs a new migration. Events the age limit will kill, or has killed, are readable (`events_at_risk`, `aged_out_events`) so the host can tell the owner before turning an agent back on; a switch-off does NOT pause the age clock (owner decision 2026-12-08, current behaviour, pinned by a test): a pending event keeps ageing while the agent is off and goes dead at 24 h.
- Sends: `retry_sends` works row by row across all orgs from the dispatcher (`tick`); a send unsent after 24 h is expired (`send_expired`), never sent stale.
- Daily cap: per org and agent across all its inboxes (200 by default, overridable on the switch), in addition to the per-inbox cap; within `claim_cap_margin` (20) runs of the cap a claim tries a per-agent lock and counts again, so two claimers cannot both slip under the last slots; far from the cap claims stay concurrent (exact while fewer than 20 claims of one agent are open at once). The lock is only TRIED: if another dispatcher holds it the claim leaves that agent to the holder for this call (the next tick offers it again), so two dispatchers walking two agents in different orders cannot deadlock. A host must never run `claim` inside a longer transaction: the lock and the inbox row locks live until it ends.
- One backoff is drawn per run and shared by its events, so a failed batch comes back as the same batch. Timers set from a run are keyed on their cause (every event of the batch) and label, so a retried run, or a batch later run in pieces, adds no second timer, while an unrelated later run is a new timer, and so is the run of an event the owner requeued after its timer was set (a timer older than the requeue is never matched). A reused timer gains the events of the retry that found it, if it is still active; a timer whose own fire event is in the batch is never matched (it has fired into this retry, so the next reminder is a new one), and neither is a timer the run itself cancelled or found already fired. The match is per batch: a batch that mixes requeued and non-requeued events under one label may duplicate or drop that label's reminder, and a fresh event that joins a retry whose timer already fired and was handled gets that fired timer back (its own reminder is dropped), so a handler that needs exactly one should key its label on the event. A cancelled timer is never matched, and the run context frees a label when its timer is cancelled and does not hold one the ledger refused, so a reminder can be rescheduled inside one run (set, cancel, set again). Handlers set timers through the run context (`ctx.set_timer` / `ctx.cancel_timer`), never `service.set_timer(from_run=...)`: the context is what refuses a second reminder under one label. Labels are unique per run: the run context refuses the same label with another due time in the same run (`lembrete_repetido`) on every attempt, never folding it into the first reminder; the same label and due time again is the same timer. A fair `sends_pending` takes the oldest send of each org and agent first and says which rows are too old on the database clock.
- Approvals: `decide_approval` is the one entry point and requires an actor; the sweep closes the approvals-organ mirror of an expired approval, and one whose close failed is offered again by the next sweep (never breaking a tick); each sweep offers the mirrors offered longest ago first, so a stuck one cannot hold back the rest.
- Leases and approval expiry are judged on the database clock by default (`lease_clock="db"`), so a skewed host cannot extend a lease. Ledger refusals are `AppException`s; reads are bounded (default 200, ceiling 1000).

## Claim and lease: own tables, not the jobs organ

The jobs organ leases one row per job and completes it alone. Here the unit of work is an inbox with a variable batch of events, the fence must also guard sends and approvals, "one live run per subject" must be structural, and events that arrive during a run must stay pending for the next one. Modelling that on jobs would mean one job per inbox with side tables holding the real state, and a lease check split across two organs. A dedicated lease on the inbox row keeps the invariant and its proof in one place.

## Alternatives rejected

- Jobs organ with one job per event: no batching, no per-subject exclusivity, retries would run events separately.
- A queue plus an in-memory lock: loses the guarantee on restart and across workers.
- Letting the agent decide to send inside its handler: mixes judgement with the safety rule; the injected decider keeps "quiet by default" testable.
- Approval decisions as direct sends: a late click would send a stale draft.

## Consequences

- Hosts must schedule a dispatcher that calls `fire_due_timers`, `sweep`, `run_next` and `retry_sends`; the organ ships no scheduler.
- A crash between a `send` finish and the outbox enqueue is recoverable (`pending_sends` / `retry_sends`), and the outbox key makes the retry safe.
- The PGlite replay is single-connection and cannot show a race; races are shown on a real Postgres with two sessions (finish vs sweep, two claimers, decide vs expire, switch-off vs send, timer cancel vs fire, claims across inboxes), observed through `pg_stat_activity` rather than sleeps, and the ledger contract also runs over the real SQL.
- The lifecycle log `ain_events` is its own append-only table and not a `transition_log` instance: its rows are not state transitions of one entity but a mixed audit of events, runs, approvals, timers and switch changes, with a closed vocabulary and a feedback rating.
- New tables and RPCs carry the usual migration cost per consuming product schema.

## Personal data: erased only when the person asks (owner decisions 2026-12-08)

1. Personal data is erased ONLY when the person asks. The organ has no time-based deletion, no retention job and no scheduled purge, and none may be added.
2. A switch-off does not pause the 24 h event age clock (a test pins it).

Path: `AgentInboxService.erase_subject(org, subject, actor=, request_ref=, reason=)` over one SECURITY DEFINER RPC. Exact guarantees and limits are in `KNOWLEDGE-BASE/CONTEXT/PATTERNS/backend/agent-inbox-organ.md` (section "Erasing a person's data"). Decisions in short:

- Reference-only outbox, content resolved at delivery by the seed handler `AgentSendDelivery` (codes only back to the outbox; refusals carry a reason, permanent or transient; stale sends refused in every mode); the approvals mirror holds codes only. This replaced an earlier "host purge" duty that the append-only approvals log made impossible.
- Stand-in keys random per inbox; a keyed (host secret, length-prefixed) hash tombstone of erased source ids stops redelivery, and drops are counted; no kept row carries the erasure instant (flag, not time) and the one `subject_erased` event holds no reference, no counts and only the day (the caller gets them back; an erased approval's mirror closes only at its original expiry); `receive` without the secret is refused once tombstones exist; dead events stay dead for measurement.
- Actor, reference and reason are validated codes; the log is append-only for all roles, with one guarded carve-out.
- Stated limits: the instant after a delivery resolved the content, a handler's in-memory batch, host-side copies, other subjects' payloads; a database administrator can still correlate transaction ids (`xmin`) to see which stand-ins one erasure made, though not which request it was; a switch off longer than the outbox's retries kills the message (re-queue within 24 h).

Legal questions not settled by the owner; the protective choice was taken: a sent message's draft is erased here, our own team's actor ids stay in the log (they say who acted, not about whom).

