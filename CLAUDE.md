# CLAUDE.md · v4.0 — router (synthesis)

> **Auto-loaded every session.** Two jobs: (a) §1 the always-on behavioral rules (rule + one-clause why + `→` pointer, one line each); (b) routing into `CLAUDE/<topic>.md` (topical), `.claude/skills/` (procedures, auto-triggered), `.claude/agents/` (specialists), and `KNOWLEDGE-BASE/` (depth). Bodies live at the pointers — never inline (the auto-loaded budget compounds every reply). Can't find a rule → open its `KB § …` pointer or `KB § INDEX.md`.
>
> **The router stays pointer-only** — `§1` carries PRINCIPLE + the MAP; PROCEDURE lives in `.claude/skills/noc-*` (auto-trigger on phrases), depth in KB. Enforced by `check_claude_md_router` (`KB § PATTERNS/common/claude-md-router-discipline.md`), not habit.

---

<!-- NEW-SESSION-CONTEXTUALIZATION -->
## 0 · New session — "contextualize"

Fresh/clean-context agent AND the user says "contextualize" (or you don't know this platform) → **skill `noc-contextualize`** → read `/CONTEXTUALIZE.md` first, then do the task. Already-oriented agent → NO-OP.

---

## 1 · Universal rules (rule + one-clause why; depth at the pointer)

- **Vocabulary — methodology, not doctrine.** Hierarchical framing runs counter to how this team works. → `KB § 01-PHILOSOPHY.md`
- **Seed architecture — one approach, five rules.** Seed first through a named seam; verify the seed ships it; seed IO ships Fake+Real+factory; seed defaults are the canonical answer; no incomplete commits. → `KB § PATTERNS/common/seed-family-index.md` · skill `noc-verify-seed`
- **Event-Oriented Architecture (EOA) is noc's official architecture.** Every state change records an immutable intent-named event in the same transaction (event-sourced only where money/past-state/contention pays); never a hand-written history table. → `KB § PATTERNS/architect/event-oriented-architecture.md`
- **Measurable by design — everything a product does generates data.** Entities are dated first-class rows, every lifecycle change lands in an append-only event table, outcomes are enums; contracts name what they record + the metrics enabled. Gated. → `KB § PATTERNS/architect/measurement-by-design.md`
- **Product-internal-wiring.** route-exists ≠ wired; a page must show real data ∧ own its CRUD. → `KB § PATTERNS/frontend/product-internal-wiring.md` · skill `noc-wiring-audit`
- **No quick fixes.** A fix touching N products for one reason is at the wrong level — go to the root. → `KB § 01-PHILOSOPHY.md`
- **No workarounds / no monkey-patching (incl. tests).** Patching our own guard means the test no longer exercises it. Gated at BOTH ends: WRITE by `test_seam_guard`, COMMIT by `check_no_self_monkeypatch`. → `KB § PATTERNS/compliance/testing.md`
- **Auth tests: assert strict `== 401`, never `in (401, 404|422)`.** The non-401 branch is a false-green (route-absent ∨ validation-before-auth); only static AST catches it. → `KB § PATTERNS/compliance/auth-boundary-false-green.md`
- **Access tiers: every route and table declares its tier; undeclared is refused.** Platform IP: platform-admin/service only; `public` is a closed allowlist (landing, auth, checkout, legal, leads); PostgREST exposure counts. Guard + keepers. → `KB § PATTERNS/security/access-tiers.md`
- **Estimate off evidence, not structure.** Cross-cutting layers hide cost; open the files before sizing. → `KB § 01-PHILOSOPHY.md`
- **Codebase is source of truth — for SOLUTIONS, not just facts.** Docs/memory/reports drift; verify against the tree first. Grep for the existing mechanism BEFORE designing one — a correct fix for a solved problem ships as a fork. → `KB § 01-PHILOSOPHY.md` · `KB § PATTERNS/common/methodology-execution-discipline.md`
- **Cache-first search — reach for a cache BEFORE grep / Read.** Semantic via `*_search`, structural via `noctus.graph.*`; grep/Read are confirmation tools, not discovery. → `KB § PATTERNS/common/cache-as-agent-tool.md`
- **Fix-on-contact — errors you touch are FIXED, not reported.** Pre-existing debt, git leftovers, broken pointers, stale artifacts, failing watchers: fix in-flight by whoever touches it, in its own small self-branch. Exits: fixed / fixing-in-a-named-branch / deferred-to-a-named-destination-with-reason; "logged/noted" ≠ done; the footer `drift-found:` outcome tag is gated. → `KB § PATTERNS/common/drift-fix-on-contact.md` · skill `noc-self-branch`
- **NEVER `--no-verify` (commit OR push) — and never a silent hooks bypass either** (`-c core.hooksPath=…`, `--config-env`, `GIT_CONFIG_KEY_*`). Commit-no-verify skips ALL keepers; the hooks-bypass shape is worse — it produces no visible flag at all. Gates: PreToolUse `decide_git_bypass` + keeper `check_git_hooks_bypass`. → `KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`
- **Gate↔methodology sync — build triad.** Enforceable things ship construction + backstop gate + telemetry in ONE change; false alarms researched; harness mods are UX, never a gate. → `KB § PATTERNS/common/gate-methodology-sync.md` · `KB § PATTERNS/common/harness-mods.md`
- **DRY — the recurrence rule.** N=2 → triage; N=3+ MUST formalize; shipping the 4th instance is forbidden. → `KB § PATTERNS/architect/project-execution.md` · skill `noc-hygiene`
- **Repetitive procedure → skill at N≥2.** Same multi-step orient→act procedure repeats ⇒ codify as a `.claude/skills/noc-*` skill — DRY for procedures, sibling of code-DRY + methodology-codification pipeline. → `KB § PATTERNS/common/repetitive-task-skill-codification.md` · skill `skill-creator`
- **Build-learn-cache mindset (not only during dev).** Body-DRY: every artifact accumulates 8 knowledge categories AS WE BUILD, cached sidecar ∨ noc-graph node, append-only. → `KB § PATTERNS/common/build-learn-cache-mindset.md`
- **Products consume canonical organs.** Organ-shaped FE components in `products/<slug>/` MUST import from `@noctusai/lib/...` — no local re-implementations. Named-seam extensions allowed when DECLARED. Enforced by `check_canonical_organ_consumption`. → `KB § PATTERNS/architect/products-consume-canonical-organs.md` · skill `noc-organ-consume-check`
- **Consent routes are seed-mounted — never re-declare per-product.** A local re-declaration shadows Google OAuth + Meta App Review URLs fleet-wide. → `KB § PATTERNS/frontend/consent-routes-mandate.md`
- **Componentize everything.** If another product will need it, build it shared from day one. → `KB § 04-SHARED-LIBRARY.md`
- **Reading & research discipline.** Whole-file reads waste budget; narrow-read + delegate breadth to Explore. → `KB § PATTERNS/common/agent-reading-discipline.md`
- **Replication-to-seed symmetry.** The trigger is LANGUAGE — "per-product X" IS the slip; right count = zero. → `KB § PATTERNS/architect/project-execution.md` · agent `architect`
- **AST-first.** If a compiler/type-checker parses the file, edit it via libcst/ts-morph, never regex. → `KB § PATTERNS/common/ast.md`
- **Flag MCP-first / AST-first opportunities proactively.** Silent skipping = silent-error shape. → `KB § 01-PHILOSOPHY.md`
- **MCP-first scripts.** A new automation IS an agent-exposable capability → a `noctus.dev.*` tool. → `KB § PATTERNS/architect/mcp-first-scripts.md`
- **Hygiene scanning.** Run hound/mole/keeper-analog sweeps before walking away; teardown = salvage-before-delete via a tool. → `KB § PATTERNS/common/storage-hygiene.md` · skill `noc-hygiene`
- **Learning posture — one loop, four rules.** Friction is a learning event on BOTH axes (process ∧ craft); safety nets firing IS the methodology working; every surfaced pattern is a hardening opportunity announced LOUDLY; triage lands at decision time with paperwork. → `KB § PATTERNS/common/learning-posture-family-index.md` · skill `noc-learn-refine`
- **Branching — ONE unified methodology.** Worktree isolation is the primitive: isolate off `origin/dev` → enqueue to the CI merge queue (the one path into `dev`) → never switch a shared HEAD. → `KB § PATTERNS/common/branching.md` · `KB § PATTERNS/devops/merge-queue.md` · skill `noc-self-branch`
- **`main` is production; `dev` is integration.** Everyday work + pushes → `dev`; `main`/`prod` when the owner asks — the ask IS the permission (2026-09-24), bless FFs to the newest CI-qualifying-green commit `main..dev` (not necessarily the tip — R1); branch model is phased (target `prod`=code-only). → `KB § PATTERNS/architect/git-branch-model.md` · `KB § PATTERNS/devops/ship-consent-riders.md` · skill `noc-ship`
- **🔴 PROD-ONLY — the dev FLEET is dormant (2026-08-11); the `dev` BRANCH is not.** Prod is first-contact for a running image, so `predeploy_check`+CI-green are MANDATORY and `deploy_image` auto-rollback is the net; never re-add a dev-container gate. → `KB § PATTERNS/devops/dev-fleet-dormant.md`
- **Prod-exposure-surface registration IS the promotion decision — the user's, never an agent's.** An agent may RECORD that decision (canonical phrase, verified against the harness-written transcript), never invent one. → `KB § PATTERNS/devops/prod-exposure-consent.md`
- **Orchestration & dispatch — one framework, fourteen rules.** Branching-first + parallelization-first posture, `task_branch` dispatch, contract-first FE↔BE, wave/collision-class, inline cutoff, PROJECT-and-notes, background-work discipline, lenses trailer, ONE CI/deploy steward, queue lifecycle, team-of-teams. → `KB § PATTERNS/common/orchestration-family-index.md`
- **Self-branching mode.** 🔴 ABSOLUTE: never work on `dev`; every writing task auto-isolates off `origin/dev`. Gated at BOTH ends — the WRITE is denied before it lands (`primary_write_guard`, PreToolUse hook), the COMMIT is the backstop (`check_primary_checkout_commit`); a gate at the first expensive consequence lets work land in the wrong tree anyway. → `KB § PATTERNS/common/self-branching-mode.md` · skill `noc-self-branch`
- **Knowledge lifecycle — one chain, six rules.** What we LEARN is captured (findings · scoped-auto-improvement · living ledgers), absorbed before archive (persistent-files · learn-before-archive), and planned across sessions (roadmaps). Capture without absorption loses it. → `KB § PATTERNS/common/knowledge-lifecycle-family-index.md`
- **The product catalog IS the working guide — read it before touching a product.** `ativo`+`deploy_scope`: ativo+live ⇒ work in prod, ativo+dev ⇒ dev only, inativo ⇒ don't touch; inativo is ASLEEP — no gate checks it (`deploy/fleet/active-scope.txt`). → `KB § PATTERNS/architect/product-working-scope.md`
- **Pilot-products-first refactor cadence.** Prove a seed/lib change on 3 pilots before fan-out. → `KB § PATTERNS/architect/project-execution.md`
- **No silent errors.** No `except: pass`, no silent fallback, no deferral without a named destination; ambiguity → ask. → `KB § 01-PHILOSOPHY.md`
- **Remediation markers.** A batch-able deferral lives in-code as `NOC-REMEDIATE[<class>]` — the named destination. → `KB § PATTERNS/common/remediation-markers.md`
- **Doc discipline — one surface-set, eight rules.** The always-on docs (CLAUDE.md router · MEMORY.md topic-router · 8-way sync · doc-propagation · symbology · lossless-refactor · durable-self-contained · keeper-check-before-doc'ing) are load-bearing infrastructure with their own budgets and gates. → `KB § PATTERNS/common/doc-discipline-family-index.md`
- **Agent-context architecture — lean L1 over canonical depth.** `.claude/agents/<name>.md` is the specialist INDEX (rule + `→` pointer); `owns_kb:` declares domain; KB holds depth; agent-context cache holds the compact extract. Keepers `check_agent_kb_alignment` + `check_agent_context_cache_freshness` enforce. → `KB § PATTERNS/common/agent-context-architecture.md`
- **Cache platform — one framework, six rules.** The keeper-mirror caches (vector search · noc-graph · locking · auto-freshness · portability · the vectorize→embed→cache pipeline) compose into ONE contract; a session that needs cache mechanics needs all of them. → `KB § PATTERNS/common/cache-family-index.md`
- **Context budget discipline.** The auto-loaded budget compounds every reply. MCP keep-list: `noctusai`+`supabase`+`n8n`+`waha`. → `KB § 01-PHILOSOPHY.md`
- **Versioning — SemVer with explicit pre-release stages.** `MAJOR.MINOR.PATCH[-alpha|beta|rc]`; contract bumps follow Conventional-Commits→SemVer; source of truth `/VERSION`. → `KB § PATTERNS/common/versioning.md`
- **Sibling workspaces consume noc read-only, whole.** Trimming the inherited surface breaks seed-first analysis + sync. → `KB § PATTERNS/architect/seed-workspace.md`
- **Divergent-architecture absorptions → house container model.** One container, `serve_spa`, seed base image; no fleet carve-out. → `KB § PATTERNS/devops/containerization.md §12a` · skill `noc-absorb-product`
- **Parallel-agent collision protocol.** Twice-reverted → STOP, wait, continue non-colliding; no collision-report project. → `KB § PATTERNS/architect/project-execution.md`
- **Frontend server state — one contract, four rules.** The screen agrees with the server: never lie while loading (never `isLoading`); a write fills every entry it touches (a queued job hands off); a refusal is never silent; a draft says it is unsaved. Keepers at the pointer. → `KB § PATTERNS/common/server-state-family-index.md` · skill `noc-cache-writes`
- **An RLS read-policy that filters a category makes every FE branch on it DEAD — and the two halves must name the same roles.** `status_pagina='desenvolvimento'` was returned to nobody, so the dev/owner branch never ran and shipped pages stayed invisible; keeper `check_status_pagina_role_parity`. → `KB § PATTERNS/frontend/status-pagina-dev-visibility.md`
- **Hand-maintained lists drift and break the fleet — derive, don't sync by hand; gate pre-push.** Slug sets ∧ lockfile snapshots ∧ coverage lists ∧ import manifests. Keepers `check_hardcoded_product_slug_set`, `check_product_lockfile_dep_sync`, `check_ci_test_matrix_coverage` + 5 siblings (listed at the pointer). → `KB § PATTERNS/devops/product-lockfile-and-slug-drift.md` · `KB § PATTERNS/devops/tunnel-ingress-source-of-truth.md`
- **npm `overrides` must be RANGES — the lockfile is already the freeze.** An exact pin wins over every peer range, never moves, and is invisible; it froze the fleet 3× via CVE cleanups while adding no reproducibility `npm ci` lacked. Keeper `check_override_is_range`. → `KB § PATTERNS/devops/product-lockfile-and-slug-drift.md` · skill `noc-dep-update`
- **Per-branch green ≠ integration green — the merge queue's CI run judges the MERGED tree, never the laptop.** File-disjoint isn't effect-disjoint; derived artifacts (baselines/lockfiles/parity/barrels) couple parallel slices. → `KB § PATTERNS/common/methodology-execution-discipline.md`
- **Verdict-channel integrity — the verdict you read must belong to what you are judging.** A pipe returns `tail`'s, a watcher its own, silence is not a pass; and a red from an invalid harness judges the SETUP. → `KB § PATTERNS/common/methodology-execution-discipline.md`

---

## 2 · The Map

**Topical behavioral rules** (`CLAUDE/<topic>.md`): `backend.md` · `frontend.md` · `projects.md` · `platform.md`.

**Specialist subagents** (`.claude/agents/`): `architect` · `security` · `agents-security` · `compliance-reviewer` · `legal-advisor` · `accountant` · `product-designer` · `product-manager` · `product-architect` · `product-analyst` (advisors) · `backend-engineer` · `frontend-engineer` · `devops-engineer` · `integrations-engineer` · `ai-engineer` · `test-engineer` · `tooling-engineer` · `product-engineer` (executors) · `skill-scout` · `ops-steward` · `reverse-engineer` · `diretor-de-edicao` · `councillor` · `council-chair`. **Tech-lead = the orchestrator** (owns git/merge/deploy; no agent file). → `KB § 06-AGENTS.md` · `KB § PATTERNS/architect/dev-team.md`.

**Procedure skills** (`.claude/skills/`, phrase-triggered): `noc-contextualize` · `noc-new-product` · `noc-new-agent` · `noc-absorb-product` · `noc-ship` · `noc-steward` · `noc-branch-dispatch` · `noc-self-branch` · `noc-wiring-audit` · `noc-container-debug` · `noc-hygiene` · `noc-roadmap` · `noc-wrap-up` · `noc-verify-seed` · `noc-triage` · `noc-organ-consume-check` · `noc-contract-first` · `noc-mcp-tool` · `noc-archive-absorb` · `noc-dep-update` · `noc-cache-writes` · `noc-fast-responses` · `noc-perf-probe` · `noc-refs-sheet` · `noc-meta-ads-report` · `noc-learn-refine` · `noc-reverse-engineer` · `noc-ig-analysis` · `noc-daily-ops` · `noc-questionnaire` · `noc-council` · `noc-research` · `noc-security-audit` · `noc-tax-params` · `noc-iterate` · `click-path-audit` · `loop-design-check` · `agent-architecture-audit` · `ui-ux-rules` · `edicao-video-preparo-de-midia` `edicao-video-corte-e-legenda` `edicao-video-legenda-por-palavra` `edicao-video-inserts-e-broll` `edicao-video-checagem-de-gancho` `edicao-video-zona-segura` `edicao-video-audio` `edicao-video-escolha-de-estilo` `edicao-video-referencia-para-preset` · `escola-producao-aula` · `skill-creator`.

**Slash commands** (`.claude/commands/`, user-invoked via `/<name>`): `/contextualize` (fresh-agent graph-shaped orientation) · `/codify` (drain codification pipeline) · `/gc` (methodology GC) · `/vector-status` (cache health) · `/baselines` (kb + code ratification status) · `/codification-radar` (promotion candidates) · `/cost-report` (vector costs) · `/verify-pass` (verify pass) · `/refresh-caches` (all-cache refresh).

**§1 family indexes** (`KB § PATTERNS/common/*-family-index.md`): a §1 family line is a router hop — the member rules live at the pointer **verbatim**. `seed` · `cache` · `orchestration` · `knowledge-lifecycle` · `doc-discipline` · `learning-posture` · `server-state`. → `KB § PATTERNS/common/methodology-gc.md`

**Architecture & depth** (KB): philosophy → `01-PHILOSOPHY.md` · landscape → `02-LANDSCAPE.md` · seed → `03-SEED-ARCHITECTURE.md` · event-oriented → `PATTERNS/architect/event-oriented-architecture.md` · shared-lib → `04-SHARED-LIBRARY.md` · infra → `05-INFRASTRUCTURE.md` · MCP toolkit/agents → `06-AGENTS.md` · gamification → `07-GAMIFICATION.md`.

**Full pattern + integration + guide + per-product catalog → `KB § INDEX.md`** (the canonical map; not duplicated). High-traffic patterns: backend · frontend · testing · database-rls · core-url-routing · dev-prod-parity · branching · containerization · product-internal-wiring · accept-with-rationale.

---

## 3 · When to read what (residual; skills auto-route)

| Situation | First stop |
|---|---|
| Fresh session / orientation | skill `noc-contextualize` |
| Writing backend / frontend code | `CLAUDE/backend.md` / `CLAUDE/frontend.md` + matching `KB § PATTERNS/` |
| Create/scaffold/absorb a product · deploy/ship · branch/dispatch · self-branch · wiring audit · container debug · cleanup | the matching `noc-*` skill (auto-triggers) |
| Specialist opinion mid-flight (design / security / compliance) | dispatch agent `architect` / `security` / `compliance-reviewer` (read-only advisors) |
| Starting/closing a project; touching `*-PROJECT.md` | `CLAUDE/projects.md` + `KB § PATTERNS/architect/project-execution.md` |
| Migration · auth wiring · OAuth/integration · LGPD · anything else | `KB § INDEX.md` → the relevant pattern/integration |

---

## 4 · Sync rule

CLAUDE.md, `CLAUDE/<topic>.md`, `.claude/skills/`, `.claude/agents/`, and `KB § INDEX.md` stay in sync — add/rename/delete a KB file or a skill/agent and every referencing layer updates the same commit.

**Pre-commit hook enforces it** (`scripts/hooks/pre-commit`): syncs `products/seed/`→`templates/product-seed/` if staged; runs `noctus.dev.kb_sync` to regenerate counts + **block** on any unresolved `KB § …` pointer in `CLAUDE.md`/`CONTEXTUALIZE.md`/`CLAUDE/*.md`/`.claude/{agents,skills,commands}/`/`KB/**`, any KB doc missing from `INDEX.md`, or any `products/<slug>/` lacking a `02-LANDSCAPE.md` roster row; and runs `check_claude_md_router` (`--check-claude-md-router`) to **block** a re-bloated router when `CLAUDE.md` is staged — word budget, per-rule shape, **and the §1 rule-COUNT ceiling** (`KB § PATTERNS/common/claude-md-router-discipline.md` · `KB § PATTERNS/common/methodology-gc.md`).

Manual: `python mcp/noctusai/cli.py --verify-kb-sync` · `--check-claude-md-router` · `--update-kb-counts [--check]`. Fresh clone: `bash scripts/install-hooks.sh`. No bypass — `--no-verify` is never sanctioned (§1).

> Throughout, `KB § X` = `KNOWLEDGE-BASE/CONTEXT/X`, else `KNOWLEDGE-BASE/X` (root files: `INDEX.md`, `AGENT-CONTEXT.md`) — the order `kb_sync` resolves.
