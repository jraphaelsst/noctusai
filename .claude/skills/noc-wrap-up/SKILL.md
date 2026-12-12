---
name: noc-wrap-up
description: Use at end-of-task wrap moments — "anything else?", "are we done?", "wrap up", "what's left?", "before we ship". Honest 3-5 polish-item survey.
version: 1.3.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use at end-of-task wrap moments — triggers "anything else?", "are we done?", "wrap up", "what's left?", "final check", "done?", "before we ship", "before I push". Honest 3-5 polish-item survey, never reflexive "all good". Born from the 2026-05-26 evening session that caught 11 silent test failures via this exact discipline.

# noc-wrap-up — honest assessment before the wrap

🔴 **The trap:** "anything else?" → reflexive "no, all good." That answer ships silent debt. Survey-and-name beats reflex.

## Workflow

1. **Survey six surfaces** (read-free; just check the actual state):
   - **Silent test failures** — `noctus.dev.pytest` over touched modules (or `pytest -q` on the slice's test file). Test files that import an undeclared dep silently skip; test files green-but-skipped count as failed surveys. → `KB § PATTERNS/common/silent-test-failure-from-missing-dep.md`.
   - **Two-leg dispatch footer leftovers** — `noctus.dev.auto_improvement_query open_only=true since=<session-start>` for unresolved `drift-found:` / `scoped-improvement:` entries opened in this session. Tech-lead RESOLVES; engineers SURFACE. Nothing should leave the session in s2-memory if a s3-codified move is cheap. → `KB § PATTERNS/common/scoped-auto-improvement.md`.
   - **s-stage backfills owed** — same query, status filter `s2-memory` or `s3-codified` without a same-target s4. `noctus.dev.codify_log` enforces s4-requires-s3; backfill in-session beats next-session-archaeology. → `KB § PATTERNS/common/methodology-codification-pipeline.md`.
   - **Untracked + uncommitted drift** — `git status --porcelain` at the worktree AND the primary checkout. Untracked at root = drift-fix-on-contact precondition; uncommitted in a peer worktree = potential cross-tree pollution. → `KB § PATTERNS/common/drift-fix-on-contact.md`.
   - **Background processes** - `noctus.dev.session_end_sweep` reports `clean_wrap`/`wrap_blockers`; while `background_processes` blocks, salvage + stop each leftover with `noctus.dev.bg_process action=stop` (reason + learnings, confirm=true) or `action=declare` it if it must live. Whoever ends the session owns its leftovers. `KB § PATTERNS/common/background-agent-lifecycle.md`
   - **Deliveries handed to the steward (hand off and end)** - every branch this session built is FILED and accepted (`release_steward action=mine`: `queued_for_steward`/`pending_ci`/`queued`, no `needs_resync`); one handoff message sent to the steward (slugs, heads, verdict refs, order, migrations + consent, runs in flight, "closing"); resume note written to the project memory; no watcher of yours still polling CI. Do NOT keep the session open to watch landing: the steward owns it and reports back. `KB § PATTERNS/devops/release-steward.md` § 7a.7
   - **Pending dispatches / orphan branches / stale caches** — `noctus.dev.cleanup_stale_worktrees dry_run=true` + `noctus.dev.orphan_branch_sweep` + `noctus.dev.detect_stale_caches`. Three single calls, ~5s total.

   - **Owner digest (cognitive debt)** — this session landed ≥2 slices ⇒ draft with `noctus.dev.owner_digest hours=<session length>`, then one short pt-BR message to the owner, grouped by area, one line per change: *what changed → why* (decision id / spec AC / owner ask), using each slice's `how-it-works-now:` line. → `KB § PATTERNS/common/cognitive-debt.md`

   - **Engineer slices judged** — every slice already has a `slice-scores.ndjson` row, recorded automatically (provisional, measured, Q1..Q7 null) at handback, filing or enqueue. Refine the ones worth judging with `noctus.dev.dispatch_log_completion` `score=` on the rubric `RUBRIC_V1` plus `engineer_return=` (its drift/improvement footer lands in the ledger); the judged row supersedes the provisional one. Watch `noctus.team.agent_metrics` `provenance.judged_ratio`: provisional rows carry no quality signal. → `KB § PATTERNS/common/dispatch-token-log.md`.

   - **Org/product/state change — live-state alignment** — if this work changed an org, a product, or any state docs describe: run `noctus.dev.scan_live_state_claims`, fix every `mismatch`, and confirm the product guide, memory, KB and catalog row were updated in the SAME change (the commit-time keeper `check_product_guide_cochange` only proves the guide was *touched*, not that it is right). → `KB § PATTERNS/common/live-state-alignment.md`.

2. **Name 3-5 polish items WITH rationale** — for each surfaced surface, write one line: `<item> — <why it matters now>`. If a survey returns clean, SAY SO ("no s2-memory entries opened this session") rather than skipping the survey line (silent-skip = silent-error shape).

3. **Classify each surfaced item, then DELIVER the clear-path ones IN-FLIGHT** — a wrap-up that only *lists* clear-path leftovers is parking work that should ship now (the in-flight-resolution rule applies to the wrap survey itself, not just mid-task). For each item:
   - **Clear-path leftover-cleanup** (small, in-domain, no decision needed — an orphan-prune, a DRY extraction of code you just duplicated, a missed test, a stale-cache refresh) → **DELIVER it this wrap, same branch.** 🔴 Litmus: *if delivering it would take less than describing-it-as-a-residual did, you must deliver it.* Listing it instead is the miss.
   - **Genuinely-hard / needs-decision** (a multi-step infra slice, a known rabbit-hole, anything needing the user's call) → PARK with a named destination (`NOC-REMEDIATE[<class>]` marker, project-followup row, roadmap entry, or s2-memory) — never a vague "follow up later".
   The survey output should read "delivered X, Y in-flight; parked Z (because <hard/decision>)" — not "here are three residuals."

4. **Present the survey, ask explicit go/no-go** — the user decides what's wrap-blocking vs ship-anyway. The survey is the gift; the decision stays the user's.

## Guardrails
- "All good" is a **positive claim** that the surveys ran clean — say WHICH surveys ran, not just the conclusion. Reflexive all-good without a survey = silent-error shape.
- Wrap-up survey is NOT the same as the hygiene sweep (`noc-hygiene` runs hound/mole; `noc-wrap-up` checks session-specific debt). Both fire at end-of-work; this one is fast (~30s), `noc-hygiene` is slower.
- Sibling discipline: when the user says "wrap up" + "ship to main" together, this skill runs FIRST, `noc-ship` runs after — the wrap survey is a pre-condition for the bless gate.
- 🔴 **Surfacing ≠ resolving (the 2026-05-29 miss).** A wrap-up that *named* a markdown-corpus orphan-prune gap + a kb/code prune-duplication as "residuals" had already done the hard part (finding them) — both were clear-path and got delivered the next turn on request. That delivery should have happened IN the wrap, unprompted. Step 3 is not optional: deliver the clear-path ones before presenting the survey.

## Depth
`KB § 01-PHILOSOPHY.md` (no silent errors · fix-on-contact · in-flight resolution) · `KB § PATTERNS/common/scoped-auto-improvement.md` · `KB § PATTERNS/common/methodology-codification-pipeline.md` · memory `feedback_honest_wrap_up_assessment.md` (the codified rule).
