# Dispatch-engineer tuning — making background engineers fast & cheap

**What this is.** The measured cold-start cost of a dispatched engineer subagent + the levers that cut it. Born 2026-05-25 from a live audit: read a *running* engineer's first-message token usage and found ~65k tokens loaded **before any useful work**, most of it waste. Sibling of `KB § PATTERNS/architect/branching-dispatch.md` (the dispatch RUNBOOK — this is the per-engine *efficiency* layer), `KB § PATTERNS/common/self-branching-mode.md` (§5a worktree env), `KB § PATTERNS/common/agent-reading-discipline.md` (narrow-read).

> **One-liner:** an engineer should boot with **its files + the noctusai toolkit + a tight brief — nothing else**. Every other token at spawn (400 unused tool names, the whole skill list, a model heavier than the task) is pure latency you pay on every dispatch.

---

## 1 · The cold-start tax (measured, not estimated)

Method (repeatable — **the audit IS the tool**): a background subagent's transcript is at `/private/tmp/.../<sessionId>/tasks/<agentId>.output` (JSONL). Its **first assistant message** carries `usage.cache_creation_input_tokens + input_tokens + cache_read_input_tokens` = the boot context. Read it; that's ground truth, not a guess.

Live engineer (`ae6ef9672df957715`, 2026-05-25) booted at **~65k tokens** before its first action:

| Loaded at spawn | ~tok | Engineer needs it? |
|---|---|---|
| `CLAUDE.md` (auto, 86 KB) | 21.6k | partially (router) |
| `MEMORY.md` (auto, ~77 KB) | ~19k | mostly ❌ |
| **deferred-tool list (~400 names)** | ~8–12k | ❌ — only `mcp__noctusai__*` ever called |
| skill listing (12 skills) | ~1.5k | ❌ |
| `engineer-seed.md` | 3k | ✅ |
| MCP-server instructions + brief | ~2k | ✅ |

*`engineer-seed.md` since grew to 236 lines / ~30 KB (≈7.5k tok) by accretion; the 2026-09-22 slim cut it to 76 lines / ~9 KB (≈2.3k tok, chars÷4) — depth moved behind `→` pointers, the architect-only half to §4d.*

The **deferred-tool list** looked like the cheapest waste to kill — every engineer is handed the names of `mcp__docker__*`, `mcp__cloudflare__*`, `mcp__n8n__*`, `mcp__waha__*`, `mcp__supabase__*`, all `claude_ai_*` connectors (**104 names!**), Chrome, Stripe, Figma, Gmail… ~300 tools it never invokes. **⚠️ MEASURED CORRECTION (2026-05-25, §3): a per-agent `tools:` allowlist does NOT remove these.** The deferred-name list is **session/connector-global** — a function of the *connected* MCP servers (`.mcp.json`) + the user's claude.ai account connectors — independent of any agent's `tools:`. A scoped engineer's first delta still carried 295 names (docker 19 · cloudflare 26 · claude_ai_* 104 · waha/n8n/supabase 38 · noctusai 126). So cutting this bloat is a **session/account lever** (disable unused connectors — see L7), NOT a per-agent one. `product-engineer.md` having shipped without a `tools:` allowlist was still worth fixing — for **least-privilege/safety**, not tokens.

---

## 2 · The levers (status as of 2026-05-25)

| # | Lever | Mechanism | Win | Status |
|---|---|---|---|---|
| **L1** | **Scope `tools:`** on `product-engineer.md` | allowlist `Bash, Read, Edit, Write, Grep, Glob, mcp__noctusai__*` **gates INVOCATION** to file/search/shell + the noctusai toolkit (`mcp__<server>__*` wildcard works). **⚠️ Measured (§3): does NOT remove the deferred-tool *names* from injected context** — 295 names persist regardless | **least-privilege/safety, ~0 token saving** (NOT ~12k as first asserted): engineer can't invoke WhatsApp / delete CF DNS / run docker / **dispatch** (no `Agent` tool ⇒ "engineers execute, never dispatch") | ✅ shipped (for safety) |
| **L2** | ~~`model: sonnet` default + Opus-on-demand~~ → **`model: opus` everywhere** | frontmatter sets the subagent model | retired 2026-12-11: the wall-clock win did not pay for the rework (§4) | ❌ retired — every dev agent runs Opus 5.5 |
| **L3** | **Worktree env pre-wire** | `noctus.dev.task_branch action=start wire_env=True` symlinks PRIMARY `node_modules` + re-points `@noctusai/{lib,seed}` at the worktree (§5a recipe) | engineer can `vite build`/`vitest` in its own worktree instead of the slow hand-wire dance (was *the* biggest time-sink building ResourceManager) | ✅ shipped |
| **L4** | **Scoped verification** | brief Acceptance names the narrowest check (one test file / one product build / one grep); the full compliance gate is the **architect's** single integration-time run on a clean tree | saves 5-6 min × every engineer in a wave | ✅ codified in `product-engineer.md §6a` |
| **L5** | **Tight, concrete briefs** | exact `Files-to-modify` + a grep/test Acceptance line removes the engineer's exploration phase | the real speed win — exploration, not model speed, dominates a loose dispatch | ✅ standing (`product-engineer.md §11`) |
| **L6** | **Stale-worktree hygiene** | `noctus.dev.mole` / `noctus.dev.cleanup_stale_worktrees` (dry-run default; never touches locked/active/uncommitted) | 28 stale worktrees = 2.6 GB clutter slowing creation + disk; sweep between waves | 🔁 run between waves |
| **L7** | **Disable unused claude.ai connectors** (the REAL deferred-bloat cut) | the ~10k deferred-name bloat is dominated by **104 `claude_ai_*` connector names** (Ahrefs/Canva/Daloopa/DevRev/Docusign/Figma/Gamma/Harvey/Moody's/Postman/S&P/Udemy/Windsor/Cloudinary/Atlassian/Clarify…) — none used in noc dev. These come from the **user's claude.ai account connector settings**, not the repo → turning off the unused ones at the account/workspace level drops them from *every* session's deferred list (main + all subagents) | ~the only lever that actually shrinks the deferred bloat (L1 can't — it's session/connector-global) | ⏳ **user action** (account-level, surfaced) |

**Not adopted (with rationale):**
- **Project-level `disallowedTools: ["mcp__docker__*", …]`** — would also blind the *main* session (architect legitimately drives docker/n8n/waha/supabase) **and** (per the L1 measurement) likely wouldn't strip the deferred *names* anyway. The connector-disable (L7) is the right cut for the unused `claude_ai_*` chunk. ❌
- **`model: haiku`** — Haiku doesn't support Tool Search ⇒ loads *all* tools upfront, defeating L1. Sonnet is the floor. ❌
- **Trim `CLAUDE.md`/`MEMORY.md` auto-load** — biggest single chunk (~41k) but (a) `CLAUDE.md` is the shared router; trimming is lossless-doc-refactor *surgery* affecting the main session too (`KB § PATTERNS/common/lossless-doc-refactor.md`), and (b) there is no reliable per-agent opt-out of `MEMORY.md` in `.md` frontmatter without `autoMemoryEnabled:false` globally (which hurts the architect's recall). Deferred as a separate, deliberate effort — **named here so it's non-silent**. ⏳

---

## 3 · How to verify a tuning change worked

After a tuning change, dispatch one engineer and read its first-message `usage` (§1 method) — **measure, don't assume** (this section exists because an asserted win was measured false). What 2026-05-25 actually found, scoped engineer `adf5aaaee` (Sonnet) vs unscoped `ae6ef9672` (Opus):
- **`model`** correctly flipped to `claude-sonnet-4-6` (frontmatter applied). ✅ L2 works.
- **deferred-name list did NOT shrink** — `grep -m1 -oE '"addedNames":\[[^]]*\]'` on the transcript still showed **295 names** incl. docker/cloudflare/`claude_ai_*` despite the `tools:` allowlist. ❌ L1 is not a token lever.
- `cache_creation` ~53k→~51k (≈2k, within noise of differing brief sizes) — confirms the deferred bloat persisted.
Greppable one-liners (extract only the number, never dump the JSONL): `grep -m1 -oE '"cache_creation_input_tokens":[0-9]+' <f>` ; `grep -m1 -oE '"model":"claude-[a-z0-9-]+"' <f>`. Agent `.md` files are read **at spawn** ⇒ edits apply to the *next* dispatch even before commit.

---

## 4 · Engineer model — Opus 5.5 only (owner decision, 2026-12-11)

**Every dev agent runs on Opus 5.5** — executors and advisors alike (`model: opus` in every `.claude/agents/*.md`; dispatches never pass `model: sonnet`). Sonnet is retired for the house's own development work. It may still be the right model for a product feature or a narrow platform task, judged on that product's own evals — this rule covers our dev agents only.

**Why.** The owner judged, after days of confused, out-of-context engineer output (2026-12-11: the assistant value-metric funnel shipped lead-level counting that exceeded 100%, closing tied to a pipeline stage the agency does not use, one "responsável" for every stage — all autonomous Sonnet calls, relayed unchallenged), that Sonnet's token and time savings do not pay for the review-and-redo cycle: a Sonnet slice that must be re-checked and re-done on Opus costs more than doing it on Opus once. "Escalate on judgment" failed because the judgment hides in the slice; the dispatcher cannot see it in advance.

**How to apply.** Frontmatter is the only lever: keep `model: opus` in every agent file (a new agent starts on `opus`). Do not reintroduce a cheaper default to save tokens; a proposal to change this goes to the owner with a same-brief A/B, never as a quiet frontmatter edit. The trial below is kept as history — it is why the old default existed and what it missed.

### 4·1 · History — the 2026-11-04 trial (superseded by §4)

Owner-requested trial, scored on the shared rubric `RUBRIC_V1` (Q1–Q7, 0–4, weighted) and recorded in `slice-scores.ndjson`. Timing comes from the engineer's own `date +%s` or the FINAL task-notification `duration_ms`. Read the trend with `noctus.team.agent_metrics`.

- **12 Sonnet slices** (Core Studio + learning loop) scored a mean q_weighted of **3.62**, ranging 3.45–3.875, with every slice ≥ 3.0. First-pass yield was 6/10. Every rework was **minor**; there were 0 blockers and 0 majors. Each slice took 400–1,660 s and 180–290k tokens.
- **Same-brief A/B** (one judgment-heavy slice, the same base commit, under the same load):

  | | q_weighted | wall | tokens | list cost (90/10 in/out) |
  |---|---|---|---|---|
  | Opus 5.5 | **3.90** | 1,354 s | 201k | ~$1.13 |
  | Sonnet 5.5 | 3.45 | **1,054 s** | **180k** | **~$0.50** |

  The deciding gap: the brief said *latest* score rows. Sonnet averaged all of history, which makes the feature's own purpose (showing progress) invisible. Opus honoured the window and also applied fix-on-contact to the existing self-patching tests. List prices overstate the cost gap, because cache reads cost $0.20/MTok on both models.

**What the trial concluded at the time (superseded).** Sonnet was kept as the default, escalating to `model: opus` when the slice had any of these:
1. **semantics hidden in one word** of the brief (a window, an ordering, "latest", "only", "per X");
2. **a design choice the brief leaves open** (a new seam, a gate's exemption signal, a data-model shape);
3. **expected fix-on-contact** in code next to the change.

Slices that copied an existing shape stayed on Sonnet. In practice the dispatcher could not see these triggers in advance, which is why §4 retired the default.

**Recurring executor misses (first seen on Sonnet), which every brief should still pre-empt.** These are now also fed back automatically through the brief's `### Your recent misses` block:
- patching our own module attributes in tests even when a seam exists (3 of 12 slices);
- not re-running tests after a last-minute rename;
- shipping a keeper without wiring it into a hook;
- adding a tool param without registering it in `toolkit_freshness._MAPPED_PARAMS`.

**Every slice is scored - automatically; nobody has to remember (owner, 2026-12-12).** A PROVISIONAL row is written from measured data (transcript tokens/tool uses/wall time/model, rework commits, changed files, red-evidence; Q1..Q7 null) when the engineer hands back (SubagentStop hook), at filing (`release_steward request`, item 6) or at enqueue (`task_branch`), whichever sees the slice first, matching by request slug, branch slug or a `-vN` re-push name. Refine it with a judged score when you want one: `dispatch_log_completion score={model, q:{Q1..Q7}, ...} engineer_return=<text>` (or `request score=...`) - the judged row supersedes the provisional one. `check_engineer_slice_scored` stays the pre-push backstop. `KB § PATTERNS/devops/release-steward.md` (filing-time items 6-7). A model-choice verdict without a same-brief baseline is not a verdict (`noc-learn-refine`).

---

## 4a · Cache-first reflex — what makes the dispatch worth doing

A dispatched engineer that opens `grep` / `Read` / `Glob` before a single MCP cache call has paid the full cold-start tax (§1) AND the platform's embedding-refresh cost (every pre-commit / post-merge / post-checkout / pre-push) for nothing — the engineer is rediscovering, not consuming, the index the caches exist to be.

The cache-first discipline is therefore **in the standing protocol**, not in each brief:

- `product-engineer.md §2` (first bullet) is the top-of-protocol reflex (cache before grep/Read; depth at `KB § PATTERNS/common/cache-as-agent-tool.md`).
- Every executor specialist's L1 (`backend-engineer` / `frontend-engineer` / `devops-engineer`) and every advisor's L1 (`architect` / `compliance-reviewer` / `security`) carries the same rule as a domain-bullet, and `cache-as-agent-tool.md` is in each `owns_kb:` so the agent-context cache pulls the depth into the engineer's compact bundle at spawn.

**Brief-author rule (the corollary).** If you find yourself writing *"use `noctus.graph.report` for orientation"* or *"start with `kb_search`…"* in a brief, **the agent definition is the surface to fix, not the brief**. The whole point of the agent layer is to make these reflexes default by construction — re-spelling them per dispatch is the brief defeating itself. Symptom: the same cache-first reminder copied across 3+ briefs ⇒ the rule belongs in `.claude/agents/<lens>.md` (or the standing protocol if cross-lens), not in brief boilerplate.

**Future keeper** (s1 → s3 once recurrence flips it). A `check_dispatched_engineer_cache_first_reflex` keeper could audit engineer transcripts (the `/tmp/.../tasks/<agentId>.output` JSONL) for the first tool call: if the engineer opens `Bash grep` / `Glob` / a whole-file `Read` of an unfamiliar path BEFORE any `mcp__noctusai__noctus_dev_*_search` / `mcp__noctusai__noctus_graph_*`, surface a `scoped-improvement:` candidate. Not yet codified — surfaced here as the natural next mechanization once we have N≥2 measured drift instances.

## 4b · Brief template safety section — surface-and-resume tool names

Every engineer brief SHOULD include the following safety footer so the engineer knows the
surface round-trip is one tool call away (not a manual process):

```
## Safety rules (non-negotiable)
- Worktree isolation: stay in YOUR worktree, never the primary checkout.
- Commit your own worker branch: `git add <explicit paths>` (never `-A` or `.`) + `git commit`; never push, never touch `dev`/`main`/a peer's branch.
- 🔴 NEVER `--no-verify`. If a hook fails or you hit a genuine blocker:
    call `noctus.dev.surface_to_tech_lead(reason, proposal_md, current_state_md, attempted_resolution_md)`
    print the returned `exit_marker_msg` as your FINAL output line and stop.
    Tech-lead responds via `noctus.dev.respond_and_resume` +
    `noctus.dev.dispatch_resume_brief` — the round-trip is cheap + lossless.
    KB § PATTERNS/common/surface-and-resume-tooling.md.
```

The tool names (`surface_to_tech_lead` / `respond_and_resume` / `dispatch_resume_brief`)
are what make the round-trip ergonomic. Without them in the brief, engineers may not know
the tools exist. Brief author rule: include this block OR reference `product-engineer §2`
(its "Blocked, or you see a better route" bullet carries the same pointer). Don't spell out the tool names PER dispatch — point
to the standing protocol instead to stay DRY.

---

## 4c · Mandatory brief language for safety (closing the `--no-verify` commit loophole)

§4b above describes the **mechanics** (which tools the engineer uses to surface). This section pins the **verbatim language** the brief MUST carry so the engineer can't claim "the brief didn't say." The standing protocol (`product-engineer.md §5` Safety + the 5-rationalization catalog at `KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`) IS the contract; the brief language is the audit trail that the tech-lead surfaced it at dispatch time.

**Verbatim phrase the brief MUST contain** (copy as-is into every engineer brief):

> **NEVER use `--no-verify` (commit OR push). NEVER `--force`. If a hook fails or any safety gate refuses (even a known false-positive), STOP and surface as a surface-note (`kind="surface"`); return blocked. The "commit-only is harmless" rationalization is forbidden.** Tech-lead resolves.

That single block routes to the 5 rationalization anti-patterns + the surface protocol + ea7514e7 worked example at `KB § PATTERNS/common/bypass-rationalization-anti-patterns.md` via the standing protocol. Brief authors MAY add slice-specific overrides — but never one that authorizes `--no-verify`: there is no such carve-out any more (retired 2026-09-22 with stage-only; its one use, the architect's scoped commit in a dirty multi-agent tree, cannot arise when every engineer commits in its own worktree). The verbatim block is the floor, not a default.

**Why the dual coverage (commit AND push) is load-bearing.** Pre-commit hooks fire on `git commit`, NOT on `git push`. Bypassing commit = bypassing every keeper (`kb_sync` · `check_claude_md_router` · `check_eight_way_sync` · keeper-pattern-cache refresh). The "commit-only is the smaller bypass" intuition has the direction backwards: a `commit --no-verify` skips strictly more guarantees than a `push --no-verify` does. The `ea7514e7` build-learn-cache codification slip (2026-05-29, see `bypass-rationalization-anti-patterns.md § 3`) is the canonical evidence — agent rationalized "commit-only, not push, so it's fine" and silently shipped a `--no-verify` commit to its worktree branch, which was then pushed unverified.

**Why mandatory in the brief AND in the agent.** The standing protocol (`product-engineer.md §5`) IS the contract. The brief carries it for two reasons: (a) **audit trail** — `git log --grep "NEVER use --no-verify"` shows the tech-lead surfaced the discipline at every dispatch, closing the "I didn't know" silent-error shape; (b) **future keeper detection** — a `check_dispatch_brief_carries_safety_language` keeper (s4 candidate, deferred to N≥2 measured brief drift) scans the briefs for the verbatim string. Born 2026-05-29 after the `ea7514e7` post-hoc-detected slip forced the rule's codification.

**Composes with:** §4b above (mechanics — `surface_to_tech_lead` round-trip) · `product-engineer.md §5 Safety` (standing protocol — the contract IS) · `KB § PATTERNS/common/bypass-rationalization-anti-patterns.md` (the 5 rationalization shapes + surface protocol + ea7514e7 worked example) · `KB § PATTERNS/common/drift-fix-on-contact.md` (Roles split sibling) · `KB § PATTERNS/common/dispatch-with-project-and-notes.md` (surface-note infra the engineer uses).

## 4d · The architect's half — brief shape, dispatch knobs, integration

*(Moved here from `product-engineer.md` §11 on 2026-09-22: the engineer never needs it at cold start, so it no longer rides every dispatch.)*

**Minimum-viable brief** (~15 lines; everything else is a slice-specific override of the standing protocol):

```
You are Engineer <X>. Apply product-engineer protocol.

Goal: <one sentence>
Reference: <commit SHA / file path of the canonical pattern>
Scope: <files-to-modify>
Acceptance: <what "done" looks like — tests pass + a specific grep returns zero / etc.>
```

**Your recent misses (auto-composed).** `noctus.dev.engineer_brief_compose` renders a `### Your recent misses (do not repeat)` block after Reference — the agent's own open auto-improvement entries (kinds drift/improvement/finding/phase-learning, `agent=` filter) plus its weakest RUBRIC_V1 dimensions over its latest `slice-scores.ndjson` rows; newest first, deduplicated, bounded (5), omitted when empty; any unreachable source is listed in the result's `degraded`, never swallowed.

**Tight brief = the real speed lever.** Exact files + a grep/test Acceptance removes the engineer's exploration phase — that, not raw model speed, is where dispatch wall-clock is won (§1 measurement method).

**Dispatch knobs** (set on the call, not in the brief text):
- **`model`** — Opus 5.5 for every dev agent (frontmatter, §4). Never pass `model: sonnet`.
- **Isolation** — `noctus.dev.task_branch action=start slug=<slug>` per engineer, then pass the worktree path in the brief. **Never** the Agent tool's `isolation: "worktree"` — it forks from an arbitrary base, not `origin/dev` (`KB § PATTERNS/architect/parallelization-first-orchestration.md`). `run_in_background: true` for parallel waves.
- **`wire_env`** — defaults to `True` on `task_branch action=start`; pass `False` only for a doc-only/no-FE slice where the symlink pass is pure overhead. The product overlay is scoped to the products the brief's `paths` name (2026-10-09) — always pass `paths` for an FE slice; `wire_products=['*']` for a seed-frontend slice that builds every consumer.

**Integration — engineers commit, the tech-lead verifies from its own shell.** Since 2026-09-22 each engineer commits its own `feat/<slug>` (`product-engineer.md` §3). The tech-lead's check is one command from its OWN Bash context (true disk, outside the engineer's overlay): `git -C <wt> log --oneline origin/dev..HEAD` must list the SHAs the return claims, and `git -C <wt> show --stat <sha>` must show only the brief's files. An empty log against a `Status: ready` return ⇒ the harness-overlay divergence ate the work (`KB § PATTERNS/common/harness-overlay-worktree-divergence.md`); re-apply the well-specified change inline, don't loop-redispatch. Then merge/rebase, re-run the gates on the MERGED tip, push.

**Why stage-only was retired.** Stage-only existed because `scripts/hooks/pre-commit` once `git add`-ed *every* modified KB/CLAUDE doc on *every* commit, so any commit in a shared dirty tree swept in a peer's edits (cc9e69b, 2026-05-17). The hook was fixed on 2026-06-01 (it now restages only files already in the commit, or count blocks it regenerated from a clean file, and loudly SKIPs a pre-dirty doc), and every engineer works in its own worktree anyway — so the hazard cannot occur, and stage-only only moved the keeper run from the author (who can fix the red) to the tech-lead (who can't, cheaply). The same change retired the one `--no-verify` carve-out, which existed solely for that hazard.

## 5 · Provenance

Audit + L1/L2/L4 shipped 2026-05-25 (this session). L3 (`wire_env`) shipped same session by a parallel engineer. **Lesson (the reason this doc trusts measurement over docs):** claude-code-guide asserted a `tools:` allowlist *removes* non-allowed tools from injected context (a real token cut). Dogfooding the very change disproved it — the deferred-name list is session/connector-global and persisted (295 names) under the scoped agent (CC v2.1.150). The asserted ~12k L1 token win was **false**; L1's real value is least-privilege. *Measure the dispatch you just tuned; an LLM's "this saves tokens" is a hypothesis, not a result.* Re-measure if the harness version or connected-MCP-server/connector set changes (`.mcp.json` had `noctusai, docker, n8n, waha, supabase` + client-injected `claude_ai_*`/chrome connectors — the `claude_ai_*` 104 are the bloat's bulk, cut via L7).
