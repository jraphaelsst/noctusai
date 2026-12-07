# ADR: always-on agents run on an inbox organ with its own lease tables

Date: 2026-12-07 · Status: accepted (organ only; no product wiring yet)

## Context

We want agents that sleep until something happens: a message, an alert, a timer, an approval decision. An event wakes ONE run, and the run may end by sending nothing. The approach follows the public guidance on always-on agents (https://claude.com/resources/articles/building-always-on-agents): a durable inbox per agent and subject, a single live run at a time, explicit wake-ups, and a cost cap. Three pilots will consume it (a platform watch, agent-set reminders, draft nudges for stalled sale processes). This decision covers only the shared seed organ `noctusai_lib.domain.agent_inbox`.

## Decision

- One organ, seven `ain_*` tables (inboxes, inbox events, runs, approvals, timers, switches, an append-only lifecycle log), all `tier:org`, service-only. All state changes go through fifteen SECURITY DEFINER RPCs, each writing the state and its lifecycle event in one transaction.
- An inbox is `(org, agent, subject)`. `claim` takes all pending events of the inbox in one batch (an approval's decision event is the exception: it is claimed alone) and increments a fencing generation; a partial unique index allows one `running` run per inbox. Finish, fail and heartbeat name the generation and are refused when stale.
- Events are idempotent on `(org, agent, source, source_id)`. Timers fire as events keyed `timer_id@due_time`, so any number of dispatchers produce one event. A decision that arrives after its approval expired creates no event, so it can never lead to a send.
- An approval is what was asked for: `needs_approval` requires a draft, and a send released by an approval carries only that stored draft (never the decider's). The approval's decision event is claimed as its own batch, so what the owner approved is never folded in with other work. In approval mode a held send is handed over only while its approval is still in time; held sends stay listed (`held_sends`). A decider that chooses a send the mode, switch or approval does not allow ends the run quiet with reason `send_not_allowed`.
- Every run ends with one outcome (send, quiet, needs_approval, failed) and a required reason. `quiet` is a normal success. The decision to send is an injected `SendDecider`, separate from the agent handler; the default stays quiet.
- The owner switching the agent off mid-run never loses the batch: the refused send raises its own error (`ain_switch_off`), the run is recorded as failed with reason `switch_off`, and its events (an approved send's decision event included) go back to pending with the attempt given back. No error at finish or at the sink escapes the dispatcher's tick: a finish error becomes a failed run, a sink error leaves the send recorded and pending for `retry_sends`; a decision without a draft cannot be built and so takes the failed-run path. In approval mode a `send` for something unapproved becomes a request for approval with that draft.
- Master switch per org and agent, default OFF, plus a send mode per org and agent (quiet, approval, auto; default quiet) that is enforced when a run finishes, with the switch read under a share lock at that moment; `receive` refuses the internal kinds and sources (timer, approval) from any caller; a daily cap on runs per inbox; a hop limit that bounds event and timer chains.
- Reuse, no reimplementation: recurring schedules stay in `routines`, delivery goes through the `outbox` (idempotency key `ain:<run_id>`), approval decisions are mirrored in `approvals`.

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
