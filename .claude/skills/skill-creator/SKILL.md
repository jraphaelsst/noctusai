---
name: skill-creator
description: Use when authoring or vendoring a skill — "create a skill", "write a skill", "new skill". Skill conventions, vendoring protocol, listing-budget caps.
version: 1.0.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use when authoring or vendoring a Claude Code skill for noc — triggers "create a skill", "write a skill", "new skill", "make a skill for X", "vendor this skill in-home". Encodes the noc skill conventions + the bring-in-home (never-depend) protocol.

# skill-creator — author/vendor noc skills the right way

A skill = `.claude/skills/<name>/SKILL.md`: frontmatter (`name` + `description`, optional `version`) always-loaded, body loaded on trigger. The description is the router — pack it with the literal trigger phrases a user/agent would say.

## Authoring conventions (noc)

- **Build triad (anything enforceable):** ship construction (the correct build is the default) + backstop gate + telemetry in one change; research reliable sources first and cite them. → `KB § PATTERNS/common/gate-methodology-sync.md` (Build triad · Alignment loop)
- **Open findings are injected by the harness hook** (`claude-inject-open-findings.py`), so a skill/agent needs no findings line; a skill that owns a loop registers its ledger with `noctus.dev.findings_ledger action=scaffold`. → `KB § PATTERNS/common/living-findings-ledgers.md`
1. **Name = `noc-<verb-noun>`** for platform workflows (instantly spottable, clusters under `noc-`). Non-noc-specific meta-skills keep a plain name.
2. **Description = what + when, third person, with trigger phrases** verbatim in quotes — house form: "Use when … — triggers '…', '…'." (**≤200 chars each, ≤9,000 total across all skills + commands** — the harness lists every name+description under a budget of 1% of the context window and DROPS the descriptions of the least-used entries when over, so they can no longer phrase-trigger; per-entry hard cap is 1,536. Single-line string, trigger phrases first, prose goes in the body. Gate: `check_skill_listing_budget`. Spec bar: `KB § PATTERNS/common/vendored-skills.md` §5).
3. **Body = a thin WORKFLOW**, not a doc: numbered steps + which MCP tools to call in sequence + a `## Guardrails` + a `## Depth` pointer to the KB home.
4. **Never restate KB.** The skill carries the *procedure*; KB carries the *depth*. A skill that copy-pastes a KB body is a new drift generator — point, don't copy (`→ KB § …`).
5. **DRY on creation (user mandate):** when a procedure moves INTO a skill, DELETE it from its old home (CLAUDE.md §2/§3 routing rows, duplicated memory). Re-home, don't duplicate.
7. **Routing corpus rows:** a new skill or command adds >= 2 labelled prompts (pt-BR and/or English, one near-verbatim trigger + one natural paraphrase) to `mcp/noctusai/tests/fixtures/skill_routing/corpus.jsonl` in the same commit; run `python mcp/noctusai/cli.py --skill-routing-report` (lexical proxy, not the model) and fix a description that loses its route. The test fails on an entry with < 2 rows. → `KB § PATTERNS/common/claude-md-router-discipline.md`
6. **Register intent:** new noc skills expand the CLAUDE.md skills keep-list — note it (a methodology decision), don't silently add.

## Vendoring an external skill (bring-in-home, never depend)

1. **Find** via the curated hunting grounds (see `skill-scout` agent): `anthropics/skills`, `travisvn/awesome-claude-skills`, `ComposioHQ/awesome-claude-skills`, `VoltAgent/awesome-agent-skills`, `GetBindu/awesome-claude-code-and-skills`.
2. **Vet the CONTENT, then the LICENSE** (content checklist + SPDX decision table: `KB § PATTERNS/common/vendored-skills.md` §3–§4). Permissive (MIT/BSD/Apache-2.0 + NOTICE) → copy + adapt. Source-available (e.g. Anthropic document skills), copyleft, no license or unclear → DO NOT copy; author an in-home equivalent from the public format knowledge + surface the license reason.
3. **Copy in-home** under `.claude/skills/<name>/` — NEVER `/plugin install`, never wire to a marketplace, never add a runtime dependency. Strip external coupling (plugin-root paths, vendor MCP assumptions).
4. **Adapt to noc** — rename to convention, point `## Depth` at our KB, add a provenance line (source URL + license + date).
5. **Record provenance** in the vendored-skill register, `KB § PATTERNS/common/vendored-skills.md` §6a, same commit, so the copy's origin survives.

## Depth
Format spec: https://agentskills.io/specification (+ Anthropic best practices, summarised in `KB § PATTERNS/common/vendored-skills.md` §5) · noc home for this practice: `KB § PATTERNS/` (the skill being authored points to its own depth doc).
