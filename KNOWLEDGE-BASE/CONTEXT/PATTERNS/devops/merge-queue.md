# Merge queue — the one path into `dev`

> **Rule.** Code reaches `dev` only through the CI merge queue. A session
> *enqueues* a small, rebased slice. GitHub runners test it on top of `dev`
> plus whatever is queued ahead of it, and the queue lands it only when that
> combined code is green. Developer machines run fast, local checks only.
> Adopted 2026-11-05 by owner order, after the julia-line integrate storm.

## 1 · Why: what the old flow cost (measured 2026-11-04/05)

Under the old flow, `task_branch integrate` rebased onto `dev`, ran the full
merged-tip gate set **on the owner's laptop**, then fast-forward pushed. About
six sessions shared two hardware slots.

| Cause class | Share of blocking events | What it looked like |
|---|---|---|
| Parallel work | ~70% | Rebase conflicts; two branches both taking SW migration 320; other sessions' reds blocking through an "inconclusive" baseline; 14 slices whose bugs only appeared once combined |
| Machine overload | ~25% (most of the wall-clock) | A 2h20m queue for a slot; toolkit tests timing out; restarts when the slot gate was toggled |
| Tooling | ~5% | `rebase` flattened a train's merge commits and lost their conflict resolutions |

The two compound each other. A local verdict takes about an hour, and in that
hour peers push to `dev`, so the verdict goes stale and the branch rebases and
re-runs. Overload stretches the window, and parallel pushes fill it.

The industry has solved this the same way for years. Bors's "not rocket science
rule", GitHub/GitLab merge queues and merge trains, and Uber's SubmitQueue all
test a change against the state the trunk *will* have, on CI, and serialize
the landing. DORA's trunk-based guidance adds small batches and short-lived
branches. Teams running parallel AI agents report the same lessons: a merge
gate on tests, one supervisor owning the merge order, about 3–5 concurrent
writers, and claiming a task before writing. Sources are in §9.

## 2 · Shape

```
session (laptop)                     GitHub Actions (merge-queue.yml, serialized)
────────────────                     ─────────────────────────────────────────────
task_branch action=enqueue           drain: oldest mq/* entries (≤ batch_limit)
  deliverable(branch) read-only        compose onto dev in a scratch worktree
  PURE PUSH <sha> →                      ff | rebase | --no-ff merge (for trains)
   refs/heads/mq/<slug>--<sha7>          eject: conflict · duplicate migration nr
  (no checkout/merge/rebase/commit)    push mq-candidate/<run>-<n>
                                       dispatch Tests & Build (full suite) on it
                                       green → FF dev to the candidate
task_branch action=landed            red   → re-run failed jobs once (flake)
  reads the `merge-queue` status         still red → halve the batch (bisect);
  landed → pointer, primary FF,                       a red single entry is ejected
           worktree cleanup          verdict → commit status `merge-queue` on the
  ejected → fix, enqueue again                  ENQUEUED sha (landed as <dev sha> | why)
```

Code lives in:

- `mcp/noctusai/tools/noctus/dev/merge_queue.py`: the driver. It is stdlib-only
  and runs on a bare runner. Its tests are `tests/test_merge_queue.py`, which use
  real git against a local bare remote, with only `gh` faked.
- `.github/workflows/merge-queue.yml`: the triggers are a push to `mq/**`, a
  manual dispatch, and a sweeper every 20 minutes. `concurrency:
  merge-queue`, never cancelled.
- `task_branch action=enqueue|landed`, in `task_branch.py`, tested by
  `tests/test_guardian_pure_push_enqueue.py` (enqueue, real git),
  `tests/test_task_branch_queue.py` (landed) and
  `tests/test_task_branch_cleanup_ownership.py` (landed never cleans what is not the caller's).
- `noctus.dev.merge_queue` / `cli.py --merge-queue list|status`: the read-only
  queue view.

## 2a · Enqueue is a pure push (2026-11-10)

`task_branch action=enqueue` does exactly this, from the guardian's own checkout (HEAD may be `dev`):

1. `deliverable(branch)`: the read-only delivery contract (`release-steward.md` § 8b): head pushed + tree clean, merge-buildable
   (contains `origin/dev` OR `git merge-tree` is clean), migration numbers free, derived files current at the head. It asks
   for NO earlier CI run: the queue's own is the one CI before `dev` (owner, 2026-12-08). Any failing item: `status=needs_resync`, exit 1, nothing pushed, nothing touched.
2. `git push origin <sha>:refs/heads/mq/<slug>--<sha7>`.

No checkout, merge, rebase, commit, stash or file write happens in any worktree (proved on real git in
`tests/test_guardian_pure_push_enqueue.py`: file hashes, refs, HEAD, index and `.git/rebase-*` state are byte-identical
before and after). Derived-file regeneration for composition is the queue's job (compose re-derives kb-counts, see § 4), never
enqueue's. Legacy `integrate` is unchanged.

**The pre-push hook knows this push, and only for `enqueue`.** `scripts/hooks/pre-push` recognises the queue path: a push whose ONLY
remote refs are `refs/heads/mq/<slug>--<sha7>`, with `<sha7>` a prefix of the pushed local sha, AND a fresh attestation: right before its
push enqueue writes `<git-common-dir>/noc-enqueue/<full sha>.json` (the `deliverable()` verdict, ok, matching sha, written < 10 min ago).
The attestation names the one fully-qualified queue ref it authorises; the hook also requires exactly ONE mq ref per push and a bare full sha
as the local side. A needs_resync re-check or a rejected push revokes it. Without it the hook REFUSES and names `task_branch action=enqueue` as the remedy (a hand-typed exact-sha push would otherwise skip the
whole delivery contract). Its local ref is a bare sha, which used to make the
branch-tree mirror keeper look for a branch named after the sha and block the push (reported only as the generic "main is
sacred" banner). Now: a bare-sha push to an exact mq ref skips that per-branch check; an mq ref that does not name its sha is
refused; an mq ref combined with ANY other ref (`dev`, `main`, `prod`...) is refused; and a push to `main`/`prod` is still gated.
Tests: `tests/test_pre_push_queue_path.py` (the real hook in a temp repo; red against the previous hook).

## 3 · Invariants

1. **`dev` only moves to a green sha.** A queue landing is a fast-forward to a
   candidate whose `Tests & Build` run is green. The one exception: when `dev`
   advanced meanwhile by `project-history/**/*.ndjson` ledger rows only, the
   candidate is replayed over them without a re-test. That is the same
   predicate `test.yml`'s `paths-ignore` uses. Any code advance of `dev` forces
   a re-test. "Dev is green" is therefore true by construction, and a red `dev`
   tip stops being something every branch inherits.
2. **Every entry gets a verdict on the sha that was enqueued.** The verdict is a
   `merge-queue` commit status: `pending` (in a batch under test), `success`
   (landed as `<dev sha>`), or `failure` (ejected, with the reason). Silence is
   never a pass. `landed` reports `queued` until a verdict exists.
   The steward may REBASE an entry before landing it (new shas, same content),
   so once landed, `task_branch` decides "merged" by CONTENT, not ancestry:
   every branch commit's patch-id is on `origin/dev` (`git cherry`), or a trial
   merge of the branch into dev yields dev's own tree. Equivalent ⇒ pointer,
   primary FF, worktree + branch teardown (the branch is then force-deleted,
   safe because the content is proven on dev). Not equivalent ⇒ refused with
   `missing_commits`, worktree untouched (it is never rebased or half-applied).
3. **A batch is judged as one tree.** File-disjoint is not effect-disjoint
   (`methodology-execution-discipline.md`). The queue tests exactly the tree
   that `dev` will become.
4. **The queue never edits an entry.** A conflict or a duplicate migration
   number ejects the entry; it is never auto-resolved on CI. The ejection is
   resolved per §4 "Ejections" (decision 2026-11-10,
   `project-history/assistant-chatbot/queue-lifecycle-decision.md`); the fix lands
   on the branch steward's branch and is filed again. Nothing edits the branch
   before the queue either: enqueue is a pure push (§ 2a), so a stale number is
   caught by the `deliverable` preflight (`migrations_free`, as `needs_resync`)
   and renumbered by the branch steward, not at enqueue time.
   **One carve-out — registered derived ledgers (2026-11-07).** A conflict that
   lies wholly inside ONE set in `merge_queue.DERIVED_SETS` (today: the
   access-tiers `FINDINGS.md` / `findings.ndjson` / `metrics.ndjson`) is not a
   content conflict — each slice regenerated the same derived artifact. Compose
   takes the head copy, finishes applying the entry, re-runs the set's regen on
   the merged tree and commits only that set (`chore(<set>): re-derive conflicted
   ledger at compose [auto]`, drain log `[mq-derived-regen]`). A mixed conflict
   still ejects as `conflict`; a failed regen ejects as `derived_regen`. Adding a
   set is one data row — never hand-resolve a derived file. Born when two slices
   ejected on these files in one batch (s1 `merge-queue/derived-ledger-coupling`).
   Sets now also cover the `gate-walls` FINDINGS.md and `gate-alignment-inventory.md` renders (2026-11-14): the `ledger-render` merge driver regenerates them first (`KB § PATTERNS/common/auto-generated-merge-drivers.md`); these rows are the backstop for a render the driver could not derive.
5. **The driver comes from `dev`.** The workflow checks out `dev` and runs
   *that* `merge_queue.py`, never the entry's copy.

## 4 · How to work under the queue (the session rules)

- **One elected steward runs the queue; everyone else files and keeps
  building.** Before any queue/deploy action check your environment
  (`ListAgents` + `release_steward action=status`). Only the steward enqueues,
  runs `landed`, blesses, promotes and deploys; the `release-steward` hook
  refuses everyone else and names the steward. A gated session does **not**
  stop: it files `release_steward action=request slug=<slug>` (re-filing keeps
  the latest `head_sha`) and continues building; the steward drains the whole
  outbox in one pass so riders batch in the queue, then replies `LANDED <dev
  sha>` / `EJECTED <reason>` / `DEPLOYED`. The steps below that say "enqueue" or
  "`landed`" are the steward's; a non-steward session's equivalent is the
  request. → `KB § PATTERNS/devops/release-steward.md`
- **Small slices, enqueued as soon as they are green.** One branch is one
  concern. Do not build a long-lived multi-slice branch. jl-ship carried 14
  slices plus a train, and that is how 40% of the blocks were our own bugs
  surfacing only when everything met.
- **Check locally before enqueueing, scoped to what you touched.** Run your
  product's own suite, plus the repo-wide toolkit gates *if you touched*
  `mcp/`, migrations, KB or compliance surfaces: `test_compliance.py`,
  `test_verify_db_guards.py`, `test_migrations.py`. Use
  `noctus.dev.gate_sweep`, which derives the set from the diff. The queue
  catches the rest, but an ejection costs a CI cycle, about 25 minutes.
- **Never push code to `dev` directly.** Ledger rows (branch pointers,
  salvage, `project-history/*.ndjson`) still drain straight to `dev`; the
  queue rebases over them.
- **Enqueue → `landed`.** After enqueueing, keep working on something else and
  check with `task_branch action=landed slug=<slug>`. Pass `confirm=True` once
  it says landed, so the pointer, primary FF and cleanup run. If ejected, read
  the reason (it links the CI run); the steward resolves it (see "Ejections").
- **About 3–4 sessions writing code at once.** More only adds queue time and
  conflict odds; the codebase's ability to absorb parallel change is the limit,
  not the session count. The figure is not arbitrary:
  - Claude Code's agent-teams guidance recommends 3–5 teammates.
  - Brooks' law: communication paths grow as n(n−1)/2, so 4 writers have 6 paths and 8 have 28.
  - Conway (1968) makes the same observation.
  Sources are in `orchestration-craft-canon.md` § Sources. Each session publishes its branch-pointer `paths`
  before the first edit (`branch-tree-tracking.md`); that is the claim.
- **Migration numbers.** Take the next free number against `origin/dev` *and*
  the queue (`noctus.dev.merge_queue` lists what is waiting). On a collision
  the later entry is ejected with the number to change.
- **Trains still work.** A branch carrying `--no-ff` merge commits is merged,
  not rebased, so its conflict resolutions survive. The queue already batches,
  so prefer enqueueing slices individually. Since 2026-11-10 the local half
  does nothing to the branch at all: `enqueue` no longer merges `origin/dev`
  into a merge-carrying branch or runs `rebase --rebase-merges` (that ran in the
  requester's worktree and left rebase state behind on a conflict, the D1 stuck
  rebase). A merge-built branch that is behind `dev` is accepted when
  `git merge-tree` against `dev` is clean; otherwise it comes back `needs_resync`.
- **The drain registers the repo's custom merge drivers first** (`scripts/hooks/register-merge-drivers.sh`, after installing toolkit deps). `.gitattributes` only names a driver; unregistered on the runner, derived kb-counts blocks text-merge and eject parallel entries (2026-11-05). Keeper `check_merge_drivers_registered_in_ci`. Merge drivers run before git writes the merged tree (ort), so they re-derive counts against the pre-merge tree: after every composed entry the drain therefore re-runs `cli.py --update-kb-counts` in its worktree and commits changed derived paths as `chore(kb-counts): regenerate derived counts at compose [auto]`; a failing regen ejects the entry (`kb_counts_regen`), never continues silently. → `KB § PATTERNS/common/auto-generated-merge-drivers.md`
- **Open enqueue (not live until items 1, 4, 6, 9 land, the CLAUDE.md word-budget check
  against the queue exists, and the owner flips decision item 10).** Any session may
  enqueue only when the queue is conflict-safe by construction: liveness (1), role
  registry (4), queue-aware migration numbers (6), derived-artifact regeneration (9).
  Fitness function: ejections are tracked by cause; if collision-class ejections pass
  the threshold, open enqueue closes again. Until then the steward enqueues (protocol v1).
- **Ejections (the branch steward fixes; council 09340534 dispositions A, B, K).** The
  guardian (lease holder) is a service leaf: on a red it withdraws the `mq/*` ref, writes
  `ejected{reason, conflict, url}` to the outbox, requeues the other riders and notifies the
  branch steward's ROLE (one batched `needs_info` question if it needs information,
  `noc-questionnaire` peer mode, TTL ~25 min). The branch steward fixes the ejection on its
  own branch and files `request` again. After 2 ejections the delivery parks as
  `blocked_on_steward`. The guardian never patches the branch and never opens a rescue
  branch. **Orphan** (the steward's session is gone or silent past the TTL): the delivery
  stays `blocked_on_steward`, the guardian alerts the owner, and the OWNER names a new
  branch steward, who adopts the branch; the guardian never adopts it. Flow:
  `release-steward.md` §7a.

## 5 · Fallback: `task_branch action=integrate`

The legacy path still exists: local merged-tip gates, hardware slots, then a
direct fast-forward push. Use it **only** when the queue itself is down
(GitHub Actions outage) and say so in the report. While a queue batch is
running, a direct code push to `dev` forces that batch to re-test (invariant 1).
That is correct but wastes about 25 minutes of CI.

## 6 · Bless and ship are unchanged

`release stage=bless` looks CI runs up by commit sha (`gh run list --commit`),
so it finds the candidate's dispatch run on the exact sha `dev` fast-forwarded
to. A ledger-replayed landing has no run of its own; R1 walks back to its
qualifying ancestor, which is normal steady state.

**Post-land dispatch — derived, not listed (2026-12-14).** A queue landing is a
`GITHUB_TOKEN` push, which GitHub deliberately never turns into `on: push`
runs. So after every landing the drain reads the LANDED tree's own
`.github/workflows/*.yml`, keeps each workflow whose `on.push.branches` names
`dev` and whose `paths` / `paths-ignore` (GitHub glob semantics: `*` never
crosses `/`, `!` later wins) match the landed diff, and runs
`gh workflow run <wf> --ref dev` for it (`plan_post_land` +
`Queue.post_land_dispatch`). Each dispatch logs one line naming the run URL and
rides on the round as `post_land.runs`. Excluded with a reason:
`test.yml` (`POST_LAND_JUDGED_IN_QUEUE` — it already judged the composed
candidate). A matching workflow without `workflow_dispatch` is logged
`NOT RUN`, never dropped. Today this dispatches `campo-de-provas.yml`,
`seed-typecheck.yml` and `agents-secc-ci.yml`. Before 2026-12-14 the list was
a hand-kept copy naming only `agents-secc-ci.yml`, and `campo-de-provas.yml`
stopped running on dev at 2026-12-13T00:06Z: it went red for a day and nobody
saw it.

## 6a · Job timeouts — a hung job without one blocks the whole queue

2026-11-05: batch run `42057027002` (`mq-candidate/42047199280-3`) hung in the
`Install system build deps` apt step of `Tooling Tests (pytest)` for 1.5h+.
The job had no `timeout-minutes`, so GitHub's 360-min default applied; the
drain job waits on the batch's `Tests & Build`, so all 13 queued entries
stalled behind one apt call.

**Rule.** Every workflow job (no `uses:`) declares `timeout-minutes` <= 120
(drain: 360); every step running apt / `playwright --with-deps` carries a
step `timeout-minutes` (10) and apt gets `-o Acquire::Retries=3 -o
Acquire::http::Timeout=30`. Keeper `check_workflow_job_timeouts`
(`--check-workflow-job-timeouts`; pre-commit when a workflow is staged, and in
the compliance sweep).

**Values are measured, not guessed** — p95/max of the last ~40 green runs per
workflow (2026-11-05), set at roughly max(2 x p95, p95 + 10), floor 5, rounded
up (max >= p95 headroom for cold caches):

| Job | p95 / max (min) | Set |
|---|---|---|
| changes | 0.5 / 0.5 | 5 |
| product-backend-tests | 2.1 / 16.0 (before the social-wiring split; 9.4 and 13.4 after, 2026-12-11/12) | 25 |
| sw-backend-shards (social-wiring shards 1-2) | 7.4 / 7.4 (two runs) | 25 |
| sw-backend-coverage | 0.2 / 0.2 (one run) | 5 |
| seed-backend-tests | 6.5 / 12.9 | 25 |
| product-frontend-tests | 1.7 / 9.2 | 20 |
| seed-frontend-tests | 2.3 / 2.7 | 15 |
| core/erp/pf frontend builds | 0.8 / 1.0 (erp, pf no data) | 10 |
| core-e2e / erp-e2e (no data) | 8.3 / 10.6 | 25 |
| sw-e2e-tests | 3.0 / 3.0 | 15 |
| docker-compose-validate, trivy, bandit, gitleaks, harness-mod | <= 2.0 | 10 |
| commit-range-keepers | 1.6 / 1.6 | 15 |
| tooling-tests | 3.0 / 6.2 | 20 |
| mcp-toolkit-tests | 14.3 / 16.8 | 35 |
| mcp-toolkit-tests-coverage | 0.2 / 0.2 | 5 |
| build-and-push build-push | 10.6 / 10.9 | 30 |
| build-transcriber build-push | 9.7 / 9.7 | 30 |
| cache-cleanup | 0.6 / 0.6 | 5 |
| deploy-prod deploy (SSH ff-only pull) | 0.1 / 0.1 | 15 |
| embedding-cache-validate (no data) | - | 20 |
| seed-typecheck (lib, framework) | 1.4 / 1.4 | 10 |

`deploy-prod` is generous on purpose: the §2a pull backs up, then
fast-forwards, and cancelling mid-FF is the one unsafe cut, so the budget is
~150x the observed runtime. Re-measure when a job's p95 drifts toward half its
timeout.

**Mirror outage (2026-11-11 ~14:16Z).** `azure.archive.ubuntu.com` answered `Ign:` for every package and every
apt step hung to its 10-min timeout. About 12 red jobs per batch (candidates -9/-10, runs `43036758510`/`43043398036`), and
the drain bisected an infra red. **Rule:** every apt use goes through `.github/actions/apt-install`. It drops the Google
source, sets apt-wide retries and timeouts (`/etc/apt/apt.conf.d/99noc-resilient`, inherited by playwright's own
`apt-get`), probes the mirror under a hard cap, and walks `archive.ubuntu.com` → `mirrors.ubuntu.com/mirrors.txt` on a
hang, `Ign:` or `Err:`. It fails loudly naming the mirror. Playwright jobs run it with no `packages` before
`--with-deps` / `install-deps`. The fix rides in the candidate's own `test.yml`, so the batch that carries it already
gets past the broken mirror.

**Slow mirror (2026-11-19).** 11+ reds in 24h, same step, with the mirror UP. The runner mirror
(`us-east-2.ec2.archive.ubuntu.com`, Ubuntu 26.04) served the 68-package cairo/pango tree (11.7 MB) at ~100 kB/s
with 5-12s stalls per small `.deb`; the 90s per-attempt cap killed a healthy download, and "switch mirror" changed
nothing (`mirror+file:` resolves to the same host). **Rule:** the cap is sized to the slow case, not the fast one. The
action now (1) restores a `.deb` cache (`actions/cache`, key = image version + package-list hash) so a hit downloads
nothing, (2) prefetches missing `.deb`s 4-wide (8-wide drew 503/504s) on a miss (the bottleneck is per-file latency), (3) takes a separate
`install-seconds` cap (420) and the package steps carry `timeout-minutes: 20`. Telemetry: `::notice::` lines
`apt .deb cache hit`, `apt prefetch: N file(s) not in cache`, `apt install OK on <mirror>`. The `::error::` CI-infra
classification stays, so a real failure is still loud.

## 6b · Watchdog — the queue tells the owner, with or without a steward

**Rule.** The queue reports itself off-host. A watcher that lives in a session
dies with it, so it cannot be the only alarm.

**Why.** Four failures reached nobody:
- **2026-11-05:** the drain crashed on every run for about 1.5 h. The verdicts never changed, so the in-session watcher printed nothing.
- **2026-11-06:** a second crash loop.
- **2026-11-07:** 9 entries were EJECTED while a dev-text watcher waited for hours.
- **2026-11-08:** one entry with a stale keeper baseline failed three candidate batches of about 50 min each. The steward session had ended, so nothing landed for 3.5 h and no one knew.

**How.** `.github/workflows/merge-queue-watchdog.yml` runs every 10 min.
- **Command:** `python -m tools.noctus.dev.mq_watchdog --state … --send`. It uses only the standard library and keeps its state in the actions cache, the same shape as `prod-watchdog.yml`.
- **Channels:** the same as prod-watchdog (WAHA WhatsApp, Resend email).
- **Per run:** at most one message.

The message reports:

| Line | When |
|---|---|
| `✅ LANDED` / `❌ EJECTED` | an entry left the queue, with its verdict (dev sha / reason + url) |
| `🟠 BATCH-RED` | a `mq-candidate/*` CI run failed. The bisect has begun, so act now, not after it ends |
| `🔴 DRAIN-FAIL` | a drain run ended failure / timed_out / startup_failure (cancelled is normal) |
| `⏸️ STALL` | the queue is non-empty and nothing has left it for `MQW_STALL_MIN` (90), or a drain is in progress over `MQW_DRAIN_LONG_MIN` (150). It reminds every `MQW_REMIND_MIN` (120), then `🟢 RECOVERED` |
| `👁️ BLIND` | the queue was unreadable `MQW_BLIND_RUNS` (3) runs in a row |

**Delivery.**
- **Routing:** failures go to every channel; a success-only digest goes to WhatsApp (else email).
- **The first run** only records a baseline.
- **An undelivered failure** exits 1, which turns the workflow red, so GitHub's failure email is the backstop. State is not advanced, and the next run retries.

**Local use:** run `noctus.dev.mq_watchdog` (dry by default), or `cli.py --mq-watchdog`. The in-session `cli.py --merge-queue watch` stays the steward's live feed; the watchdog does not replace it.

**In-session feed reports batches too (2026-11-09).** `cli.py --merge-queue watch` also prints `MQ-BATCH <candidate> -> success|failure|cancelled <url>` once per finished candidate batch (the first poll is a silent baseline; a failed read prints `MQ-WATCH-ERROR batches …`). Before this an entry-only watch stayed silent through a whole bisect, because nothing leaves the list while suspects are retried. One Monitor on `^MQ-LEFT|^MQ-BATCH|^MQ-WATCH-ERROR` is the whole live loop; the procedure is skill `noc-steward`.

## 6c · Priority lane and parallel product-disjoint candidates (2026-11-11)

**Priority lane.** An entry whose diff vs dev touches `.github/`, or whose tip commit carries a
`MQ-Priority: <why>` trailer, composes FIRST and ALONE, ahead of oldest-first order and ahead of
an open bisection (a priority run never moves the bisection state). Why: on 2026-11-11 the
apt-mirror CI fix waited behind FIFO and the first candidate went infra-red without it. The
trailer is the flag because it rides the commit through enqueue's rebase untouched: no enqueue
change. (`.github/workflows/*` still needs the push token, as before.)

**Parallel candidates (K=2, `PARALLEL_CANDIDATES`).** When the leading entries of the next batch
are all product-only (every changed path under `products/<slug>/`, other than the shared
`products/seed/`) and fall into 2+ disjoint product groups, each group is composed on the SAME dev
base and pushed as its own candidate (`mq-candidate/<run>-<n>p<i>`); their CI runs overlap, which
is the gain. Entries sharing a product merge into one group. A red candidate ejects (or
attributes/bisects) on its own and never touches the others.

**What never runs in parallel.** Anything outside `products/<slug>/` (seed, mcp, `.github`, KB,
scripts, ledgers, an unreadable diff) is ONE shared area that conflicts with everything: a shared
entry is never a second candidate, an open bisection never forms a wave, a priority entry is
always alone. With a shared entry first in line the queue behaves exactly as before.

**Land rule.** The first green lands as today. A later green is re-composed on the new dev tip
(re-running the kb-counts/derived regen on the COMBINED tree) and lands WITHOUT a CI re-run only
when the result is provably the exact union of the two tested trees: the two diffs vs base share
no file, the re-composed tree differs from the tested candidate only in the peer's files, and it
differs from the tip in exactly the candidate's own files. Any miss (shared derived file such as
counts moved, dev moved beyond the wave, re-compose not clean) leaves the entries queued and the
next round re-tests them on the combined tree, so a miss costs time, never correctness.
**Residual risk, stated:** file-disjoint is not effect-disjoint (per-branch green is not
integration green); restricting the skip to product-only entries with no shared file is what
keeps that risk small, not zero. Path areas come from `ci_scope` (the classifier CI's `changes`
job and release-steward item 5 use): the wave's product slugs, and the culprit-attribution areas,
where a shared root (seed, requirements, `.github/`, the CI scripts dir, package.json, active-scope)
can break any product's tests (2026-11-12).

## 6d · Toolkit shards are balanced by measured time (2026-11-11)

The slowest `MCP Toolkit Tests` shard gates every batch. Round-robin by file count gave 933s / 206s / 357s / 665s
(run `43029073315`). The split is now longest-processing-time bin packing over per-file seconds
(`mcp/noctusai/tools/noctus/dev/ci_shards.py`, table `scripts/ci/mcp-test-durations.json`; an unknown file weighs
the median). Predicted 540s per shard. `test_compliance.py` stays isolated. Refresh the table from a run's shard
logs (recipe in the module docstring) when a shard drifts more than ~2x from the others. The coverage-proof job
uses the same splitter, so a file can never be dropped or run twice. Owner-approved speedup 5.

## 6e · Enqueue records what it can instead of refusing (2026-11-14)

- **`score=` on enqueue/integrate.** An engineer slice with no slice-scores row used to be refused and the steward asked for a separate `dispatch_log_completion` call (66 denies in two weeks). `task_branch` now takes the same `score={model, q, duration_minutes?, agent?, engineer_return?}` payload and, on `confirm=True`, writes the row itself (plan mode reports `would_score`). A bad payload still refuses with the reason (`score_error`). Since 2026-12-12 no payload is needed either: an unscored slice gets a provisional row from measured data (`would_auto_score` / `source: auto-at-enqueue`; `KB § PATTERNS/devops/release-steward.md`).
- **Migration numbers include queued heads.** `next_migration_number` also reads `refs/remotes/origin/mq/*` (fetched), so a number held by a delivery waiting in the queue is not free (source `queue:<ref>`, listed in `sources_checked` as `queued-mq-heads`).
- **Recurrence andon (steward enqueue only).** A refusal class recurring >=3 times in 14 days with no open fix (`gate_alignment.refusal_recurrence`, read behind a guarded `getattr`) is reported as `recurrence_andon`: a warning until 2026-11-21, a refusal (`refused='refusal_recurrence'`) after. One `findings_ledger` update (`in-progress <branch>` or `accepted <rationale>`) or a `NOC-REMEDIATE` marker clears it, and since 2026-11-19 the system opens the `open` finding itself when a class first crosses the threshold (`gate_alignment.file_missing_findings`; intended refusals are declared in `refusal-class-policy.json` and never count; the `check_refusal_classes_owned` keeper blocks at pre-push) so the andon points at a real row instead of an orphan (KB § PATTERNS/common/gate-methodology-sync.md, Refusal recurrence); an owner branch with no commits for 72h lapses. Requesters are never blocked: `request` does not call it.
- **Pointer roles.** `executor` and `advisor` (the agent-file vocabulary) are accepted aliases for the `engineer` pointer role.

## 6f · Scoped verdicts by default; the whole suite on a 6h schedule and before main (2026-11-17)

Every branch verdict and every queue batch was a `workflow_dispatch`, which ALWAYS ran the full suite - so each delivery ran it twice (its verdict run, then its batch). Owner-approved change:

- **`test.yml` takes `scope` (`changed` default | `full`).** `changed` diffs against the `base` input (the dev sha a batch was composed on) else `git merge-base origin/dev <sha>` (git answers it, zero API calls) and runs through `ci_scope.py`: ledger-only skips everything; a shared surface (`seed/`, `.github/`, `scripts/ci/`, root lockfiles/requirements, `active-scope.txt`) runs every product (the `mcp/` toolkit is not imported by products: its own suite plus the repo-wide keepers judge it); otherwise only the touched products. The repo-wide suites (toolkit, seed, tooling, keepers) run whenever anything but a ledger changed. No usable base fails toward `full`. `changed` is the dispatch default, so queue batches (`merge_queue.py`, unchanged) and branch verdicts (`ci_verdict` passes it explicitly) are scoped.
- **Full suite on dev every 6h** (`schedule: '0 */6 * * *'`). When red, the `scheduled-full-report` job writes the commit range since the last full-green scheduled / `scope=full` run to the job summary (`git log --oneline <last_full_green>..HEAD`), using the Actions `GITHUB_TOKEN` (its own quota) and two server-filtered `gh run list` calls.
- **Full-green before main.** The run title carries `[scope=full|changed]` (`run-name`, `ci_full_green.FULL_MARK`); `release stage=bless` refuses a target no green `scope=full` run covers and says how to dispatch one (`KB § PATTERNS/architect/git-branch-model.md`). A `workflow_dispatch` green is no longer a qualifying heavy run on its own - it must be `scope=full`.

GitHub API calls (owner constraint, the 5000/h quota): per branch verdict ~2 before (dispatch + run lookup + polls) and the batch run no longer repeats the full suite (fewer job minutes, same call count); per queue batch unchanged (dispatch + list + view polls); per scheduled run 0 from the owner (Actions token) + 2 list calls only when red; per bless +1 (exact-sha full probe) +1 only when that sha has no full run. No loop over runs or jobs was added.

## 6g · Per-entry pre-check, path attribution and drain telemetry (2026-12-11)

**Why (measured 2026-12-11).** The drain is serial and each candidate is a full `Tests & Build` (~25-35 min). Drain run 48785591253 used 12 candidates and hit the 350-min timeout; run 48849110498 was on its 7th candidate after 3.5 h; 13 of that day's 23 candidate runs were red. Almost every red was a CHEAP live-tree keeper, not test logic: `test_check_silent_refusal.py::test_live_tree_is_clean` (naming `MeusChamadosPage.tsx` under the seed suporte components), `test_compliance.py::TestSeedCompliance` (a new high issue vs the baseline), `test_llm_prompt_from_registry.py::test_real_tree_holds_the_ratchet`, the commit-range keepers, a vitest. The failing message NAMED the file, yet attribution fell back to bisection (~30 min a step, everyone else waiting), because filing / `deliverable` / `enqueue` run no tests, so the red was first seen inside a batch. Owner: "toda hora qqr merdinha para a operacao inteira".

**1. Pre-check (construction).** `kick` (on the `mq/**` push) posts `merge-queue/precheck` = `pending` on the entry sha, then dispatches `merge-queue-precheck.yml` ON `dev` (its file and the driver come from dev, never from the queued branch's copy; it reads no secret: `contents: read`, `statuses: write`, `actions: write`). That job merges the ONE entry onto current dev (merge drivers registered like the drain) and runs, 3 at a time, the cheap keepers: the commit-range keepers (LGPD entry removal, product-guide co-change, doc staleness range + tree, workflow cli-flags / requirements path), `check_polling_request_budget`, every test file DERIVED by content to hold a `test_live_tree_*` / `test_real_tree_*` / `*ratchet*` test (`-k "live_tree or real_tree or ratchet"`, so a new live-tree keeper test joins by existing), `test_compliance.py -k TestSeedCompliance`, and `--migration-replay` only when the diff touches migrations. Entries pre-check in parallel with each other, one runner each. Target <= ~12 min (the job timeout is 20; not yet measured on a runner - read the first runs before trusting it). Verdict: `success` | `failure` (`red: <keeper>: <offending file>`) | `error` (unmeasured), posted on the entry sha; the last step wakes the drain.
- **Drain gate** (`Queue.gate_precheck`, every round): `success` -> may batch; `failure` -> THAT entry is ejected alone (`precheck_red`, reason = the status text) and costs no candidate; `pending` -> it waits while the rest keeps draining, up to 45 min (`PRECHECK_MAX_WAIT_S`); no status / `error` / unreadable / stuck -> proceeds UNMEASURED. A broken pre-check can therefore cost the speed-up, never freeze the queue (unmeasurable is never red) - and the full candidate CI stays the only thing that moves dev.
- **Not blamed on the entry:** a tree-wide check that is red on bare dev too (re-run on dev only when red) is reported `error: ... red on dev too`; a throwaway merge that conflicts is `error` (the drain's compose owns conflicts and derived-file re-derive); exit codes other than 0/1 (inconclusive, nothing collected) are unmeasured.
- **Residual:** file-disjoint is not effect-disjoint; the pre-check judges the entry on dev, not on the batch, so batch-only interactions still reach the candidate run.

**2. Attribution from failure text (backstop).** `attribute_by_paths`: repo file paths the failure log NAMES (keeper messages do; traceback frames, `site-packages` and test files are ignored - the failing test is where it is seen, not what broke it) are matched to the batch entries' diffs. Exactly ONE entry touches a named path -> it is ejected without a bisect (`ci_red_attributed`). Several -> bisect; none -> the older test-area attribution, then bisect. Pure; unit-tested with the real message shapes above.

**3. Telemetry.** Each drain logs one `MQ-TELEMETRY {...}` line and a step-summary line: duration, candidate runs, reds, landed/ejected, and how each red was resolved - `precheck` (ejected before any candidate) / `attributed` / `single` (red batch of one) / `bisect`. The weekly read is `grep MQ-TELEMETRY` over the drain logs; success looks like `bisect` and `candidates` per drain trending to ~0 and `precheck` carrying the reds. (Rounds were previously only in the summary text; there was no durable per-drain record.)

**Expected drain time with one red entry.** Before: batch (~30 min) red + attribution by area or bisect ~2 more candidates = 1-2 h for the others. Now: the red entry is ejected at its pre-check (minutes, in parallel with the rest), the others batch in the next candidate: ~one candidate (~30 min).


## 6h · social-wiring backend pytest is sharded like the toolkit (2026-12-11)

**Before.** Run `48891840528` (a candidate run, 22:45:12-23:12:41Z, 27.5 min): `Product Backend Tests (pytest) (social-wiring)`
ran 22:47:04-23:12:40 (25.6 min: 1.4 min setup + 24.2 min for 17,759 passed / 244 skipped, 1429s of pytest). Every other job
ended by 23:03:46; the slowest `MCP Toolkit Tests` shard was 13.3 min (shard 3), `Seed Backend Tests (seed/lib/backend)` 11.4,
`Product Frontend Tests (vitest) (social-wiring)` 9.6. One product suite was the whole critical path, and bisection multiplies it.

**Change.** Same mechanism as 6d, not a second one: `ci_shards.py --suite sw-backend` (duration-balanced LPT over
`scripts/ci/sw-backend-test-durations.json`, 831 files, no isolated file since the heaviest is 85s). 3 shards, from
`1.4 setup + 24.2 / N`: N=2 predicts 13.5 min (no margin against the 13.3 floor set by the toolkit), N=3 predicts ~9.5, N=4 ~7.5
for one more runner's setup. 3 leaves ~3 min under the toolkit shards. `SW_BACKEND_TOTAL_SHARDS` (workflow `env`) is the one knob.
Shard 0 stays social-wiring's entry in `product-backend-tests` so the job name `... (social-wiring)` and step `Run tests`
that `predeploy_ci_evidence` and the queue's culprit attribution read are unchanged; shards 1-2 are `sw-backend-shards`
(names end in `(social-wiring)`, so `JOB_PRODUCT_RE` still attributes them). `sw-backend-coverage` is the gate: it finds every
`test_*.py` / `*_test.py` under the backend dir with `find` (not through the splitter), requires the union of all shards to
equal that set with no file twice, and requires the shard matrix to match `SW_BACKEND_TOTAL_SHARDS`. Both new jobs are in
`scheduled-full-report.needs` (the `test_ci_scoped_verdicts` guard requires it) and skip when social-wiring is asleep.

**After.** `workflow_dispatch` scope=full of the branch, run `48900971489` (2026-12-11, 23:49:07-00:08:04Z, 18.9 min):
social-wiring backend shards 9.4 / 6.7 / 6.1 min (pytest steps 8.3 / 5.4 / 4.7; the table's equal 483s estimate is
approximate, so shard 0 is the heavy one: refresh the table from a sharded run's shard logs when the spread matters). The
slowest job is no longer social-wiring: toolkit shards 11.4-16.3 min (shard 1 16.3 in that run, 13.6 min of pytest; it was red only because the new jobs were
missing from `scheduled-full-report.needs`, fixed in the next commit), `Seed Backend Tests (seed/lib/backend)` 11.3.
Second run `48905014078` (00:20:33-00:38:11Z, 17.6 min, green on the final head): shards 13.4 / 7.4 / 5.9 min, but every job ran ~30% slower that hour (compliance 10.4 vs 7.7, toolkit shard 3 15.6), so runner noise is about +4 min on a ~9 min job. Timeouts: `product-backend-tests` 30 to 25 and the shard job 25 (max measured 13.4; rule max(2 x p95, p95 + 10) gives ~25 on two samples; tighten when more sharded runs exist).

## 7 · Limits and options

- **Why not GitHub's native merge queue?** It needs an organization-owned
  repository, and `jraphaelsst/noctusai` is user-owned. Moving the repo to a
  (free) organization would unlock it, along with PR-based required checks.
  That is the owner's decision, so it is recorded here as an option, not done.
- **No scope lanes yet.** Every batch runs the full suite (a `workflow_dispatch`
  run is never scoped down, by `test.yml` design). That costs about 25 minutes
  per batch, but runner minutes are free for a public repository and batching
  amortizes it. Per-product lanes are the next step if queue time becomes the
  bottleneck.
- **Range keepers judge exactly the batch (2026-11-05).** The drain dispatches
  `test.yml` with `-f base=<dev sha the candidate was composed on>`; the
  commit-range keepers use `base..candidate`. Before this, a dispatched run had
  no `event.before` and fell back to `SHA~50..SHA`, re-judging 50 commits
  already on dev.
- **Local pre-push doc-staleness covers `mq/*` (2026-11-05).** The leg matched
  only pushes to `dev`, so it never fired once code took the queue; an `mq/*`
  push is judged against its merge-base with `origin/dev`.
- **Bisection is "first half", not speculative.** A red batch of N retries its
  first ⌈N/2⌉. That is enough at our volume; Uber-style speculation is not
  warranted.
- **A red batch is attributed before it is bisected (2026-11-11).** Each
  bisect step is a ~50-minute CI run, and a 2-hour stall happened. So on a red
  batch the drain first reads the failing tests (`gh run view --log-failed`,
  `FAILED path::Class::test`), maps each to an area, and compares that with each
  entry's diff against the batch base (`attribute_culprit`, a pure function):
  - `products/<p>/...` test -> that product + `seed/`; `seed/...` -> `seed/`;
    `mcp/...` -> `mcp/`; no readable test id -> only a scoped job name
    (`Product Backend Tests (pytest) (<p>)`, `Seed ...`, `MCP Toolkit Tests`);
  - the migration edge: `verify_db_guards`, `*_on_replay*` and migration-replay
    tests map to entries whose diff adds `products/<p>/.../migrations/*.sql`
    (the product `<p>` when the test names it, e.g. `TestAgentsStudioProbes` ->
    agents; otherwise any migration).
  EXACTLY ONE matching entry is ejected as `ci_red_attributed`, the reason
  naming the failing test and the matching path (it rides the `merge-queue`
  status, so the `MQ-LEFT` line carries it), and the rest go to a fresh
  candidate. Zero or several matches, or an unreadable failure, bisect exactly as
  before; the log line says `ATTRIBUTED` or `bisecting (<reason>)` and each
  round record carries `attribution: {path: attributed|bisect, reason}`. It
  never guesses. Covered by the `culprit attribution` tests in
  `test_merge_queue.py`.

- **The suspects stay isolated until the culprit is out (2026-11-05).** The
  entries of a red batch are *suspects*. While any of them are still queued,
  batches are drawn only from them:
  - a green half clears its entries, and the rest are tested alone;
  - a red singleton is ejected;
  - only after that do fresh entries join a batch.

  Before this, a green half reset the limit to a full batch, so the culprit
  was re-composed with innocent entries and turned their batch red too. That
  happened live: -6 red, -7 green, then -8 was the culprit plus 3 innocent
  entries. Covered by
  `test_a_green_half_does_not_reset_bisection_onto_fresh_entries`. The suspect
  set lives for one drain run only. A new run starts clean and re-bisects if
  needed.

- **Workflow-file entries cannot ride the queue (2026-11-05).** The drain
  pushes `mq-candidate/*` with `github.token`, and GitHub refuses any pushed
  *new* commit object that changes `.github/workflows/*` unless the token has
  the `workflows` permission, which `GITHUB_TOKEN` can never have. A rebased or
  merged entry that touches a workflow file was unpushable, and the drain
  raised on the push, wedging the whole queue (17 entries `queued` for ~1.5h).
  Now:
  - compose ejects such an entry up front with kind `needs_workflow_token`
    ("changes .github/workflows/* - the queue's token cannot push workflow
    edits; land via the steward's workflow-file path") and continues;
  - a fast-forward entry reuses its already-pushed commit, so it is not
    pre-ejected;
  - any rejected candidate push is caught, never raised: a "without `workflows`
    permission" rejection ejects the workflow-touching entries with the same
    reason; any other rejection ejects a lone entry (`push_rejected`, with the
    stderr tail) or bisects a batch;
  - the seam is the env var `MQ_PUSH_TOKEN` (see below); with it unset the
    pre-eject above applies unchanged.

  **The token path (2026-11-05).** The owner created a fine-grained PAT
  (contents + workflows write), stored as the environment secret
  `MQ_PUSH_TOKEN` of the GitHub environment `merge-queue`. When it is set the
  queue is workflow-capable: the pre-eject is off, and for a batch whose
  composed diff against dev touches `.github/workflows/` the candidate push and
  the dev fast-forward go to `https://x-access-token:<tok>@github.com/<repo>.git`.
  Every other batch pushes through the plain remote with `github.token`. Why
  only workflow batches: a push made with a PAT triggers push workflows
  (`test.yml`, seed-typecheck, agents-secc-ci fire on a push to dev) while a
  `github.token` push does not, so using the PAT everywhere would double-run CI
  on every landing. The token is redacted from every error, stderr tail and
  status the drain surfaces (`redact()`).

  **Why a dev-only environment and a kick job.** The environment's
  deployment-branch policy allows only `dev`, so only a run whose workflow file
  comes from dev can read the secret; a queued branch could otherwise edit
  `merge-queue.yml` to print it. A run triggered by the `mq/**` push has the
  queue branch as its ref, so `merge-queue.yml` is split: `kick` (push only, no
  secrets, no environment) dispatches the workflow on dev, and `drain` (only on
  `refs/heads/dev`, `environment: merge-queue`) does the work. The concurrency
  group is on the drain job so a kick never waits behind a running drain.

  Covered by `test_workflow_touching_entry_is_pre_ejected_and_the_rest_land`,
  `test_workflow_token_seam_switches_the_pre_eject_off`,
  `test_rejected_candidate_push_ejects_instead_of_raising`,
  `test_workflow_permission_rejection_maps_to_the_workflow_reason`,
  `test_workflow_batch_pushes_candidate_and_dev_via_the_token_url_and_lands`,
  `test_non_workflow_batch_with_token_still_pushes_via_the_plain_remote`,
  `test_token_never_surfaces_in_errors_statuses_or_verdicts`,
  `test_merge_queue_workflow_splits_kick_from_the_dev_only_drain`.

## 8 · Related

`KB § PATTERNS/common/self-branching-mode.md` (the worktree lifecycle around
it) · `KB § PATTERNS/architect/branching-dispatch.md` (dispatch and trains) ·
`KB § PATTERNS/devops/dev-main-ci-gates.md` (what CI gates) ·
`KB § PATTERNS/devops/release-steward.md` (who runs the queue: one elected
session) · `KB § PATTERNS/devops/hardware-admission-budget.md` (the local slot gate, which
now covers local checks only) · `KB § PATTERNS/common/methodology-execution-discipline.md`
(per-branch green ≠ integration green).

## 9 · Sources

- Graphite, *What is a merge queue*: https://graphite.dev/blog/what-is-a-merge-queue
- Mergify, *Merge queue in a monorepo*: https://mergify.com/learn/monorepo/merge-queue
- matklad, *GitHub Merge Queue* (the "not rocket science rule"): https://matklad.github.io/2023/06/18/GitHub-merge-queue.html
- Uber, *CI at Scale: Lean, Green, and Fast* (SubmitQueue): https://arxiv.org/html/2501.03440v1 · https://github.com/uber/submitqueue/
- DORA, *Trunk-based development*: https://dora.dev/capabilities/trunk-based-development/
- Bytebase, *Migration guidelines* (timestamps vs sequence): https://docs.bytebase.com/gitops/best-practices/migration-guidelines.md
- GitLab, *Parallel branch migrations deploy out of order*: https://gitlab.com/gitlab-org/container-registry/-/work_items/2099
- *5 Lessons from Running AI Coding Agents in Parallel*: https://dev.to/battyterm/5-lessons-from-running-ai-coding-agents-in-parallel-53on
- Augment, *Multi-agent coding workspace*: https://www.augmentcode.com/guides/how-to-run-a-multi-agent-coding-workspace
- GitHub Docs, *Triggering a workflow* (why `GITHUB_TOKEN` pushes start no runs): https://docs.github.com/en/actions/using-workflows/triggering-a-workflow
