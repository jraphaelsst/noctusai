# Operation discovery — scope inside the operation, validate with the people who use it, carry the adoption

> Status: **trial v0 (2026-12-10)**. A procedure, not a gate yet. Decide on a gate after two real uses (see § 8).
> Skill: `noc-operation-discovery`. Owner decisions 2026-12-10:
> - adopt the forward-deployed practice as a procedure that chains the existing agents, not as a new agent;
> - it covers **every operation**: a client's, One's (the owner's consultoria), and NoctusAI's own internal operations;
> - it **includes adoption**, the work of convincing people. The agent prepares it and the owner leads it.

## 1. Why

We change how people work: a client's team, One's team, and our own (the owner plus the agent sessions). Our product
agents start from the owner's request (`product-manager`) and judge the result after shipping (`product-analyst`).
Three steps were missing.

1. **Scope from the operation itself.** How the team works today: its messages, records and steps, before anyone
   writes a story.
2. **Validation by the people who will use it.** A labelled set of real cases says what a correct output is. It is
   built before the build and becomes the "done" criterion.
3. **Adoption.** A tool nobody adopts changes nothing. People have to understand the change, want it and learn it,
   and the new way has to stick. This is the hardest part, and it is the owner's to lead.

Generalizing (no fork per operation) and measuring by the outcome are already rules here. This procedure points to
them and does not restate them: see `KB § PATTERNS/architect/project-execution.md` (replication-to-seed) and
`product-analysis-canon.md`.

## 2. Which operation

| Operation | Data we may read | Who the "people who use it" are | Owner-only boundary |
|---|---|---|---|
| A client organization | Only what the owner authorizes for this purpose | The client's staff | All contact with the client's team |
| One (the owner's consultoria) | Only what the owner authorizes. The same LGPD floor applies: staff and customer data stay private. | One's staff and brokers | No message to staff or brokers without the owner's approval of the exact text |
| NoctusAI internal (owner + agent sessions) | The repo, ledgers, telemetry, session transcripts | The owner and the agent sessions | Methodology changes follow the normal rules (gates, owner decisions) |

For internal operations, phase 2's labellers are the owner (and, for agent-facing tools, the measured outcomes of the
sessions). Phase 4's audience is the owner, plus the agents through skills, gates and docs.

## 3. Sources (checked 2026-12-10)

| Claim we rely on | Source | Mark |
|---|---|---|
| FDE work aims at a solution working in production. Evals were built together with the customer's own domain engineers. Gaps found in the field went back to research and product. | OpenAI, "What forward deployed engineering means at OpenAI", Colin Jarvis, 2026-10-22: https://openai.com/index/forward-deployed-engineering-means/ | 🟢 read |
| Four principles: always be scoping; generalize our work; do more; we win when our customers win. Questioning a requirement on a call avoided about 3 engineer-days of work. | Ramp Builders, "Forward Deployed Engineering": https://builders.ramp.com/post/forward-deployed-engineering (no date or author in the page text) | 🟢 read |
| "One customer, many capabilities" (FDE) vs "one capability, many customers" (developer) | Attributed to Palantir by secondary sources (The Pragmatic Engineer). The Palantir post was not opened. | 🟡 secondary |
| A fixed three-phase split (scope → validation → delivery), and examples labelled by the customer's end users | A Portuguese-language explainer video. Not found in the OpenAI page, which speaks of the customer's domain experts. | 🔴 not in the primary source |
| ADKAR: individual change needs Awareness, Desire, Knowledge, Ability and Reinforcement. Developed by Jeff Hiatt (Prosci). | Prosci: https://www.prosci.com/methodology/adkar (structure). The element wording comes from secondary pages citing Prosci. | 🟡 secondary wording |
| Adoption is faster when the change has relative advantage, compatibility, trialability and observability, and slower with complexity | Rogers, *Diffusion of Innovations*, 5th ed., Free Press, 2003, via Newcastle University's theory library: https://open.ncl.ac.uk/theories/8/diffusion-of-innovations/ | 🟡 secondary summary |
| Kotter's eight steps, including urgency, a guiding coalition, short-term wins, and anchoring in the culture | Kotter, "Leading Change: Why Transformation Efforts Fail", HBR 1995, and the book *Leading Change* (1996), via ICAEW: https://www.icaew.com/technical/business/webinars-and-publications/special-reports/kotters-theory-of-change-management | 🟡 secondary summary |

Our four phases (§ 4) are **our own choice**, informed by these sources. We do not attribute them to anyone.

## 4. The procedure

### Phase 1 — Scope inside the operation
- **Input.** The operation's own data (§ 2). Under measurement-by-design it already exists.
- **Outputs.** For a client or One, these go to the private area (`~/.noctusai/private/discovery/<org-slug>/`),
  never to git. For an internal operation they may go to `project-history/` when they hold no personal data.
  1. **As-is process map.** Each step: who does it (a role, not a name), the input, the output, the tool, and how
     long it takes when the data shows it.
  2. **Ranked value list.** Each item gives the pain, its evidence (a count from the data, or "owner said") and the
     smallest change that would help. A change to the process with no code counts as an answer too (Ramp: "always be
     scoping").
  3. **Question script for the owner** to use with the team. A step we cannot see in the data is a 🔴 gap, and it
     becomes a question. It is never filled in.
- Every claim is marked 🟢 / 🟡 / 🔴, as in `product-management-canon.md`. No evidence means 🔴.

### Phase 2 — Validate with the people who use it
- Build a **labelled set**. Its unit is one real case: the input (ids and codes only, no free text, no personal
  data), the expected output, who labelled it (a role), and the date.
- **The labellers are the people who will use the output**, chosen by the owner. For a client or One, the owner sends
  the request, and its exact text is approved by the owner.
- **Deterministic features** (rules, reminders, filters): the label answers "should this case appear / is this
  output right?". It is compared with what the rule produces, and the sample includes cases the rule did NOT show.
  A disagreement means the rule is wrong, the label is wrong, or the process differs from what we assumed. Each one is
  resolved with the owner, never silently.
- **LLM agents:** the labelled cases become eval cases in the agents product. The loop is `noc-iterate`. Templates
  keep generic placeholders. Real cases stay in the org only.
- The owner sets the size and the agreement target. Nothing is built past the smallest slice until the target is agreed.

### Phase 3 — Smallest slice in production
- Ship the smallest piece people can use. It counts as **delivered** when all three hold:
  1. it is in production;
  2. it still passes the labelled set;
  3. its success-metric target has a `product-analyst` verdict.
- What the field teaches goes back into the shared layer, and the seed first if it is shared. A one-off patch is the
  "octopus" Ramp warns against: see replication-to-seed.

### Phase 4 — Adoption (the agent prepares, the owner leads)
The agent writes an **adoption kit** next to the phase-1 files. The owner uses it, and nothing in it is sent by an agent.
1. **People map.** For each role (names only in the private area):
   - what they gain;
   - what they lose: habit, control, visibility, time;
   - who decides and who influences;
   - where each person stands on ADKAR. Is the blocker awareness, desire, knowledge, ability or reinforcement?

   Every entry is marked. A guess about a person is a 🔴 question for the owner, never a filled value.
2. **Shape the change for adoption** (Rogers' attributes). Check each one:
   - Is the advantage visible in their own terms?
   - Does it fit how they already work?
   - Can it be made simpler?
   - Can they try it without committing? (Quiet mode and pilots exist for this.)
   - Will others see the result?

   Complexity found here goes back to the build, not to persuasion.
3. **Talking points per person or role.** Their pain (from phase 1), what changes for them, the first small win, and
   the likely objection with an honest answer. No pressure tactics, and nothing that is not true.
4. **Rollout plan.** Start with whoever is closest to the pain and most willing (a guiding coalition, in Kotter's terms).
   Schedule one early, visible win. Prepare short training material in their language. Name a person they can ask.
5. **Adoption measured from data, not impressions.** Usage events (read rate, actions taken, return after a week)
   come from measurement-by-design. A drop is a finding for the owner, never a reason to push harder in silence.
6. **Reinforcement.** Fold the new way into the routine (checklists, defaults, a weekly look). Retire the old path
   when the owner decides.

## 5. Who does what

| Step | Who |
|---|---|
| Reading the operation's data, process map, value list | tech-lead (this procedure); `product-manager` turns the result into stories |
| Which function goes to which organ/product | `product-architect` |
| Adoption kit (people map, talking points, rollout plan, training material, adoption metrics) | tech-lead prepares; `product-designer` for training screens or material when it needs design |
| Talking to the team, convincing, training, deciding pace | **the owner**. No agent contacts staff, brokers or customers. |
| Labelled set → eval cases / rule check | tech-lead; `agent-creator` + `noc-iterate` for LLM agents |
| Judging the shipped result and the adoption | `product-analyst` |

## 6. Floors

- Client and One data never enter git or peer messages. LGPD applies: purpose, minimum data, erasure only on the
  person's request.
- The people map is about roles and the work. It holds no assessment of a person's character, health or private life.
- Asleep products get zero work, including discovery.
- Nothing is inferred. A gap is a 🔴 question for the owner.

## 7. Applied

| Date | Where | What | Result |
|---|---|---|---|
| 2026-12-10 | Pilot 2, sales-process reminders (always-on agents, One) | Phase 2 only: a labelled-set design for "should this case be in my reminder today?". It replaces a check that compared the rule with the list screen, which uses the same function. | Draft. Waits for the owner's choice of org and labellers. |

## 8. Next decision

After two real uses, decide whether the "labelled set before build" step deserves a gate (build triad,
`KB § PATTERNS/common/gate-methodology-sync.md`), or whether it stays a procedure. Destination: the next review of
this file after its second row in § 7.
