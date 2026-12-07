# Owner questionnaire: never assume, interview until the context is complete

> Procedure: skill `noc-questionnaire` (v2.2.0). This doc holds the WHY and the shape.
> Born 2026-11-03; replaced 2026-11-09 by the never-assume interview (owner rules of
> 2026-11-07 and 2026-11-09).

## 1 · Why

An agent that fills gaps with defaults builds the wrong thing quietly. The owner's time is
spent deliberately, up front, to buy a complete context; only then is the plan written and
the owner says "go". Never infer, guess, assume or act on doubt.

## 2 · What is asked, what is researched

| Kind | Handling |
|---|---|
| Verifiable fact (code, memory, KB, catalog, public docs) | researched, shown as a fact; never asked |
| Decision, preference, scope, meaning, priority, taste, money, prod exposure | always asked |
| Owner's stated assumption that research contradicts | corrected with the source, then confirmed |

Research runs first (background, primary sources) so questions carry verified context.

## 3 · The interview shape

`AskUserQuestion`: 2-4 options (auto "Other" = free text), up to 4 questions per call, as many
rounds as needed. Options are self-contained, recommended first, each naming its consequence
and its strongest argument against. Ambiguous, compound or contradicting answers are restated
and confirmed next round; an override names the decision it replaced. Unanswered: work only on
what does not depend on it, and write an owner reminder at session end (silence is never
consent). The spec is a live Claude Doc (How to read / Decisions table / Research facts /
topic sections with `- [ ]` open items / Plan), copied to `project-history/<slug>/SPEC.md` at
close. Close = completeness check, Plan, owner "go". Each interview ends with a 3-line method
note via `noctus.dev.auto_improvement_log`.

**Council before a recommendation** (owner yes, 2026-11-09). The asking agent is a model that
leans toward agreeing with the owner and with its own first idea, so a bare `(Recommended)`
label hides the case against it. Before recommending, the agent runs five lenses on every
option — contrarian, first principles, expansionist, outsider, executor — and each option
then states its strongest argument against in one clause, the recommended one included.
Inside one session this is a single-chat council (one model, one context): it surfaces
counter-arguments but is not independent review, and the agent says so rather than hiding it.
The same council is step 4 of `noc-iterate` (before a refine), so owner decisions and loop
refinements are argued the same way.

For high-stakes questions the independent council runs first: skill `noc-council`
(`KB § PATTERNS/common/council.md`, stage `owner_question`).

## 4 · Channels and durability

Local session → `AskUserQuestion`; away → WhatsApp via `noctus.dev.notify` (owner's own
number only), reply read back via WAHA; unanswered at session end → owner reminder in
`MEMORY-reminders.md`. Durable answers land in memory (dated) or the accept-with-rationale
register — a decision that lives only in a chat transcript is a decision we will ask again.

## 5 · Superseded (v1, 2026-11-03)

v1 minimized questions: it dropped any question a default could answer ("decide and state the
assumption"), limited asks to money/prod/delete/wording/priority/taste, and carried a
"default-on-silence" rule. Replaced because acting on a default or on silence is assuming, and
the owner prefers a longer interview to a wrong build. Kept from v1: the council, the channels,
verify-before-asking, batching, durable recording.

## 6 · Shaping an idea and a technical decision (owner, 2026-12-07)

The owner brings an idea, not a specification. The interviewer helps draw the context, so that the
owner understands what is being chosen and can knowingly ask for something else. A proposal optimized
for data reliability is wrong if the owner needed performance and nobody asked.

### 6.1 Draw the context first

Before any technology question. Skip what research or an earlier answer already settles.

| Topic | Ask, in the owner's words |
|---|---|
| Problem | Who has it, and what do they do today? |
| One real case | Walk me through one person using it, from start to finish. What happens if it goes wrong there? |
| Outcome | What will be different when it works? How will we see it? |
| Size | How many people and how often, now and in a year? When is the busiest moment? |
| Data | What is recorded? Is any of it personal, money or a contract? |
| Limits | Date, monthly cost, who maintains it, what it must connect to |
| Out of scope | What should the first version not do? |

Restate the result in a few plain lines and have the owner correct it before going on. Offer a
concrete draft to react to when the owner has only a loose idea; label it as a draft.

### 6.2 Find the priority by consequence

"Is performance important?" always gets a yes. Describe a moment of the owner's own product in which
two good things cannot both be had, and ask which loss hurts less. Ask **per operation or kind of
data**: a payment and a view counter in the same product have different answers. Use only the rows that could change
this design.

| Tension | Question (adapt to the product) | What the answer decides |
|---|---|---|
| Reliability × performance | The server dies right after "saved". May the last moment's records vanish if saving gets faster? | Durable commit, or asynchronous commit for that write. Postgres: faster small transactions, risk of losing the most recent ones, no corruption [1] |
| Fresh × fast | May this screen show data a minute old? What decision is made from it? | Cache, replica or read from the source |
| Availability × correctness | If we cannot confirm the stock, do we refuse the sale or sell and fix it later? | Fail closed or open |
| Recovery × cost | How long can it be down? How much recent work may be lost? | The two answers are RTO and RPO; the business sets them [2], and protection beyond them is waste [3] |
| Speed of delivery × flexibility | If this works, what is the next thing you will want to change? | What is kept easy to change, what stays simple |
| Cost × performance | Is it acceptable to be slow at the peak and cheaper all month? | Capacity for the peak or for the normal day |
| Simplicity × autonomy | Will different teams need to release parts of this separately? | One modular application, or services |

More pairs, to check coverage: Azure Well-Architected trade-offs for reliability [4], performance [5],
cost [3] and security [6].

**Floors are stated, not traded.** Tenant isolation, access control, legal duties and house gates are
shown as fixed limits with their cost; they are never offered as a faster or cheaper option.

### 6.3 Present each option so it can be judged

In the doc, one card per real option; in `AskUserQuestion`, the short form.

- **What it is**, in one sentence without jargon, or with the term explained.
- **What you gain and what you give up**, in this product, with a number and its source or "not measured".
- **Why I recommend it**: the priority it serves. **What would change my mind**: the priority or number that flips it.
- **How hard it is to undo** (`KB § PATTERNS/architect/architecture-craft-canon.md` §2).

Include the option the owner already mentioned and a fair case for it. Language, database and server
choices always get this card, "keep what we use" included.

### 6.4 When the owner answers

- **"I don't know"** is a valid answer: give one concrete example of each side and ask again. Still
  unknown: park it, and say what stays blocked. Never turn it into a silent default.
- **The owner prefers a different option:** ask once what drives it (performance, team knowledge,
  learning, a client, taste; all are legitimate). New information may change the recommendation. Then say
  plainly what it costs and follow it. Do not argue the same point twice. Only a floor (6.2) stops it.
- **"Everything is a priority":** ask for the order by removing one thing at a time.

### 6.5 Hand over

The spec's Decisions table gains three columns: **priority served · given up · revisit when**. It
also carries the 6.1 context and the unanswered items. `architect` and the engineers design
from those priorities instead of guessing them; one that cannot be met comes back as a question.

### 6.6 Worked example

> Owner: "I want the agent to record every click of the visitor."
>
> Weak: "Do you prefer reliability or performance?"
>
> Good: "If the server crashes, losing the last second of clicks makes saving cheaper; losing none makes
> every click wait for the disk. These clicks feed a monthly report. Which fits?
> **(A) May lose the last moment (Recommended):** lighter; the report barely changes. Against: not valid if clicks are ever billed.
> **(B) Lose none:** every click is kept. Against: more work per click, for a difference this report will not show.
> **(C) I don't know, show me an example.**"
>
> If the owner answers "we will charge per click", the recommendation becomes B.

Sources, read 2026-12-07: [1] [PostgreSQL 16, Asynchronous Commit](https://www.postgresql.org/docs/16/wal-async-commit.html) ·
[2] [AWS, DR objectives](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/disaster-recovery-dr-objectives.html) (RTO/RPO definitions; AWS marks the page as historical) ·
Azure Well-Architected trade-offs: [3] [cost](https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/tradeoffs),
[4] [reliability](https://learn.microsoft.com/en-us/azure/well-architected/reliability/tradeoffs),
[5] [performance](https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/tradeoffs),
[6] [security](https://learn.microsoft.com/en-us/azure/well-architected/security/tradeoffs). The questions
are ours.
