# Client-operation discovery — scope inside the operation, validate with the people who use it

> Status: **trial v0 (2026-12-10)**. A procedure, not a gate yet. Decide on a gate after two real uses (see § 7).
> Skill: `noc-client-discovery`. Owner decision 2026-12-10: adopt the forward-deployed practice as a procedure
> that chains the existing agents, not as a new agent.

## 1. Why

We build for client organizations (a consultoria imobiliária, a studio, a clinic). Our product agents start from the
owner's request (`product-manager`), and they judge the result after shipping (`product-analyst`). Two steps were missing.

1. **Scope from the operation itself.** That means how the client's team works today: its messages, its records and
   its steps, before anyone writes a story.
2. **Validation by the people who will use it.** A labelled set of real cases says what a correct output is. It is
   built before the build and becomes the "done" criterion.

Generalizing (no per-client fork) and measuring by the client's outcome are already rules here. This procedure
points to them and does not restate them: see `KB § PATTERNS/architect/project-execution.md` (replication-to-seed)
and `product-analysis-canon.md`.

## 2. Sources (checked 2026-12-10)

| Claim we rely on | Source | Mark |
|---|---|---|
| FDE work aims at a solution working in production. Evals were built together with the customer's own domain engineers. Gaps found in the field went back to research and product. | OpenAI, "What forward deployed engineering means at OpenAI", Colin Jarvis, 2026-10-22 — https://openai.com/index/forward-deployed-engineering-means/ | 🟢 read |
| Four principles: always be scoping; generalize our work; do more; we win when our customers win. Questioning a requirement on a call avoided about 3 engineer-days of work. | Ramp Builders, "Forward Deployed Engineering" — https://builders.ramp.com/post/forward-deployed-engineering (no date or author in the page text) | 🟢 read |
| "One customer, many capabilities" (FDE) vs "one capability, many customers" (developer) | Attributed to Palantir by secondary sources (The Pragmatic Engineer); the Palantir post was not opened | 🟡 secondary |
| A fixed three-phase split (scope → validation → delivery), and examples labelled by the customer's end users | A Portuguese-language explainer video. Not found in the OpenAI page, which speaks of the customer's domain experts. | 🔴 not in the primary source |

Our three phases (§ 3) are **our own choice**, informed by these sources. We do not attribute them to anyone.

## 3. The procedure

### Phase 1 — Scope inside the operation
- **Input.** The client's own data, and only the data the owner authorizes for this purpose: messages, records,
  event tables. Under measurement-by-design these already exist.
- **Outputs.** Write them to the private area (`~/.noctusai/private/discovery/<org-slug>/`), never to git, because
  they describe a real client.
  1. **As-is process map.** Each step: who does it (a role, not a name), the input, the output, the tool, and how
     long it takes when the data shows it.
  2. **Ranked value list.** Each item gives the pain, its evidence (a count from the data, or "owner said") and the
     smallest change that would help. A change to the process with no code counts as an answer too (Ramp: "always be
     scoping").
  3. **Question script for the owner** to use with the client's team. A step we cannot see in the data is a 🔴 gap,
     and it becomes a question. It is never filled in.
- Every claim is marked 🟢 / 🟡 / 🔴, as in `product-management-canon.md`. No evidence means 🔴.

### Phase 2 — Validate with the people who use it
- Build a **labelled set**. Its unit is one real case: the input (ids and codes only, no free text, no personal
  data), the expected output, who labelled it (a role), and the date.
- **The labellers are the people who will use the output**, chosen by the owner. The owner sends them the request.
  Its exact text is approved by the owner (standing rule: no message to staff without that approval).
- **Deterministic features** (rules, reminders, filters): the label answers "should this case appear / is this
  output right?". It is compared with what the rule produces. A disagreement means the rule is wrong, the label is
  wrong, or the process differs from what we assumed. Each one is resolved with the owner, never silently.
- **LLM agents:** the labelled cases become eval cases in the agents product. The loop is `noc-iterate`. Templates
  keep generic placeholders. The real cases stay in the client's org only.
- The owner sets the size and the agreement target. Nothing is built past the smallest slice until the target is agreed.

### Phase 3 — Smallest slice in production
- Ship the smallest piece people can use. It counts as **delivered** when all three hold:
  1. it is in production;
  2. it still passes the labelled set;
  3. its success-metric target has a `product-analyst` verdict.
- What the field teaches goes back into the shared layer, and the seed first if it is shared. A one-client patch is
  the "octopus" Ramp warns against: see replication-to-seed.

## 4. Who does what

| Step | Who |
|---|---|
| Reading the operation's data, process map, value list | tech-lead (this procedure); `product-manager` turns the result into stories |
| Which function goes to which organ/product | `product-architect` |
| Talking to the client's team, convincing, training | **the owner**. No agent contacts staff, brokers or customers. |
| Labelled set → eval cases / rule check | tech-lead; `agent-creator` + `noc-iterate` for LLM agents |
| Judging the shipped result | `product-analyst` |

## 5. Floors

- Client data never enters git or peer messages. LGPD: purpose, minimum data, erasure only on the person's request.
- Asleep products get zero work, including discovery.
- Nothing is inferred. A gap is a 🔴 question for the owner.

## 6. Applied

| Date | Where | What | Result |
|---|---|---|---|
| 2026-12-10 | Pilot 2, sales-process reminders (always-on agents) | Phase 2 only: a labelled-set design for "should this case be in my reminder today?". It replaces a check that compared the rule with the list screen, which uses the same function. | Draft. Waits for the owner's choice of org and labellers. |

## 7. Next decision

After two real uses, decide whether the "labelled set before build" step for client work deserves a gate (build
triad, `KB § PATTERNS/common/gate-methodology-sync.md`), or whether it stays a procedure. Destination: the next
review of this file after its second row in § 6.
