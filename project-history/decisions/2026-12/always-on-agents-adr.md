# ADR: always-on agents run on an inbox organ with its own lease tables

Date: 2026-12-07 · Status: accepted (organ only; no product wiring yet)

## Context

We want agents that sleep until something happens: a message, an alert, a timer, an approval decision. An event wakes ONE run, and the run may end by sending nothing. The approach follows the public guidance on always-on agents (https://claude.com/resources/articles/building-always-on-agents): a durable inbox per agent and subject, a single live run at a time, explicit wake-ups, and a cost cap. Three pilots will consume it (a platform watch, agent-set reminders, draft nudges for stalled sale processes). This decision covers only the shared seed organ `noctusai_lib.domain.agent_inbox`.

## Decision

- One organ, seven `ain_*` tables (inboxes, inbox events, runs, approvals, timers, switches, an append-only lifecycle log), all `tier:org`, service-only. All state changes go through twelve SECURITY DEFINER RPCs, each writing the state and its lifecycle event in one transaction.
- An inbox is `(org, agent, subject)`. `claim` takes ALL pending events in one batch and increments a fencing generation; a partial unique index allows one `running` run per inbox. Finish, fail and heartbeat name the generation and are refused when stale.
- Events are idempotent on `(org, agent, source, source_id)`. Timers fire as events keyed `timer_id@due_time`, so any number of dispatchers produce one event. A decision that arrives after its approval expired creates no event, so it can never lead to a send.
- Every run ends with one outcome (send, quiet, needs_approval, failed) and a required reason. `quiet` is a normal success. The decision to send is an injected `SendDecider`, separate from the agent handler; the default stays quiet.
- Master switch per org and agent, default OFF; a daily cap on runs per inbox; a hop limit that bounds event and timer chains.
- Reuse, no reimplementation: recurring schedules stay in `routines`, delivery goes through the `outbox` (idempotency key `ain:<run_id>`), approval decisions are mirrored in `approvals`.

## Claim and lease: own tables, not the jobs organ

The jobs organ leases one row per job and completes it alone. Here the unit of work is an inbox with a variable batch of events, the fence must also guard sends and approvals, "one live run per subject" must be structural, and events that arrive during a run must stay pending for the next one. Modelling that on jobs would mean one job per inbox with side tables holding the real state, and a lease check split across two organs. A dedicated lease on the inbox row keeps the invariant and its proof in one place.

## Alternatives rejected

- Jobs organ with one job per event: no batching, no per-subject exclusivity, retries would run events separately.
- A queue plus an in-memory lock: loses the guarantee on restart and across workers.
- Letting the agent decide to send inside its handler: mixes judgement with the safety rule; the injected decider keeps "quiet by default" testable.
- Approval decisions as direct sends: a late click would send a stale draft.

## Consequences

- Hosts must schedule a dispatcher that calls `fire_due_timers`, `sweep` and `run_next`; the organ ships no scheduler.
- A crash between a `send` finish and the outbox enqueue is recoverable (`pending_sends` / `retry_sends`), and the outbox key makes the retry safe.
- Two sessions racing cannot be shown in the single-connection PGlite replay; that proof rests on the unique indexes and `SKIP LOCKED`, plus threaded races against the Fake.
- New tables and RPCs carry the usual migration cost per consuming product schema.
