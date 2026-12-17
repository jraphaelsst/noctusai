# Hardware admission budget — push the machine, behind a gate

> Mechanism: `noctus.dev.hw_admission` (`mcp/noctusai/tools/noctus/dev/hw_admission.py`)
> · config `deploy/fleet/hardware-budget.json` · capacity log `~/.noctus/hw-admission.ndjson`.
> Born 2026-11-04 (owner: "push the machine, but with safety gates … measure our actual
> system's capacity … make it dynamic … multiple setups and different machines").

## 1 · Why

> **Scope since 2026-11-05.** The merged-tree verification moved to the CI merge queue (KB § PATTERNS/devops/merge-queue.md), so this gate now admits only LOCAL heavy checks (scoped pre-enqueue suites, predeploy, ad-hoc runs). The 2026-11-04/05 storm — five integrates queued on two slots, one waiting 2h20m — is the reason: the laptop was running the same full suites CI runs anyway.

One 8-core / 8 GB laptop runs many Claude sessions, and each one fans out agents and
gates. On 2026-11-04:
- The load average reached 74, swap usage hit 5.4 of 6 GB, and about 31 Claude processes were running.
- The noctusai MCP server dropped.
- Two heavy suites overlapping starved each other. The RG integrate went false-red with 40
  vitest timeouts in tests the diff never touched, plus an e2e `page.goto` timeout.

Every heavy suite that ran **alone** was green. Overlap destroys verdicts, wastes the hardware,
and buys a rewrite instead of a save. A false-red is a reliability failure for us, and later for
clients.

## 2 · The rule

**Heavy work runs only when a machine-wide slot is free and the machine's measured
capacity admits it.**
- Heavy means: product pytest suites, vitest, playwright/e2e, vite build, local Whisper
  transcription (fallback only; the server is the default), and every
  `gate_sweep` leg, `task_branch` merged-tip gate and `predeploy_check` run.
- Light work never takes a slot: git, single tests, keepers, MCP reads, editing.

| Knob (phase `build`, owner-approved 2026-11-04; 2 slots since ~20:35Z) | Value |
|---|---|
| Heavy jobs at once, machine-wide | 2 (was 1 until 2026-11-04 ~20:35Z) |
| Workers inside one heavy job (`job_workers`) | 2 (vitest `--maxWorkers`, playwright `--workers`) |
| Admit when | a slot is free **and** CPU idle ≥ 15 % over 10 s **and** swap-out < 50 pages/s. No memory floor and no memory veto since 2026-11-04 ~23:15Z (both opt-in per phase: `min_reclaimable_mb`, `"memory_veto": true`) |
| Claude sessions | ≤ 3 (advisory: surfaced, not enforced) |
| Wait before giving up | 30 min, polling every 20 s |

**Two slots is the normal shape (owner, 2026-11-04 ~20:35Z: "make the 2-slot the normal
methodology" · "lower the cpu limit to 15%, not 25%").** Evidence: trial-mh2-mem
(17:10–17:57Z) ran 40.6 jobs/h with 2 failed and 0 timeouts, against 21.8 jobs/h with 13 failed
+ 6 timeouts at one slot (06:30–16:52Z). Its auto-abort came from swap while ZERO slots were
held — ungated load — which is why aborts now count gated samples only (§7). Memory stays the
binding limit, but it is guarded by SWAP, not by a free-memory floor. Every session uses both
slots; nothing to opt into.

**The gates are CPU % + slot count (owner, 2026-11-04 ~23:15Z: "all my shit is stopped because
of the 2 slot rule with 63% cpu idle … After setting % + number of slot gates, we set the rule
back up").** The memory-aware veto required free memory − the job's expected peak ≥ 1 GB, i.e.
~2 GB free; this box idles at 1.3–1.7 GB with 7 sessions and one job peaks at 0.9–1.1 GB, so
the 2nd slot stayed empty at 63–80 % CPU idle and the FIFO head (vetoed) blocked every waiter
behind it for 30+ min. Lesson: a gate whose threshold sits inside the machine's normal idle band
is not a safety net, it is an outage — calibrate a floor against the idle distribution before it
gates. Swap-out stays the memory net (admission + the trial abort).

**Machine-wide OFF switch:** while `~/.noctus/hw-admission-suspended` exists, every heavy job is
admitted at once (verdict `suspended`, logged as `suspended_admit`) and current waiters leave the
line. Its text is the reason. Owner-only lever, for when the gate itself is the incident; remove
the file to re-arm. Older code copies ignore it — they honor `NOCTUS_HW_SLOT_HELD=<reason>`.

**The slot bounds how many jobs run; `job_workers` bounds how wide each one fans out.**
With one slot, a single `vitest run` still started about 7 workers on the 8-core M2. The cap
is applied where real gate subprocesses launch (`gate_sweep._default_run_gate` via
`hw_admission.cap_worker_argv`). An explicit cap already in the command wins. Without the knob
the default is cores / (2 × `max_heavy`), and an unreadable budget gives 1. `hw_admission.py run`
caps a known fan-out command too. Every `ran` / `not_admitted` row carries a top-level
`job_workers`: the cap the job ran with, or null for a job with no fan-out. That field is the
contract `usage_eval` reads; never parse it out of argv. Pytest runs
single-process here (no xdist), so it needs no cap.

**Don't gate on load average alone on macOS.** It counts threads blocked on I/O and memory,
and it decays slowly. On 2026-11-04 the load was 21–29 while the CPU sat 89 % idle. Memory
is the binding limit on this machine.

**Swap-out is a rate over the MEASURED interval, in pages.** `swapout_per_s` is
pages/s (16 KB pages on Apple Silicon); `swapout_mb_per_s` is the same rate in MB, and
`elapsed_s` is the interval it was divided by. Until `probe_version` 2 (2026-11-04) the
probe divided by the nominal `sample_s`. Under load the interval stretches (`top`'s
startup alone can take many seconds), so the old rows read about 10× high: 35669/s at
04:02Z. Read any row without `probe_version`, or with version 1, as an upper bound.
Every log row carries `probe_version`, and `usage_eval`'s sync copies it into
`dev_telemetry_os.extra`. Bump it whenever a metric changes meaning.

## 2a · Heavy tests run on GitHub; the laptop runs only small and fast (2026-11-16, hardened 2026-12-16)

Owner's top priority: the single laptop slot was slowing all work (ten sessions, hours of queueing, swap 9/10 GB, runs killed
for low memory). Every HEAVY pytest / vitest / `npm test` run goes to a GitHub Actions runner **by construction**.

**The rule (owner, 2026-12-16: "o que for pesado no GitHub, local só rápido e pequeno").** Commit + push your branch,
then run ONE test command per call; heavy goes to GitHub automatically. A heavy run that cannot go remote is **refused**
(exit 75, nothing ran, the fix named), never run on the laptop as a fallback. Why the hardening: over 30 days the
"loud fallbacks" sent 2028 runs to the laptop against 250 remote runs (1381 of them only because of a trailing
`2>&1 | tail -N` / `| grep` or a `PYTHONPATH=` prefix); one session alone put three heavy suites on the laptop
(11 GB swap, load ~13, 32 vitest tests red from load).

- **Small and fast = may run locally without asking** (`remote_test.small_reason` + `p90`): at most **5 named test
  files** (`t.py`, `t.py::x`, `a.test.tsx`), or a `-k`/`-t` narrowed run over at most 5 explicit targets, or a command
  whose **recorded p90 is under 60 s** (≥ 3 samples of the same command: local `ran` rows and remote test-step seconds,
  filed under `cmd_key`). Evidence for the numbers: 2445 pytest summaries in `~/.noctus/hw-runs` — < 60 tests p90 29 s,
  60-150 tests p90 62 s, 400+ tests p50 137 s; a test file holds ~10-30 tests. A directory, a bare run, an xdist
  `-n N` fan-out or a vitest substring filter is never small by shape. Everything else is **heavy**.
- **Write runs stay local, classified.** An env name or flag that regenerates files (`NOC_UPDATE_GOLDENS=1`,
  `*UPDATE*`/`*REGEN*`/`*GOLDEN*`/`*SNAPSHOT*`, `-u`, `--snapshot-update`, `--force-regen`) must write into THIS tree:
  `local-write`.
- **Overrides.** `--local` / `NOCTUS_TEST_BACKEND=local` (also written inline in the command) is an explicit,
  logged `local-override`; `--remote` / `=remote` sends even a small run remote.

- **One entry.** `hw_admission.py run --job X -- <cmd>` first calls `remote_test.try_remote`
  (`mcp/noctusai/tools/noctus/dev/remote_test.py`). Engineers' briefs say "push, then `hw_admission run`"; a bare
  heavy command is rewritten into that form by the `heavy_run_guard` (§6a), so both paths are remote by default.
- **The shape that goes remote** (`remote_test.read_shape`): `[cd DIR &&|;] [VAR=v | export VAR=v | source
  .../activate]... [VAR=value ...] [timeout N | env -u X | nice ...] <test cmd> [args] [2>&1] [> file] [| tail | grep |
  head | cut | sort | uniq | wc | cat | tee | tr | sed]`. Variables the command itself assigns, `$PWD` and `~` are
  expanded. The **filters and redirects run locally on the remote output**; the exit code is the TEST's, never the
  filter's (a `| grep` with no match cannot turn a green red). A heredoc, a second command, `$(...)` or an unknown
  `$VAR` is not the shape: such a command runs locally only when every test command in it is small, else it is refused.
- **Env forwarding.** An explicit allowlist goes to the runner as the optional `test_env` input (sent only when
  non-empty): `PYTHONPATH` (each entry rewritten relative to the repo root, put before the workflow's own),
  `NOC_*`, `NOCTUS_*`, and CI-safe flags (`PYTHONHASHSEED`, `PYTHONDONTWRITEBYTECODE`, `PYTHONUNBUFFERED`,
  `PYTHONWARNINGS`, `PYTEST_ADDOPTS`, `TZ`, `LANG`, `LC_ALL`, `CI`, `NO_COLOR`, `FORCE_COLOR`). `PATH`, `VIRTUAL_ENV`,
  `HOME` are dropped (the runner has its own toolchain) and named; a secret-looking name or anything else is refused,
  named. The runner re-validates (`validate_env`).
- **What runs.** Exactly the one test command from the same subdirectory, same args, at the **pushed** head sha,
  through `.github/workflows/remote-test.yml` (`workflow_dispatch` inputs `ref`, `sha`, `workdir`, `cmd`, `nonce`,
  `key`, `test_env`). The workflow checks out `ref`, refuses a `sha` that is not its head, validates the
  command against an allowlist (pytest, python -m pytest, vitest, npx vitest, npm test: `validate_argv`, run by the workflow
  itself, no shell), sets up the toolchain (`.github/actions/python-test-env` / seed-frontend + `npm ci`), runs the
  command and prints `NOC-REMOTE-TEST-EXIT=<rc>`. No secrets, `permissions: contents: read`, one job, concurrency
  group per ref+workdir+cmd with `cancel-in-progress` (a re-dispatch cancels the stale run). Test-asserted.
- **Same contract as local.** Progress lines on stderr (`REMOTE-TEST START … run=<url>`), the pytest/vitest summary on
  stdout, the **exact** exit code of the test command. The caller verifies the run's `head_sha` equals local HEAD
  before trusting the code (verdict-channel integrity). A run that did not finish, finished at another sha, or never
  printed the marker exits **75** (unmeasured, never green or red), like "not admitted".
- **Run attribution (2026-12-12).** Two dispatches ~1s apart on one branch+sha once both reported the SAME run (the
  client took "the new run at this sha"), so one suite's green stood in for another's verdict. Each dispatch now
  sends a fresh `nonce` that the workflow renders into its `run-name` (`Remote test [<nonce>] …`); the client judges
  ONLY the run whose `display_title` carries it and re-checks the title after the watch. Dispatched but not
  identifiable = **75** (`conclusion: unidentified`), never a borrowed verdict. A branch whose `remote-test.yml`
  predates an input gets HTTP 422 on dispatch: a refusal naming "rebase onto origin/dev".
- **Branch resolution.** The dispatched ref is the remote branch holding HEAD: the configured upstream (`@{u}` on
  `origin`) when its tip is HEAD, else the same-named branch, else any `origin` branch whose tip is HEAD — so a
  harness worktree's local `worktree-agent-xxxx` pushed as `feat/<slug>` runs remotely.
- **Refusals, never a silent local run** (`REMOTE-TEST REFUSED: <reason>. Nothing ran (exit 75).` + `fix:`): uncommitted
  changes (fix: `git add -A && git commit && git push origin HEAD:refs/heads/<branch>`), unpushed HEAD (fix: the push),
  detached HEAD, a heavy multi-command script (fix: one test command per call), `gh` missing/unauthenticated,
  `remote-test.yml` missing on GitHub. **Decided 2026-12-16 (D-testes-pesados-sempre-no-github-001): refuse, never
  auto-push** — a push runs the ~20 pre-push keepers whose refusals the agent must see and fix, and a test tool stays
  side-effect free. Local by design, no row: build/playwright. Local, one row each: `local-small`, `local-write`,
  `local-nested` (inherits a slot), `local-override`.
- **Telemetry.** `~/.noctus/hw-admission.ndjson` gets ONE `test_backend` row per decision (`decision` = remote |
  local-small | local-write | local-override | local-nested | refused, `reason`, `cmd_key`) plus `remote_run` outcome
  rows (`run_id`, `sha`, `wall_s`, `test_s`, `outcome`); local `ran` rows carry `outcome.cmd_key`.
  `hw_admission action=report` -> `backends.decisions` (counts, refusal reasons, `remote_share_of_heavy` = remote /
  (remote + local-override + refused), `local_small_ratio`); `remote_fallback` rows are the pre-2026-12-16 history.
- **Stale slot files.** Lock files at index >= `max_heavy` (a lowered budget) are swept on slot acquisition
  (`sweep_excess_slots`); a still-flocked one is reported, never touched.
- **Gate row.** `noctus.dev.gate_alignment` declares `remote_test_default` (mechanism: the single `run` entry + the guard's
  rewrite context and the engineer brief, which teach "commit + push, one test command per call"; backstop: the
  refusal in `try_remote` + `tests/test_remote_test.py`; telemetry: the `test_backend` rows above).

## 3 · Guarantees

- **No silent start.** A job that isn't admitted is **not run**:
  - `gate_sweep` records it as `waiting_for_slot`, and the verdict is `inconclusive`.
  - `task_branch integrate` returns `waiting_for_slot` and does not push. There is no
    accept-anyway path.
  - Shell runners get exit code 75.

  This replaces the per-session "wait ≤ 15 min for load < 12, then start anyway" fallback,
  which was a silent bypass.
- **Machine-wide.** Slots are `flock`s under `~/.noctus/hw-slots`, shared by every session
  and worktree. The OS frees a slot when its holder dies. Child processes inherit the
  parent's slot (`NOCTUS_HW_SLOT_HELD`), so a nested run never deadlocks.
- **Fail closed.** If the budget is missing or malformed, the result is `budget_error`
  (not admitted). There is never a fallback to "no gate".
- **Tests stay real.** The gate wraps real subprocess runs only. An injected test runner
  passes `admit=None` as a declared parameter, so nothing is patched.

## 4 · Dynamic per machine

- Phase resolution: `NOCTUS_HW_PHASE` > `hosts[<hostname>].phase` > top-level `phase`.
- `hosts[<hostname>].overrides` changes individual knobs for one machine. A new machine adds
  its own `hosts` row.
- The `stable` and `big-box` phases are placeholders. Set them from data:
  `noctus.dev.hw_admission action=report` summarizes every admitted run (wait, duration,
  peak child RSS, metrics at admit) and every refusal.
- The same file becomes the owner-editable setting in core admin. That's queued under platform
  observability (memory `project-platform-observability`).

## 5 · Adaptive re-check timer

`action=sample` logs one monitoring tick. `recheck_timer()` then works from the measured
overload episodes:
- **Window:** 7 days, so it sees both the daily and the weekday rhythm and still adapts
  within a week.
- **Re-check interval:** the median overload episode length × 1.1 (a little longer than the
  typical episode), clamped to 60–1800 s.
- **Pattern change:** `pattern_changed` is set when the last 24 h median differs from the
  7-day median by more than 30 %.
- With no data yet, the interval defaults to 900 s.

This is the first instance of the platform observability organ: telemetry, then a baseline,
then change detection, then alerts.

## 6 · How to use

- **Status:** `noctus.dev.hw_admission` (or `python mcp/noctusai/tools/noctus/dev/hw_admission.py status`).
- **Any heavy shell run:**
  `python mcp/noctusai/tools/noctus/dev/hw_admission.py run --job <kind:target> -- <cmd…>`
- **Self-gating tools — don't wrap them.** `gate_sweep`, `task_branch` integrate and
  `predeploy_check` take the slot themselves, and they do it AFTER their cheap preconditions
  (stale tree, measured tree identity). An outer `hw_admission.py run` wrapper waits first and
  checks second: on 2026-11-04 a wrapped `gate_sweep` waited 57 min, then was refused as
  `refused_stale_tree`. A wrapper is harmless (the inner call inherits the slot) but costs
  the wait. `predeploy_check` takes no slot when GitHub already ran its two heavy legs on the
  exact commit (2026-12-07): what is left is network reads.
- **Time-boxes count running time, never slot-wait.** The `task_branch` merged-tip ceiling
  (`NOCTUS_GATE_OVERALL_CEILING_S`, default 3600 s) runs on an active clock that advances only
  while one of the sweep's gates is running. Before 2026-11-04 it was a wall-clock deadline.
  Once gates had to wait for the slot, a ~25-gate integrate at `max_heavy` 1 timed out with 6
  gates never run. Admission must never turn a runaway guard into a guaranteed timeout: wait
  limits belong to `heavy_slot` (`wait_s`), run limits to the ceiling.
- **An e2e gate must serve its OWN tree.** Every `playwright.config.ts` here uses a fixed
  `webServer.port` with `reuseExistingServer: !process.env.CI`. When something already listens
  on that port (another worktree's dev server, a baseline run, another session's e2e),
  Playwright silently reuses it and the spec tests a different tree. That gives a false red
  (e2e:core, two integrates in a row, 2026-11-04), or a false green for code never served.
  `gate_sweep` therefore checks the port before the slot wait AND right before launch. If the
  port is busy, the gate reports `HARNESS INVALID` (`webserver_port_free`, naming the pid),
  does not run, and is not counted. It also runs e2e with `CI=1`: reuse is off, and the config's
  CI settings apply (retries 2, github reporter), the same as CI.
- **Waiters queue first-come, first-served; an integrate waits its turn instead of quitting.**
  Before 2026-11-04 every waiter polled for a free slot independently, which is a race with no
  fairness. noctusai-04's integrate 6 lost that race to another session's 9 predeploys, gave up
  after `wait_s` (1800 s) as `waiting_for_slot`, and needed a human to relaunch it. Now:
  - Every `heavy_slot` waiter drops a ticket in `~/.noctus/hw-queue/`. Only the oldest live
    tickets (as many as there are free slots) may try a slot. Tickets of dead pids are swept.
  - Each move in line writes a `queued` row to the capacity log, with `queue_position`, `ahead`
    and `eta_s` (median recent run duration × rounds ahead). `status` lists the `queue`, and
    `Admission.queue_position` lands on the `ran` and `not_admitted` rows.
  - `task_branch` integrate's merged-tip gates queue against ONE shared deadline
    (`hw_admission.shared_deadline_admit`): `NOCTUS_INTEGRATE_SLOT_WAIT_S`, default 4 h. Only
    after that is the result `waiting_for_slot`.
  - The queue is best-effort across code versions: a waiter on older code still races, but it
    can only jump queued waiters, never an admitted job.
- **An integrate retry runs only what changed.** Before 2026-11-04 every retry re-ran all ~30
  merged-tip gates from zero (~45 min), including gates already green on identical inputs. Each
  retry was a new lottery against load, on a moving `dev`. Now `task_branch` integrate (the
  merged-tip check and its baseline) turns on `gate_verdict_cache`, and a GREEN is reused when
  its key is unchanged. The key combines:
  - the gate's argv and cwd;
  - the git tree ids at HEAD of its input closure, plus every root-level tracked file;
  - a runner fingerprint: the `gate_sweep` and `harness_signatures` source, the interpreter and
    `node` stamps, the e2e CI flag, and `job_workers`.

  The input closure depends on the gate:
  - product gates use `products/<slug>/`, `seed/`, `templates/` and `deploy/`;
  - seed gates use `seed/` and `templates/`;
  - mcp, keeper and contract gates read the whole repo, so they are never cached.

  The cache only stores unambiguous greens: no harness flag, timeout, slot wait or `false_red`.
  A dirty closure is never looked up or stored. A hit costs no slot. It carries `cached_from`
  (tip, ts, original duration), and the sweep warns with the list of reused gates. The store is
  `~/.noctus/gate-verdicts.ndjson` (machine-local); the kill switch is
  `NOCTUS_GATE_VERDICT_CACHE=off`.
- **A red under load re-runs its failing tests once, alone, before it counts.** At
  `max_heavy` 1, integrates 4 and 5 (2026-11-04) each failed on a DIFFERENT timing-sensitive
  test that passed in isolation: one vitest assertion at 2333 ms, and one pytest failure that
  nobody could name. `gate_sweep` now handles this in two ways:
  - Pytest gates carry `failing_tests`, the node ids parsed from the `FAILED`/`ERROR` lines.
  - When load/core is at least `LOAD_PER_CORE_SUSPECT` (1.5), a vitest or pytest red with at
    most `RERUN_MAX_FAILING` (10) named failures re-runs ONLY those tests once, in the same slot.
    - Green on the rerun: the gate is not red, and it is marked `false_red` plus
      `flaky_under_load`. The `false_red` flag also lands on the capacity log's `ran` row
      (`outcome.false_red`) for usage_eval.
    - Red again: it is a real red, carrying the rerun's names.
    - No verdict (usage error, nothing collected): the first red stands.

  On a quiet host a red stays red with no rerun, because a failure there is signal. The vitest
  timeout-shaped rerun (all failures are timeouts) is separate and fires on any host.
- **Pin the tree for evidence runs.** Run predeploy against a tree nothing will
  fast-forward under it: `--predeploy-check <slug> --worktree-path <detached worktree>`.
  The result carries `tree.head_start` / `head_end` / `behind_origin_dev`. A HEAD that moves
  mid-run makes it `inconclusive` (`tree_moved`), because a straddled run judges neither tree.
- **Before dispatching agents:** check status. If the result is `would_wait`, hold and
  re-check on the timer instead of dispatching.

## 6a · Enforcement: the heavy-run PreToolUse guard

The wrap rule used to be discipline-only (one agent file + this doc), so on 2026-11-04 several
sessions ran suites ungated (1,253 + 273 + 568 tests) and the 8 GB machine swapped. Gate and
methodology ship together: the heavy-run judge, wired since 2026-11-14 through the ONE Bash rewrite hook
`scripts/hooks/claude-guard-bash-rewrite.py` (composed with the background wrapper, hw_admission innermost,
`bg_run.py` outermost: `KB § PATTERNS/common/background-agent-lifecycle.md` Rewrite chain; the former standalone
hook script was retired into it; fail-closed via
`_guard_failclosed`, marker `[noc-guard:heavy-run]`, PreToolUse on `Bash`) over the pure
`mcp/noctusai/tools/noctus/dev/heavy_run_guard.py::decide`.

- **Matched** (per command segment, shlex token scan, so `cd x && pytest`, `a | pytest`,
  `(pytest)` and `bash -c "..."` are seen): `pytest` / `py.test` / `python -m pytest`,
  `vitest`, `playwright test`, `vite build`, `npm|pnpm|yarn [run] test|build[:x]`, and the
  same behind `npx` / `pnpm exec` / `uv run [opts]`. Wrapper flags are skipped, so
  `nice -n 10 pytest` is judged (2026-11-07; before, `-n` was read as the command).
- **Local Whisper (2026-11-07, owner rule "transcription runs on the server"):** the
  `whisper` / `faster-whisper` / `whisperx` CLIs, `python -m *whisper*` and
  `python <…whisper….py>`. The deny message points to `noctus.transcription.transcribe` /
  `.batch` (`segmentos=true`) FIRST. It offers the `--job whisper:local` wrapper only for
  after a real server failure. → `KB § PATTERNS/common/instagram-content-analysis.md` §2.
- **Allowed:** a segment that runs `hw_admission.py` (the wrapped command is its argument);
  `--collect-only` / `--co` / `--version` / `--help` / `-h`; commands that merely mention the
  word (`grep pytest f`, `echo "pytest"`).
- **REWRITE, not deny (2026-11-14):** the guard knows the correct form, so it PRODUCES it. A heavy
  run (anything but local Whisper or an unparseable command) is rewritten via `updatedInput` into
  `<absolute venv python> <abs>/hw_admission.py run --job <derived> --wait-s 7200 -- bash -c '<the whole
  original command, shlex-quoted>'`; the allow carries `additionalContext` `[noc-guard:heavy-run] REWROTE …`
  and a guard-event row `outcome=rewrite`. The whole command travels as ONE job, so the compound "heredoc
  writes the test, then runs pytest" works (the heredoc is inside the quoted argument). A `cd` inside it no
  longer persists in the session shell. Why: 206 denies in 22 sessions were each a wasted round trip; a gate
  that knows the answer should not make the agent retype it. Local Whisper (policy: server first) and an
  unparseable command (cannot quote what cannot be parsed) are still refusals.
- **Escape:** inline `NOC_HW_UNGATED_OK=<non-empty reason> <cmd>`; the reason is echoed to
  stderr. An empty reason is still a deny. Use it only when the gate itself is what is being
  debugged. The escape is read BEFORE parsing (2026-11-05), so it works on a command the
  scanner cannot parse; it used to be checked only after a successful parse.
- **Heredocs + newlines (2026-11-05):** a heredoc body is data and is not scanned
  (`cat > run.sh <<'EOF' … pytest … EOF` writes a script, it runs nothing), unless the heredoc
  feeds `bash`/`sh`/`zsh`. Newlines outside quotes separate commands (`cd x⏎pytest` is judged).
  Before this, writing a test-runner script was refused as an ungated run, and an apostrophe
  in any heredoc body made the whole command "unparseable" and refused.
- **A gated pytest run proves a test ran, or it fails (2026-12-02, N=2).** The rewrite wraps the whole command in
  `bash -c`, so its exit code was the LAST pipeline stage's and its `python`/`pytest` came from the caller's PATH:
  `python3 -m pytest x | tail` or `... || true` under a pytest-less system python exited 0 with
  `No module named pytest`. `hw_admission.run_streamed` now: (1) leads the child PATH with the project venv
  (`project_venv_bin`: this tree, else the primary's; seam `NOCTUS_HW_VENV_BIN`); (2) REFUSES before running
  (exit 78, `HW-RUN REFUSED`) when a pytest command's interpreter is missing or cannot `import pytest`;
  (3) runs `bash -o pipefail -c`; (4) turns an rc 0 with no `N passed` line, or one printing
  `No module named pytest`, into exit 76 (`HW-RUN NO-VERDICT`; `-qq` exempt). Exit 75 additionally prints
  `HW-RUN NOT RUN`: nothing in the command executed, including a heredoc that writes the test file. The
  rewrite chain (bg_run -> hw_admission -> command) preserves the status; only the inner shell lost it.
  Tests: `mcp/noctusai/tests/test_hw_admission_verdict.py`.
- **Self-gating tools are untouched:** `task_branch` integrate, `gate_sweep` and
  `predeploy_check` spawn their gates inside the MCP server process; a PreToolUse hook only
  sees the agent's own tool calls, never an MCP server's subprocesses.
- **Limits (stated):** `$(...)`, backticks, `xargs pytest`, aliases and wrapper scripts are not
  resolved; the hardware gate and CI stay the backstops.

## 7 · Load experiments: time-boxed trials

To find this machine's real limit (the point where adding concurrency stops adding throughput,
or starts producing false-reds), raise the limit in **scheduled, measured steps**:

- **Where the steps live.** `schedule` entries in the budget file
  (`{phase, from, until, hosts, abort}`), applied to the whole machine. While an entry is
  active it overrides `hosts[].phase`; the env var `NOCTUS_HW_PHASE` still wins.
- **First run, 2026-11-04.**
  - Baseline A: `build`, 03:45Z–05:45Z.
  - B: `trial-mh2` (two heavy jobs at once, CPU-idle floor lowered to 25 %), 05:45Z–07:45Z.
  - C: `trial-mh3`, 07:45Z–08:25Z.
  - A step with 4 heavy jobs runs only if `trial-mh3` comes out clean.
- **Every row is tagged.** `sample`, `ran` and `not_admitted` rows all carry `phase`. `ran`
  rows also carry `outcome` (exit code, harness_suspect, timed_out).
  `report(since, until)['by_phase']` compares the steps.
- **Automatic abort.** If `consecutive` samples in a row breach the limits (reclaimable
  memory under 500 MB, or swap-out at or above 50 pages/s), the trial is aborted. The abort is
  stored in `~/.noctus/hw-trial-aborts.json`, keyed to that step (`phase@from`), and the
  machine goes back to its normal phase for the rest of that window. **Every later step chained
  to it** (its `from` equals the previous step's `until`) is cancelled with it, by construction
  (`cancelled_steps` on the `trial_aborted` row). A stepped experiment never climbs past a
  failed step: on 2026-11-04, `trial-mh3` had to be cancelled by hand after `trial-mh2` swapped.
- **The slot count is a ceiling; memory decides the second job.** A heavy job joining others
  is admitted only if `reclaimable − expected peak ≥ min_reclaimable_mb`. The expected peak is
  the p90 of that job's measured `children_peak_rss_mb`, else its kind's (`gate:pytest`), else
  `default_job_peak_mb` (1024). The measure is the largest single child, so multi-process jobs
  are under-counted: treat it as a floor. The first heavy job is judged by the plain
  thresholds only.
- **How to read verdicts during a trial.** A red under `trial-*` is a data point. It still
  blocks the integrate, because reds always block. Re-run it at `build` before trusting it or
  fixing anything. A green under load can be trusted: overlap produces false-reds, not
  false-greens.
- **The output.** The knee: the highest concurrency where throughput still rises and the
  false-red rate stays near 0. Write it into the budget as a durable phase row, and record
  the rationale here.

- **Only gated samples count toward an abort** (owner, 2026-11-04). trial-mh2-mem aborted at
  17:57Z partly on a sample that held ZERO slots but swapped at 3023 pages/s from Chrome and
  ungated sessions. That penalized the gate for load it never admitted. A sample with
  `busy_slots == 0` now neither counts nor breaks the streak, and admission still refuses new
  work on a swapping machine. Machine-wide counting comes back with `"count_ungated": true` in
  the rule.
- **Results so far (usage_eval, noctusai-3d).**
  - 1 slot, 06:30–16:52Z: 21.8 jobs/h, 13 failed + 6 timeouts, swap max 396 MB/s.
  - 2 slots + memory-aware admission (trial-mh2-mem), 17:10–17:57Z: 40.6 jobs/h, 2 failed,
    0 timeouts, same average wait, swap max 144 MB/s.
  - Next step: trial-mh3-mem (3 slots, memory veto, `job_workers` 2), 21:00–23:00Z (moved from 19:20Z: the stop-rule change could only land after the queue drained).

## 8 · Measured by

Every admission and sample in the capacity log is joined with Claude usage (tokens, cost, chars per session) by `noctus.dev.usage_eval` — before/after any phase change, `action=compare`. → `KB § PATTERNS/devops/usage-evaluation.md`

The CURRENT numbers, the process that produced them (`process_version`), every cycle's evidence and the deferred auto-tune + observability-organ phases live in the roadmap: `project-history/roadmaps/hw-capacity-calibration-2026-11.md`. Read it before sizing parallel work.

## Open items

- Pre-commit wall time under load (2026-11-19): a hook commit took ~6-7 min while several heavy sessions held the machine; the keepers in `scripts/hooks/pre-commit` are not admitted through the hw gate, so they compete with it. Measure per-keeper wall time (`--gate-alignment walls`) and decide which diff-scoped keepers can skip on unrelated paths.
