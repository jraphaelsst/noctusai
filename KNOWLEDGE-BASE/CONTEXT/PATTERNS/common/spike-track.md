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
| Timebox | none | 2 days; past it, no new spike can start until this one is discarded |
| Lands on `dev` | via the merge queue | **never**: `task_branch` refuses to enqueue, integrate or train a `spike/*` branch and `release_steward` refuses to file one (gate `merge-path:spike-track`, each refusal a `deny` event naming the three exits) |
| Deploy | via `noc-ship` | never |

**Exits (exactly one, recorded with the experiment when the spike ends):**
1. **Learning note.** What was learned goes to the learning ledger or a findings row (`noc-learn-refine`). It is the default exit.
2. **Spec draft.** The spike proved something is feasible, so `product-manager` writes the spec on a normal branch. The spike can be cited as evidence of feasibility; claims it supports may be marked confirmed only where they cite real code that stays on `dev`, never the spike's code (`KB § PATTERNS/common/reverse-engineering-craft.md` §3a).
3. **Dropped.** One line saying why. Dropping is a valid outcome, not a failure.

**Reusing spike code.** Code moves into a `feat/` branch only by being rewritten test-first: one red test per acceptance criterion, then the implementation (`KB § PATTERNS/common/methodology-execution-discipline.md`). It is never cherry-picked as is. The spike exists to learn what to build; the feature branch builds it.

## Starting and ending one

```bash
# start: a worktree on spike/<slug> off origin/dev, with its pointer
python mcp/noctusai/cli.py --task-branch start --task-branch-slug <slug> \
  --task-branch-branch spike/<slug> --task-branch-confirm

# end: saves the experiment record + exit, then discards the worktree, the local and the remote branch
python mcp/noctusai/cli.py --task-branch cleanup --task-branch-slug <slug> --task-branch-branch spike/<slug> \
  --task-branch-spike-exit "learning|spec|dropped: <note or pointer>" \
  --task-branch-spike-record "$(cat record.json)" --task-branch-confirm
```

**Only the learning is kept (owner, 2026-12-07).** Cleanup refuses a spike with no exit note or no repeatable experiment record, and deletes nothing if either cannot be saved. Once saved, the code goes for good, on this machine and on GitHub, uncommitted files included. This is the owner's standing approval for remote deletion, for `spike/*` only. Spikes cannot pile up: `task_branch start` refuses a new one while another is older than 2 days (calendar days since its first commit), and the session-end sweep lists every open spike with its cleanup command.

## The experiment record: repeatable without the code

A spike is a scientific experiment: somebody else must be able to repeat it, reach the same result and follow the reasoning, after its code is gone (owner, 2026-12-07). The record is one row in `spike-experiments.ndjson` on `origin/ledgers`:

| Field | Holds |
|---|---|
| `question` · `hypothesis` | what we asked, and what we expected before running it |
| `setup` | what the repo does not pin: service versions, input data, accounts, settings |
| `steps` | the exact commands or actions, in order |
| `code` (optional) | `{path: content}` of the minimal script the steps need. A step that names a file the spike changed must carry it here, or cleanup refuses |
| `result` | what was observed, with numbers |
| `conclusion` | what it means and why, so the decision can be re-argued |
| `replicates` (optional) | the id of the experiment being retested |
| `id` · `base_sha` · `exit` · `ts` | added by the tool. `base_sha` pins the code and every lockfile the experiment ran on |

The repository is public: no secret, customer data or private business context in a record. Write it so the experiment runs on sample data.

**Retesting one.** Find it (`noctus.dev.ledger_store action=read name=spike-experiments.ndjson`), start a new spike, write its `code` files, follow its `steps`, and compare with `result`. Today's `dev` answers "is it still true?"; a detached worktree at `base_sha` answers "was it true then?". Close the new spike with `replicates: <id>`, whether it confirmed or contradicted the first.

**Blocking from day one (owner, 2026-12-07).** The merge refusal skips the usual shadow period: it fires only on a branch deliberately named `spike/`.

The brief of a spike is a question ("can WAHA send a carousel?", "is library X fast enough for Y?"), not a feature. When the answer is known, the spike ends, even before the timebox runs out.

## Anti-patterns

- **"It's basically done, just merge the spike."** The queue refuses it. Write the feature test-first in a `feat/` branch.
- **A spike that lives for weeks.** Past the timebox it is either a feature without a spec or forgotten work. End it with one of the three exits.
- **A spike used to dodge a gate on real work.** That is the bypass rationalization in a new costume (`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`).
- **A spike touching prod, real customer data or consent.** The safety invariants never relax on this track.

## Sources

- Sandeco Macedo, *Engenharia de Software & Agentes Inteligentes*, ch. 1 "A Morte do Vibe Coding" (2026): https://physia.com.br/capitulo1/sandeco_cap1_aieng.pdf
- Sapkota, Roumeliotis, Karkee, *Vibe Coding vs. Agentic Coding* (arXiv 2505.19443): https://arxiv.org/abs/2505.19443
- Methodology review that proposed this track (proposal 5): https://claude.ai/artifact/ESvyNhEMfpYGxDzFHLZ9Uv
