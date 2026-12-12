# Self-branching mode — per-task worktree isolation for peer terminal-agents

> **Front-door.** The *solo* mode of the unified [[branching]] methodology (the §0 primitive at scale = 1). Read [[branching]] first for the decision spine, the worktree-sensitivity map, the known-errors bump catalog, and the §4.5 **branch-tree tracking layer** ([[branch-tree-tracking]] — create+push your branch-pointer right BEFORE you self-branch, then update+push it on every commit; never skip); this doc is the solo-mode depth.

> **One-liner.** When a terminal-agent is assigned a **writing** task, it **self-isolates** by default: do the work in a per-task `git worktree` forked from `origin/dev`, integrate straight to `origin/dev`, tear the worktree down, return to idle — **without ever switching the shared primary checkout's branch out from under a sibling**. Automatic (no "branch this" keyword), one `noctus.dev.task_branch` lifecycle call per stage.
>
> **The governing frame.** In a multi-terminal world (N agents in N terminals on the **same workspace/checkout** — e.g. several terminals in one Antigravity window) there is **no single architect on top**. Every terminal-agent is a **peer**, and a peer **cannot cheaply know whether a sibling is active in the same checkout**. So the safe default is **assume peers always exist ⇒ self-isolate every writing task**. This is the *unconditional* generalization of [[branching-and-merging]] §9a (which isolates only *when* a second agent is known active). Born 2026-05-24 (user: *"every task i ask you to do, you branch yourself on a branch separate from dev … after finalizing and pushing the branch to dev, agents switch back to dev and await for next branch dispatch"*).

---

## 0. The absolute rule — NEVER work directly on `dev` (non-negotiable, user mandate 2026-05-25)

**Every agent — dispatched or inline, team or individual, "main session" or peer — works on its OWN branch off `dev`, and NEVER does work directly on the `dev` branch / primary `dev` checkout.** Working on `dev` is *prohibited*. The primary `dev` checkout is a **clean, idle integration anchor only** (a fetch/rebase target) — never a workspace for edits.

- The FIRST action on ANY assigned task that will produce changes is to self-branch: `git worktree add .claude/worktrees/<slug> -b feat/<slug> origin/dev` (or `noctus.dev.task_branch action=start`), then work THERE. The `.claude/worktrees` model is proven — there is no reason to ever edit `dev` directly.
- Binds **inline** work too: "inline" = *no dispatch*, NOT *work on dev*. A tiny inline writing task STILL branches (§1).
- **Nobody is exempt** — dispatched engineers, agent teams, and the orchestrator/"main" session itself all branch.
- `dev` is touched ONLY at integration, and only as a **ref** (rebase-onto-latest → FF-push from the worktree, §5b) — never by editing the `dev` checkout.
- Reads / pure conversation may stay on `dev` (they produce no changes); the instant a task writes, it branches.

**Why (the mandate's root):** work done directly on `dev` is the collision source — a peer's uncommitted work on the primary `dev` checkout makes the tree "hot," and any cross-tree tool then collides (§5b). Banning work-on-`dev` removes the precondition entirely. This makes the long-standing self-branching default a hard prohibition: no exceptions, no "just this once on dev."

---

## 1. The trigger — write-vs-read (NOT size)

The trigger axis is **"will this task produce committable changes?"** — *not* task size.

| Task class | Mode |
|---|---|
| **Writing** — edits code / docs / config (any size, even 1 line) | **Self-branch** — always. The driver is **collision-safety across terminals**, not effort: even a 1-line edit collides if two agents share one checkout. |
| **Read-only / conversational** — "explain X", "what does Y do", design/architecture discussion, a pure query | **Stay on `dev`** — no branch. Branching for a read is pure overhead. |

> **⚠ Distinct axis from the [[branching-and-merging]] §18.2.1 inline cutoff.** The inline cutoff is **size-based** (`<100 LoC ∧ <3 files` ⇒ architect does it *without dispatching a subagent*). Self-branching is **binary on write-vs-read** and is **orthogonal**: a tiny inline writing task **still self-branches** (it's collision-safety, not dispatch economics). Do **not** reuse the word "inline" for this mode — `inline` = "no dispatch"; this is "self-isolate." Two different decisions.

---

## 2. Why a shared checkout *forces* worktrees (the physics)

A single git working directory has exactly **one `HEAD`** — one branch checked out at a time. N agents sharing one checkout **cannot** each be on their own branch: the moment agent B runs `git switch B`, agent A's files on disk become B's — A's work vanishes mid-flight. That is the literal [[branching-and-merging]] §9a *"2-days-of-chaos"* failure. So the mode's substrate is **mandatory**:

- **`git worktree`** — one `.git` object store, N separate working dirs each with its own `HEAD`/branch. Cheap, shares objects. **This is what self-branching uses.** Worktrees live under `.claude/worktrees/<slug>` (gitignored; bulk-swept by [[storage-hygiene]] / `noctus.dev.cleanup_stale_worktrees`).
- *(separate clones — heavier; coordinate via `origin/dev` only. Not the default.)*

The shared primary checkout **stays on `dev`** as the idle baseline; active work never happens *in* it.

---

## 3. Branch model + the engineer/peer boundary

Self-branching sits **on top of** the sacred-`main` model ([[branching-and-merging]] §0) — it changes *who isolates and when*, not the branch roles.

- **`main` / `prod` are off-limits** to everyday work entirely; they move only via the consent-gated `dev→main` (bless) + `main→prod` (promote) gates (`noctus.dev.release`).
- **Engineers** (dispatched subagents) **commit/stage ONLY on their own worker branch** — they **never merge, switch, or touch `dev`, `main`, OR `prod`.** All integration is the architect's job. *(The `prod` clause was previously implicit — made explicit 2026-05-24 alongside this mode.)*
- **A peer terminal-agent in self-branching mode acts as the architect of its own task** — so it MAY integrate *its own* worktree branch to `dev` (`integrate` below). If a peer-agent itself **dispatches** engineers for a sub-task, those engineers stay on their own sub-branches and the peer-agent (as their architect) integrates — the model **nests** cleanly.

So integration to `dev` is done by an **architect** — either the lone architect of a dispatch, or a peer-agent-as-its-own-architect. Engineers never push anywhere.

---

## 4. The lifecycle — `noctus.dev.task_branch`

> **Isolated agent worktree = already your worktree (2026-12-05).** A subagent run with harness `isolation: worktree` works in `.claude/worktrees/agent-<id>` on `worktree-agent-<id>`. Call `action="start" slug=<slug> worktree_path=<your pwd> confirm=True`: the tool then RENAMES that branch to `feat/<slug>` in place (pointer claimed, gate event `task-branch-isolated-start`) and creates NO second worktree. The second worktree used to hold the local `feat/<slug>` at the dev tip while the agent pushed from its own — the stale local ref behind 4 false `landed` acks / 3 false enqueue `up_to_date` (reconcile now judges the request's head; see `release-steward.md`). Without `worktree_path` the tool cannot know your cwd and behaves as before.

Four actions. Writes are **DRY-RUN by default → `confirm=True` executes**; `status` is always read-only. (The agent passes `confirm=True` itself when ready — the gate is a safety review point, not user friction.)

```
# on a WRITING task assignment (automatic — no keyword needed):
noctus.dev.task_branch action="start" slug="<task-slug>" confirm=True
#   → git fetch origin
#   → git worktree add .claude/worktrees/<slug> -b feat/<slug> origin/dev
#   → cd .claude/worktrees/<slug>   ← the agent works HERE, isolated

# ... do the work; commit on feat/<slug> (explicit-path git add, own files only) ...

noctus.dev.task_branch action="enqueue" slug="<task-slug>" confirm=True   # THE DEFAULT (2026-11-05)
#   → fetch → rebase onto origin/dev → migration renumber, doc-staleness, KB counts, pre-push keepers
#   → push HEAD → refs/heads/mq/<slug>--<sha7>   (NOT dev; NO local merged-tip gates)
#   → the CI merge queue composes it onto dev (+ queue ahead), runs Tests & Build on GitHub
#     runners, lands it green / bisects a red batch / ejects with the reason (KB § PATTERNS/devops/merge-queue.md)
noctus.dev.task_branch action="landed" slug="<task-slug>" confirm=True
#   → reads the `merge-queue` commit status; once landed: pointer, primary FF, auto-cleanup

# FALLBACK only when GitHub Actions is down (local gates, direct push):
noctus.dev.task_branch action="integrate" slug="<task-slug>" confirm=True
#   → fetch → rebase onto origin/dev → FF-push HEAD → origin/dev
#   → on the concurrent-push race (non-FF): fetch, rebase, RETRY (≤5)
#   → on a rebase CONFLICT: abort (worktree restored clean) + surface loudly — never auto-resolve

noctus.dev.task_branch action="cleanup" slug="<task-slug>" confirm=True
#   → learn-before-delete (KB § storage-hygiene § 2.3): surfaces the learnings-extraction checkpoint
#     + sequences a mole worktree-sweep (no salvage row: the branch is merged, origin/dev recovers it —
#     2026-09-24), THEN
#   → git worktree remove (refuses if dirty — no --force) → prune → git branch -d feat/<slug> (merged-only)
#   → agent idle on the dev baseline; next writing task re-fetches + re-branches
#   ⚠️ Tear down ONLY via this tool (or mole sweep / cleanup_stale_worktrees) — a bare hand-typed
#     `git worktree remove` skips all three salvage legs (lost learnings + lost recovery pointer).

noctus.dev.task_branch action="status"   # read-only: active self-branch worktrees + ahead/behind vs origin/dev
```

This realizes the user's `dev → branch.commit/push → dev` lifecycle, done collision-safely.

### 4.1 The integrate mechanic — `origin/dev` is the only integration site

Under one shared checkout the primary tree must **never** be the integration site (switching its `HEAD` is the collision). So the worktree integrates **straight to `origin/dev`**, never touching the shared local `HEAD`:

```
git fetch origin
git rebase origin/dev          # replay my task commits on the latest tip   (in the worktree)
git push origin HEAD:refs/heads/dev   # FF-push my commits straight to remote dev
  └─ rejected (a peer FF'd dev first)? → fetch; rebase origin/dev; retry
```

This is **exactly [[branching-and-merging]] §10.2 Option A** with `dev` substituted for the integration ref. The concurrent-push race **self-heals** via fetch→rebase→retry (standard distributed-git). Pushing only the task branch's own commits respects *commit-only-your-own-work* (the branch forked from `origin/dev`, so it carries nothing but this task's work). **Pushes only ever target `dev`** — the tool refuses any refspec to `main`/`prod` by construction.

### 4.2 Safety (the tool enforces, tests assert)
- Safe git allowlist; **no banned token** (`reset`/`checkout`/`switch`/`restore`/`clean`/`merge`/`--force`/`--force-with-lease`/`-f`/`-D`) ⇒ can't force, reset, rewrite history, or switch the primary checkout.
- **Dev-only push boundary** — every push dst MUST be `dev`; main/prod refused structurally; `NOCTUS_ALLOW_MAIN_PUSH` never set (this tool can't reach the sacred lines).
- `cleanup` refuses a **dirty** worktree (no `--force`) ∧ refuses an **unmerged** branch (`-d` not `-D`) ⇒ never silently drops unintegrated work. "Merged" is ancestry OR content: a branch the merge queue rebased before landing (new shas, every patch-id on `origin/dev`, or an empty trial merge) counts as merged and is deleted with a proven-safe `-D`; `landed` uses the same proof and refuses, worktree untouched, naming `missing_commits` when content is genuinely absent.
- `cleanup` **learns before deleting**: surfaces the learnings checkpoint + sequences a mole worktree-sweep ⇒ a precise teardown can no longer silently lose the worktree's durable knowledge. It writes **no** salvage row since 2026-09-24 — it only ever deletes a branch already merged into `origin/dev`, which is itself the recovery pointer; those rows were 373 `chore(salvage)` dev commits of noise (`KB § PATTERNS/common/ledger-store.md`).
- Rebase conflict ⇒ **abort + surface** (no silent auto-resolve, no half-rebase left behind).

---

## 5. Multi-terminal / Antigravity note

Each peer-agent's edits land **on disk in its worktree** (`.claude/worktrees/<slug>/…`), not in the primary tree the IDE editor shows. Trade-off: the user won't *see* a peer-agent's edits live in the primary editor unless they open the worktree dir — but the work is correct and lands on `dev` at integrate. This is the price of collision-safety under a shared checkout; it is the right default (the alternative — editing the shared tree — is the §9a hazard).

---

## 5a. Verifying builds/tests in a fresh worktree (the env recipe)

**🔴 2026-09-17 — `wire_env` now DEFAULTS TO TRUE on `task_branch action='start'`.** Four independent incidents hit the SAME false-red in one session — two frontend engineers reading `tsc --noEmit` noise as real drift, `predeploy_check` reading a missing local install as a blocked deploy, and the MCP toolkit's own pytest suite reading missing `ts-morph` as a detector regression — all because `node_modules/` is gitignored and a bare `task_branch action=start` never wired it in. A fresh worktree must come ready to run gates **by construction**, not by the caller remembering `wire_env=True`. Nothing below changes: pass `wire_env=False` to opt OUT (e.g. a doc-only slice where the symlink pass is pure overhead); a worktree forked some other way (a bare `git worktree add`) still needs the manual recipe or a follow-up `task_branch action=start` call. The `@noctusai/*` re-points are now **DERIVED** from each product's own `package.json` `file:` deps (`_derive_product_repoints` in `task_branch.py`), not a hand-maintained fleet-wide pair — see the module for the fallback when a `package.json` is absent/malformed. Every node-toolchain-dependent gate (`frontend_build` in `noctus.dev.predeploy_check`, the lying-loading-state Mode-B scan) also now self-diagnoses a missing `node_modules` via the shared `mcp/noctusai/node_env.node_deps_ready()` predicate BEFORE shelling into vite/node, so a worktree wired some OTHER way than `task_branch` (a bare `git worktree add`) still reads as "environment not provisioned" instead of a raw vendor error.

**🔴 2026-10-10 — a worktree's `.env` is SCRUBBED, never the primary's.** `wire_env` used to symlink the primary `.env` into every worktree, production service-role key included. The seed's `ProductSettings.env_file` and Vite's `envDir` both read the tree-root `.env`, so on 2026-10-09 a social-wiring test run from a worktree read real credentials and wrote into production. `gate_subprocess_env` only scrubbed the gate's environment; the product read the file.

The worktree now gets a generated `.env` (`env_bootstrap.render_scrubbed_dotenv`):
- **`VITE_*` keys only.** That's the frontend's build-time config, public by construction, so the SPA still boots. A `VITE_` value that looks like a credential is dropped too.
- **The backend runs exactly as in CI, with no `.env`.** Measured: a merely non-secret `REDIS_URL` flips every product into shared-Redis session mode, which then demands an encryption key; `SENTRY_DSN` would ship test errors to production; `SUPABASE_URL` trips the seed's live-DB pytest guard (`noctusai_lib.testing.live_db_guard`, noc-2 — the complementary second layer).
- **The toolkit is unaffected.** `env_bootstrap.load_repo_env` reads the primary `.env` by path.
- **One classifier.** `is_secret_entry` holds the secret rule: by name, token shape, or credentialed URL.
- **Migration.** A pre-existing symlink is replaced on the next `wire_env`, and the SessionStart sweep converts any remaining one (`cli.py --scrub-worktree-dotenvs`). A real file without the scrub marker is someone's own and is left alone.

**2026-11-15 — hooks run the PRIMARY's toolkit, judging the worktree (CI-refusal inventory class 15a, ~144 hits: stale or invented CLI flags).** `scripts/hooks/pre-commit` and `pre-push` used to run the WORKTREE's own `mcp/noctusai/cli.py`, so a branch cut before a flag landed - or one carrying a broken `cli.py` - ran stale or broken hook logic on its own commit. They now resolve the primary checkout from `git rev-parse --git-common-dir`, run ITS `cli.py`, and pass `--worktree-path <the worktree>` on every hooked call (`cli.py` rebinds `settings.REPO_ROOT` before any tool imports, so each keeper reads the worktree's tree; `test_pre_push_toolkit_and_pointer.py` audits every call site, derived from the hook files). The one named exception: a change that needs its own toolkit (the commit that introduces a flag the hook then calls) sets `NOCTUS_HOOK_OWN_TOOLKIT=<reason, 10+ chars>`; every use is printed. The same hook also writes the branch pointer by construction (`KB § PATTERNS/architect/branch-tree-tracking.md` §5). Consequence: a hook can only call a flag the PRIMARY already has - land the flag, then the hook call. **Data vs logic (2026-11-19):** `check_migration_guard_has_probe` reads the probe-registry DATA (`REGISTERED_GUARD_NAMES` from the judged tree's `verify_db_guards.py`, read as DATA with `ast`, never executed - importing it would run branch code inside the keeper) while the keeper LOGIC stays the primary's - so a branch adding a `GuardProbe` for its own migration passes without `NOCTUS_HOOK_OWN_TOOLKIT`, yet cannot weaken the keeper by editing it. Literal `guard_name=` keywords are unioned with the primary set; non-literal names stay unregistered (flagged); an unparseable file falls back to the primary set with a warning. Test: `test_guard_probe_registry_from_judged_tree.py`.

**2026-11-10 — `wire_env` also links the primary's toolkit venv.** `scripts/hooks/pre-push` runs its keepers with the worktree's own toolkit venv (`.venv/bin/python` under `mcp/noctusai`); a fresh worktree has none (gitignored), so every keeper printed "SKIPPED - no toolkit venv (unmeasurable, not a pass)" and the push was judged by nothing. Same rules as `node_modules`: whole-dir symlink, a real `.venv` in the worktree is never clobbered, reported in `wired`/`skipped`, dry-run honoured; a primary with no `.venv` reports the exact command to create it (a `python3 -m venv .venv` plus a `pip install -r requirements.txt` inside the primary's `mcp/noctusai`).

**2026-12-11 — co-change claims at start.** A file a slice's commit keeper will DEMAND is claimed with the slice, never discovered at commit: `task_branch.CO_CHANGE_RULES` (today: a `paths` entry under `products/*/backend/migrations/`, or a brief that says migration, also claims `mcp/noctusai/tools/noctus/dev/verify_db_guards.py`, where `check_migration_guard_has_probe` requires a new trigger/CHECK/UNIQUE guard's probe). The start result lists them under `co_change` (path, trigger, why); the keeper stays the backstop. Add a rule there when a keeper refuses a file outside the claimed paths at N≥2.

**2026-10-09 — the per-product overlay is SCOPED.** Wiring every product cost ~5,865 symlinks per worktree (46,920 across 8 live worktrees) for slices that touched one product or none. `task_branch action='start'` now overlays `node_modules` only for products named by a `paths` entry under `products/<slug>/` (~200–490 links each); no product paths ⇒ no product overlay (`.env`, the toolkit and seed `node_modules` are still wired). `wire_products=[slugs]` overrides the derivation, `['*']` restores wire-everything (e.g. a seed-frontend slice that builds every consumer). Every product left out is reported in `skipped` with the exact opt-in — never silent. **So: a frontend slice must pass its `paths`** (it should anyway — they fill the branch-tree pointer). Gate: `test_wire_env_link_budget_does_not_regress` (`mcp/noctusai/tests/test_task_branch.py`).

A fresh worktree is a clean git checkout — `node_modules/`, `.venv/`, and seed-version stamps are **gitignored, so they are ABSENT**. `noctus.dev.vite_build`/`noctus.dev.pytest` (MCP) run against the **primary** tree, not the worktree — so to verify *your worktree's* changes before integrate, wire the env in (all gitignored ⇒ never staged). The manual recipe below is the FALLBACK for a worktree that wasn't forked via `task_branch action='start'`:

**Frontend (vite build / vitest):** symlink the PRIMARY's per-package `node_modules` into the worktree, then **re-point the `file:` local deps to the WORKTREE copies** so your lib edits are seen:
```
PRIMARY=/Users/rapha/Documents/repository/NoctusAI/noctusai ; WT=$PRIMARY/.claude/worktrees/<slug>
ln -sfn "$PRIMARY/products/<slug>/frontend/node_modules" "$WT/products/<slug>/frontend/node_modules"
ln -sfn "$PRIMARY/seed/lib/frontend/node_modules"        "$WT/seed/lib/frontend/node_modules"
ln -sfn "$PRIMARY/seed/framework/frontend/node_modules"  "$WT/seed/framework/frontend/node_modules"
ln -sfn "$WT/seed/lib/frontend"       "$WT/products/<slug>/frontend/node_modules/@noctusai/lib"
ln -sfn "$WT/seed/framework/frontend" "$WT/products/<slug>/frontend/node_modules/@noctusai/seed"
( cd "$WT/products/<slug>/frontend" && npx vite build )   # the product-FE CI gate (esbuild — compiles, no typecheck)
```
The `@noctusai/{lib,seed}` re-point is the crux: the symlinked `node_modules/@noctusai/lib` otherwise points at the PRIMARY lib, so your worktree lib changes are invisible to the build.

**Backend (pytest):** the seed backend has no per-product venv; use the PRIMARY root `./venv` (it carries the deps) + put the framework + lib on `PYTHONPATH` (conftest only adds the lib):
```
PYTHONPATH="$WT/seed/framework/backend:$WT/seed/lib/backend" "$PRIMARY/venv/bin/python" -m pytest products/<slug>/backend/tests/ -q
```
MCP-toolkit tests: `"$PRIMARY/mcp/noctusai/.venv/bin/python" -m pytest tests/ -q` run from `$WT/mcp/noctusai` (cwd selects the worktree's files).

**Known worktree-env caveats (codified breadcrumbs):** (a) the lib's *vitest render* tests dual-React-fail in a symlinked worktree — pre-existing, **not CI-gated** (lib CI gate is `tsc`); see [[reference_lib_frontend_vitest_render_harness_gap]]. (b) Seed-version-stamp critical false-positives in compliance scans (stamp gitignored/absent) — scope the scan or copy the stamp. (c) `noctus.dev.scan_wiring` may not be live as an MCP tool in a long-running session (no CLI flag yet); call the pure `analyze_*`/`scan_wiring()` functions directly. **Fallback when env-wiring is too fragile: author in the worktree, let the architect build-verify on the primary at integrate** (the documented verify-on-integrate path). **Automated, by default:** `noctus.dev.task_branch action=start` now auto-wires this recipe AFTER the worktree exists — no `wire_env=True` needed. It symlinks the PRIMARY tree's per-package `node_modules` in + re-points each product frontend's `@noctusai/*` deps (DERIVED from that product's own `package.json` — `_derive_product_repoints`, not a hand-maintained pair) at the WORKTREE's seed copies, reports `wired`/`skipped`, honors dry-run (reports `would_wire` without `confirm`), and is best-effort (missing primary `node_modules` — the reason NAMES the exact `npm install` to run — / a real `node_modules` already in the worktree are reported in `skipped`, never clobbered). All target paths are gitignored ⇒ never staged. Pass `wire_env=False` to opt out.

**Dependency changes in a wired worktree use `npm install --package-lock-only` (2026-09-23, feat/website-docs-viewer).** A wired worktree's per-package `node_modules` entries (whole scoped folders like `@vitest/` included) are symlinks into the PRIMARY, so a plain `npm install`/`ci`/`add`/`update` writes THROUGH them and breaks the primary's install (seen: primary `products/core/frontend` vitest, `Cannot find package '@vitest/utils'`). `--package-lock-only` edits `package.json` + the lockfile and never touches `node_modules`; run the real install on the primary at integrate. Mechanical guard: `decide_wired_worktree_npm` in `primary_write_guard.py`, chained into the PreToolUse hook `scripts/hooks/claude-guard-primary-write.py`, refuses a node_modules-mutating `npm` call whose package dir (cwd / `cd` / `--prefix`) is a wired worktree and lacks `--package-lock-only`. A hook was picked over an `.npmrc` (npm has no refuse-install switch) or a README marker (advisory; nobody reads it mid-command); fails open like its siblings.

**Primary-contamination fix (2026-07-16 bug, closed 2026-07-20).** The
observable contract above is unchanged; the INTERNAL mechanism for
per-product node_modules changed. The old scheme whole-dir symlinked
`wt/products/<slug>/frontend/node_modules` → the PRIMARY's real directory,
then created `@noctusai/{lib,seed}` *inside* that path — since the path
resolves THROUGH the symlink, the write landed in the PRIMARY's shared
node_modules, re-pointing **every worktree fleet-wide** at whichever
worktree wired last (confirmed live twice: 9 products silently pointing at
a peer's `.claude/worktrees/n8n-page-ui/seed/lib/frontend`, then again at
`orbity-funnel-seed`). Fix: a product's `node_modules` is now a REAL
directory *in the worktree*, populated with one symlink per top-level
primary vendor package (cheap — a symlink, not a copy) EXCEPT the
`@noctusai` scope, which is always worktree-owned. A pre-existing stale
whole-dir symlink (left by a worktree wired before the fix) is converted
to a real directory before any entry is planned under it. See
`mcp/noctusai/tools/noctus/dev/task_branch.py` `_plan_env_wiring` /
`_apply_env_wiring` module doc + the `test_two_worktrees_wire_env_never_
contaminates_primary` regression test in `test_task_branch.py`.

---

## 5b. Cross-tree hazards under LIVE peers — the worktree isolates Edits, not the tooling

A worktree perfectly isolates your **Edits**. It does NOT, by itself, isolate **tooling** or the **shared `dev` ref**. Two hazards bit us 2026-05-25 (`social-wiring-waha-youtube`) *even though the worktree was correct* — so "I branched but still collided with the peer" is a real, recurring failure, and here is its anatomy:

**(a) MCP-fixed-CWD crossing.** `noctus.dev.*` MCP tools run from the **PRIMARY checkout's CWD**, not your worktree ([[feedback_harness_cwd_resets_to_primary]] / MCP-fixed-CWD). A git-**mutating** MCP tool — `task_branch action='integrate'` — therefore operates partly on the **primary tree**; if a peer has uncommitted work there, its rebase **leaks the peer's uncommitted files into your worktree** and aborts with an empty `conflicted_files`. → **Rule:** under a live peer, do git **mutations** worktree-explicitly — integrate with a direct ref-only push: `git -C <wt> fetch origin && git -C <wt> rebase origin/dev && git -C <wt> push origin HEAD:dev` (NOT the MCP `integrate` wrapper). `task_branch` **`start`** is safe (it only `git worktree add`s a fresh checkout); **`integrate`** is the CWD-crossing one — prefer the manual ref-only push until the tool is made `git -C`-aware. Reads/scans are fine **only with** `worktree_path=` (e.g. `scan_wiring`).

**(b) Peer-on-primary makes the primary tree "hot".** The collision needs TWO conditions: a peer with uncommitted work in the primary checkout AND a tool that crosses into it. Remove the first: **everyone worktrees — nobody parks WRITES on the primary `dev` checkout.** The primary stays clean/idle as the integration anchor; *every* agent (including the one that "feels like the main session") works in its own `.claude/worktrees/<slug>`. A peer editing the primary tree directly is the §9a sin wearing a different hat.

**(c) `dev` integration is a shared-ref RACE.** With N active agents `origin/dev` moves under you (it moved 3× in one session: 5755947a→01ea5bf0→8060cbf4→4c629672). Integrate is therefore *always* fetch→rebase-onto-latest→FF-push, **retry on non-FF** — never `--force`. A clean rebase (no file overlap) is the norm; a true conflict is abort+surface.

> **"Can two agents branch in parallel in the same workspace?"** — **YES**, that is exactly what worktrees are for (§2 physics): each gets its own working dir + `HEAD` off `origin/dev`, sharing one `.git`. The thing that *cannot* coexist is plain `git checkout` of two branches in ONE directory (single `HEAD`). So the recurring collision was **never the worktree concept** — it was (a)+(b): tooling crossing into a peer-occupied primary tree. The fix is process + tooling discipline, not a different branching model.

---

## 6. Anti-patterns

- **Integrating via the MCP `task_branch integrate` while a peer occupies the primary tree.** It runs from the primary CWD and leaks the peer's uncommitted files into your worktree (§5b a). Use the ref-only `git -C <wt> push origin HEAD:dev`.
- **A peer parking WRITES on the primary `dev` checkout.** Makes the primary "hot" so every cross-tree tool collides; everyone worktrees, primary stays the clean integration anchor (§5b b).
- **Sharing one checkout + independent `git switch`.** The cardinal §9a sin; self-branching exists to make avoiding it automatic. A peer NEVER switches the primary checkout's branch.
- **Branching for a read.** Empty worktrees for "explain this function" — the trigger is write-vs-read; reads stay on `dev`.
- **Reusing "inline" for this mode.** `inline` = no-dispatch (size). This = self-isolate (write-vs-read). Distinct axes (§1).
- **Blind `--ff-only` / `push origin dev` from a shared local `dev`.** The integration site is `origin/dev` via rebase+retry from the worktree, never a switch-and-push of the shared local `dev` (which moves it under siblings).
- **An engineer touching `dev`/`main`/`prod`.** Engineers commit only on their own branch; the architect (or peer-as-own-architect) integrates.
- **Leaving the worktree behind after integrate.** No longer a discipline item (2026-10-09, 37 worktrees / 9.9 GB made VS Code list ~42 repos): `integrate` auto-runs `cleanup` (opt out `keep_worktree=True`), and a SessionStart hook sweeps the rest. Do not call `cleanup` in a loop. Legacy text: always `cleanup`; the terminal returns to the `dev` baseline. (Stale worktrees are caught by [[storage-hygiene]], but lifecycle hygiene is the agent's job.)

---

## 7. Composition / references

- [[branching-and-merging]] §9a (concurrent-agents-never-share-one-checkout — the conditional rule this generalizes) · §9b (this mode's home there) · §0 (branch model) · §10.2 Option A (the rebase-retry integrate) · §16 (worktree recipe) · §19 (worktree lifecycle/cleanup).
- [[branching-dispatch]] — the *dispatch* runbook (architect dispatches N engineers). Self-branching is the *self*-case: the agent isolates itself rather than dispatching. They nest (§3).
- `noctus.dev.task_branch` (this mode's tool) · `noctus.dev.cleanup_stale_worktrees` (heuristic bulk-sweep sibling) · `noctus.dev.release` (the sacred-line gates self-branching never touches).
- Codification: emerged + s2 memory `feedback_self_branching_mode.md` + s3 this doc + CLAUDE.md §1 pointer; s4 tooling = the `task_branch` tool (the *process*-shape analogue of a keeper).

---

## §10 · The gate (2026-08-05) — why the rule needed one

**This rule was the most-violated rule in the methodology.** It is stated as
🔴 ABSOLUTE in `CLAUDE.md` §1, restated as step 0 of `noc-self-branch`, and it
was broken in essentially every session — including twice in one session by an
agent that had it in context both times and had *already apologised for it once*.

### Why discipline could never have worked

**Nothing fails at the moment of the mistake.** `git commit` on `dev` in the
primary checkout succeeds. Every hook passes. Every test passes. Local `dev`
diverges from `origin/dev` silently.

The bill arrives later and elsewhere:

```
hint: Diverging branches can't be fast-forwarded, you need to either:
```

…at integrate or deploy — several steps from the cause, and reading like a git
problem rather than the process slip it is. Agents therefore "fixed" it with a
rebase and moved on, learning nothing, and repeated it the next session.

That shape — **invisible at the moment of violation, expensive much later** — is
the signature of a rule that needs a mechanism. Restating it more loudly is a
non-intervention; every restatement had already been tried.

### The gate

`check_primary_checkout_commit` (`--check-primary-checkout-commit`), wired as
the **first** step of `scripts/hooks/pre-commit`. Blocks when all three hold:

1. the repo is the **primary** checkout (`--absolute-git-dir` == `--git-common-dir`;
   a linked worktree reports a path under `<common>/worktrees/<name>`), **and**
2. `HEAD` is a **shared** branch — `dev` / `main` / `prod`, **and**
3. the staged set contains anything outside `project-history/`.

It runs first deliberately: it costs ~50ms, and its failure invalidates every
gate after it. Spending two minutes of checks before telling the committer they
are on the wrong branch would be its own small cruelty.

### The one exception, and why it cannot be laundered

The MCP toolkit commits its append-only ledgers straight to `dev` from the
primary checkout **by design** — `branch_pointer`, worktree-salvage, cost logs.
That is how parallel agents publish their collision zones, so blocking it would
break coordination.

> **2026-09-24 — largely historical.** Those ledgers now live on the orphan
> `origin/ledgers` branch, written by git plumbing (`KB §
> PATTERNS/common/ledger-store.md`): no current writer commits a ledger row to
> `dev` any more. The exception below stays until S4 of
> `project-history/roadmaps/ledgers-off-dev-2026-09.md`, because a peer on stale
> code still commits its rows to the dev copy until it restarts, and the drains
> must be able to ship them.

So a commit whose **entire** staged set lives under `project-history/` passes.
Stage one source file alongside them and it blocks, with only the source file
named. Without that, "it's just a ledger commit" becomes a hole wide enough to
drive the original slip through — and `test_work_MIXED_INTO_a_ledger_commit_is_still_blocked`
exists to keep it shut.

### Escape hatch

`NOCTUS_ALLOW_PRIMARY_COMMIT=1` — an env var rather than a CLI flag, so it
cannot be baked into a script and forgotten. `--no-verify` is **not** an escape
hatch (`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`).

### Recovering a commit already made on the wrong branch

Nothing is lost — the commits just need a branch to live on:

```bash
git branch feat/<slug>              # give the commits a home
git reset --hard origin/<branch>    # return the shared branch to origin
git checkout feat/<slug>            # ...or work from a worktree off it
```

### The general lesson

Per `KB § PATTERNS/common/gate-methodology-sync.md`: **a rule whose violation
produces no immediate signal is advice, not a rule.** When a documented
constraint is found to have been violated repeatedly, the correct response is
not a stronger restatement — it is to ask *what would have failed at the moment
of the mistake*, and build that.

---

## §11 · The gate, again (2026-08-19) — the commit keeper fires too late

§10 built the gate and closed with the right question: *what would have failed
at the moment of the mistake?* It answered "the commit", and that answer was
**one step too late**.

**The 2026-08-18 recurrence.** An agent slipped twice in one session with
`check_primary_checkout_commit` installed and working. The keeper caught
neither, because neither slip ever reached `git commit` — the edits were spotted
by eye first. Nothing was lost, but the remedy was still a hand migration: diff
the primary, re-apply in the worktree, revert the primary, re-verify. The gate
prevented the *divergence*; it did nothing about the *waste*, because the
mistake is made when the file is written, not when it is committed.

**The mechanism the slip actually uses.** Both times it was the same shape:

```bash
cd /path/to/primary && sed -i '' 's/…/…/' products/…/app.py
```

A `cd` inside one Bash call silently re-points the write. The harness reports
the **session** cwd, which still says the worktree, so nothing in the tool call
looks wrong — and a guard that only reads the reported cwd sees nothing either.
This is why the guard parses `cd` out of the command itself.

### The gate

`primary_write_guard.decide()` (`mcp/noctusai/tools/noctus/dev/primary_write_guard.py`),
wired as a **`PreToolUse` hook** over `Edit`/`Write`/`MultiEdit`/`NotebookEdit`/
`Bash` in the checked-in `.claude/settings.json` →
`scripts/hooks/claude-guard-primary-write.py`. It **denies the tool call**, so
the wrong-tree edit never happens at all.

Refuses when all three hold:

1. the target resolves **inside the primary checkout** — and *not* inside a
   linked worktree. Linked worktrees live at `<primary>/.claude/worktrees/<slug>/`,
   i.e. physically under the primary root, so containment alone would refuse the
   one place work belongs. Worktree roots come from `git worktree list
   --porcelain`, never from the path convention; **and**
2. the primary checkout's `HEAD` is a **shared** branch (`dev`/`main`/`prod`);
   **and**
3. the tool call is a **write**. Reads are never blocked — `cat`, `grep`,
   `sed -n`, `git status`, `git log` in the primary checkout stay free.

### What is deliberately NOT guarded

**The orchestrator's own git duties**, exempt *by name*: `git pull`, `fetch`,
`merge`, `push`, `worktree`, `tag`, `branch`. Syncing and integrating the
primary checkout on `dev` **is** the job. A guard that fought it would be
switched off within a session, and a gate that gets switched off protects
nothing. Designing the legitimate case out of the guard beats teaching anyone
to bypass it (`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`).

`project-history/` is exempt for the same reason it is exempt at commit time —
one definition, imported: `compliance.py` now takes `SHARED_BRANCHES` and the
ledger allowlist **from** `primary_write_guard`, so the two gates cannot drift
into disagreeing about what "shared" or "ledger" means.

#### What git ignores, the guard ignores (2026-08-30)

The guard refused **every** path under the primary except worktrees, `.git/` and
the ledgers — including paths git itself declares out-of-repo. That blocked a
whole class of ordinary work with no correct alternative:

| refused | why it was never a divergence risk |
|---|---|
| `npm install` → `node_modules/` | gitignored |
| any python import → `__pycache__/` | gitignored |
| `vite build` → `dist/` | gitignored |
| removing a scratch dir | gitignored (once declared) |

🔴 **A gitignored file cannot be committed, so it cannot diverge `dev`** — which
is the harm the refusal message itself names. This is the same reasoning that
already exempts `project-history/`, with one improvement: **git decides**, not a
hardcoded prefix list, so the exemption tracks the repo's own declaration and
cannot drift from it.

**Still refused, and this is the point:** every TRACKED path, and every
untracked-but-**not**-ignored path. That second category is the original
2026-08-18 incident — a NEW source file created in the wrong tree is untracked
too. Only git saying *ignored* exempts it.

**Fails closed.** `git check-ignore` exits 0 = ignored, 1 = not ignored,
128 = cannot answer. Only a clean 0 exempts. This is load-bearing rather than
defensive: in the test environment the probe genuinely returns 128, so 37
existing refusal tests pass *because* it fails closed — verified by mutating it
to fail open and watching them go red.

**Cost is nil on the hot path.** The probe is only reached for a path already
inside the primary, outside every worktree, outside `.git/` and outside the
ledgers — the about-to-refuse set. A worktree write returns before it, pinned by
`test_worktree_writes_never_reach_the_ignore_probe`.

> **Corollary for scratch dirs.** Untracked-but-not-ignored at the repo root is
> now doubly bad: it is the `drift-fix-on-contact` class *and* it makes the path
> un-deletable by an agent. Declare scratch in `.gitignore` (root-anchored) at
> the moment it is created. `/tmp/` was declared 2026-08-30 for exactly this.

#### The ledger exemption covers the WHOLE round trip (2026-08-27)

An exemption that lets a file be dirtied but not cleaned is not an exemption —
it is a one-way door. Three legs are exempt when, and only when, every path
they name is under `project-history/`:

| leg | judged on |
|---|---|
| `git add <paths>` | the pathspecs |
| `git restore <paths>` · `git checkout -- <paths>` | the pathspecs |
| `git commit` | the real staged set |

**Why `restore` had to join them.** `noctus.dev.auto_improvement_log` and its
siblings write their ledger into the **primary** checkout by design. When the
orchestrator decides those lines belong elsewhere, the guard permitted the
write, permitted the `add`, permitted the `commit` — and refused the
`git checkout --` that would undo it. The only remedies left were
`reset --hard origin/dev`, which also discards unrelated pointer commits living
in the same tree, or `NOCTUS_ALLOW_PRIMARY_WRITE=1` — switching the gate off to
undo something the gate itself had allowed. That is the anti-pattern, not the
repair (`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`).

**A bare `git checkout <token>` stays refused.** Only the explicit `--`
separator makes a `checkout` qualify, because before it a lone token is
ambiguous between a path and a **branch** — and switching the primary's HEAD out
from under every linked worktree is the §9a sin this whole methodology exists to
prevent. `git restore` needs no separator: it cannot switch a branch. Pathless
forms (`git checkout .`, `git restore .`) name nothing readable and stay
refused; those are the destructive ones.

**`git add <ledger> && git commit -m …` in ONE call now works.** It never did
before, and the reason was invisible: the hook runs *before* the command, so the
`add` had not executed and `git diff --cached` was empty. The commit leg read
"nothing staged" and refused. Splitting the two across separate tool calls
worked — a trap rather than a rule, since the compound is how the command is
habitually written. An empty index is now allowed, which is safe because a
preceding `add` of non-ledger paths refuses the whole command on its **own**
leg; a commit can therefore only reach an empty index behind an add that was
already ledger-confined. Still refused: `git commit -a`/`-p` (they stage at
commit time, so an empty index proves nothing) and any non-ledger pathspec.

🔴 **Empty ≠ unanswerable.** `_run_git` returns `""` both when git said nothing
and when git could not be asked. The commit leg is the one caller where those
point in *opposite* directions, so it uses `_run_git_checked` and refuses when
the probe did not answer. Collapsing the two would turn every environment where
the probe breaks into a blanket allow — a fail-OPEN inversion, pinned by
`test_git_commit_falls_closed_when_the_staged_probe_cannot_answer`.

### Two gates, deliberately

The Bash leg can only ever be a good *parser* of an arbitrary shell command,
never a proof. So the commit keeper stays as the backstop for whatever the
parser misses, and the two are independent:

| | fires at | catches | can be fooled by |
|---|---|---|---|
| `primary_write_guard` | the write | the mistake itself | exotic shell quoting, an interpreter one-liner |
| `check_primary_checkout_commit` | the commit | the divergence | a LEDGER-ONLY staged set — see below |

### Measure, don't predict (2026-09-23)

A gate is a **safety net behind a mechanism**, not a wall an agent steers by
— driving with walls instead of a steering wheel. Until 2026-09-23 the Bash
leg tried to be the wheel: when the parser could not resolve a target but saw
write intent (a `python -c` that opens a file, a `$VAR` destination), it
refused against the command's *effective cwd* — a **guess**, not a proof.
That guess is what turned this leg into an arms race: 13 `fix(guard)` commits
since 2026-08 chasing one more shell-quoting shape (heredocs, `${…}`
expansions, redirect operators mistaken for `rm` targets, `2>&1` read as a
path — see the sections above), and it still refused a live
`cd <scratchpad-abs-path> && curl … -o <scratchpad-abs-path>/x.js` on
2026-09-23 — an absolute target **outside the repo**, unresolved only because
`curl -o` is not (and can never exhaustively be) a shape the parser
recognizes as a write.

**What changed.** An *explicitly* resolved target is still judged exactly —
that half of the parser is a real proof, and stays a refusal. An
*unresolvable* one is now **allowed** pre-emptively instead of refused
against a guess. The Bash leg gained a second, PostToolUse half instead:

* **PreToolUse** (`claude-guard-primary-write.py`, unchanged trigger) — when
  every decision allows a `Bash` call and the primary is on a shared branch,
  it stashes `git status --porcelain` of the primary as a baseline
  (`capture_pretool_baseline`), written to a single gitignored cache file
  (`.claude/cache/primary-write-guard-baseline.txt`) rather than one per
  invocation — no per-call id is available to a stdlib-only hook to pair them
  precisely, and a concurrent sibling call only widens the reported window by
  one call's worth of dirt, which is acceptable because this net is advisory
  only.
* **PostToolUse** (new: `claude-guard-primary-write-post.py`, matcher
  `Bash`) — after the command runs, `measure_posttool_dirt` re-snapshots the
  primary, diffs it against that baseline, and reports any genuinely NEW dirt
  by name (minus the `project-history/*.ndjson` ledger exemption — the MCP
  toolkit legitimately writes those). It **never refuses anything**: the
  command already ran, there is nothing left to block, only to surface
  loudly so the agent cleans up (`git checkout -- <file>` / `rm <file>`)
  before committing.

`Edit`/`Write`/`NotebookEdit` are untouched by any of this — their target is
always an exact path, so a PreToolUse refusal there is a proof, never a
guess, and the wall/net distinction does not apply.

🔴 **The commit keeper's one blind spot, and why it stays.** That table used to
read "can be fooled by: nothing — it reads the real staged set". It is not
nothing. `check_primary_checkout_commit` deliberately ALLOWS a commit whose
ENTIRE staged set lives under `project-history/`, because the MCP toolkit pushes
its append-only ledgers (`branch_pointer`, the salvage ledger, cost logs) to
`dev` from the primary BY DESIGN — `task_branch action=cleanup` cannot complete
otherwise. Mixing one source file in re-blocks it, which is what stops the
exemption being laundered.

The consequence is worth naming because it is counter-intuitive: the commit an
orchestrator makes MOST often right after a cleanup sweep — a lone salvage-ledger
row — is exactly the one that passes silently if cwd has drifted back to the
primary. Bit the tech-lead on 2026-09-03 in exactly that shape, and the first
diagnosis was "the keeper has a gap", which is wrong and would have led to
"fixing" the exemption and breaking the cleanup tool.

So: for ledger commits the gate is NOT the backstop. `git -C <abs-worktree>` is
(§ the absolute-path rule above, and memory `feedback_harness_cwd_resets_to_primary`).
Recovery while unpushed is cheap: branch at the stray commit, cherry-pick onto the
intended branch, `git reset --hard origin/dev` on the primary.

### Performance is a correctness property here

The hook runs before *every* Bash/Edit/Write call. `compliance.py` costs ~0.27 s
to import — a quarter-second tax on every command in every session is how a gate
becomes the thing someone deletes. So the decision lives in a **stdlib-only**
module the hook loads **by path** (not as a package), and the whole hook runs in
~60 ms.

### Claim-only fast path — no git on the hot path (2026-11-14, finding GW-8a7e7ce8)

443 fail-closed timeouts in 43 sessions: every non-read call spent 4+ `git` processes (`discover_context` x3,
`decide_hook_integrity`) before the guard could say "this is your own worktree", and machine load burned the
8 s deadline. `decide_claimed_fast` (`primary_write_guard.py`) decides the dominant case from the claim file
plus three plain file reads: the claim -> `<wt>/.git` (a FILE) -> its gitdir under THIS primary's
`.git/worktrees/` -> `HEAD` names a non-shared branch. An Edit/Write whose realpath is inside the claimed
worktree, or a Bash call whose cwd is inside it and that carries no `cd` / `git -C`, no `..`, no shell
expansion (`$`, backtick, `~`; heredoc bodies excluded), no absolute path into the primary outside the
worktree, and EVERY write target `bash_write_targets` can see (relative ones too, symlinks followed -- `wire_env`
links node_modules into the primary) resolving inside the worktree with a certain parse, is allowed with zero subprocesses (the hook measures ~2 ms vs several seconds under load).
Anything unproven (incl. every write into the primary's `.git/hooks` / `.git/config` by absolute path, symlink or
`git -C`) falls through to the full git-backed decision incl. `decide_hook_integrity`, which still fails closed: the fast path only
ever turns a slow allow into a fast one. The hook runs it after the pure-string bypass check and the
node_modules-overlay check, and before the git-backed integrity check.

### Redirect into a claimed worktree (owner-approved 2026-10-06)

A refused **Edit / Write / MultiEdit / NotebookEdit** is rewritten into the session's worktree instead of being refused, when that session has **claimed** one. The guard then answers `allow` with `updatedInput` (the same input, path rebased from `<primary>/<rel>` to `<worktree>/<rel>`) and `additionalContext` beginning `[noc-guard:primary-write] REDIRECTED <from> → <to>`. The model is told, never silently moved.

- **Claim store:** `.claude/cache/session-worktrees.json`, keyed by the hook payload's `session_id`.
  - Written by `noctus.dev.harness_claim_worktree` / `cli.py --harness-claim-worktree` (`primary_write_guard.write_claim`, the one definition).
  - The noc-harness mod claims automatically when its session runs `task_branch start`; `/noc-claim <slug> | release` does it by hand.
  - `task_branch cleanup` releases every claim on the worktree it removes.
- **Never redirected:**
  - Bash naming an absolute primary path, or choosing its own directory (`cd`, `git -C`). A relative-path Bash write IS redirected since 2026-11-05 (next section).
  - A worktree that is unregistered or missing, or on `dev`, `main` or `prod`. `claim_problem` rejects it both when the claim is written and on every redirect.
  - Another session's claim.
  - A malformed claim file. It reads as no claims, so the refusal stands.
- **Why it was held first:** it changes the guard that refuses the agent's own writes. The harness permission classifier blocked it as self-modification until the owner switched out of auto mode and approved each edit. That is the right posture for any change that loosens a guard.

### Auto-claim + relative-path Bash redirect (2026-11-05)

**The drift it closes.** The owner reported it as recurring. A session edits correctly in its worktree, then runs `git add … && git commit …` (or `echo … > rel/path`) with its cwd still in the primary. The refusal fired every time, and the next commit repeated the habit. A refusal that the same agent hits again and again is a gate at the wrong place (§10/§11): the act itself must land right. Two changes, both in `primary_write_guard.py`, both visible:

- **Auto-claim.** Any call that demonstrably works inside a registered non-shared worktree makes it the session's claim, with no explicit `harness_claim_worktree` needed. That means an Edit/Write/NotebookEdit under it, a Bash call whose cwd is in it, or a Bash call that `cd`s or `git -C`s into it. The last worktree used wins (`auto_claim`).
- **Bash redirect.** A refused Bash command is rewritten to `cd <claimed worktree> && <command>` (`redirect_bash_for`) only when all of these hold:
  - its session holds a valid claim;
  - its cwd is the primary root;
  - every guarded target comes from a RELATIVE path, meaning no `cd`, no `git -C`, and no absolute path into the primary outside a worktree.
  The allow carries `[noc-guard:primary-write] REDIRECTED …` and tells the agent to `cd` once. An explicit primary path, another session's claim, a stale claim or a command that picks its own directory keeps the refusal.
- **The refusal text was itself drift.** It said "a bare `cd` does not survive to the next tool call". That is no longer true for a main session, where Claude Code carries the cwd forward inside the working directories. It also pointed at `integrate`. It now says: `cd <worktree>` once (subagents: absolute paths / `git -C`), then `action='enqueue'`.
- Tests: `tests/test_guard_redirect.py::TestAutoClaimAndBashRedirect` (real hook subprocess, throwaway repo).

### Two false positives fixed at the root (2026-10-06)

- **`W=<abs>; cd $W; …`** was refused as a write to the primary: `_effective_cwd` could not expand `$W`, so it kept the session cwd. `expand_literal_assignments` now substitutes variables the SAME command assigned a literal, only after the assignment, as the shell would. `W=$(pwd)` and other non-literals stay unresolved, consistent with "measure, don't predict".
- **The post-hook advised `rm` on the owner's files.** `git restore --staged -- .` turned nine pre-existing untracked files from `A ` to `??`; the line-set diff read each status change as new dirt. `diff_new_primary_dirt` now compares PATHS: a path dirty before the call, in any state, is never reported. A missing baseline reports nothing, which is what `measure_posttool_dirt` already promised.

### A third false positive: quoted newlines (2026-11-05)

**`cd <wt> && git commit -m "multi\n\nline"; cd <primary> && …`** was refused as a primary write. `_segments` split on every newline and `;`, inside quotes too. It cut the commit message into fragments, so shlex failed on the dangling quote. `_segment_cwds` then returned None, and the whole call fell back to the last `cd`. `_segments` now honours quotes and backslash escapes. An unbalanced quote keeps the old split, so the walk still distrusts it (fail-conservative). The reverse order, a quoted primary commit followed by `cd <wt>`, is still refused. Tests are in `test_primary_write_guard.py` under "quote-aware segments".

### Escape hatch

`NOCTUS_ALLOW_PRIMARY_WRITE=1`, mirroring `NOCTUS_ALLOW_PRIMARY_COMMIT=1`. An
env var, never a flag, and never `--no-verify`.

### The general lesson, sharpened

§10 said: build what would have failed at the moment of the mistake. §11 adds
the follow-up — **ask when the mistake is actually made, not when it becomes
expensive.** A gate placed at the first *expensive* consequence still lets the
work be done in the wrong place; a gate placed at the *act* prevents it. When a
gate fires but the same class of incident keeps costing rework, the gate is at
the wrong point in the pipeline, not too weak.

**The PreToolUse guards fail CLOSED (2026-10-06).** Claude Code treats a command
hook that crashes (non-zero exit other than 2) or exceeds its `timeout` as a
non-blocking error and lets the tool call run, so "fail open, loudly" meant a
crashed guard silently stopped guarding (the silent-error shape). Every
PreToolUse guard script (`claude-guard-primary-write.py`,
`claude-guard-test-seams.py`) now runs through the ONE shared runner
`scripts/hooks/_guard_failclosed.py::run_guard`: unexpected exception, the
internal 8 s deadline (below the 10 s settings timeout; `SIGALRM`, a
`BaseException` so a guard's own `except Exception` cannot swallow it), or
empty/malformed stdin all emit a `deny` and exit 0. Every deny reason starts
with the machine-readable marker `[noc-guard:<name>]` (`primary-write`,
`test-seams`) so a UI can attribute it. `NOCTUS_ALLOW_PRIMARY_WRITE` /
`NOCTUS_ALLOW_SELF_PATCH` live inside the judges and are unchanged. Every `claude-guard-*.py` (PreToolUse and the advisory PostToolUse pair) loads
its decision module through the ONE shared `_guard_failclosed.load_module(path)`
(DRY, N=6): a load failure raises, so inside a `judge` `run_guard` denies with
the guard's marker; the advisory hooks catch it and stay non-blocking. A new
PreToolUse guard script MUST use `run_guard` and `load_module`; tests in
`mcp/noctusai/tests/test_guard_failclosed.py`.

**Dispatch-time gate for executors.** `claude-guard-executor-dispatch.py`
(matcher `Agent|Task`; logic `executor_dispatch_guard.py`) **rewrites** the dispatch of an
EXECUTOR subagent (2026-11-14; it used to deny, 37 times) unless `isolation == "worktree"` or the
brief names an EXISTING `.claude/worktrees/<slug>` directory (absolute or repo-relative): the
Agent input gets `isolation: "worktree"` added via `updatedInput`, the allow carries
`[noc-guard:executor-dispatch] REWROTE …` (pointing at `noctus.dev.task_branch action=start`
for reusing an existing worktree) and a guard-event row `outcome=rewrite`. The EXECUTOR set is derived from the
`description` frontmatter of `.claude/agents/*.md` (the word `EXECUTOR`) — a new
executor agent must carry it; never a hand-listed constant. Activation is a
`.claude/settings.json` PreToolUse entry: `{"matcher": "Agent|Task", "hooks":
[{"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/scripts/hooks/claude-guard-executor-dispatch.py\"", "timeout": 10}]}`.

---

### §11c · Read-only fast path + the timeout asymmetry (2026-11-12)

Measured in `guard-events.ndjson` (422 `slow` rows, 409 timeouts): a plain `grep`/`ls` still ran
`discover_context` (3 `git` subprocesses), the hook-integrity probe, the auto-claim and a `git status`
baseline -- seconds under load, past the 8 s alarm, so a READ was denied "timed out".

- **Fast path.** A call that provably cannot write (`Grep`/`Glob`/`Read`/any non-write tool, or a `Bash`
  command `bash_is_read_only` accepts) runs only the pure-string git-bypass check; no `git`, no worktree
  discovery, no baseline (a stale baseline is removed by a plain file delete). ~0.03 s vs seconds.
  Consequence: only writes auto-claim a worktree.
- **Asymmetry.** If the guard STILL times out or crashes on a read-only call, the call is ALLOWED with a
  stderr warning and an `allow-timeout` row in the event log (`run_guard(fail_open_when=...)`); a write
  (`Edit`/`Write`/non-read-only `Bash`) stays FAIL-CLOSED. Rationale: a read cannot cause the divergence
  the guard exists to stop, so blocking it on a slow probe is pure cost and is how guards get disabled.
- Test: `mcp/noctusai/tests/test_primary_guard_readonly_fastpath.py` (latency budget with a slow `git` shim).

### §11b · Guard-event log (2026-11-05)

**Advisor write-scope guard (D34, 2026-11-09).** `claude-guard-advisor-write.py` (logic `advisor_write_guard.py`) keeps a spec-writing ADVISOR (`product-manager`, `product-architect`, `product-designer`: derived from agent frontmatter = `Write` tool + `ADVISOR` in the description) to spec/notes paths: any `scratchpad/` directory, or `projects/<slug>/spec/` (designer: `mockups/`). It keys on the hook payload's `agent_type`, which a branch-level keeper cannot see because the tech-lead commits these files. WARN-FIRST SHADOW: a violation is logged as a `warn` event and the write proceeds; promote with `MODE = "enforce"` (or env `NOC_ADVISOR_WRITE_MODE=enforce`) on evidence from `gate_alignment walls`. Fails closed like the others (`[noc-guard:advisor-write]`).

Every deny and every rewrite from a PreToolUse guard (`_guard_failclosed.run_guard`: primary-write, test-seams, heavy-run, executor-dispatch, harness-signature) appends one JSON line to guard-events.ndjson in the gitignored .claude/cache directory (machine-local, runtime-only): `ts`, `guard`, `outcome` (`deny`|`rewrite`), `tool`, `target` (path or command, 200 chars), `reason`, `session`, `cwd`. The 2026-11-05 gates audit could count guard friction only by grepping transcripts; now a `jq -r .guard` over that file, piped to `sort | uniq -c`, answers it. A failed write is reported on stderr and never changes the verdict. Tests point it elsewhere via `NOCTUS_GUARD_EVENT_LOG` (autouse fixture).

## §12 · The primary/origin divergence loop (2026-08-31) — six encounters, one unlifted fix

**Symptom.** After a worktree `integrate` + `cleanup`, the PRIMARY checkout is left
diverged from `origin/dev` (typically `1↔1`), with an uncommitted
`project-history/vector-costs.ndjson`. The operator clears it by hand with
`git -c rebase.autoStash=true rebase origin/dev`, every session.

**Why it kept coming back.** `task_branch cleanup` records the worktree-salvage
recovery pointer by committing it on the primary and delegating the push to
`_ledger_push.commit_and_ff_push_ledger`, whose push leg is
`fetch → divergence-guard → rebase onto origin/dev → FF-push`. Two facts collide:

1. `git rebase` refuses on **any** dirty file — it does not care which.
2. The cost-log pre-commit hook dirties `project-history/vector-costs.ndjson` on
   essentially **every** commit — including the ledger commit made one line earlier.

So the rebase was refused ("cannot rebase: You have unstaged changes"), the helper
returned `committed_locally=True, pushed=False`, and the primary stayed diverged.

**The fix already existed — one level up.** `task_branch.integrate` hit the identical
wall on 2026-05-28 (logged N=5+, "Bug C") and solved it: classify dirty files into
benign-vs-real, auto-stash the benign ones before the rebase, pop after. That fix was
never lifted into `_ledger_push`, which has the *same rebase leg* and is used by four
ledger writers. One site was fixed; its twin kept paying.

**Now.** Both share `tools/noctus/dev/_benign_stash.py` — one pattern set, one
stash/pop mechanism. `_ledger_push` stashes benign artifacts around its rebase and
pops them in a `finally`, so the tree is restored whatever the outcome.

### What stays loud

Only the known-benign set is stashed. Real in-progress work still blocks the push —
but as an explicit `status="dirty_blocked"` naming the files and saying what to do,
instead of a generic failure that surfaces sessions later as an unexplained
divergence. **Never** `--autostash`/`--force` over a tree you have not classified.

### Two lessons worth more than the fix

- **A fix lifted into a shared helper must be lifted from every call site that shares
  the leg, not just the one that hurt.** The DRY lift to `_ledger_push` (2026-06-30)
  moved the *idiom* but left the *hardening* behind in `task_branch`. Extracting shared
  code without its accumulated fixes silently un-fixes the copy.
- **A fake that cannot express the failure will pass forever.** Every `_ledger_push`
  test used a runner whose `rebase` returned a scripted rc regardless of tree state, so
  no fake-based test could ever have caught this. The regression is pinned in
  `test_ledger_push_realgit.py` against **real git**, with a control proving the old
  code fails the same scenario. When a bug lives in a tool's interaction with an
  external process, the test must use the real process.

### Related, and NOT the same thing

The 2026-06-30 `post-checkout` entry ("cost-log churn vs rebase") looks identical and
is not: it guards churn *during* a rebase's checkout step (the `sequencer` check). This
one is dirt *before* the rebase starts. Closing that one is part of why this looked
already-solved for two months.

## §12a · The SAME symptom recurred hours after §12 shipped — a second, deeper cause

**§12's fix was real and correct — and did not close the loop.** Hours after the stash
lift shipped, a `task_branch cleanup` returned a bare `salvage_pushed: false` and left
the primary `8 behind / 1 ahead` of `origin/dev`. §12's own regression tests all still
passed; the incident happened anyway. Two claims in §12 (and in the `prod-fleet-swap-handoff`
project's §7, corrected alongside this entry — that project was archived 2026-09-11 once this
fix was confirmed; its residue lives in
`project-history/roadmaps/prod-fleet-swap-residue-2026-09.md`) need
retraction: **the primary-write guard was never involved** — the salvage commit is made
*deliberately* on the primary by `task_branch._push_salvage_ledger_from_primary`, and
that commit **succeeds**; and the failure this time was **not** the rebase refusing on
dirt — reproduction showed the tree was *clean* by the time the rebase leg ran.

**Root cause, pinned to a line.** `commit_and_ff_push_ledger`'s commit leg runs
`git commit -m <msg> -- <rel_paths>`. That does **not** restrict the resulting commit
to `rel_paths` — pathspec-limited commit (`--only` included) only controls what git
stages *for you*; it does **not** exclude a path a pre-commit **hook** stages mid-commit
via its own `git add`. Verified with plain git, no python involved: a hook that
`git add`s a second file during `git commit --only -- <pathspec>` puts that file in the
resulting tree regardless. Our own pre-commit hook's step 10c does exactly this on
**every** commit — it drains the vector-costs spool into
`project-history/vector-costs.ndjson` and unconditionally `git add`s it, *by design*
(KB § PATTERNS/common/vector-cost-tracking.md — "rides along with whatever is being
committed"). So the ledger commit this helper makes touches two files:
`rel_paths` (the caller's ledger) **and** `vector-costs.ndjson` (the hook's rider) — but
the divergence guard's `ledger_set` only ever knew about `rel_paths`
(`mcp/noctusai/tools/noctus/dev/_ledger_push.py`, the `if any(f not in ledger_set ...)`
check in `_push_leg`). It saw a commit touching a path outside `ledger_set`, correctly
by its own (incomplete) rule, and refused: `committed_locally=True, retryable=False`.
Collapsed through the old `bool(res.get("pushed"))` return, that surfaced as a bare
`salvage_pushed: false` with no reason (its own defect — see below).

**Why this is worse than §12's bug: it is self-latching.** A dirty-tree rebase refusal
clears itself the moment the tree is clean again — transient. A stranded non-ledger-
looking commit does not: it stays ahead of `origin/dev` forever, so the guard refuses
on **every subsequent call** too, until a human reconciles by hand. That matches the
observed history exactly — a loop that "regrows on every teardown" and needed manual
clearing once per session, the `8 behind / 1 ahead` shape growing as `origin/dev`
advances underneath the stuck commit.

**The fix.** The divergence guard now tolerates a rider *iff* it is a known-benign
refresh artifact — `_benign_stash.is_benign`, the **same** predicate the stash
pre-check already uses, not a second hand-maintained list (the platform's own
"hand-maintained lists drift" rule applies to the guard's tolerance set exactly as much
as to a product-slug roster). A rider that is **not** declared benign still blocks
loudly — real work never leaks onto `dev`, no matter how it got staged. This also
self-heals a commit *already* stranded by the pre-fix code, as long as its only rider
was benign: the very next call now passes the guard and pushes it, instead of the
divergence growing forever.

**The reporting defect, fixed alongside it.** `_push_salvage_ledger_from_primary` used
to collapse the full structured result to `bool(res.get("pushed"))`, discarding
`status`/`error`/`dirty_files`. It now returns the full dict; `task_branch cleanup`
surfaces `salvage_push_reason` (and folds it into `message`) whenever `salvage_pushed`
is `False`, so a failed salvage push says WHY instead of a silent `false`
(no-silent-errors).

**Pinned with real git, again.** `test_ledger_push_realgit.py` gained a second fixture
that installs an *actual* `.git/hooks/pre-commit` mimicking step 10c (stage a second
file mid-commit), plus a control run that applies the exact pre-fix predicate to the
real resulting commit and shows it would have blocked. A third test proves a
genuinely non-benign rider (not on `BENIGN_REFRESH_PATTERNS`) still blocks loudly and
never reaches `origin/dev` — the property the fix must preserve, not merely the
symptom it must remove.

## §12b · The loop recurred a THIRD time — the list itself was the bug (2026-09-01)

**§12a's mechanism was correct. What it fixed was a mechanism gap, not the underlying
one.** §12a made the divergence guard tolerate a rider *iff* `_benign_stash.is_benign()`
says so — but `BENIGN_REFRESH_PATTERNS` was still a **hand-copied list of six literal
strings**, and it was incomplete on arrival. A primary checkout was observed
`51 behind / 1 ahead` with a stranded `chore(branch-pointer)` commit and two dirty
files still sitting in the tree.

**Root cause: two regenerated siblings were never added to the hand-copied list.**

1. `scripts/hooks/pre-commit` step 2 (`--update-kb-counts` → `kb_sync.update_kb_counts`)
   rewrites **three** marker-block targets: `KNOWLEDGE-BASE/AGENT-CONTEXT.md`,
   `KNOWLEDGE-BASE/CONTEXT/06-AGENTS.md`, and `KNOWLEDGE-BASE/CONTEXT/02-LANDSCAPE.md`
   (`kb_sync._regions()` — the "inventory" and "database" regions both target
   `02-LANDSCAPE.md`). Only the first two were ever copied into
   `BENIGN_REFRESH_PATTERNS`. `02-LANDSCAPE.md` gets rewritten — and auto-`git add`ed
   by step 2 when it started clean — on essentially every commit that changes the
   product/schema/tool counts, so it rides into whatever commit is being built exactly
   like `vector-costs.ndjson` did in §12a, and refused the rebase every time it mattered.
2. `branch_pointer.py`'s `_write_row` writes the ledger **and** a byte-identical mirror
   (`project-history/branch-tree.mirror.ndjson`) atomically, every call — the
   `check_branch_tree_mirror` keeper hard-blocks any drift between the two. Only the
   ledger's filename was ever copied into the list; the mirror was not.

**This is the exact anti-pattern CLAUDE.md §1 names** for hardcoded coverage lists
("hand-maintained lists drift and break the fleet — derive, don't sync by hand"),
applied one layer beneath where that rule usually bites (product-slug rosters,
dependabot coverage, CI matrices) — here the "fleet" is the set of files a hook
regenerates, and the "coverage list" is `BENIGN_REFRESH_PATTERNS` itself.

**The fix — derive what's derivable, generalize what's a directory convention, and
name what's neither out loud.**

* **KB-counts docs** (`AGENT-CONTEXT.md` / `06-AGENTS.md` / `02-LANDSCAPE.md`) are now
  read straight from `kb_sync._regions()` — the SAME manifest the regenerator itself
  walks — via `_benign_stash._kb_counts_regenerated_rel_paths()`, instead of re-typed.
  A fourth marker-block target added to `kb_sync` in the future is covered on arrival.
  `kb_sync` has zero reverse dependency on `_benign_stash` / `_ledger_push` /
  `branch_pointer`, so importing it — even at `_benign_stash` module-load time — cannot
  form an import cycle (verified by importing in every module order: `branch_pointer`
  first, `task_branch` first, `_ledger_push` first — all clean).
* **The `project-history/*.ndjson` ledgers** are now covered by a directory-wide glob,
  not one literal per filename. This is not a new invariant invented for the fix — it's
  the SAME rule `.gitattributes` already encodes for the whole directory
  (`project-history/*.ndjson merge=union`), because every ledger there is an
  append-only structured log an MCP tool writes, never hand-edited prose. The glob
  closes the mirror-file gap and covers any future sibling ledger by construction. The
  four prior literal filenames stay in the tuple ALONGSIDE the glob, purely for
  backward compatibility: `test_task_branch.py`'s
  `test_benign_patterns_contains_worktree_salvage` and siblings pin specific
  **substrings** inside `_BENIGN_REFRESH_PATTERNS` itself, and a glob string does not
  contain a literal filename as a substring — functionally the glob alone already
  covers all of them (`is_benign` matches via `fnmatch`, not substring).
* **`project-history/PROJECT-HISTORY.md`** (pre-commit step 3b's target, discovered
  in-flight while auditing this same recurrence class — regenerated + auto-staged by
  the SAME hook, same failure shape, not previously reported) stays a literal entry:
  its output path is a local default inside `history.render_project_history`, not an
  importable module-level constant, so unlike the two groups above it genuinely cannot
  be derived without reaching into that function's internals.

**Preserving the boundary.** Widening one literal filename into a directory glob risks
swallowing genuine work that happens to live in the same directory. Only the STASH is
widened, not the risk profile: `stash_benign` + `pop_stash` round-trip the content
losslessly, so a brand-new `project-history/*.ndjson` file surviving the stash is the
intended outcome (extensibility), not silent loss. A NON-`.ndjson` file under
`project-history/` (e.g. a hand-authored roadmap doc) still classifies as real and
still blocks — pinned by `TestWidenedGlobStillBlocksRealWork` in `test_benign_stash.py`.

**The gate.** `test_benign_stash.py` gained two cross-module contract tests that do
NOT re-derive from `_benign_stash`'s own production code: `TestKbCountsDerivationGate`
independently re-reads `kb_sync._regions()` and asserts `is_benign()` covers every
target; `TestBranchTreeMirrorDerivationGate` independently reads
`branch_pointer.LEDGER_REL` / `MIRROR_REL` and asserts both are benign (branch_pointer
is deliberately NOT imported by `_benign_stash`'s production derivation, to avoid the
import cycle — this test is the genuinely independent check that the outcome still
agrees). Both failed against the pre-fix hand-copied list (verified: `git stash` the
fix, re-run, 5 failures surface exactly the two known gaps; `git stash pop`, all green)
— the mechanism that stops a fourth recurrence, not a description of one that already
happened. `test_ledger_push_realgit.py` gained a third real-git fixture
(`stale_primary_with_kb_counts_hook_that_stages_mid_commit`) installing an actual
`.git/hooks/pre-commit` that regenerates a `02-LANDSCAPE.md`-shaped file mid-commit on
a stale/behind primary — proven to strand the commit (`dirty_blocked`) against the
pre-fix code and land cleanly (`pushed=True`, primary level with `origin/dev`) against
the fix. A fake-runner test cannot express this: a scripted `rebase` call returns a
canned code regardless of tree state, which is precisely why this bug survived three
rounds before a real-git harness caught it.

## §12c · The recurring rider stops being generated on feature branches at all (2026-09-23)

§12/§12a/§12b all treat a dirty KB-counts doc as an unavoidable rider to be tolerated
(stashed, restaged, or globbed) — a mechanism to survive the file existing. The owner's
gates-are-nets-not-walls directive names the deeper fix: stop generating that rider on
a feature branch in the first place. `scripts/hooks/pre-commit` step 2 now runs the
MUTATING `--update-kb-counts` (and its auto-stage) only when the committing branch is
`dev` itself; every other branch — i.e. essentially every commit under self-branching
mode — gets `--update-kb-counts --check` instead: read-only, warns on drift, writes
nothing, so there is nothing left to stash, restage, or glob-tolerate at the pre-rebase
dirty check `§12`/`§12a`/`§12b` hardened.

The regeneration itself did not disappear — it moved to the ONE place a derived
snapshot is actually meaningful: `noctus.dev.task_branch(action='integrate')`, on the
REBASED tip, right before the push. It shells out to the worktree's own `cli.py
--update-kb-counts --worktree-path <wt>` (the identical subprocess idiom the hook
itself used), then `git add`s + commits whatever that regen actually dirtied as ONE
scoped `chore(kb-counts): regenerate derived counts at integrate [auto]` commit —
mirroring the migration-renumber commit's `add`/`commit`-via-`runner` idiom
(`KB § PATTERNS/backend/database-rls.md` § the collision RENUMBERS). Best-effort:
a regen or commit failure is reported under the `kb_counts_regenerate` result key,
never raised — it never blocks a clean integrate, the same posture `settle_fn` and
the merged-tip check (`KB § PATTERNS/common/methodology-execution-discipline.md` § 6
addendum) already hold. Opt out with `regenerate_kb_counts_at_integrate=False`.

Why this closes §12b's root cause rather than adding a FOURTH tolerance layer: the
auto-improvement this section answers (2026-09-14) and the merge-driver patch
(`0d95a7250`) were both papering over PARALLEL branches each writing their OWN
snapshot of the SAME derived numbers into their own history — a conflict shape no
amount of stash/restage/glob widening on the READING side can prevent, because the
WRITING side kept happening N times (once per feature commit, per branch) instead of
once (at the moment a tip is actually about to land).


---

## §12d · The loop's root removed — the ledgers leave `dev` (2026-09-24)

§12 → §12c each hardened the SAME place: a ledger row committed on the primary
checkout, then rebased and FF-pushed to `dev`, racing every other ledger push and
every integrate. The owner's decision removes the place instead of hardening it
again. The append-only ledgers (branch-tree, worktree-salvage, auto-improvement,
vector-costs and its siblings, ship-consent) now live on the ORPHAN `origin/ledgers`
branch, written by `_ledger_store` with plumbing only (hash-object → mktree →
commit-tree → FF push, retried on the race). Plumbing never touches a working tree
or an index, so it cannot dirty the primary checkout, cannot diverge it from
`origin/dev`, cannot move the `dev` tip, and cannot cancel a CI run. 41% of `dev`'s
commits since 2026-08-01 were those ledger chores.

What stays until S4 (trigger T1: 7 consecutive days with zero ledger commits on
`dev` and no dual-read divergence): the dev copies (read via the dual-read), the
drains (`_drain_ledgers_from_primary`, `deliver_trailing_ledgers`, which also publish
this clone's spooled rows now), and the ledger-drain keeper. They exist only for
peers still running pre-move code. Full design: `KB § PATTERNS/common/ledger-store.md`.

## Automatic worktree reclamation (2026-10-09)

Cleanup used to be a discipline-only ritual; sessions that integrated and then ended, crashed or forgot left the worktree forever. Compliance by construction, two legs, both reusing existing code:

1. **`task_branch integrate` auto-cleans.** After the FF-push (and ledger drain) it runs the `cleanup` action for the same slug: merged check, refuse-if-dirty, `worktree remove` from the PRIMARY checkout, merged-branch delete, pointer -> `shipped`, claim release. The caller's cwd (usually the worktree) no longer exists afterwards (`result.auto_cleanup.cwd_removed`). A dirty tree is SKIPPED (`auto_cleanup.status=skipped`), never failing the integrate. Opt out: `keep_worktree=True` (CLI `--task-branch-keep-worktree`). Default is on for the real runner, off under an injected test `run` (same rule as `settle`).
2. **SessionStart backstop** `scripts/hooks/claude-session-start-worktree-sweep.py` (wired in `.claude/settings.json`) runs `cleanup_stale_worktrees(force=True, respect_min_age=True)` via cli.py. Every guard stays on: dirty / stash / lock / live pointer / 60-min recent-mtime / 60-min min-age (`respect_min_age` stops `force` from bypassing the age guard, so a peer's brand-new 0-ahead fork is never taken). Silent on no-op, one stdout line when it removed something, lock-file protected, never blocks (exit 0).

**The primary checkout follows `origin/dev` by construction (2026-10-09).** Everything that "runs the primary's cli.py" — `task_branch`'s fresh-subprocess fallback, this SessionStart sweep, the merged-tip gates — executed pre-integrate toolkit code until someone fast-forwarded the primary by hand (3x in one day: shipped gate fixes simply did not run). Now `task_branch integrate` (after the push + ledger drain, `result.primary_ff`) and the SessionStart child (first, with a fetch, under its own lock) call `mcp/noctusai/primary_ff.py` → `git merge --ff-only <remote>/dev` in the primary. It refuses — loudly, as a `skipped_*` status in the result / the next session's summary line — a non-`dev` branch, a detached HEAD, tracked modifications, a diverged `dev`, or an FF that would overwrite an untracked file; other untracked files are left alone. `merge` stays banned in `task_branch`'s git wrapper; this fixed ff-only argv is the one documented carve-out (it creates no commit and switches no branch). No `primary_write_guard` carve-out was needed: that guard intercepts Claude's own tool calls, not the toolkit.

**Integrate's critical path always returns (2026-10-09).** Two integrates hit the 1800 s fresh-subprocess timeout and came back `outcome_unknown` — the structural settle (noc-graph rebuild) ran TWICE inline (integrate + its auto-cleanup) and the primary FF's `post-merge` hook waited 271–346 s on an OpenAI embedding refresh (key out of credits → per-chunk 429 retries). Now: push → pointer → `primary_ff` → auto-cleanup return to the caller; the slow best-effort tail (settle, THEN ledger drain — order kept) runs ONCE in a detached child (`--task-branch-post-integrate`, log `<git-common-dir>/noc-post-integrate.log`), reported as `result.post_integrate = {status: scheduled, pid, log}`; the hook's memory-embeddings refresh is detached too (`noc-memory-embed.log`). Injected test runners keep the inline tail. The tail is COALESCED (flock `noc-post-integrate.lock` + `noc-post-integrate.rerun` marker): at most one settle runs fleet-wide on this machine, a concurrent request queues exactly one re-run (bounded passes) — concurrent settles had thrashed (graph build 25 s alone → 198 s under 3-way contention). Standalone `cleanup` uses the same detached tail.

A worktree whose pointer is stuck at the non-terminal `integrated-worktree-live` (crash between integrate's pointer write and cleanup, or a queue landing whose owner session never tore down) is reclaimed by the stale-worktree sweep once its work is on `origin/dev` — by SHA ancestry OR patch-id (2026-11-14: the merge queue re-applies commits with new SHAs, so ancestry-only left 26 landed worktrees immortal at 94% disk). Any genuinely unmerged commit keeps it `pointer_blocked`. → `KB § PATTERNS/common/storage-hygiene.md`
