# Cognitive debt — the owner keeps understanding the system

> **Rule:** a slice that changes behaviour tells the owner, in product language, how the thing works now. A session that lands two or more slices closes with an owner digest saying what changed and why. Code can be clean and still be understood by nobody. That is a different debt from technical debt, and agents in parallel accumulate it fastest.

## Why this exists

Margaret-Anne Storey named it *cognitive debt* (Feb 2026): the erosion of human understanding of code written by AI. Technical debt makes code hard to change. Cognitive debt makes the system hard to *reason about*, even when the code is fine. The METR RCT (Jul 2025) shows the same blind spot from the other side: experienced developers were 19% slower with AI while believing they were 24% faster. Perception and reality drift apart when nobody looks.

The noc process is exposed by design. Several agents land slices on `dev` in parallel through the merge queue; the owner decides what to build (`.claude/agents/product-engineer.md` §6) but reads few diffs. The 2026-12-03 methodology review counted zero mentions of the concept in the KB. Every other safety net here guards the code; nothing guarded the owner's model of the system.

## Two legs

**1. Per slice — `how-it-works-now:` in the return.** Two to four sentences, in pt-BR product language, describing the behaviour after the slice as a user or the owner would experience it. No file names unless the owner works with that file. Required when the slice changes something a user sees or a flow the owner reasons about (a gate, a deploy path, a price, an agent's behaviour); otherwise `n/a — <reason>`. The tech-lead relays it to the owner in the hand-off, near the top, never buried under the commit list. The line sits in the return template of `.claude/agents/product-engineer.md` §4.

**2. Per session that lands two or more slices: the owner digest.** One short message, grouped by product or area, one line per change: *what changed → why* (the decision id, spec AC or owner request behind it). Built from the landed commits (`Noc-Branch`, `AC:` and `Decisions:` trailers), the decision log and the slices' `how-it-works-now:` lines. The tech-lead writes it at wrap-up (`noc-wrap-up`). `noctus.dev.owner_digest hours=<n>` (CLI `--owner-digest`) drafts it from those sources; rewrite the draft in plain language before sending. The `how-it-works-now:` line reaches it through `dispatch_log_completion engineer_return=…`, which keeps it on the slice-score row.

## The signal

An owner question like *"how does X work now?"* or *"when did this change?"* about something that landed in the last 30 days is a cognitive-debt event. Treat it as a learning event (`noc-learn-refine`): answer it, then ask which leg should have caught it.

## What this is not

- Not a demand that the owner review code. The owner reviews behaviour and decisions; the queue and the reviewers judge code.
- Not long documentation. Four sentences per slice, one line per change in the digest.
- Not a gate. If returns keep missing the line, making it mandatory in the return linter goes through the build triad (`KB § PATTERNS/common/gate-methodology-sync.md`).

## Sources

- Margaret-Anne Storey on cognitive debt (Feb 2026), as reported by Abranet / The Shift: https://abranet.org.br/the-shift/vibe-coding-do-zero-ao-caos/
- METR, randomized controlled trial on AI-assisted development (Jul 2025), same report.
- Methodology review that proposed both legs (proposal 4): https://claude.ai/artifact/ESvyNhEMfpYGxDzFHLZ9Uv
