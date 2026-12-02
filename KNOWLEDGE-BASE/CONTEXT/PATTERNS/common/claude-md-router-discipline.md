# CLAUDE.md router discipline

> **The rule.** `CLAUDE.md` is the **always-on, auto-loaded router** — its budget compounds across *every* reply. It carries **PRINCIPLE + MAP**, never PROCEDURE or rule-bodies. Procedures live in `.claude/skills/` (auto-triggered on demand); depth lives in `KB § …` (read on demand). The router only *points*.

This is a Stage-4-codified pattern (`KB § PATTERNS/common/methodology-codification-pipeline.md`): the discipline below is enforced by the `check_claude_md_router` keeper, not left to habit.

## Why (the design reasoning)

The always-on layer and the on-demand layers have **different jobs**:

| Layer | Job | Carries |
|---|---|---|
| `CLAUDE.md` §1 (always-on) | the behavioral contract | **principle** — rule + one-clause why + `→` pointer |
| `.claude/skills/noc-*` (on-trigger) | the procedures | **the WHAT/how** (the steps + which tools) |
| `KB § …` (on-demand) | the depth | bodies, slip-history, examples |

An LLM applies a **principle** robustly and generalizes it to novel cases; an enumerated *procedure* only fires when the situation matches. So the always-on rule keeps the *why*; the *what* is recovered from the skill/pointer when actually needed. Putting procedure-bodies in the always-on file is **redundant** (the skills/pointers already carry them) and **expensive** (paid every turn).

## The synthesis (why this exact shape)

The v4.0 router was chosen by comparing three poles (all preserved in `backup/`):

- **original** (`backup/CLAUDE.md.bak`, ~11.7k words) — full bodies inline. Baseline.
- **aggressive** (`backup/CLAUDE-Aggressive.md.bak`) — §1 = operational *what* (redundant with skills); §2 = shortlist + `→ INDEX.md` (DRY-clean).
- **moderate** (`backup/CLAUDE-Moderate.md.bak`) — §1 = *why* (higher quality); §2 = full pattern list (duplicates `INDEX.md` → drift risk).

**Live = the synthesis:** moderate's **§1 (why-based)** + aggressive's **§2 (shortlist + `→ KB § INDEX.md`)**. Smallest, highest-quality, drift-free — `INDEX.md` stays the single canonical pattern roster (no parallel list to drift).

## Enforced invariants (`check_claude_md_router`)

Deterministic, commit-gating:

1. **Whole-file word budget** — `CLAUDE.md` ≤ `_CLAUDE_MD_MAX_WORDS` (2500). Blocks re-bloat toward the verbose original.
2. **§1 rules are one-line** — every `- **Rule.**` bullet is a single line carrying a `→` pointer (routes to its KB/skill depth) and ≤ `_CLAUDE_MD_MAX_RULE_WORDS` (60) words.
3. **§1 has no prose bodies** — only rule bullets + the section header + blanks/`---`/`>`. A non-bullet prose line in §1 IS the inlined-body tell.

Caps are one-line knobs at the top of the detector. The synthesis passes all three by construction.

## Mechanism (where it lives — Stage-4)

- **Detector:** `check_claude_md_router(repo_root)` in `mcp/noctusai/tools/noctus/dev/compliance.py` (mirrors `check_doc_symbology_drift`).
- **Validate gate:** registered in `check_all_products()` → runs under `noctus.dev.validate` (regression-baseline semantics — `KB § PATTERNS/compliance/compliance-regression-baseline.md`).
- **Commit gate:** `cli.py --check-claude-md-router` + a blocking block in `scripts/hooks/pre-commit` (fires when `CLAUDE.md` is staged).
- **Test:** `mcp/noctusai/tests/test_claude_md_router.py` (`TestClaudeMdRouter`, 6 cases).

**Activation note:** the installed git hook is a symlink to the main checkout's `scripts/hooks/pre-commit`, so the commit-gate goes live for all worktrees once this lands on `dev` (main repo on that tip). Until then it enforces on demand via `validate` + the CLI flag.

## Skill + command listing budget (sibling surface, 2026-11-28)

The harness injects every skill/command **name + description** each turn. The listing has a character budget (default 1% of the context window, `skillListingBudgetFraction`); past it Claude Code keeps every name but **drops the descriptions of the least-used entries**, so those skills stop phrase-triggering. Each entry's `description`+`when_to_use` is also cut at 1,536 chars (`skillListingMaxDescChars`). Source: Claude Code docs `skills.md` § "Skill descriptions are cut short" · `settings-reference.md`. Measured 2026-11-28: 58 entries / 23,261 chars, 11 skills + 6 commands name-only; after the trim 8,346 chars, max 173.

- **Caps (ours, tighter than the harness):** ≤200 chars per description, ≤9,000 total over `.claude/skills/*/SKILL.md` + `.claude/commands/*.md`; single-line string; trigger phrases first, prose in the body.
- **Construction:** `.claude/skills/skill-creator/SKILL.md` convention 2. **Gate:** `check_skill_listing_budget` (`--check-skill-listing-budget`, warning/shadow, also in `validate`); test `mcp/noctusai/tests/test_skill_listing_budget.py`. **Telemetry:** the cli exit wrapper logs each run to `guard-events.ndjson`.
- **Not a lever:** `skillOverrides: "name-only"` / raising the fraction just move the cost; trim at the source.
- **Routing corpus (2026-12-02):** the length gate does not prove the trimmed descriptions still route. `mcp/noctusai/tests/fixtures/skill_routing/corpus.jsonl` holds labelled owner prompts (pt-BR + English; `expected` = accepted entries, `[]` = must route to NO skill) for every skill and command, scored by `tools/noctus/dev/skill_routing_eval.py` (BM25 over name + frontmatter `description`; no LLM, no network) through `mcp/noctusai/tests/test_skill_routing_eval.py` and `cli.py --skill-routing-report`. **It is a lexical proxy for the model's routing, not the model itself:** a miss means the description lost a phrase a human would key on, not that the model certainly misroutes (shape borrowed from ECC `evaluate-context-routing.js`, read-only).
  - **Baseline (174 positive + 12 negative):** pre-trim long descriptions top-1 0.920 / top-3 0.954; after the trim 0.885 / 0.925; after restoring six lost triggers (agent-architecture-audit, noc-contract-first, noc-mcp-tool, noc-perf-probe, noc-steward, noc-triage) 0.920 / 0.948, 0/12 negative false loads at the abstain floor 4.5 (negatives top out at 4.28).
  - **Thresholds (report-only):** top-1 >= 0.90, top-3 >= 0.93, negative false loads <= 1. Below a floor the test WARNS; `NOC_SKILL_ROUTING_ENFORCE=1` makes it fail. Promote to blocking once the report is quiet for a few waves (ECC targets 0.80 / 0.88). Structural checks always fail: corpus names must exist and every skill/command needs >= 2 rows.
  - **New skill/command = add its >= 2 corpus rows** (one near-verbatim trigger, one natural paraphrase, in the language the owner would use) in the same commit; a description edit re-runs the report.
  - **Deferred:** a blocking keeper (`check_skill_routing_corpus`) once the report is quiet; a `noctus.dev.*` wrapper if agents need to call it (today CLI + pytest).

## Provenance
Born from the `harness-agents-skills` refactor (2026-05-25): the always-on budget was cut 11.7k→~1.5k words by re-homing procedures into `.claude/skills/` and personas into `.claude/agents/`. The "is aggressive really better?" comparison surfaced the principle-vs-procedure split — codified here so the router can't silently re-bloat. Siblings: `KB § PATTERNS/common/doc-symbology.md`, `KB § PATTERNS/common/lossless-doc-refactor.md`.
