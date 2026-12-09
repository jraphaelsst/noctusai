# Decision: the platform watch, first always-on agent pilot

Date: 2026-12-08, revised 2026-12-09 after the independent review (findings F1 to F9 below) · Status: backend built (slices S1 to S4), shipped OFF; admin screen (S5) and trial (S6) not built.

Follows `always-on-agents-adr.md` (the organ). This note records how core hosts the first agent, the rules it follows, and where the
reviewed design turned out wrong once checked against the code.

## What it is

An always-on agent that watches the platform's own scheduled routines and e-mails the owner when one is failing or has stopped and
has not come back on its own. It uses no model: fixed rules decide, fixed Portuguese texts write. It sends e-mail only, and only to the owner's own internal list (see the send path).

It sees what core's ledger sees (`scheduler_runs`, `scheduler_jobs`, `products`). It cannot see core itself being down, the VPS, the
database, its own tick being dead, or a tripped Supabase breaker (the scheduler then holds every job and writes no row). Those stay with
the off-host GitHub watchdogs.

## Decisions

- **Host.** Core, one scheduler job `core_agent_inbox_tick` every 5 minutes. One fixed org per agent (uuid5, pinned by a test); the organ
  SQL has no foreign key to organizations. A small registry maps `agent_key` to its parts; an unknown key fails loudly.
- **Ships OFF.** No migration inserts a row. The agent's switch is the owner's act; the organ's own default is off, and the first mode is
  `quiet`. The job reads the switch first: off means nothing is collected, run or sent, and the host is not even built.
- **Quiet mode.** The organ refuses a send in quiet mode and a quiet run keeps only its reason. So the decider itself returns quiet with
  the reason `avisaria:<rule>`, and those rows count toward the 24 h and 5-a-day rules, so a week of quiet mode leaves the data the trial needs.
- **Events.** One event per failure per hour of the error's own time (`<product>:<job>:erro:<hour>`), so two overlapping reads of the
  same failure are one event. A missing routine uses the due time plus the current six-hour UTC bucket (`faltou:<due>:<bucket>`; same
  for the product event): a routine that stays stopped has no error to date an id by, so without the bucket one lost, capped or quiet
  verdict silenced it for good. Three or more missing routines of one product add one product event. Only awake products, checked when
  collecting, when judging and again at delivery. The watch never reports on its own job.
- **No error text is ever forwarded.** An event, a timer, a draft and an e-mail carry the product, the routine, the time and, at most,
  the exception CLASS name strictly matched at the start of the error (`error_class`). Earlier the note and the code said the ledger's
  text was "already redacted" and copied it (capped); that was wrong, the ledger's redaction missed keys such as `access_token=` and
  `client_secret=` (fixed in the seed in its own commit) and a redaction list can never be complete. The details stay in Operação.
- **What is filed at all.** When the collection has candidates, a subject already told in 24 h gets no event, and no event is filed
  while the day's limit is reached: such an event could only end in `ja_avisado` or `limite_diario`, and filing it every hour used the
  agent's whole run budget on subjects already answered (six chronic failures used the 100 runs a day and a seventh got none).
- **Verdict**, fifteen minutes after the event, in this order: product asleep, recovered, already told in 24 h, 5 e-mails in 24 h, send.
  A batch holding several fired timers judges each of them and e-mails the latest one still failing; a NEW alert in the same batch gets
  its own fifteen-minute timer (it used to be ignored). "Told" and the daily count are by DECISION: a send that is decided but not yet
  delivered (not enqueued, `pendente`, `falhou`, `retido`) counts, because one tick judges up to 20 inboxes before the drain delivers
  any (12 failures at once sent 12 e-mails when only delivered mails counted). Only a message that ended `morta` or `nao_suportado`, or
  a run that expired, is given back. Quiet-mode would-be e-mails count only while the mode is quiet.
- **Send path.** Decider `send` goes to the outbox sink (destination `dono`, operation `avisar`), then the drain, then the delivery
  wrapper, then a provider that calls the existing `notify_owner` for the declared internal kind `vigia_plataforma` (e-mail only). The
  provider has no recipient parameter; `notify_owner` e-mails EVERY active recipient on the owner's list that has an internal e-mail, so
  "owner only" means the people the owner put on that list, not one address. The provider re-checks at delivery that the product is
  still awake. Status mapping: sent or partial is delivered; suppressed or no recipient is a final refusal; a failure before anything
  could leave (line not installed, no e-mail transport installed, read failure) is "not sent" and retried; any other failure is
  uncertain and shown dead, never retried blind.
- **Modes.** The agent has `quiet` and `auto`. `approval` is refused loudly: the job raises before collecting anything (the organ's
  approval path would file approvals nobody is shown, and a mail could then never leave).
- **No model, no time-based deletion.** The watch deletes nothing. The organs keep their history until a person asks for erasure.
- **Pepper.** `AGENT_INBOX_TOMBSTONE_PEPPER` (16+ characters), read by the job each tick, never at boot. Missing while the switch is on:
  the job fails loudly (error run in the ledger, names the key, never a value) and core keeps serving. Missing while the switch is off:
  silent, because nothing runs.

## Where the reviewed design was wrong or incomplete

1. The design cited `ledger.py:140-183` as a no-cursor read of failed runs. That range is the alert dedupe and the admin notice, not a
   read. There is no such helper; the watch reads `scheduler_runs` itself (status error, last 2 h, paged).
2. The call estimate was low. An idle tick is one switch read, three collection reads, five organ calls (timers, sweep, pending sends,
   claim, plus the switch read) and one outbox drain: about 10 calls, about 2,900 a day (design: 8 and 2,300). Still far under the
   15,000 single-shape warning. The test pins the collection (exactly 3) and the organ calls (exactly the five listed).
3. `env.fleet.keys` and the compose file need no change for the pepper. Core's container loads the root `.env` through `env_file`;
   that manifest lists only names the compose files interpolate. The key is a settings field read from the environment.
4. "Send on 3 or more errors in the last hour" conflicts with "a recovery within 15 minutes stays quiet". Recovery wins; flapping is
   already one event per hour.
5. The organ wraps a fired timer's payload under `payload`; the handler unwraps it. And in production the organ judges timers on the
   database clock (`lease_clock="db"`); tests need `host`, set only in the test world.
6. The outbox organ was not registered (`NOC-REMEDIATE[outbox-organ-registration]`). Closed in S1; its registry test no longer skips.
7. The design said to check name collisions for `apr_`, `obx_`, `ain_` in core's `public` schema. The repo chain has none (migration
   replay on a clean database is green, including a second application). The live database was not checked: see below.
8. The switch had to be read before the host is built, or an unset pepper would raise an error run every 5 minutes while the agent is off.

## Residual risks

- A crash between "provider sent" and "outbox marked delivered" may repeat one e-mail. Our e-mail adapter does not pass an idempotency
  key. Accepted for the pilot.
- The 5-a-day cap and the 24 h rule are read, then acted on, without a lock. Within one worker the in-flight sends are counted, so one
  tick can no longer overshoot. Two workers judging two different subjects in the same second could still send a sixth; one worker runs
  today. Same subject is safe (lease, fencing and the send's idempotency key). The earlier version of this note called the cap safe
  inside a worker; it was not (see Verdict).
- A routine that recovers and fails again in the same hour is picked up again only in the next hour's bucket.
- A message that ends `morta` after an UNCERTAIN send may in fact have left; it is given back to the count, so the day's count can undercount
  by that one. Accepted: the other choice silences the watch after a transport blip.

## For the owner

- Check the live database for existing objects named `apr_*`, `obx_*`, `ain_*` before applying migrations 127 to 130 (read-only query:
  `select table_name from information_schema.tables where table_schema='public' and table_name ~ '^(apr|obx|ain)_'`).
- Set `AGENT_INBOX_TOMBSTONE_PEPPER` (16 or more characters, generated on the VPS) in the root `.env` before turning the agent on.
- Confirm your e-mail is on the internal recipient list and that `RESEND_API_KEY` is set in core.
- Turn it on yourself (quiet first). Nobody else does.

## Left to build

S5: admin routes `/api/admin/platform-watch` (status, runs, switch and mode, feedback) and the Operação tab. S6: the weekly positive
control (one failing and one recovering test event) and the trial measures.
