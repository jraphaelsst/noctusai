# Engineer-output linter — mechanize the two-leg footer rule

**What it is.** A mechanical check that a dispatched-engineer's return text carries the mandatory `drift-found:` + `scoped-improvement:` two-leg footer. Replaces social-contract enforcement ("architect eyeballs the return") with deterministic detection.

**Status**: v4.0-beta follow-up (F1 from `automation-orchestration-followup-2026-06.md`).

## The rule it enforces

Per `KB § CONTEXT/PATTERNS/common/scoped-auto-improvement.md`, every dispatched engineer's return text MUST carry:

```
drift-found:
  - <leftover OUTSIDE the slice brief; surfaced not resolved>
  - ...

scoped-improvement:
  - <slip / improvement IN-slice; applied if cheap, surfaced if expanded scope>
  - ...
```

Both sections required. Both must be non-empty OR carry a sentinel (`none`, `n/a`, `nothing`). Anything else is a compliance gap.

## What `engineer_output_lint(text, changed_files=None)` returns

```python
{
  "ok": bool,                  # True iff both legs present + non-empty (or sentinel)
  "missing": list[str],        # section headers absent entirely
  "empty": list[str],          # section present but no body + no sentinel
  "untagged": list[str],       # drift-found bullets without an outcome tag
  "warnings": list[str],       # format-drift hints (not blocking)
  "red_evidence": dict,        # shadow leg check (see Tolerances)
}
```

## Tolerances

- **Outcome tags (2026-11-05)**: every `drift-found:` bullet must end in `[fixed <sha>]` | `[fixing → feat/<slug>]` | `[deferred → <NOC-REMEDIATE[class] | project-history/roadmaps/… | MEMORY-reminders | owner-decision> because <reason ≥10 chars>]`; untagged bullets land in `untagged` (+ `expected_tag_shape`), `ok=False`, and `dispatch_log_completion` refuses. `- none` stays valid. See `drift-fix-on-contact.md`.
- **Red evidence (shadow, 2026-12-04, D50)**: `red_evidence: {required, required_because, status, message}`. `required` when the return touches tests or behaviour: the `changed_files` argument holds a non-doc path, or (without it) the text cites a code path, a test run, or a `feat`/`fix`/`test`/`perf`/`refactor` commit. `status` ∈ `present` (a failure line: `FAILED`, `AssertionError`, `E   assert`, vitest `×`, next to a test id) · `n/a` (`n/a — <reason ≥10 chars>`) · `missing` · `empty` · `n/a-without-reason` · `unquoted` (a claim with no failure line) · `not-required`. A required leg in any of the four bad states adds a warning and a `warn` event for gate `lint:engineer-red-evidence`; it never changes `ok`. Promotion criterion: `methodology-execution-discipline.md` §4.
- **Inline legs**: `scoped-improvement: (none surfaced)` on one line (the product-engineer §4 template form) counts as the leg with its inline body.
- **Case insensitive**: `Drift-Found:` / `DRIFT-FOUND:` / `drift-found:` all match.
- **Bold wrapping**: `**drift-found:**` matches.
- **Sentinels accepted as "intentional empty"**: `none`, `n/a`, `(none)`, `no drift`, `no drift found`, `no improvements`, `nothing`.
- **Format-drift WARNING (not blocking)**: text contains a `Co-Authored-By` trailer but no footer — likely a commit message instead of an engineer return.

## When to use

- **Architect integration step**: before merging an engineer's branch, paste the return text into `noctus.dev.engineer_output_lint` → confirm compliance.
- **Pre-commit hook leg** (FUTURE): when a dispatched engineer commits, validate their commit message contains the footer (sibling rule applied to commits).

## Why it stays warning-severity (when wired to a keeper)

The two-leg footer is a SOCIAL contract turned mechanical. False positives are possible (a brief that legitimately produced no drift + no improvements should still have sentinel-acknowledged sections; sentinel detection covers the common case). Severity stays advisory because the linter is the floor, not the ceiling — architect review remains the final check.

## Anti-patterns

- **DON'T** demand semantic richness in the sentinel path. `none` is a valid answer. Forcing prose where there's nothing to say creates worse-than-noise content.
- **DON'T** wire to a hard blocking gate. Composition keeper (`check_dispatched_engineer_returns`?) is a future evolution but currently advisory.

## Composes with

- [`scoped-auto-improvement`](scoped-auto-improvement.md) — the rule this enforces.
- [`drift-fix-on-contact`](drift-fix-on-contact.md) — the `drift-found:` leg surfaces what fix-on-contact addresses or escalates.
- `engineer_brief_compose` (MCP tool) — authors the brief that mentions the requirement; this lints the return.
