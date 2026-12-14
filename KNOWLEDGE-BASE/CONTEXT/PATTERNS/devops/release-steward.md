# Release steward — ONE elected session handles CI queueing and deploy

> **Rule.** Per machine, exactly ONE session holds the CI/deploy role: it
> enqueues to the merge queue, runs `landed`, blesses, promotes, deploys and
> applies prod migrations. Every other session files its delivery in the shared
> outbox and **keeps building** — gated is not blocked. The holder is a
> **leader** (an interactive, top-level session the owner is running), never a
> dispatched subagent. Mechanism: `noctus.dev.release_steward` + the
> `release-steward` PreToolUse hook. Adopted 2026-11-05 by owner order.

## 1 · Why

2026-11-05: the methodology was still drifting. An agent had to be paused so it
would not push to `dev` and get in another agent's way. The CI merge queue
(`KB § PATTERNS/devops/merge-queue.md`) serialises the *merges*, not the
*sessions*: N sessions could still race to enqueue, bless, promote and deploy,
interleave a migration with an image swap, or run two ships at once. A queue is
not coordination, and "be careful" is discipline, not a mechanism
(`KB § PATTERNS/common/gate-methodology-sync.md`). The fix is one owner of the
shared lane, enforced at the first expensive consequence, plus a non-blocking
way for everyone else to hand work to that owner.

## 2 · The ten specs (each is enforced or recorded as shown)

1. **One session per machine holds the role** — enqueue, `landed`, bless,
   promote, deploy, prod migrations. *Lease* `~/.noctus/release-steward.json`
   (flock + atomic replace); `claim` is refused while a live other holder exists.
2. **The holder is a leader, never a subagent.** The hook refuses a `claim`
   made from a dispatched subagent (hook payload `agent_id`); the lease records
   `child_session`. A steward's own subagents share its session id and act
   **under its lease** — they may run its shipping steps when it dispatches
   them to.
3. **On claim the holder announces itself to every peer** (`ListAgents`, then
   `SendMessage` each session) and keeps them informed: `LANDED <dev sha>` /
   `EJECTED <reason>` / `DEPLOYED` / `FAILED` back to each requester. Since 2026-12-09
   this is **mechanical, not a habit** (§ 7d): every outcome queues its notice and the
   steward cannot end a turn with one unsent. The `claim` result prints this as its `next` step.
4. **Before ANY queue/deploy action, every session checks its environment:**
   `ListAgents` + `release_steward action=status`. Not elected? See §3.
5. **The hook refuses queue/deploy/push-to-dev from non-holders and names the
   holder.** Override = `NOC_STEWARD_OVERRIDE=<reason ≥10 chars>`, recorded in
   `~/.noctus/release-steward.ndjson` (same shape as `NOC_HW_UNGATED_OK`).
   The MCP tools re-check (`status: refused_not_steward`): one decision
   function, two ends.
6. **Gated ≠ blocked.** A gated session files its delivery with
   `release_steward action=request slug=<slug>` (non-blocking, returns at
   once) and KEEPS BUILDING. Re-filing the same slug keeps the **latest
   `head_sha`**, so a session can keep adding commits and re-queue. Only a
   session with literally nothing else to do may idle — and it still never
   waits on a lane it does not own.
7. **The holder drains the whole outbox at once**: `action=inbox` lists
   pending requests grouped by requester plus the batched drain list; enqueue
   every ready request in one pass (riders batch in the merge queue), `ack` each,
   then report to each requester.
8. **Unreachable peers are covered by the gate, not by messages.**
   `SendMessage` can fail for an idle session. The outbox (what was asked and
   its outcome) and the hook (what is refused) are the record; messages are
   sugar on top.
9. **Handoff.** When the holder ends or goes idle past the TTL, the next leader
   `claim`s (a stale lease is taken over; `handoff to_session_id=…` transfers
   at once, `handoff to_name=…` offers the lane and the named session accepts
   with `claim`) and announces.
10. **Sequencing is the steward's job.** A migration that must precede an image
    (e.g. SW 323) is applied by the holder (`migrate_product confirm=True`)
    BEFORE `deploy_image`; one driver means no one else can interleave a swap
    between the two. Ordered cutovers pin `release sha=`.

## 3 · The election protocol

On session start, and before any shared-lane action:

1. `ListAgents` — who else is running? `release_steward action=status`.
2. A live steward exists → do not claim. File deliveries with `action=request`
   and keep building. Read-only calls stay open.
3. None (or `state: stale`) → the **leader session that has shipping work**
   claims: `release_steward action=claim name=<session name> reason=<why>`, then
   announces to every peer by `SendMessage`:
   `STEWARD <name> (session <id8>): queue deliveries with release_steward action=request slug=<slug>; I reply LANDED/EJECTED/DEPLOYED.`
4. A session with nothing to ship does not claim. Two leaders contending: the
   first `claim` wins (flock); the other files requests.
5. The steward ends (or will idle for long): `release` (or `handoff`) and tell
   the peers; otherwise the lease goes stale after `ttl_s` (default **7200 s**,
   `NOCTUS_STEWARD_TTL_S`; a drain + deploy is tens of minutes and every steward
   call heartbeats) or immediately when its process is gone (`claude_pid`).
   **A live holder never reads stale (2026-11-14):** the session-heartbeat hook (SessionStart +
   UserPromptSubmit, advisory, fail-open, throttled) renews the holder's OWN lease (heartbeat + pid) via
   `renew_own_lease`; no other session's lease is ever touched (~15 "stale lease" denies).

### From a cloud session (2026-12-07)

The inbox is per machine. In a cloud session (`CLAUDE_CODE_REMOTE=true`) every
write (`request`, `claim`, `ack`, …) is **refused** with `refused_cloud_session`:
it would go to the container's own files, which nobody reads. Reads answer with a
warning. Deliver by committing and pushing the branch, then tell the owner it
still has to be filed from a session on their machine.

## 4 · Message formats (the outbox is the record)

| Direction | Message |
|---|---|
| requester → outbox | `release_steward action=request slug=<slug> [branch=feat/… head_sha=… products=[…] migrations=true notes=…]` (the CLI/SendMessage form: `SHIP-REQUEST slug=<slug> branch=<feat/...> products=<...> migrations=<y/n> notes=<...>`) |
| steward → outbox | `release_steward action=ack slug=<slug> outcome=enqueued\|landed\|ejected\|deployed\|deploy_failed dev_sha=<sha> notes=<reason>` (`landed` is written by auto-reconcile; `deployed`/`deploy_failed` by `deploy_image` itself, § 7d) |
| steward → requester (SendMessage, one per event, never batched) | `LANDED <slug> <dev sha>` · `EJECTED <slug>: <reason>` · `DEPLOYED <slug> (<head7>) on prod <sha>` · `FAILED <slug>: <reason>` (queued by § 7d; `action=notices` lists them) |
| requester reads | `release_steward action=mine` (or `status`) |

Status of a request: `queued_for_steward` → `enqueued` → `landed` → `deployed`
(or `ejected`; or `deploy_failed` when the prod swap rolled back; a request with no
`products` is final at `landed`). New commits after `enqueued`, or any re-request after `ejected`, put it back
to `queued_for_steward` (`requeued: true`); a same-head re-request after
`enqueued`/`landed`/`deployed` is a no-op (`unchanged: true`).

## 5 · What is steward-only, what stays open

| Steward-only (hook + tool refuse a non-holder) | Open to every session |
|---|---|
| `task_branch action=enqueue \| integrate \| landed` with `confirm=True` | `task_branch` status / start / cleanup / train; every dry-run (no `confirm`) |
| `release stage=bless \| promote \| backmerge` with `confirm=True` | `release stage=status \| manifest`, `merge_queue` list/status |
| `deploy_pull`, `deploy_image`, `migrate_product` with `confirm=True`; `record_applied_migrations`; `vps recreate` with `confirm=True` | `deploy_verify`, `vps` ps/logs/health, all read-only tools |
| Bash: `git push` to `dev`/`main`/`prod`/`prod-backup`/`mq/*` (incl. `--all`/`--mirror`), `cli.py` `--task-branch enqueue\|integrate\|landed`, `--release bless\|promote\|backmerge`, `--deploy-pull`, `--deploy-image`, `--migrate-product` each with its confirm flag | `git push origin feat/<x>` (your own branch), `git push --dry-run`, `release_steward` itself (`claim`, `request`, `status`, `mine`, `inbox`) |

## 6 · Mechanism

- **Session binding.** Claude Code starts one MCP server per session and gives
  it `CLAUDE_CODE_SESSION_ID`; the hook receives the same value as
  `session_id`. Both ends compare it to the lease. Subagents share the parent's
  id. After `/clear` the id can change: re-`claim` (a same-process lease is taken
  over via `claude_pid`).
- **Files** (`~/.noctus/`, override dir with `NOCTUS_STEWARD_DIR`):
  `release-steward.json` (lease), `release-steward.ndjson` (audit: claim, takeover,
  handoff, release, override, unattributed), `ship-requests.ndjson` (append-only
  outbox; state is folded per slug, latest wins).
- **Hook** `scripts/hooks/claude-guard-release-steward.py` →
  `tools/noctus/dev/release_steward.py::decide` (fail-closed via
  `_guard_failclosed.run_guard`, marker `[noc-guard:release-steward]`). Registered
  in `.claude/settings.json` for `Bash` and the steward-class MCP tools. The deny
  message names the steward and says: *queue it with release_steward action=request
  slug=<slug> and keep building — do not wait*; with no steward elected it says to
  run `ListAgents`, then claim (leaders) or request.
- **Backstop.** `task_branch`, `release`, `deploy_pull`, `deploy_image`,
  `migrate_product`, `record_applied_migrations`, `vps recreate` call
  `release_steward.tool_refusal` first (`ok: False, status: refused_not_steward`).
  A caller with no session identity (CI, an ops script) is allowed but audited
  `unattributed` — never silent.
- **Deliberate limits.** Token scanning of Bash, not a shell interpreter
  (`$(…)`, aliases, scripts that push internally, raw `ssh … docker compose` are
  not resolved) — CI, the pre-push keeper and `check_primary_checkout_commit`
  remain the backstops. A peer worktree forked before this landed has the old
  `.claude/settings.json` until it rebases onto `dev`, so its hook is not yet
  active (its tool-layer backstop applies after `/mcp` reconnect). Claude Code
  snapshots hooks at session start: a running session picks the hook up on
  restart or after reviewing it in `/hooks`.

## 7 · Bootstrap (first claim, and why the hook cannot lock the steward out)

`release_steward` itself is never denied, and the hook denies a steward-class
call only when no live steward is elected — so the very first step is allowed.
From any session (the Bash environment already carries the session id):

```
python mcp/noctusai/cli.py --release-steward claim --steward-name <name> --steward-reason "CI + deploy steward"
```

(or MCP `noctus.dev.release_steward action=claim name=<name> reason=…`). Then
`ListAgents` and `SendMessage` the announcement. `--steward-session-id` overrides
`$CLAUDE_CODE_SESSION_ID` for an operator acting for another session.

## 7a · Ejection flow and hand-off-and-end (the branch steward fixes; not live until build 4 inbox fields; hand-off-and-end live 2026-11-16, its `mine` tool support build 5)

Guardian spec, council 09340534 (dispositions A: the guardian is a service leaf whose authority is the lane only; B: a rejected delivery returns to its steward, not to a rescue branch; K: ejection fixes belong to the branch steward). It supersedes the rescue-branch flow of the 2026-11-10 queue-lifecycle decision (council a341e383, `project-history/assistant-chatbot/queue-lifecycle-decision.md`) and the older `merge-queue.md` §4 "the owning session fixes".

1. **Diagnose** from the failed log (`noc-steward` §3).
2. **Withdraw and tell.** The guardian withdraws the `mq/*` ref, writes `ejected{reason, conflict, url}` to the outbox, requeues the other riders, and notifies the branch steward's **ROLE** (resolved through the role registry at send time; owner fallback).
3. **Ask once, if needed.** An inbox `needs_info` record to that ROLE, one batched question, TTL about one CI cycle (~25 min). Method: `noc-questionnaire` peer mode.
4. **The branch steward fixes it** on its own branch and files `request` again (the `deliverable` preflight runs again at filing). The guardian never patches the branch, never opens a rescue branch and never dispatches an engineer for it.
5. **Two strikes.** After 2 ejections the delivery parks as `blocked_on_steward` until its steward re-files a fix the preflight accepts.
6. **Orphan.** If the steward's session is gone, or silent past the TTL, the delivery stays `blocked_on_steward`. A delivery HANDED to the steward (§ 7a.7, § 7c) is not an orphan: the steward adopts it and finishes it itself (owner, 2026-11-17). Only a delivery whose session vanished WITHOUT a handoff goes to the owner, who may name a branch steward (role registry `to_session_id=`) or leave it to the dev steward.
7. **Hand off and end** (owner 2026-11-16; supersedes the old "end only when LANDED/DEPLOYED" predicate). **Two triggers:** the session finished its main task, OR the owner asks it to hand off ("hand it to the steward"), which may leave the work UNFINISHED. The handoff message follows the § 7c report structure either way. A requester does NOT wait for its deliveries to land. It ends as soon as every delivery is **filed and accepted** by the outbox (`queued_for_steward`, `pending_ci` or `queued`; never `needs_resync`/refused, which it fixes and re-files first). Close-out, in order:
   1. **File everything.** `request` per branch, landing order in `notes`; fix any `needs_resync` item that is fixable now (derived files, kb-counts) and re-file.
   2. **One handoff message to the steward** (`SendMessage`; the outbox stays the record): each slug + head + verdict ref, the landing order, migrations and whether the owner's prod consent is already in the steward's transcript, which CI runs are still in flight, and that the requester is closing.
   3. **Resume note** in the project memory (the named destination for a RED run, an ejection, or post-landing cleanup): final heads, run ids, what is owed after landing (worktree cleanup, installs).
   4. **Stop your own watchers.** `session_end_sweep` clean: no poll loop, monitor or subagent outlives the session; the steward watches CI from here (one check per run, polls ≥ 60 s).
   5. **Worktrees of filed-but-unlanded branches stay**; they are cleaned after landing by the next session on the line or the mole sweep.
   **The steward owns the delivery from the handoff:** it checks the CI runs itself, enqueues in the given order, lands, runs the prod cut, and reports `LANDED <sha>` / `EJECTED <reason>` / `DEPLOYED` to the requester if it is live (the § 7d notice queue does it), otherwise to the owner. A red run or an ejection after the requester left is the steward's to fix (§ 7c step 3): it merges `dev` in, resolves, re-verifies and re-enqueues, without asking the owner or messaging another session. **Why:** a session waiting for landing holds context, memory and poll loops on an 8 GB laptop shared by up to 7 sessions, while the steward already watches the queue. Tool support (not live): `release_steward action=mine` reporting `can_end` = every request accepted + no own background process (build 5).

## 8 · Reboot / multi-steward (2026-11-09/10)

After a machine reboot sessions return under NEW names, so a name is not an identity — a ROLE is.

- **Role registry** (`release_steward action=role role=<role> [name=] [op=clear] [to_session_id=]` · `action=roles`;
  `~/.noctus/release-steward-roles.json`). Any session sets its own role; setting another session's is
  steward-only. `dev-steward` is DERIVED from the lease (not settable); `branch-steward:<branch>` is the second kind
  (below); others are free (`agents`, `sw-product`, `assistant`). `status`/`roles` flag a role whose session is
  dead/stale (pid gone or no heartbeat past the lease TTL; every action refreshes the caller's roles). `claim`'s
  `next` says: announce AND re-map roles.
- **Dev steward vs branch steward.** The dev steward holds the lease and is the only one touching mq/main/VPS. A
  branch steward (e.g. `branch-steward:feat/assistant-chatbot`) merges its sub-slices into its integration branch and
  DELIVERS that branch to the dev steward with `action=request`; it never enqueues or deploys.
- **Consent is typed in the session that runs the action** (`KB § PATTERNS/devops/ship-consent-riders.md`): tell the
  owner the ROLE ("the dev steward"), never a session name that a reboot invalidates. **Consent phase
  `pre-third-users` (owner decision 2026-11-11; revisit when a 3rd user onboards):** the owner's plain deploy / go-to-prod
  ask, typed in the steward's own transcript, is the go for bless/promote/deploy AND prod migrations - no exact wording,
  no per-slice sha or migration filenames (chair ruling 59c61ef0 superseded for this phase). A relayed ask is still not
  consent. `KB § PATTERNS/devops/prod-exposure-consent.md` § Consent phase.
- **Parked branches must not hold a migration number**: renumber (`next_migration_number`) before reviving one.
- **Auto-reconcile (2026-11-17, owner: "he should be marking done tasks. this is a drift").** Reporting `already_landed` was not enough: acking depended on the steward remembering. `StewardStore.auto_reconcile()` now runs at the top of `inbox`, `status`, `mine` and every merge-queue watch tick (`steward_feed.StewardFeed.tick` -> `AUTO-LANDED <slug>` line), using the SAME `_partition` judgement as `reconcile` (one landed-detector). Every open request whose head is in origin/dev is acked `landed` with its dev_sha, `acked_by=auto-reconcile`, no lease needed (the fact is git-derived). `uncertain`/`unresolvable` are never auto-acked. Idempotent (a landed row is closed). Telemetry: an `auto_reconcile` row (count, slugs, methods) per pass in `release-steward.ndjson`; `inbox.auto_reconciled` / `status.outbox.auto_reconciled` report it. Backstop test: `test_auto_reconcile_is_idempotent_audited_and_leaseless`. Manual `reconcile` stays for the leftovers.
- **Reconcile judges the REQUEST'S head, never a local ref (2026-12-05, 4 false `landed` + 3 false enqueue `up_to_date` in 12 h).**
  A local `refs/heads/<branch>` is shared by every worktree of the clone and goes stale (an isolated agent's second `task_branch start`
  worktree held it at the dev tip), so `git cherry` printed nothing and an unlanded delivery was acked `landed`. Order now: the request's
  `head_sha` (unresolvable -> `unresolvable`, never another ref), else `origin/<branch>`, local LAST; a disagreeing local ref is reported
  as `stale_local_ref`, never decided from. A re-request at the same head RE-OPENS a request `acked_by=auto-reconcile` (a git-derived
  guess; the steward's own ack stays authoritative). `task_branch enqueue` reads the request's `branch` + `head_sha` the same way.
  Tests: `test_release_steward_head_first.py`, `test_task_branch_isolated_start.py`.
- **Inbox reconcile detection.** `inbox`/`status` judge each request against `origin/dev` (ref order: the request's `head_sha`,
  `origin/<branch>`, local `<branch>` last) with three methods, recorded per outcome as `method`:
  1. `cherry` - `git cherry`: zero `+` lines (patch-ids all present) => `already_landed`.
  2. `post_image` - when cherry leaves commits unmatched (rebase with conflict resolution, squash, `--no-ff` train
     all change patch-ids): for every file the branch changes vs its merge-base, dev's blob equals the branch head's
     blob (deleted == deleted) => `already_landed`.
  3. `range_diff` - otherwise `git range-diff <mb>..<branch> <mb>..<dev>`; every branch commit marked `=` =>
     `already_landed`.
  A PARTIAL match (some files equal, some not, or range-diff `!`) lands in the NEW `uncertain` group with
  `evidence` (matched/unmatched files, range-diff marks). `uncertain` is NEVER auto-acked: `inbox.next` leads with
  `UNCERTAIN`, `reconcile` returns it, and a `reconcile_uncertain` audit row is written; the steward decides by hand.
  No match at all => pending; unresolvable ones are listed in `unresolvable`, never dropped. The fallback runs git
  with cwd = the git common dir (never the primary work tree). `action=reconcile confirm=True` (steward) acks all
  already-landed in one call.
- **Split delivery.** `request branches=[feat/a, feat/b]` (ordered): `drain` emits ONE `task_branch action=train` then
  ONE enqueue of the train. A request whose notes say "together"/"two branches"/a second `feat/` name without
  `branches=` returns a warning.
- Telemetry: `role_set|role_clear|reconcile|reconcile_uncertain|train_drain` rows in `release-steward.ndjson`.

### 8a · Withdrawal and the exchange record kinds (2026-11-10)

- **`withdrawn`.** `ack outcome=withdrawn notes=<reason>` (steward; the reason is required) or `action=withdraw slug=`
  (the requesting session or the steward; a third session gets `refused_not_requester`). A withdrawn row leaves `pending`
  and `drain`, hides from `mine` unless `include_done`, appears under inbox `include_done`, and writes a `withdraw` audit
  row. A later `request` for the slug re-opens it as a new revision (`requeued: true`), like any re-file.
- **One record type, a `kind` field**, appended to the same outbox (append-only, same lock, history never rewritten):
  `request` (default; every request row carries `kind: request`), `needs_info`, `position`, `decision`.
  - `needs_info` (`action=ask slug= question= [addressed_to=<role> deadline_min=30]`, steward-only): ONE bounded question
    with an id `ni-N`, `addressed_to` (the registered role's session, else the requester session, with a warning if the
    role is unregistered), `deadline_ts` (default now + 30 min) and `owner_fallback: true`. `mine` shows the addressee its
    open/expired items.
  - `position` (`action=position slug= notes= [ref=ni-N]`): the answer (`ref` defaults to the latest unanswered
    needs_info addressed to you) or a peer's stance. An answer after the deadline still counts.
  - `decision` (`action=decision slug= notes=`, steward-only): the final call; it does not change the request status and
    retires the slug's answered/expired threads from the inbox.
  - `inbox` lists answered/expired `needs_info` under `needs_info`; an expired one with no `position` is also under
    `escalate_to_owner` and named in `next`. Nothing is sent automatically: surfacing only.
- Telemetry: `withdraw|needs_info|position|decision|needs_info_escalate` rows in `release-steward.ndjson`.

## 8b · The guardian model (ratified 2026-11-10)

The lane holder is a **guardian**: a service leaf under the owner whose authority covers the *lane* (queue, merge into
`dev`, deploy, watch), never content or priorities. Each branch is owned end to end by its **branch steward**. The two
meet at one read-only contract, so the guardian never has to touch a branch.

### Glossary

| Term | Meaning |
|---|---|
| **guardian** | The `release_steward` lease holder (a.k.a. dev steward): queues, merges into `dev`, deploys, watches the queue. First filed, first served; the owner may override the order, and a delivery that blocks the queue jumps it. |
| **branch steward** | The session that owns ONE branch end to end: dispatches its team, makes the branch meet the delivery contract, files `request`, fixes its own ejections, and stays alive until the delivery lands. Branch-tree pointer `role=steward` marks its (long-lived) branch; role registry `branch-steward:<branch>` names the session. |
| **delivery** | One filed `request`: a branch (or an ordered train of branches), its pinned `head_sha`, `products`, `migrations`, and the `verdict_ref` for item 5. Latest head wins on re-filing. |
| **deliverable** | The verdict of the read-only `deliverable(branch)` preflight: all five contract items pass. |
| **needs_resync** | The verdict when any item fails. The delivery goes BACK to its branch steward naming the failing item(s); it is recorded (`mine` shows status `needs_resync`) and never reaches the guardian's `drain`. The guardian may also `ack outcome=needs_resync notes=<why>` when its pre-enqueue re-run fails. |

### Roles

| | Guardian | Branch steward |
|---|---|---|
| Does | queues (`enqueue` = pure push), `landed`, merges into `dev`, deploys, watches the queue, re-runs `deliverable` before every enqueue | dispatches its team; makes the branch meet the contract (merge `dev` in, renumber, regenerate derived files, run the scoped suites); `request`; fixes its own ejections; stays alive until landed |
| Post-landing tail | runs `landed` only for deliveries it owns or when asked; gets the ownership skips (`skipped_owned`) on anyone else's worktree | **owns it**: once its work is on `origin/dev` and its worktree is clean, the branch steward (requester / pointer session / worktree-claim holder) runs `task_branch landed` itself - pointer, primary FF, worktree cleanup. The guard allows exactly that and nothing else of the steward class |
| **NEVER** | edits, merges into or renumbers a delivery branch NOT handed to it (a handed one it owns, § 7c); rebases or force-pushes any branch; commits steward tooling while holding the lease (the keeper refuses; never routed around); arbitrates content; deploys to prod without consent the owner typed in its own session; removes a worktree/branch it does not own (`skipped_owned`) | enqueues, deploys, touches `mq/*`, `main` or the VPS, or uses the override |

### Delivery contract: `deliverable(branch)`

ONE read-only check (`release_steward action=deliverable slug=|branch=`, open to every session; code:
`release_steward.deliverable`). `request` runs it at filing; `task_branch action=enqueue` runs it again before it pushes. Read-only
by construction: its git calls pass an allowlist (no checkout/merge/rebase/commit/add/push; `worktree` only as `list`;
`status` with `--no-optional-locks`); the trial merge runs with its cwd inside the git dir (merge drivers drop scratch files
in the cwd); derived files are regenerated in a `git archive` export, never in the worktree. **G1 - what it may touch:**
the remote-tracking `origin/dev` ref (`fetch --no-write-fetch-head`; enqueue's own fetch likewise: no `FETCH_HEAD`), loose
objects from `merge-tree`, and the shared verdict store / enqueue attestation below. Never a work tree, an index, HEAD or a branch.

| # | Item | Passes when |
|---|---|---|
| 1 | `head_pushed_clean` | local head == `origin/<branch>` (`ls-remote`) AND the branch's worktree has no real dirt (known-benign refresh artifacts and untracked files are not part of the head) |
| 2 | `merge_buildable` | `origin/dev` is an ancestor of the head, OR `git --attr-source=<dev tip> merge-tree --write-tree origin/dev <head>` is clean. NOT strictly 0-behind: demanding that livelocks while `dev` moves. **Attributes (`merge=union`, the kb-counts/lgpd/gate-inventory drivers) come from DEV only** - a bare-context trial merge reads none, which made every ledger/counts touch a conflict; and never from the head, so a branch cannot declare its own conflict away. A conflict names its files |
| 3 | `migrations_free` | no migration number the branch adds is claimed by a different file in the composed tree (the head, or the merge-tree result). Reuses `task_branch._MIGRATION_NUM_RE` and the keeper's accepted-duplicates set via `migration_number_collisions` |
| 4 | `derived_current` | every derived artifact is already current AT the head: `--render-project-history --check`, `--gen-promotions-index --check` against an export of the head (table `DERIVED_ARTIFACTS`; **kb-counts is NOT in it** - counts are a function of the whole tree and dev moves, so a branch head is stale by definition; the merge queue owns them on the composed tree, 2026-11-18; a missing regenerator is UNMEASURED, never green) (a session whose MCP server PRE-DATES that change still ran the old item: since 2026-11-26 every steward action but `status`/`roles` re-runs in a fresh `cli.py --release-steward` subprocess when the server is stale, `executed_via=fresh_subprocess` - `KB § PATTERNS/common/methodology-execution-discipline.md` §7). The export must equal `git ls-tree -r <head>` (an `export-ignore` difference is UNMEASURED) and runs in the hermetic env with `PYTHONPATH` = the HEAD's seed packages (derived from its `requirements.txt` `-e` lines; EVERY top-level seed package under those paths, plus `noctusai_lib` and `noctusai_seed` when the
head ships them, must import from inside the export, else UNMEASURED), so it never judges the primary's seed lib |
| 5 | `scoped_green` | no verdict is filed (the default: the merge queue's CI judges it), or the one filed is green: a `gh-run:<id>` on the exact head, or a local CI-parity record (`ci-parity:<id>`, `run_scoped=true`) |
| 8 | `guide_cochange` | the help-chat guide keeper passes on the COMPOSED range (the branch's commits as the queue replays them onto `origin/dev`), judged as one delivery: the SAME `compliance.judge_guide_cochange_delivery` the CI range leg runs. A miss names the guide(s) and behaviour files; the fix is ONE more commit (2026-12-14, the followup-cadencia ejection). Gate-event class `guide-cochange-at-filing` / `-at-enqueue`. `KB § PATTERNS/common/live-state-alignment.md` |

**Re-filing supersedes (2026-12-14).** `request supersedes=<older slug>` closes the older request as `withdrawn` ("superseded by
<slug>", requester notified) once the new filing is accepted - same authority as `withdraw`; a refusal is reported under
`superseded`, never fails the filing. `ack outcome=withdrawn` takes `notes=` or `reason=` (a `--steward-reason` withdraw was an error).

Not measurable is never green: an item that cannot run fails as `UNMEASURED`.

**Filing-time items 6-7 - the requester hears it, never the steward later (owner, 2026-12-11).** Requesters kept being refused at
the steward's enqueue for things knowable at filing, then fixed and re-filed - a loop. The rule: every enqueue-time refusal a
requester can satisfy is ALSO a contract item judged at `request` / `deliverable` (`release_steward.FILING_ITEMS`, added by the
store's `filing_checks`; `task_branch enqueue` keeps its own copy as the backstop and calls the SAME code):

| # | Item | Passes when |
|---|---|---|
| 6 | `slice_scored` | the branch is inline (tech-lead pointer) or an engineer slice with a `slice-scores.ndjson` row. ONE resolver, `slice_score_gate.unscored`, shared with enqueue: a row matches when its slug or branch slug equals the REQUEST slug or the branch slug after stripping a trailing `-vN` on both sides (a rebased branch is re-pushed as `feat/<slug>-v2` in this harness: force-push is blocked), or its `sha` is the head. With no row, `request` WRITES one (see below) and the item passes; `request score={model, q:{Q1..Q7}, ...}` writes a JUDGED row instead; read-only `deliverable` writes nothing and reports `would_auto_score`. Only a failed write refuses (with `log_completion_calls`, the exact `dispatch_log_completion` call). Patch-id matching was left out: one `git patch-id` per ledger row per check, and slug/`-vN` covers the observed re-push path |
| 7 | `ac_test_trace` | `spec_trace.trace` (the enqueue's AC <-> test trace) is not BLOCKING; inconclusive is reported, not failed |

Audit of the other enqueue-time refusals (2026-12-11): `refusal_recurrence` (the andon) is NOT a requester item - it names
a refusal CLASS with no open fix across sessions and is the steward's to clear (requesters are never blocked by it);
`slice_scores_unreadable` surfaces at filing as item 6 UNMEASURED; `pending_ci` is item 5's own state; a pre-push hook
rejection of the queue push and a stale `request_head` that no longer resolves depend on the moment of the push and cannot
be judged earlier; `spike` branches were already refused at filing. Telemetry: every failing item is a gate event with
`stage=filing|enqueue` (`gate_alignment.record_event`); `gate_alignment.stage_split` (also in each refusal-backlog snapshot as
`delivery_refusals_by_stage`) gives the LATE-refusal rate = enqueue / (filing + enqueue), which should fall toward 0.

**The score row is written by construction, never remembered (owner, 2026-12-12).** "Agents never remember": five slices in one
day bounced at the steward for a missing `slice-scores.ndjson` row, each a round trip. An unscored engineer slice is now never
refused for it; `slice_score_gate.auto_score_now` writes a PROVISIONAL row at the FIRST of three moments that sees the slice:

| Moment | Where | `source` |
|---|---|---|
| the engineer hands back | SubagentStop hook `scripts/hooks/claude-slice-score-at-handback.py` (detached; runs `noctus.dev.slice_score_auto` on the branch the subagent pushed most) | `auto-at-handback` |
| the slice is filed | `release_steward request` (item 6) | `auto-at-filing` |
| the steward enqueues | `task_branch enqueue|integrate` (backstop) | `auto-at-enqueue` |

The row holds measured data only: tokens, tool uses, wall time, model and the handback text from the subagent transcript
(`slice_tokens.slice_measure`); commits, rework commits (`fixup!`/`squash!`/`Revert`/"rework"/"address review" subjects;
`first_pass` = none) and changed files (tests counted) from the branch diff; the red-evidence status when a handback text
exists. Every unmeasurable leg is named in `evidence`, never a zero. The rubric Q1..Q7 is the neutral default `null`
(unjudged): `q_weighted` is None, so a provisional row never moves `mean_q_weighted` - a made-up mid score would. A judged
row (`dispatch_log_completion score=...`, or `request score=...`) for the same slice SUPERSEDES it, `-vN` names folded
(`agent_metrics.supersede_provisional`, latest wins). Telemetry: `noctus.team.agent_metrics` returns `provenance {judged,
provisional, provisional_by_source, judged_ratio}` (and per-group judged/provisional counts; `by_week` shows a decay of judged
scoring); `auto-at-enqueue` rows count slices whose filing never ran. Only a failed write refuses: not measured is never green.

**One CI before `dev`: the queue's (owner, 2026-12-08).** A filing starts NO test run, on GitHub or locally; the steward enqueues it at once
and the merge queue's GitHub run on the composed tree is the only CI. Why: each delivery ran `test.yml` twice in sequence (median 24 + 19
min), and the queue's run is the one that cannot be dropped. Accepted cost: the branch run was red in 58 of 234 runs (2026-11-30..12-08),
and those reds now surface inside the queue (culprit attribution, bisect, ejection). Watch `release_steward action=verdicts`
(ejected vs landed per requester). For an early answer on your own branch, run one test command through `remote_test` (GitHub).

**Item 4 also carries `cli.py --help` (4b, folded in).** When the delivery's diff vs `origin/dev` includes `mcp/noctusai/cli.py`, the HEAD's
`cli.py --help` is run in the export (hermetic env, the head's seed packages; never the worktree) and a non-zero exit fails
item 4, naming the stderr tail. Why: argparse %-formats every help string, so a literal `%A` in a new `--help` text crashes the whole CLI and
every `cli.py --<flag>` gate with it (merge-loss-gate was ejected on exactly that, 2026-11-10; before this it was discipline in the
noc-steward skill). The result lists a `cli-help` artifact: `skipped: true` (and the detail says so) when the delivery does not touch
`cli.py`; when it runs, a `deliverable:cli-help` row (`pass`/`deny`) lands in the same gate-event sink as the other gates.

**Item 5 by GitHub CI (`gh-run:<id>`; the default 2026-11-16..12-08, now only judged when handed over).** The local CI-parity run needs a machine-wide heavy slot on a
shared 8 GB laptop and came back UNMEASURED or timed out on every filing, so the filing's test run moved to GitHub
(`tools/noctus/dev/ci_verdict.py`; the GitHub access is a Protocol seam: Real shells `gh`, Fake for tests). `validate_verdict_ref` judges the id against GitHub itself (this repo, workflow
`.github/workflows/test.yml`, FULL head sha, completed+success = green): not forgeable. A still-running run is item 5 PENDING
(`verdict: pending_ci`, detail `CI running: <url>`): the filing is accepted, and the guardian's pre-enqueue re-check
(`task_branch enqueue`) answers `pending_ci` - leave it queued for the next drain round, never a resync; a red run is `needs_resync`
naming the run URL. `run_scoped=true` keeps the local run as an explicit opt-in. Telemetry: each request event records `verdict_kind` (`gh-run` | `ci-parity`) and
`release_steward action=verdicts` reports `by_verdict_kind`.
A `gh-run:` verdict binds to the EXACT head, not to being 0-behind: item 2 already accepts a branch behind `origin/dev` when the
driver-aware `compose_merge` against CURRENT `origin/dev` is clean (the merge queue's CI then judges the composed tree), so a landing
elsewhere does not invalidate a green run. `needs_resync` remains only for (a) a conflicting composed merge (item 2 names the files)
or (b) the head moved since the run (item 5: the run's `head_sha` != the branch tip). Item 4 is judged at the head itself (it does not
depend on dev), so it is unaffected by dev moving. The merge queue's own CI still judges the composed tree.

**The local CI-parity path (`run_scoped=true`) runs what CI blocks on, in the environment CI has (D1, merge-queue run 42753204233).** Two things passed locally and
failed in CI: keepers that only WARN in pre-commit but BLOCK in CI (the mcp-first-scripts manifest rows, `check_gate_triad`'s
inventory row), and a test that passed only because `CLAUDE_CODE_SESSION_ID` was set. So:

- *The CI-blocking set is derived, never listed.* From the head's own CI definition: (a) every `cli.py --check-*` step of
  `.github/workflows/test.yml` that is not `continue-on-error` and needs no CI-resolved argument (`ci_blocking_flags`);
  (b) every test in `mcp/noctusai/tests/` that asserts a `check_*` keeper returns `[]` on the live tree, found by AST
  (`ci_keeper_test_ids`), PLUS every toolkit test that READS THE LIVE REPO TREE (`live_tree_test_ids`: a test naming a
  module-level `Path(__file__)...parents[n]` constant, so invariants like `assert not unmarked` over a tree walk are
  included), always when the diff is heavy; (c) **ONE selector (2026-11-12)**: the suites gate_sweep would select for the diff
  (`select_ci_suites` -> `gate_sweep._derive_scope` + `_build_gate_specs`: touched product/seed backend suites, the seed
  fan-out to provable consumers, `CONTRACT_OF` cross-product consumers, the toolkit tests that import a changed toolkit
  module, the replay/DB-guard suites). There is no second selector (`local_suites` is gone). Why: 185 verdicts, ONE ran a
  suite; every ejected entry (~12, ~25 of 37.8 red runner-hours, 2026-11-07..12) had a green verdict that ran none -
  e.g. a `merge_queue.py` change broke the guardian snapshot test and nothing selected it. What it cannot run is NAMED in
  the verdict (`skipped`): FE gates (no `node_modules`) and the FULL toolkit suite (a core toolkit file changed: CI shards
  it, 2h locally). **Wall-clock budget** (`NOC_ITEM5_SUITE_BUDGET_S`, default 1800s): suites not started when it is spent are
  listed and the verdict says `PARTIAL` - never silently trimmed. Scope is still `ci_scope.classify` over `origin/dev...head`.
  Earlier trade-off (owner 2026-11-11, full CI split = 2h04m locally) now applies only to the two named skips and the budget.
  **Toolkit wiring tests by name (2026-11-15):** a diff touching `cli.py` or a non-test `.py` under `mcp/noctusai/tools/noctus/`
  (where a `register()` wrapper lives) ALSO selects `test_toolkit_freshness*`, the CLI flag/parse tests (`test_cli_*`,
  `test_toolkit_cli*`) (`gate_sweep._mcp_wiring_tests`, derived from file names, never a hand list), merged into
  `mcp_toolkit_tests:scoped` (the module's own tests already come from its import/symbol scoping); when the full split is the
  selection a separate `mcp_toolkit_wiring` gate also carries the module's own `test_<stem>*` tests. The full toolkit split stays CI-only. Why: `enqueue-score-mq-migrations` added a `score` param to a
  `register()` wrapper without `toolkit_freshness._MAPPED_PARAMS`; no import graph points at that registry test, the scoped verdict
  selected "0 suites" and the queue ejected the batch. A seed-only diff selects none of these.
  **It judges the MERGE, not the head (2026-11-12):** the export is the tree of `git merge-tree --write-tree origin/dev <head>`
  (`merge_tree_sha`); a conflict is UNMEASURED. The verdict ref still binds the HEAD sha + head tree; the record adds `merge_tree`.
  The run holds ONE machine-wide heavy slot
  (`hw_admission.heavy_slot`; not admitted = `UNMEASURED`, never green). **Migration -> DB-guard edge (owner, 2026-11-11):** a
  diff touching `products/<p>/backend/migrations/*.sql` also runs `test_verify_db_guards.py` + that product's PGlite
  `*replay*` tests + the generic `test_migration_*` ones (`migration_guard_suite`). PGlite is linked from the source checkout only when
  `mcp/noctusai/node/package-lock.json` is byte-identical (`link_pglite`, now a thin call to the shared `node_toolchain.resolve`); otherwise `UNMEASURED`. **Gap, `NOC-REMEDIATE[scoped-green-fe-and-tooling]`:**
  FE vitest and the bespoke `tooling-tests` job stay CI-judged only - a branch steward touching a product FE or an MCP connector server
  (`mcp/<connector>/tests`) runs that suite itself before filing. **Follow-ups, out of this slice:** a Linux-container leg (BSD vs
  GNU `sed`, process start times, runner image) and `merge_buildable` against the queue tip (dev + `mq/*` refs ahead), not only dev.
  **Telemetry (2026-11-12):** every verdict record carries `suites_ran`, `tests_ran` (pytest-summary counts), `diff_scope`,
  `skipped`, `partial`, `warnings`; a heavy scope with 0 suites ran adds `WARNING: heavy diff scope but 0 suites ran`.
  `release_steward action=verdicts [since=]` (read-only; CLI `--release-steward verdicts`) JOINS verdict records to drain outcomes
  (request `verdict_ref`, else head sha, then the `ack ejected|landed`) and reports `false_green_rate` (green then ejected),
  the zero-suite split, and the rejection rate per requester - the number that says whether item 5 is honest.
  CI's "Prime hermetic state" step is replayed first (`ci_prime_flags`).
- *The env is scrubbed the way CI's is.* `hermetic_env`: OS basics only (`HERMETIC_BASE_ENV`) plus the toolkit job's own
  `env:` plus `CI=true`. Everything else (`CLAUDE_*`, `ANTHROPIC_*`, `OPENAI_*`, `SUPABASE_*`, `NOC*` ...) is absent, because it is
  absent on a runner.
- *The verdict is a RECORD, not a string.* `run_scoped=true` (`export_ci_parity_check`) APPENDS a record to the append-only
  store `~/.noctus/deliverable-verdicts.ndjson` (DI seam; `record_verdict`): the full head sha, the head tree, the `test.yml`
  blob, the interpreter, the flags and test ids it ran, and `ok`. It returns `ci-parity:<id>`. Item 5 accepts only that ref
  (`validate_verdict_ref`): it resolves the id, requires an EXACT full-sha (and tree) match, `ok=true` and the env-scrubbed /
  CI-keeper markers the run itself set. Free-form strings, short shas, another head's record and RED records are refused.
  (A local file is not tamper-proof against an agent with shell access; it closes the typed-string forgery and the
  stale-head reuse, which is what the contract is for.) Running takes minutes, so the branch steward runs it once and files the ref.
- `release_steward action=deliverable slug=<s> run_scoped=true` (CLI `--steward-run-scoped`) RUNS the CI-parity check
  (`export_ci_parity_check`) and its result carries the `ci-parity:<id>` ref to file with the request (also for a RED run, which then
  refuses as RED).
  The check runs in a **throwaway git checkout** of the export (`_git_init_export`: `git init` + one commit in the temp dir, global/system git
  config ignored; never the requester's worktree, never the real repository): CI runs in a checkout, `--stamp-seed-version` needs git
  and the keeper-mirror caches live under the git dir (first live use: "prime step failed" with only the banner as detail). A failing
  step reports its exit code and the last ~20 MEANINGFUL lines (`meaningful_tail`: ANSI, banner and INFO lines stripped); every red keeper flag
  carries its last error line. `request run_scoped=true` is never ignored: it runs this check on the branch head, files with the `ci-parity:<id>`
  it mints (red -> `needs_resync` via item 5; an UNMEASURED run -> `needs_resync` naming the reason) and refuses what it cannot honour
  (no runner configured, a multi-branch train: one record judges ONE head).
- *`run_scoped=true` at filing.* The request runs the check itself: under a wall-clock deadline (`NOCTUS_STEWARD_SCOPED_DEADLINE_S`, default 3600) with a progress line
  every minute on stderr. A crash, an overrun or an UNMEASURED run mints no record and the request is REFUSED (`ok:false`, CLI exit 1,
  failing `scoped_green`) - never filed on nothing.
- *Head semantics.* `deliverable` pins a head only when the caller passes `head_sha` explicitly; otherwise it judges the branch's CURRENT
  tip. "head moved since filing" is a `notes[]` entry, not a failure, and a stored `verdict_ref` is reused only when its record judged
  this very tip.
- *Refusals are counted by class.* `deliverable()` records one gate event per failing item (`gate=deliverable`, `source`=the refusal-class
  key when `gate_alignment.refusal_class` exists); the verdict record stores `failing_items` + `failing_tests`, plus `failure_excerpts` (per failing test, up to 20: its own pytest block, last 40 lines / 4000 chars, and its `short test summary` line), so a red that does not reproduce later is still diagnosable from the record alone (2026-12-04: a `test_prod_watchdog` load flake was not). `request` /
  `deliverable` return `recurrence[]` (`gate_alignment.refusal_recurrence`, 14 days) and print "class X has recurred N times across S
  sessions with no open fix branch" - both hooks are optional until the gate-alignment slice lands.

### Enqueue, cleanup and the pre-push hook

- **`task_branch action=enqueue` is a pure push**: `git push origin <sha>:refs/heads/mq/<slug>--<sha7>`, after `deliverable` passes.
  No checkout, merge, rebase, commit, stash or file write in any worktree; a failing branch returns `status=needs_resync`
  (exit 1) naming the items. `branch=` accepts the real branch (a docs- or fix-prefixed one, not only feat-prefixed); otherwise the slug resolves among the
  conventional prefixes and an ambiguous slug refuses. `scripts/hooks/pre-push` recognises exactly this push as the queue path
  (see `merge-queue.md` § 2a). The slug is validated with the request rule (`[A-Za-z0-9._/-]+`, no `..`). Right before its push
  enqueue writes an **attestation** `<git-common-dir>/noc-enqueue/<full sha>.json` (the `deliverable()` verdict, timestamp and the ONE
  fully-qualified queue `ref` it authorises); the hook's queue path requires a fresh (< 10 min) ok attestation for exactly that sha AND
  that ref, exactly ONE mq ref per push, and a bare full sha as the local side (`HEAD:`/branch forms are refused), so typing the
  refspec by hand cannot skip the contract. A `needs_resync` re-check or a rejected push REVOKES an earlier ok attestation.
  All refs are fully qualified (`refs/remotes/<remote>/<dev>`, `refs/heads/<branch>`): a branch or tag NAMED `origin/dev` or
  `feat/<slug>` cannot make the head read as dev, redirect what is pushed, or let cleanup delete unmerged work; the request's
  head is compared in full, never by a 7-char prefix.
- **`landed` / `integrate` auto-cleanup / `cleanup` never remove what is not the caller's**: a worktree claimed by another
  session that is not dead (`harness_claim_worktree`; `unknown` counts as live), a branch whose pointer has `role=steward`, or - on
  the AUTO path - a branch whose pointer session is another live/unknown session, is reported
  `cleanup: {status: skipped_owned, owner, reason}` and the landed verdict is unaffected. A steward (or the pointer's own session)
  may clean its branch with an explicit `cleanup`; the auto path never does. The auto path **fails closed**: if the pointer store
  was not fully readable (exception, or `origin/ledgers` unreadable and answered from the dev copy), or nothing says whose the
  worktree is (no pointer carrying a session and no claim by the caller: `source: no_pointer`), it skips the deletion with owner
  unknown. A corrupt or unreadable worktree-claims file counts as OWNED (`claims_unreadable`), never as "no claims", and claim
  writes take an flock. A DIRECT `cleanup` by a session that is not the branch pointer's also leaves a live/unknown pointer
  session's worktree alone; with the pointer's own session it keeps the old behaviour, and an unreadable pointer store on a direct
  cleanup still proceeds (an explicit act - the verdict is never failed over a pointer failure). The nested cleanup receives the exact branch and the checked worktree and refuses
  (`refused_branch_mismatch`) if the worktree holds a different branch. `dead` needs the recorded pid gone AND the heartbeat older than
  the TTL; every action re-records the caller's pid (`role_touch`), a stale pid alone is not dead.
- **What is and is not protected (honest G3).** `scripts/hooks/pre-push` refuses client-side pushes to `main`/`prod` (the sanctioned
  `release` tool sets the override). Server-side, GitHub ruleset **#26931674 `dev-no-rewind-no-delete`** is active on `refs/heads/dev`
  (rules: deletion + non_fast_forward; no bypass actors; created 2026-11-10 on the owner's decision): `dev` can be neither deleted nor
  rewound, but any session with write access can still fast-forward it, and the legacy `integrate` pushes `dev` by design (the
  queue-down fallback). The queue path is guarded by the attestation above, not by the server. **Phase 2 is awaiting_owner**: a dedicated
  queue identity (a GitHub App) as the ONLY bypass/push actor for `dev`; it needs the owner's decision and the repo-admin setting. Until
  then the attestation is a guard against accidents and a typed-refspec bypass, not against a session that deliberately writes the
  attestation or fast-forwards `dev` itself.
- **Guardian tool authorship (separation of duties; owner-approved 2026-11-10).** `check_guardian_tool_authorship` refuses a commit
  staging protected tooling while the committing session holds the live guardian lease. The protected set is DERIVED
  (`derive_guardian_protected_files`, AST import walk, never hand-listed): `release_steward.py` + `task_branch.py`, every
  `tools/noctus/dev` module either imports anywhere (lazy imports included), those modules' module-level transitive imports, plus the
  anchors `scripts/hooks/pre-push`, `scripts/hooks/claude-guard-release-steward.py`, `scripts/hooks/claude-guard-session-heartbeat.py`,
  `.github/workflows/merge-queue.yml`, `prod_consent.py`, `ship_consent.py`. `compliance.py` (the keeper registry every gate edits) is
  the one deliberate exemption (residual `NOC-REMEDIATE[guardian-keeper-self-edit]`: the guardian can still neuter the keeper via
  `compliance.py`, `scripts/hooks/pre-commit` and the `cli.py` dispatch until phase 2, the queue-only GitHub App push identity plus a
  CI-side authorship check). The keeper derives from HEAD UNION the index, never the working tree. The set is pinned as a snapshot in `test_check_guardian_tool_authorship.py`, so a new import is a test
  diff in review. If derivation fails the keeper fails CLOSED for the guardian (refuses) and records an `unmeasured` row.
- **Derived/CI-parity checks are sandboxed.** Items 4/5 (`export_derived_check`, `export_ci_parity_check`) run the delivery's own
  `cli.py`/tests with a throwaway HOME, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL` = an empty file, and every inherited `NOCTUS_*` key the CI
  job env does not declare DROPPED (derived via `ci_job_env`, no hand-kept list), so the guardian's real `~/.noctus` is never written; a sandbox that cannot be set up is
  UNMEASURED (fails). Residual: this is environmental, not a kernel FS sandbox (macOS has no unprivileged one) - a delivery hard-coding an
  absolute path can still write it; the export-from-`git archive` isolation and the branch steward's review cover that.
- **Heartbeat from a hook.** `scripts/hooks/claude-guard-session-heartbeat.py` (SessionStart + UserPromptSubmit) calls
  `StewardStore.role_touch(session_id, claude_pid)` so a quiet but alive session does not age toward `dead`. Advisory: always exit 0,
  fail open, ~1s deadline, at most once per 60s per session, an error telemetry row only. It refreshes the caller's OWN role rows
  (heartbeat + pid together, pid = nearest `claude` ancestor, else heartbeat only); it never touches the lease or other sessions' rows,
  so it cannot make a guardian whose pid changed pass the lease check, and `dead` still needs the pid gone AND the heartbeat past the TTL.
- Failures, takeover and prod consent (ejection -> `ejected{reason, conflict, url}` and requeue, 2 ejections -> `blocked_on_steward`;
  stale-guardian takeover that may only resume or roll back; one plan hash per deploy window) are the ratified spec and are
  tracked as follow-ups; this section records what is built.

## 7c · The handoff report: one structure, finished or not (owner, 2026-11-16)

The owner closes a session the moment it says "the steward will handle the rest", so the handoff message must carry everything the steward needs to finish the work without the requester's context. It also has to stay short, because the steward holds many of them at once. One message, these blocks in this order, one line per item, and a block left out means "none":

```
HANDOFF <session name> -> steward · state: FINISHED | UNFINISHED · closing: yes|no
DELIVERIES   <slug> <branch> <head sha> <worktree path> · verdict <gh-run:id|ci-parity:id> tested <sha> · <green|running|red|none>
ORDER        <slug> before <slug> (why) · independent: <slugs>
PROD         migrations <numbers> · owner consent typed in steward transcript: yes|no|n/a · deploy products <list> · post-land <e.g. /mcp reconnect>
NEXT STEPS   (UNFINISHED only) <step> · spec <file or 1-line> · done when <acceptance check>
STATE        what works now, what is half-done, the last thing tried and its result
ON RED       fix line: <worktree> · known traps <one line each>
CLEANUP      worktrees to remove after landing · memory files to absorb or delete · remote branches (owner deletes)
OWNER ASKS   open decisions only the owner can make
RESUME NOTE  <memory file> (the long form; the message is the index into it)
```

**The steward's side**, in order:
1. **Ack in one line**: name the runs it now watches. That ack is the requester's cue to stop its own watchers (§ 7b) and end.
2. **Register every run in the ONE feed** (§ 7b). No new watcher per handoff.
3. **The steward finishes handed work itself — finished or not (owner, 2026-11-17).** It adopts the handed worktree and does the NEXT STEPS / ON RED work directly or through its own subagents: merge `dev` in, resolve conflicts, regenerate derived files, fix the red, re-verify, re-enqueue. It does NOT ask the owner for permission to finish, and does NOT send the work to another session: every extra message pollutes a context. **One fence stays:** `check_guardian_tool_authorship` refuses a commit of NEW steward tooling by the lease holder (a merge of `dev` passes). On that refusal the steward stops that one item and lists it in its batched report; it never spoofs an identity, drops the lease or uses a carve-out to pass. The owner is told only: OWNER ASKS, prod consent the steward does not hold, and fence refusals.
4. **Close the loop after landing**: `landed`, prod cut if PROD says so, then CLEANUP. Remove the worktree (salvage-before-delete), absorb the resume note into its durable home and delete it (`noc-archive-absorb`), and list remote branches for the owner. Nothing handed off leaves an old worktree or a stale memory file behind.
5. **Report** to the owner LANDED / EJECTED / DEPLOYED per slug in one summary at the end of the pass. That summary is for the owner and is NOT the requester's notice: each requester is told at once, per event, never batched (§ 7d; owner feedback 2026-12-01, asked three times). A batched owner report must never delay a requester's notice (this line once told the steward to report everything in one batch, which contradicted the rule).

## 8c · Lessons that recur (the full append list lives in skill `noc-steward` § Lessons that recur)

- **A known false alarm with live evidence never re-blocks a cut.** `predeploy_check` may BLOCK on a check whose output the steward has already proven to be a harness or tooling defect (2026-11-15: `schema_drift` reported `missing_table:monica.*` for `nosnolimiar` - live had 25 tables in `nosnolimiar`, 0 in `monica`; two prod cuts stalled on re-measuring it). Then: record the live evidence (the query and its rows) in the shift memory, file the tooling fix on its own branch, and ship the cut. Do not keep re-measuring. Only a DIFFERENT output re-opens it; "still red" does not.
- **A `schema_drift` that lists ONLY tables created by migrations pending in this same cut is expected pre-state, not a block.** Predeploy runs before the cut's migrations are applied, so exactly those tables are absent live. Compare the `missing_table` list against the pending migrations (`migrate_product` dry-run, `earlier_pending`); anything outside that set is real drift and blocks.

## 7b · One watcher per GitHub run: handed to the steward means the requester stops watching (owner, 2026-11-16)

Every session shares ONE GitHub REST quota (5000/h per account). On 2026-11-16 it ran dry at ~20:50Z: every `gh` call in every session returned 403 for ~25 min, the merge-queue watch included. Part of the drain was the same run watched twice, by the requester and by the steward.

1. **Hand off with run ids.** A requester files the branch (`release_steward action=request`) or messages the steward with slug, head and `gh-run:<id>` for every run in flight.
2. **Stop your watchers.** Once the steward confirms it watches those runs, the requester stops its own watchers on them (`TaskStop` the background `gh` waits, stop Monitors). It does not keep a second watcher "to be sure". The steward reports red/LANDED/EJECTED back, so a second watcher only spends quota.
3. **The steward watches in one feed** (`steward_feed`, built into `--merge-queue watch`). A handoff is ONE registry append: `cli.py --steward-feed register --feed-slug S --feed-run ID --feed-sha FULLSHA [--feed-after SLUG]` (`--steward-feed pending` lists them). The same watch polls every registered run through the `ci_verdict` seam (conditional GET, never `gh run watch`; keeper `check_gh_calls_via_seam`), at most once per run per 120s (300s while `rate_remaining` < 500), and prints ONE greppable line per event: `RUN <slug> <run> -> success|failure|cancelled <sha> rate_remaining=<n>` (a red adds `jobs=` and `first=` from one log fetch), `ENQ <slug> -> queued|refused:<why>|needs_resync:<item>` (the lease is heartbeated right before each enqueue), `LANDED-RECORDED <slug> <dev sha>` (the feed runs `task_branch landed` itself), `MQ-SUPERSEDED` (a `conflict` ejection whose content is already on dev: `git cherry` or content-equal), plus `MQ-LEFT` / `MQ-BATCH` / `MQ-WATCH-ERROR`. `--merge-queue-idle-exit` prints `MQ-IDLE` and exits 0 when the queue is empty and nothing is registered-pending. Registry: `~/.noctus/steward-handed-runs.ndjson` (append-only; a `done` row closes a slug).
4. **Requester exceptions.** It reads a run once when it needs the log of a red run the steward reported, or when its own engineer is still iterating on that branch and the steward was told to hold it. In that case the engineer watches it and the steward does not.

Telemetry: `remote_run` rows carry `api_calls` + `rate_remaining_*` (`ci_verdict` seam). `gh api rate_limit` is free; check it before arming any watcher. Composes with § 7a.7 (handoff-and-end): a requester that has handed everything off ends its session.

## 7d · Outcome notices: the requester learns without anyone remembering (owner, 2026-12-09)

**Failure that made it mechanical.** Session 865d53be held 24 requests, every one `landed` by `auto-reconcile`, none ever `deployed`; lead-manual and the 2FA change were live from prod cut 9 (2026-12-08) and the requester knew only because it asked. The rule "message every requester at once" had been asked three times and lived only as an instruction. Triad (KB § PATTERNS/common/gate-methodology-sync.md), one change:

| Leg | What | Where |
|---|---|---|
| **Construction** | Every outcome goes through ONE function, `release_notices.record_outcome`, that writes the `ack` AND queues the requester's notice: manual `ack`, `auto_reconcile`, `reconcile`. `deploy_image` (confirmed run) calls `record_deploy_outcomes`: every `landed` request whose `products` include the deployed product and whose delivery is **inside the revision that was deployed** (landed dev sha an ancestor, else the steward's own landed detector with the prod sha as base) becomes `deployed` (prod sha) or, on `rolled_back`/`rollback_failed`, `deploy_failed` - but only for a request the RESTORED image does not already hold (one already live from an earlier deploy is recorded `deployed` at the restored sha, never FAILED; an unreadable restored revision is `unverified`). `up_to_date` records `deployed` too (the result carries the running revision). A multi-product request becomes `deployed` only when every product has (`deploy_part` events). A request with no products is final at `landed`. Unjudgeable containment is listed under `steward_notices.unverified`, never guessed. | `tools/noctus/dev/release_notices.py` · `deploy_image.py` (`steward_notices` on the payload) |
| **Delivery** | Every outcome writes its notice: ack, auto_reconcile, reconcile, withdraw, deploy_image. A manual `ack outcome=deployed|deploy_failed` REQUIRES `prod_sha=` (CLI `--steward-prod-sha`). Python cannot message another session (SendMessage is a model tool; there is no socket). So two pulls, one hook script `claude-guard-steward-notices.py`: **Stop** refuses to let the lease-holding steward end a turn while a notice is unsent, naming the requester's session and the exact line (map session to peer with `ListAgents`, `SendMessage`, then `release_steward action=notices op=sent slug=<slug>`); bounded to 5 blocks per notice and 48 h so a dead requester cannot hold it hostage; the block lists ONE message per requester, never one send per line. **SessionStart/UserPromptSubmit** injects the requester's own outcomes it has not SEEN as context (14 days) and marks them seen, which reaches an idle or offline requester. `sent` clears only the steward's obligation, never the requester's view: it attests an attempt, and a closed session received nothing (2026-12-09: a 201-line first-deploy backlog marked `sent` with slug='*' would otherwise have hidden every outcome from requesters that come back). An outcome for a request filed over 48 h earlier is **backlog**: queued for the requester's hook only, never a Stop obligation (a first deploy of a long-unshipped image records dozens of old requests at once). | `.claude/settings.json` |
| **Backstop** | `release_steward action=notices op=audit`: a request `landed` with products for over 6 h (`deadline_min=` overrides) whose product's prod image (latest `deployed`/`up_to_date` row of the deploys ledger) already contains it but has no `deployed` row. Names the fix. Unreadable revision/containment = `unmeasured`, neither green nor red. Run it in the daily-ops sweep and after any deploy done outside `deploy_image`. | `release_notices.deploy_audit` |
| **Telemetry** | `action=notices` (list) returns `latency_report`: seconds from outcome to sent/seen per outcome kind (median/max), notices still open, notices that expired never told. Hook firings land in `guard-events.ndjson` (guard `steward-notices`). | `release_notices.NoticeQueue.latency_report` |

**What still relies on a person:** the steward must actually SendMessage the line and run `op=sent` (the Stop hook forces it, it cannot do it); `sent` is attested, not verified; a deploy made outside `deploy_image` is caught only by the audit. **Never again answer a missed notice with a reminder: check the mechanism fired** (`action=notices`).

## 7e · Stale filing: a filed request cannot be left un-enqueued (owner, 2026-12-12)

**Failure that made it mechanical.** The steward read a filtered view of `inbox` and left 18 `queued_for_steward` requests from 4 sessions un-enqueued for hours: no refusal, no notice. Its stated fix, "I'll read the full list", was memory again (owner principle: a rule that depends on an agent remembering fails; build it into the tool). Triad, one change:

| Leg | What | Where |
|---|---|---|
| **Detection** | A request still `queued_for_steward` (not enqueued, acked, withdrawn, landed, ejected or `needs_resync`) whose wait exceeds the threshold (default 60 min, env `NOCTUS_STEWARD_STALE_FILING_MIN`) is STALE. The wait starts when it first entered the queue (`queued_since`: a re-filing does not reset it), restarts at the latest `ask`/`position`, and a `decision` after it entered the queue clears that revision. `inbox` AND `status` carry it as a top-level `stale_unenqueued[]` (slug, requester, age, `fix`) and lead `next` with `STALE:`; no view (`include_done`, a filtered read of `requests`) can drop it. | `release_notices.stale_unenqueued` / `flag_stale` · `StewardStore.stale_unenqueued` |
| **Backstop** | The steward's **Stop** hook (the same `claude-guard-steward-notices.py`) refuses to end the lease holder's turn while `stale_unenqueued` is non-empty, naming each slug and its fix: `task_branch action=enqueue` (a train for a multi-branch request), or `release_steward action=ask` (restarts the clock) / `action=decision` (final for the revision) with a reason. Not capped by the notice nag limit: ask/decision is always available, so the steward is never wedged. The read goes through the steward's own fold (no git), so hook and `inbox` agree. A failed read fails OPEN for this leg only, loudly (stderr + a guard `error` row); the notices leg still runs. | `.claude/settings.json` (Stop) |
| **Construction** | An enqueue IS the `enqueued` ack: `task_branch action=enqueue` confirm=True that pushes the queue ref acks the slug's open request itself (`train-<slug>` acks the multi-branch request `<slug>`), result key `request_ack`. A failed ack is reported there with the manual `ack` call, never hidden. | `task_branch._ack_enqueued` |
| **Requester** | The FIRST time a request goes stale, its requester gets one notice (`STALE <slug>: ...`, outcome `stale`, backlog-style: shown by the requester's own hook, not a relay the steward owes). A steward-filed request gets none. | `release_notices.flag_stale` |
| **Telemetry** | Every read with stale rows writes one `stale_unenqueued` row (count, newly stale, slugs, max age) to `release-steward.ndjson`: the per-drain count. Each newly stale row writes one `gate_alignment` event (gate `steward-notices`, class `stale-filing`); hook blocks land in `guard-events.ndjson` (`stale-filing: N`). | `release_steward._stale_filing_event` |

## 7f · The inbox drains itself; the manual drain is the fallback (owner, 2026-12-12)

**Failure.** 2026-12-12: the steward missed 10 filed requests for hours, because the inbox drained only when a session remembered to read it. Requests filed `deliverable` were then refused at enqueue for things filing never checked: no slice-scores row, a spec with no numbered acceptance criteria, a stale head after a re-filing. Owner: "most of these questions the queue stopped for could have being answered without me". Triad, one change:

| Leg | What | Where |
|---|---|---|
| **Construction: filing parity** | Filing runs every enqueue refusal that is knowable at filing: items 6 `slice_scored` and 7 `ac_test_trace` (`release_steward.FILING_ITEMS`, `filing_checks_default`, added by `merge_filing_items` at `request` and `deliverable`, same resolver as enqueue; item 6 auto-scores a provisional row and refuses only when that write fails, § 7e/slice-score-auto). `task_branch.ENQUEUE_REFUSALS` maps every class `_enqueue` refuses with to its filing twin (`filing:<item>`, or `filing:deliverable` for items 1-5) or to `exempt: <why>`. The production `filing_checks` default is `default_filing_checks` (it forwards `auto=`; the inline lambda it replaced raised TypeError on every production `request()`). | `task_branch.py` (`ENQUEUE_REFUSALS`) · `release_steward.py` · `slice_score_gate.py` |
| **Construction: auto-drain** | The lease holder's `--merge-queue watch` spawns ONE detached `cli.py --steward-feed autodrain --feed-confirm` pass at most every 60 s (`steward_feed.build_feed`, the only place the watch's hooks are wired; it also wires `autocut_fn`, § 10). A pass (`steward_autodrain.AutoDrain`): lease holder only; `queued_for_steward` requests, priority notes (`MQ-Priority` / "priority") first, then filing order; at most `merge_queue.DEFAULT_BATCH` per pass; re-reads each request (a re-filing skips it); heartbeats; ONE `task_branch enqueue confirm` (or `train` then one enqueue for `branches=[...]`), which re-runs the contract at the filed head. `queued` → the enqueue's own `enqueued` ack (§ 7e, `request_ack`), else acked here (never when the queued sha is not the filed head any more); a delivery refusal (`deliverable`, `slice_unscored`, `ac_test_trace`, `push_rejected`, train conflict) → ack `needs_resync` with the reason, which queues the requester's notice (§ 7d), and the pass STOPS; an infrastructure refusal stops without an ack (the next pass retries); `pending_ci` / `up_to_date` are skipped. An `--idle-exit` watch does not exit while the inbox holds work. Plan only: `--steward-feed autodrain` without `--feed-confirm`. | `steward_autodrain.py` · `steward_feed.py` · `merge_queue.watch_live` |
| **Backstop** | `tests/test_steward_auto_drain.py` collects every `refused=` class `_enqueue` and its module callees can return (AST, plus `slice_score_gate.REFUSAL`) and requires it in `ENQUEUE_REFUSALS`; each `filing:<item>` must name a `FILING_ITEMS` entry or `deliverable`, and every `FILING_ITEMS` entry must be some refusal's twin. A new enqueue refusal with no filing twin or reason fails the suite. Every non-ok return of `_enqueue` names its class. The CLI pass is steward-gated at the hook (`_CLI_GATES`). The § 7e Stop hook stays the backstop for a request the drain skipped. | test + `release_steward._CLI_GATES` |
| **Telemetry** | One `auto_drain` row in `release-steward.ndjson` per pass that judged or refused anything (empty passes write none, else ~1440 rows a day): `judged`, `enqueued`, `refused` [{slug, class, reason, notified}], `skipped`, `filing_to_enqueue_s` {slug: seconds from (re)filing to enqueue}, `max_filing_to_enqueue_s`. The watch prints `AUTO-DRAIN judged=… enqueued=…`, `AUTO-DRAIN-ENQ`, `AUTO-DRAIN-REFUSED`, `AUTO-DRAIN-SKIP`, `AUTO-DRAIN-HEAD-MOVED`, `AUTO-DRAIN-ERROR`. | `release-steward.ndjson` |

**What still relies on a person:** a refusal stops the pass until the requester re-files (by design: the first refusal is the signal); an `uncertain`/`unresolvable` request is left for the steward; the watch must be running. The manual drain (`release_steward action=inbox` + enqueue + `ack`) stays as the fallback when the watch is down.

## 10 · The risk-judged cut and the escalation rubric (owner, 2026-12-11)

**Why.** Landed -> deployed took a median 26.8 h (p90 106.8 h, 2-4 manual cuts a day) while the prod image builds in 10-15 min:
the wait was the owner's ask, not the machinery. The owner, 2026-12-11: *"not whatever, brother. but we have enough knowledge to
judge on the process... im not loosening the leash, im just impatient with rookie decisions freezing the process that is much
bigger. most of these questions the queue stopped for could have being answered without me."* So the leash gets a shape: a
range that is low-risk by construction reaches prod without the ask; everything else keeps the old rule.

**Triad (one change).**

| Leg | What | Where |
|---|---|---|
| **Construction** | `release_risk.classify`: a PURE function from the landed range `prod..<candidate>` (paths, added lines, commit metadata) to tier `auto` or `owner` with the reasons. `auto_cut` runs on the steward's tick: tier `auto` + a clean `predeploy_check` for every changed product => `bless` -> `promote` -> (when the prod build is green) `deploy_image` per changed product, whose auto-rollback is the net and whose `record_deploy_outcomes` queues the existing DEPLOYED notices. Tier `owner` HOLDS the range. | `tools/noctus/dev/release_risk.py` · `auto_cut.py` · `steward_feed.BackgroundAutoCut` (the watch's `autocut_fn`) |
| **Backstop** | Fail-closed everywhere: an unknown path, an unreadable catalog or range, an empty range, a missing predeploy result is `owner`. Bless picks its own target at confirm time, so a bless that lands a different sha than the one judged is never promoted (`AUTO-CUT-ABORTED`) and is re-judged from scratch next tick. Any failed deploy PAUSES the auto-cut until `--auto-cut resume`. Kill switch: `NOCTUS_AUTO_CUT=off` or the file `~/.noctus/auto-cut.off`. Only the lease-holding steward can run a confirm tick. | `auto_cut.AutoCut` |
| **Telemetry** | One `release-escalations.ndjson` row (`~/.noctus/`) per hold and per question taken to the owner, with its category and whether the rubric owns it (`rubric_owner`). `--release-escalation report` lists the questions the rubric says were NOT the owner's. | `release_escalations.py` · MCP `noctus.dev.release_escalation` |

**What makes a range `owner`** (reason code -> rubric category; each path set is derived from its catalog where one exists):

| Reason | Trigger | Derived from |
|---|---|---|
| `migration` | a migration file added/changed/deleted in an AWAKE product | `migrations/*.sql` shape (the one `release_steward` + `access_tier_guard` use) |
| `exposure_surface` | prod compose, tunnel ingress, `build-and-push.sh` | `compliance._PROD_COMPOSE_REL/_PROD_INGRESS_REL/_PROD_BUILD_PUSH_REL` |
| `access_tier_registry` | the access-tier registry, its baselines, `deploy/consent/` | `access_tiers.REGISTRY_REL` |
| `new_route` | an added route decorator or `include_router` in backend code | `access_tier_guard._ROUTE_RE` (tier changes live in the registry path above) |
| `money` / `auth_legal` / `outbound_messages` | billing, credits, checkout, wallet...; auth, SSO, RLS, consent, legal...; WhatsApp, email, notifications... (non-test, non-doc paths) | the one hand list, in `release_risk.py` (no catalog names "money paths"; conservative on purpose) |
| `data_deletion` | an added `.delete(` / `DELETE FROM` / `DROP` / `TRUNCATE` / `rmtree` in backend code | added lines of the diff |
| `infra_config` | `deploy/`, `.github/`, compose, Dockerfiles, `.env*`, `scripts/infra/` | path shape |
| `commit_marked_owner` | a `Release-Tier: owner` trailer (any author can set it) or a breaking-change mark | commit metadata |
| `unclassified` | a path no rule knows, an unreadable catalog/range, an empty range | fail-closed |
| `predeploy_not_clean` | `predeploy_check` is not `ready` for a changed product (unmeasured counts) | `auto_cut.decide` |

Asleep products (not in `deploy/fleet/active-scope.txt`) are skipped: zero work, no image. The changed products come from
`ci_scope.classify` (a `seed/` change rebuilds every product in `build-scope.txt`). A docs/tests/tooling-only range is `auto` with
no image to deploy.

**Held ranges, and main being linear.** `main` is linear and `promote` ships ALL of `prod..main`, so one `owner` commit holds every
commit behind it. The hold is NOT reordered around (no prefix cut, no cherry-picking past it): the held line says so
(`main is linear: N later auto-tier commit(s) wait behind <sha> (history is not reordered)`). It goes, one line per distinct hold,
to the steward watch (`AUTO-CUT-HELD ...`), `release_steward action=inbox` (`auto_cut_held`) and the owner digest ("Held for
you"); a hold also writes one escalation row. The owner's ask releases it exactly as before (`bless` -> `promote` -> `deploy_image`).

**Cadence.** At most one cut per 30 min; commits landing meanwhile batch into the next cut. A tick is two-phase (the image is
built by CI after `promote`): `idle -> cut (bless + promote) -> building -> deploy changed products -> idle`; a build that is red
or over 90 min pauses. The watch runs the tick as a detached child every 5 min (`steward_feed.real_autocut_fn`); `cli.py
--auto-cut tick [--auto-cut-confirm]` runs it by hand (dry unless confirm).

**Escalation rubric: whose question is it?** The OWNER's: **money** (prices, billing, credits, checkout), **prod schema/data**
(migrations, deleting or rewriting user data), **messages to people** (WhatsApp/email behaviour), **new exposure surfaces**
(a route tier, a new public route, a new product on the fleet), **legal/consent** (auth, consent, terms, privacy), **product
scope** (what the product should do). EVERYTHING ELSE is the steward's or the agent's, decided from evidence, policy or precedent,
logged with `noctus.dev.decision_log` (tier `notify`), and it never stalls the queue: which of two equivalent fixes, whether a
red is a flake, which order to land in, how to word a notice, whether a test is redundant, a rebase conflict in derived files.
**Every time you do take a question to the owner, record it first**: `release_steward action=ask ...` and
`python mcp/noctusai/cli.py --release-escalation record --escalation-category <money|prod_schema_data|messages_to_people|new_exposure_surface|legal_consent|product_scope|other> --escalation-summary "<one line>" [--escalation-slug <slug>]`.
`other` is allowed on purpose: it is the signal. Review with `--release-escalation report`: each `not_rubric_questions` row is a
question the steward should have decided itself, or evidence the rubric is missing a category.

**What still relies on a person.** The owner's kill switch and `resume`; the rubric categories are judgement calls (`other` exists so
a miss is visible, not hidden); the keyword families are conservative by design (a false `owner` costs a held cut, a false `auto` a
prod incident). Prod-exposure registration of a NEW product stays the owner's decision, unchanged (`prod-exposure-consent.md`).

## 9 · Related

`KB § PATTERNS/devops/merge-queue.md` (the queue this role feeds; §4 session
rules) · `KB § PATTERNS/devops/hardware-admission-budget.md` (the machine-wide
flock-lease pattern this reuses) · `KB § PATTERNS/devops/ship-consent-riders.md`
§ Concurrent sessions · § The standing ask (2026-12-11) · `KB § PATTERNS/common/self-branching-mode.md` ·
`KB § PATTERNS/common/gate-methodology-sync.md` · `KB § PATTERNS/common/orchestration-family-index.md` ·
`KB § PATTERNS/architect/orchestration-craft-canon.md` (session↔session peer protocol) ·
skills `noc-ship` · `noc-self-branch` · `noc-branch-dispatch`.
