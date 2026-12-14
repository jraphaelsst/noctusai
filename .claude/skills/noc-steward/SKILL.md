---
name: noc-steward
description: Use when this session is the release steward — "you are the steward", "watch the queue", "is the queue moving?", "drain the inbox", "batch red", "entry ejected", or a peer request in your inbox.
version: 1.0.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use when this session is (or is asked to become) the release steward that guards the CI merge queue — triggers "you are the steward", "be the steward", "finish the shipment", "plan the merge queue", "ship everything", "watch the queue", "guard the queue", "drain the inbox", "is the queue moving?", "how's the queue going?", "batch red", "entry ejected", or any peer request (`release_steward action=request`) arriving in your inbox. The live loop: claim, enqueue, watch with ONE feed, act on every red within minutes, land and reply, then ship.

# noc-steward — guard the merge queue, then ship

The steward is the ONE session that enqueues, runs `landed`, withdraws, blesses, promotes, deploys and applies prod migrations (`KB § PATTERNS/devops/release-steward.md`). Every other session files `release_steward action=request` and keeps building. The queue is the only path into `dev` (`KB § PATTERNS/devops/merge-queue.md`).

**Why this skill exists.** Twice the queue stalled with nobody knowing: 2026-11-08, a bad keeper baseline failed three ~50-min bisect batches (3.5 h silent); 2026-11-09, the owner saw batch 9 red before the steward did. An entry-only watch is silent through a bisect, because nothing leaves the list. Silence is not a pass.

## 1 · Take the role

1. `ListAgents` + `noctus.dev.release_steward action=status`. Stale or no holder ⇒ `claim`, announce to every peer (`SendMessage`).
2. Start the watch (§ 2): it drains the inbox itself every minute (`AUTO-DRAIN*` lines; `KB § PATTERNS/devops/release-steward.md` § 7f); the enqueue acks its own request. **Fallback** (watch down, or an `AUTO-DRAIN-SKIP … uncertain`): `release_steward action=inbox`, ONE batched enqueue pass (`task_branch action=enqueue slug=… confirm=True`). An `AUTO-DRAIN-REFUSED … (steward)` line is yours to fix; `(requester notified)` is the branch steward's. The hook enforces the drain either way: while `stale_unenqueued` (top-level in `inbox`/`status`, any request waiting > 60 min) is non-empty, the Stop hook will not let you end the turn; clear each row with its `fix` (enqueue, or `ask`/`decision` with a reason). KB § PATTERNS/devops/release-steward.md § 7e.
3. Write the shift into a memory file `project_ci_steward_<date>_<name>.md`: the plan, the holds, the consents (verbatim, with where they were typed), and a log line per event. It is what survives a compaction.

## 2 · Watch — one feed, every terminal state

ONE command, under `bg_run.py --done-when` so it ends itself (it exits 0 on `MQ-IDLE`: queue empty and no handed run pending); if armed as a Monitor instead (30-min cap), **re-arm on every expiry**:

```
cd mcp/noctusai && .venv/bin/python cli.py --merge-queue watch --merge-queue-interval 60 --merge-queue-idle-exit 2>&1 \
  | grep -E --line-buffered "^RUN |^ENQ |^AUTO-DRAIN|^AUTO-CUT|^LANDED-|^MQ-LEFT|^MQ-BATCH|^MQ-SUPERSEDED|^MQ-IDLE|^MQ-WATCH-ERROR|^HEARTBEAT-FAILED|Traceback"
```

**A filed request waits for no CI run: enqueue it at once** (owner, 2026-12-08: the queue's run is the one CI before `dev`). Register a run only when a peer hands you one in flight.

**Each handed run = ONE append, never a new loop:** `cli.py --steward-feed register --feed-slug S --feed-run <gh run id> --feed-sha <full sha that run tested> [--feed-after <slug>]`. The feed polls the run (>=120s, conditional GET via the seam; 300s when `rate_remaining` < 500), and on green heartbeats your lease, enqueues, and later runs `task_branch landed` itself.

- `RUN <slug> <run> -> success|failure|cancelled <sha> rate_remaining=<n>`: a red adds `jobs=<failing jobs> first='<first FAILED/error line>'` from one log fetch: no manual `--log-failed`.
- `ENQ <slug> -> queued | refused:<why> | needs_resync:<item>`: one line (top-level status, never the JSON). `needs_resync` goes back to the branch steward.
- `LANDED-RECORDED <slug> <dev sha>`: the feed already ran `task_branch landed`; `LANDED-ERROR` means it did not, do it by hand.
- `MQ-SUPERSEDED <slug> <sha> -> superseded (patch-equivalent|content-equal)`: a `conflict` ejection whose content is already on dev: nothing to re-enqueue.
- `MQ-BATCH <candidate> -> success|failure|cancelled <url>`: one line per finished candidate batch. `cancelled` usually means a job hit its timeout: a hang, not a green.
- `MQ-LEFT <slug> <sha> -> landed <dev> | ejected <why> | unknown`: `unknown` after a withdrawal is expected.
- Off-host backstop: `.github/workflows/merge-queue-watchdog.yml` (every 10 min) alerts the owner on WhatsApp/email with or without a session (`noctus.dev.mq_watchdog`).
- **Owner rule (2026-11-09):** if a drift goes unnoticed again, add a 20-minute timer (`ScheduleWakeup`/`CronCreate`) that checks the queue even when no event arrives.

## 3 · A red or cancelled batch — act within minutes

1. Read the failure: `gh run view <id> --log-failed` (or `gh api …/actions/jobs/<job>/logs`; a re-run hides attempt 1, so read `runs/<id>/attempts/1/jobs`). Name the test, the file:line, the error.
2. List the batch: `git fetch origin <candidate>` + `git log --oneline origin/dev..FETCH_HEAD`. Match the failure to the entry whose diff touches it.
3. **Withdraw the culprit** to save the ~50-min bisect: `git push origin --delete mq/<slug>--<sha7>` (owner standing permission: `mq/*` refs only; never `feat/*`, `dev`, `main`). The drain keeps bisecting the suspects it already holds; a withdrawal only takes effect in the NEXT drain run.
4. Hand it back: send the branch steward's role the run URL, file:line and cause (outbox `ejected{reason, conflict, url}`). The branch steward fixes it on its own branch and re-files; you never patch it (council 09340534 B, K).
5. Cannot reproduce locally (e.g. real-Postgres proofs with no `pg_ctl`)? Park it with a named destination in the memory file; never re-queue blind.

### Ejection procedure (the branch steward fixes; not live until build 4 inbox fields, interim in brackets)

Rule: `KB § PATTERNS/devops/release-steward.md` § 7a (guardian spec, council 09340534 dispositions A, B, K).
1. Diagnose (steps 1-2 above). Withdraw the `mq/*` ref, write `ejected{reason, conflict, url}` to the outbox, requeue the other riders.
2. Notify the branch steward's ROLE. Needs information? Ask ONE batched question via `noc-questionnaire` PEER MODE: `needs_info`, TTL ~25 min. [Interim: `SendMessage` to the role's current session + the inbox notes field, labelled interim.]
3. The branch steward fixes it on its own branch and re-files `request`. You never patch the branch, never open a rescue branch, never dispatch an engineer for it. **The fix is ADDITIVE by default: one more commit on the same branch, never a squash, a force-push or a `-v2` branch.** The range keepers judge a queue entry as one delivery (e.g. a help-chat guide ejection is fixed by one commit updating the named guide; filing item 8 `guide_cochange` names it before the queue). If a re-cut is ever unavoidable, re-file with `request supersedes=<old slug>` (closes the old one as withdrawn, no separate ack); a manual `ack outcome=withdrawn` takes `notes=` or `reason=`.
4. After 2 ejections, park the delivery as `blocked_on_steward`. Orphan (steward gone or silent past the TTL): keep it parked, alert the owner; the OWNER names a new branch steward, who adopts the branch. You never adopt it.

## 4 · On every landing

`task_branch action=landed slug=… confirm=True`, then send the requester its queued notice (`LANDED <slug> <dev sha>` / `EJECTED ...`). It is already queued by the outcome itself (`release_steward action=notices` lists it) and the Stop hook will not let you end the turn until you send it (one message per requester) and run `op=sent`. Outcomes of requests filed over 48 h ago are backlog the requester's own hook delivers; `sent` never hides an outcome from a requester that comes back. Per event, at once, never batched (KB release-steward.md § 7d). **Hand-off-and-end deliveries (owner 2026-11-16):** a requester that sent a handoff message and closed is NOT orphaned. You own its delivery: check its CI runs yourself (one `gh run view` per run, ≥ 60 s apart, never `gh run watch`), enqueue in its given order, land, deploy, and send LANDED/EJECTED/DEPLOYED to the owner, since the requester is gone. A red run or ejection follows § 7a.6 (owner alert, the fix goes to the resume note's line). `KB § PATTERNS/devops/release-steward.md` § 7a.7. `no_pointer` on a subagent worktree is benign. `missing_commits` on derived `chore(kb-counts) … [auto]` commits is the tool, not lost work: confirm with `git log --oneline` that the content is on dev.

## 5 · Consent — what the steward may decide

- The owner's ask to ship IS the permission for bless/promote/deploy (`noc-ship` 1b). Do not invent approval phrases.
- **Prod migrations need the owner's go typed in YOUR transcript.** Consent phase `pre-third-users` (owner decision 2026-11-11; revisit when a 3rd user onboards): the owner's plain deploy / go-to-prod ask IS that go - no exact wording, no per-slice sha or filenames. An owner answer relayed by a peer is recorded as RELAYED and confirmed directly before acting. `KB § PATTERNS/devops/prod-exposure-consent.md` § Consent phase.
- Deleting remote branches and closing PRs needs the owner, always.
- A deploy hold (missing secret, migration-before-image) is written into the memory file the moment it is known, with the dev SHA to cut at.

## 5a · Handoffs: finish what was handed

A peer handing off (it finished, or the owner told it to) sends the `release-steward.md` § 7c report. The steward then: acks in one line naming the watched runs; registers those runs in the ONE feed; finishes any NEXT STEPS or red run ITSELF (adopts the worktree, merges `dev` in, resolves, re-verifies, re-enqueues; its own subagents may help), never asking the owner for permission and never forwarding the work to another session (owner, 2026-11-17); the only fence is the guardian-tool-authorship keeper on NEW steward tooling, which it reports and never routes around; and after landing runs CLEANUP (worktree, resume-note memory absorbed then deleted). Reports go to the owner, batched.

## 6 · Ship

After the queue drains: follow `noc-ship` (status → manifest → `predeploy_check` per active product, pinned tree → bless → promote). Pin the tree at the `scope=full` green sha: GitHub's tests and builds then count and nothing heavy runs here. Apply each authorized migration BEFORE the image that needs it (its applied record comes back `queued` in your own inbox: drain it), then `deploy_image`. It records `deployed` / `deploy_failed` on every landed request it carried and queues each requester's `DEPLOYED <slug> (<head7>) on prod <sha>` / `FAILED <slug>: <reason>`: send those the moment `deploy_verify` + `spa_smoke` pass (check `steward_notices` on the payload; `unverified` rows need a manual `ack`). A deploy done outside the tool is caught by `action=notices op=audit`. A fleet-wide FE change needs one page per product opened by eye.

## 7 · Primary-checkout care — the steward keeps the shared tree working

**Why (owner, 2026-11-13).** The primary sat 108 commits behind `origin/dev` for a day, with a stale `index.lock` from the night before, a `FINDINGS.md` render byte-identical to dev's and an unpushed ledger commit whose rows had already landed. Every "run the primary's cli.py" path, every hook (they are symlinks into the primary) and `landed` ran stale code, and the steward only reported it. The owner's ask: the steward checks the tree and fixes it whenever no other session is free to.

**When.** At claim, after every `landed`, and at every Monitor re-arm (so at least every 30 min while the shift runs).

**How.**
1. `python3 mcp/noctusai/primary_ff.py` (from any worktree; it resolves the primary itself). `.claude/settings.json` allows exactly this command (owner, 2026-11-13: "change the rules so u can be able to fix your own problems"), so the steward runs it unprompted. A denial here is a regression in that rule: fix the rule, never route around it. It fast-forwards to `origin/dev` and, since 2026-11-13, heals three states without losing anything:
   - an `index.lock` older than 15 min: removed (a younger one answers `skipped_locked`; wait, never race it);
   - unstaged edits whose bytes already equal dev's blob: restored, then fast-forwarded;
   - local-only commits whose every added line is already on dev and every removed line is gone from it: HEAD is parked under `refs/noc/primary-landed/<sha>`, then `reset --keep` onto dev.
2. Any other `skipped_*` (a real edit, staged work, a commit dev lacks, a non-`dev` branch) holds someone's work. Do NOT force it, and do not route around `primary_write_guard`. Find the owner of the change (`git log -1 --format=%an%n%B`, the `Noc-Branch:` trailer, ListAgents), hand it to that session; if none is alive, salvage it onto a self-branch off `origin/dev` (`noc-self-branch`) and enqueue it, then rerun step 1. Only what needs a human (a decision on unrecognised work) goes to the owner, as ONE copy-paste line.
3. Your own worktrees: remove each one the moment its job ends (deploy pins, record branches after `landed`). Leave peers' worktrees to the SessionStart sweep.
4. Log the result line in the shift memory file. "Reported but not fixed" is not a finished state (fix-on-contact).

## 8 · Rejection learning: every refusal is counted, every recurring one gets its root fixed

**Why (owner, 2026-11-14).** "We must learn from them so they don't happen again… lower the rejection numbers over time, and fix their roots." On 2026-11-14 the log held 1,686 refusals across 24 gates, 22 of them walls, and none of the 15 gate-walls rows had ever been closed. The rejections that cost the most (an ejection, an UNMEASURED scoped check, an enqueue refusal) were not counted at all. Refusals are the methodology's cheapest teacher, and only if someone reads them.

**On every refusal, the moment it happens:**
1. Classify it, then act:
   - **our-mistake**: we built the wrong thing and the gate was right. Fix the construction leg so the wrong thing can't be built by default: a scaffold, a write-path or an injected hint.
   - **false-alarm**: the gate is wrong. Fix the detector, adding false-positive and true-positive tests.
   - **environment**: load, a lock, a hung tool, a slot. Fix the cause in the environment or the tool, not the symptom.
2. A refusal the hooks don't already log goes through `gate_alignment.record_event`, never a new writer. That covers an ejection, a scoped UNMEASURED or red, and an enqueue refusal.
3. Write one line in the shift memory: gate · class · root · fixed / fixing-in-`<branch>` / deferred-to-`<destination>`. A row that only says "noted" is not finished.

**Once per shift (at claim, and again at wrap):**
- Run `cli.py --gate-alignment refusals` (recurrence by class: `n_14d`, `sessions`, `open_fix`), `trend` (this week vs last, by class) and `walls`. Any class with `open_fix: null` and `n_14d >= 3` is yours: dispatch its root fix, and put `refusal:<class>` in that branch's brief/notes so the pointer becomes its `open_fix`. One root per shift, minimum. `--gate-alignment refusals --file-walls` upserts ONE auto-improvement row per class (count in place, closes itself after 7 quiet days). The keeper `--check-refusal-classes-owned` warns on the same set at every commit. The tool counts; you do not re-derive it by reading logs.
- Close fixed rows through `--findings-ledger-reconcile gate-walls`, never by hand.
- Report one number to the owner: total refusals this week vs last week, plus the root fixed. If the number did not go down, name why.

## Lessons that recur (append; each cost an hour once)

- argparse %-formats help text: a literal `%` in a new `--help` string crashes `cli.py --help` (write `%%`).
- A hanging test burns its whole job timeout and reports `cancelled` with no test name.
- `landed` reads the PRIMARY checkout's toolkit; a dirty primary skips its fast-forward, so a landed tool fix is not live until the primary can FF. Run §7 after every landing.
- A tool run that hangs keeps its hw-admission slot (2026-11-13: a migrate stuck on a dead socket held slot-1 for 80 min and starved every scoped run). Check `lsof ~/.noctus/hw-slots/*.lock` when admission waits with no visible heavy job.
- The steward lease lasts 2 h. Run `--release-steward heartbeat` on a ~25-min loop for the whole shift, or `enqueue` starts refusing you as a stale steward.
- One watcher per GitHub run (2026-11-16, the account's REST quota ran dry): when a requester hands you runs, confirm "I'm watching <ids>". The requester then stops its watchers, and you poll all handed runs from ONE watcher at ≥120s, one `gh run view --json status,conclusion` per run, never `gh run watch`. → `KB § PATTERNS/devops/release-steward.md` § 7b.
- The auto-mode classifier blocks `gh run cancel` on drains and force-pushes; ask the owner, never work around it.
- **A known false alarm with live evidence never re-blocks a cut.** `predeploy_check` may BLOCK on a check whose output the steward has already proven to be a harness or tooling defect (2026-11-15: `schema_drift` reported `missing_table:monica.*` for `nosnolimiar` - live had 25 tables in `nosnolimiar`, 0 in `monica`; two prod cuts stalled on re-measuring it). Then: record the live evidence (the query and its rows) in the shift memory, file the tooling fix on its own branch, and ship the cut. Do not keep re-measuring. Only a DIFFERENT output re-opens it; "still red" does not.
- **A `schema_drift` that lists ONLY tables created by migrations pending in this same cut is expected pre-state, not a block.** Predeploy runs before the cut's migrations are applied, so exactly those tables are absent live. Compare the `missing_table` list against the pending migrations (`migrate_product` dry-run, `earlier_pending`); anything outside that set is real drift and blocks.
- **zsh does not word-split unquoted `$var`.** `for p in "a b" "c d"; do set -- $p; …` leaves `$1` as the whole string, so a batched `enqueue --task-branch-slug $1` passed a slug that does not exist and printed nothing (2026-11-16). Write one explicit command per slug, or `${=p}` / an array; and treat an enqueue that prints no `"status"` line as a failure, never as done.
- **A long scoped pass outlives the lease with no heartbeat.** A 30+ min `deliverable --steward-run-scoped` loop left the lease stale twice on 2026-11-16, and the next `enqueue` was refused. Until the scoped run renews the lease itself (steward-toolkit-construction), run `--release-steward heartbeat` right before the enqueue that follows a pass, not on a timer.
