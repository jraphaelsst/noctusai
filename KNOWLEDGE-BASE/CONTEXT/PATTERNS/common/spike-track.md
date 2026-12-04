# Spike track — a sanctioned throwaway exploration

> **Rule:** exploration runs on a `spike/<slug>` branch that never enters the merge queue. It may be rough. Its only exits are a learning note, a spec draft carried by a normal branch, or a one-line "dropped because". A spike is evidence, never code to ship.

## Why this exists

Every source on the vibe-coding → agentic-engineering shift agrees that vibe coding has a place: exploring, validating a hypothesis, a throwaway prototype, learning a library. The failure is mistaking the draft for the delivery (Sandeco, *Engenharia de Software & Agentes Inteligentes*, ch. 1). The academic taxonomy says the same: the gain is in **harmonising the two**, vibe for exploration and agentic for implementation and operation (Sapkota et al., arXiv 2505.19443).

The noc process had no sanctioned middle. Work either paid the full process (spec, red-first, keepers, queue) or happened outside it with no rule. The only line about spikes said "label it a spike and do not merge it as product code" (`KB § PATTERNS/common/engineer-operating-discipline.md`), with nothing to stop a merge. The owner's direction on gates (2026-09-23): *"we dont want to be too strict in a sense that our deving loses criative potencial"* (`KB § PATTERNS/common/gate-methodology-sync.md` § Walls). This track gives exploration room by construction instead of by exception.

## The track

| | Normal slice | Spike |
|---|---|---|
| Branch | `feat/<slug>` (or `fix/`, `docs/`) | `spike/<slug>` |
| Base | `origin/dev` | `origin/dev` |
| Spec, AC ids, red-first, quality keepers | required as usual | not required |
| Safety invariants (secrets, `--no-verify` and hooks-bypass bans, primary-write guard, prod/data/consent exposure) | apply | **apply, unchanged** |
| Timebox | none | 2 working days by default; the brief or the owner may set another |
| Lands on `dev` | via the merge queue | **never**. The backstop, `task_branch` refusing to enqueue, integrate or train a `spike/*` branch, is being built in `feat/spec-trace-gates`; until it lands this line is a rule |
| Deploy | via `noc-ship` | never |

**Exits (exactly one, recorded on the pointer's `notes` when the spike ends):**
1. **Learning note.** What was learned goes to the learning ledger or a findings row (`noc-learn-refine`). It is the default exit.
2. **Spec draft.** The spike proved something is feasible, so `product-manager` writes the spec on a normal branch. The spike can be cited as evidence of feasibility; claims it supports may be marked confirmed only where they cite real code that stays on `dev`, never the spike's code (`KB § PATTERNS/common/reverse-engineering-craft.md` §3a).
3. **Dropped.** One line saying why. Dropping is a valid outcome, not a failure.

**Reusing spike code.** Code moves into a `feat/` branch only by being rewritten test-first: one red test per acceptance criterion, then the implementation (`KB § PATTERNS/common/methodology-execution-discipline.md`). It is never cherry-picked as is. The spike exists to learn what to build; the feature branch builds it.

## Starting and ending one

```bash
# start (task_branch start creates feat/<slug>; spikes are started by hand for now)
git fetch origin dev
git worktree add .claude/worktrees/spike-<slug> -b spike/<slug> origin/dev
python mcp/noctusai/cli.py --branch-pointer-append --bp-branch spike/<slug> \
  --bp-base "origin/dev@$(git rev-parse --short origin/dev)" --bp-commit "$(git rev-parse origin/dev)" \
  --bp-role engineer --bp-agent spike --bp-parent dev --bp-paths <the area it explores> \
  --bp-status on_going --bp-brief "spike: <the question this spike answers>"

# end: record the exit on the pointer, then remove the worktree and the branch
python mcp/noctusai/cli.py --branch-pointer-update --bp-branch spike/<slug> --bp-status shipped \
  --bp-notes "exit: learning|spec|dropped — <pointer or reason>"
```

The brief of a spike is a question ("can WAHA send a carousel?", "is library X fast enough for Y?"), not a feature. When the answer is known, the spike ends, even before the timebox runs out.

## Anti-patterns

- **"It's basically done, just merge the spike."** The rule forbids it (and `task_branch` refuses it once the backstop lands). Write the feature test-first in a `feat/` branch.
- **A spike that lives for weeks.** Past the timebox it is either a feature without a spec or forgotten work. End it with one of the three exits.
- **A spike used to dodge a gate on real work.** That is the bypass rationalization in a new costume (`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`).
- **A spike touching prod, real customer data or consent.** The safety invariants never relax on this track.

## Sources

- Sandeco Macedo, *Engenharia de Software & Agentes Inteligentes*, ch. 1 "A Morte do Vibe Coding" (2026): https://physia.com.br/capitulo1/sandeco_cap1_aieng.pdf
- Sapkota, Roumeliotis, Karkee, *Vibe Coding vs. Agentic Coding* (arXiv 2505.19443): https://arxiv.org/abs/2505.19443
- Methodology review that proposed this track (proposal 5): https://claude.ai/artifact/ESvyNhEMfpYGxDzFHLZ9Uv
