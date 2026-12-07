# System design process — from a request to an architecture, and from an idea to a distributed system

> **Rule.** Design a system in the order of §1: requirements, numbers, entities, access patterns,
> store, API, smallest drawing, then **attack it and fix only what broke**, scale last, failure
> pass before sign-off. Evolve an application along §2, moving a stage only when its exit trigger
> is met. Owned by `architect`. Worked designs: `KB § PATTERNS/architect/system-design-casebook.md`.
>
> Written 2026-12-07 from the owner's system-design study, our synthesis. Steps marked **(house)**
> are ours. This is the entry procedure; the canons it points to hold the depth.

## 1. The design process (run in order)

| # | Step | Question | Output |
|---|---|---|---|
| 1 | **Requirements** | What must it do? How well, as a number? | Functional list; non-functional list where every adjective is a number ("fast" → p95 ≤ 300 ms). Missing number ⇒ ask the owner |
| 2 | **Find the difficulty** | Which 2–3 requirements would a plain CRUD app fail? | Those requirements, plus an explicit out-of-scope list. The rest is assumed CRUD |
| 3 | **Estimate** | How many per second, how many bytes, kept how long? | The sums of §1.1 |
| 4 | **Entities** | In each requirement, who does what to what? | Rough entity list, refined later. Split **metadata** (database) from **bytes** (object storage) |
| 5 | **Access patterns + consistency (house)** | How is each thing read and written? May it be stale? | One row per command and query (`KB § PATTERNS/architect/database-selection.md` §2) |
| 6 | **Store** | What do steps 3 and 5 require? | Postgres unless a measured trigger says otherwise |
| 7 | **API** | What is the smallest contract per requirement? | About one endpoint per requirement (skill `noc-contract-first`) |
| 8 | **Smallest drawing** | What is the most obvious design that serves ONE flow? | Client → service → store. No load balancer, queue or cache yet |
| 9 | **Attack it** | What happens at the extreme value (biggest file, hottest key, worst burst, slowest network)? | One named break. Choose the extreme on purpose: at the average value a bad design looks fine |
| 10 | **Fix only that** | What is the cheapest change that removes this break? What new problem does it create? | One new version. Repeat 8–10 until the flow holds, then take the next flow |
| 11 | **Scale pass, last** | For each box: does it scale, who runs it, what if it dies? | The scaling ladder (§3), only the rungs the numbers need |
| 12 | **Failure pass (house)** | See §1.2 | Every row answered |
| 13 | **Close** | What was parked? What is out of scope? What does it cost per month? | ADR block (`KB § PATTERNS/architect/architecture-craft-canon.md` §3) |

Steps 9–10 are the heart. Write them as a four-column log, so a reader sees why each box exists:

| We have | It breaks because | We add | New problem |
|---|---|---|---|
| file inside the POST body | a 256 GB file never fits in one request | parts sent straight to storage | an upload can stop half-way ⇒ explicit states |

**Component gate.** Every box added in 10 or 11 answers three questions, or it is removed: which
measured or computed number fails without it? what does it cost per month? what new way to fail
does it bring?

### 1.1 The sums (step 3)

- **Per second:** per day ÷ 86,400, × a peak factor (2–10), + background traffic (polling, cron,
  webhooks, refetch), × synchronous fan-out.
- **Concurrency:** requests/s × average seconds each (Little's law). For viewers or open
  connections this is the number that matters.
- **Storage:** items/day × **average** size × days kept × copies. Multiplying by the maximum size gives
  a ceiling, not an estimate.
- **Bandwidth:** bytes out per second. For media it dominates every other number.
- **"N users" is not a load.** One million registered, 10% active daily, 50 requests each is 58
  requests/s on average; one million simultaneous at one request per 10 s is 100,000/s. Always convert.

### 1.2 Failure pass (step 12, house)

| Ask | Where the answer lives |
|---|---|
| Two writes to two systems? ⇒ outbox | EOA §5b; backend canon §6.4 |
| Same message or request twice? ⇒ idempotency key | backend canon §4.5, §6.5 |
| Two actors at the same instant? ⇒ constraint or conditional write, never check-then-act | `KB § PATTERNS/backend/postgres-craft.md` |
| Async step: which states, what if it never finishes? | EOA E1 transition log |
| Reading a copy to make a decision? ⇒ read the source | EOA rule 9 |
| Who may call it, for whose rows? | `KB § PATTERNS/security/access-tiers.md` |
| Each dependency down: fail open or closed? | `KB § PATTERNS/devops/sre-craft-canon.md` |
| Abuse: can ids be guessed, can one caller exhaust it? | agent `security` |

## 2. How an application evolves

The stages of the **code and its boundaries**. A mess is never a planned stage: start at 0, aim for 3
directly. Stages 1 and 2 are the rescue path for code that already decayed. Most systems stop at 3.

| Stage | You are here when | Do | Leave when |
|---|---|---|---|
| **0 · Idea / MVP** | nobody knows yet if it is wanted; rules are still being discovered | simplest version that gets feedback; "needed now?" before each feature; no infrastructure before validation. Here: `scaffold_product`, seed organs | real users, and a second business area shows up in the code |
| **1 · Mess** (accident) | **rigidity** (small change spreads), **fragility** (unrelated things break), **immobility** (nothing can be reused), **viscosity** (the hack is easier) | stop the decay: tests on the most sensitive flows FIRST, then refactor in small steps. No full rewrite without a plan; no extra people; no microservices as a cure | critical flows have tests, a change can be made without fear |
| **2 · Organized code** | business rules tangled with vendors and IO | wrap each vendor in our own adapter behind a Protocol, Fake for tests; rules depend on the Protocol; delete duplication at N=3 | rules are testable without vendors; groups of code that change together are visible |
| **3 · Modular monolith** (target, usual end) | the domain is known well enough to name its areas | one module per bounded context; each owns its rules, tables and tests; others use only its public surface; an automatic gate on imports and table access. Scale by running more copies, or a copy group for one route or job type | BOTH: boundary already clean **and** a measured need (§2.2) |
| **4 · Services** | one module meets both keys | extract that ONE module (§2.3), with its own data, deploy and owner | a business flow crosses services |
| **5 · Events and sagas between services** | flows cross services | past-tense events via outbox, idempotent consumers; saga for multi-step flows (compensable → pivot → retryable) | — |

In-process events and the outbox do not wait for stage 5 here: EOA applies from stage 0. Stage 5 is
about a **broker and distributed flows**.

### 2.1 Finding the modules (EventStorming, from stage 2 to 3)

1. Write every business event in the past tense (`proposta_aceita`), in time order.
2. Walk the line asking "what happens next?" until no gap remains.
3. Add the **command** that causes each event.
4. Add who issues it: an **actor**, or a **policy** ("whenever X, do Y").
5. Add the **aggregate** that decides, the **read model** consulted, and any **external system** (with an
   anti-corruption layer).
6. Draw boundaries. The same word with two meanings marks two contexts. Classify each: core,
   supporting or generic; invest in the core, buy the generic.

Skip it for simple CRUD. Depth: `KB § PATTERNS/architect/architecture-craft-canon.md` §8.

### 2.2 Two keys to distribute

Both are required (`KB § PATTERNS/architect/architecture-craft-canon.md` §9): **(1)** the boundary is visible in
code and the module owns its tables; **(2)** a measured need: load, failure isolation, runtime or release
cadence. Minimum in place first: independent deploy, monitoring and tracing, one owner, no shared tables. A
shared database or a chain of synchronous calls makes a *distributed monolith*: all the cost, no
independence.

### 2.3 Extracting one module (strangler, house)

1. Write the measured reason. 2. Choose a module with few dependencies. 3. Force every caller through its
public interface. 4. Make it the only owner of its tables. 5. Test current behaviour at that interface.
6. Put a switch in front; build the service behind it. 7. Move data: copy, sync by outbox, compare.
8. Shift traffic gradually, with a way back. 9. Delete the old code and tables. 10. Measure against
step 1 before extracting a second. Steps 3–5 pay off even if 6–10 never happen.

## 3. How the infrastructure evolves

Separate axis from §2: a modular monolith can sit at any row. There is no user count per row; the
**bottleneck** moves you. Monitoring, backups and CI/CD belong at row 0.

| # | Bottleneck | Add | New problem to handle |
|---|---|---|---|
| 0 | none | one server: app + database, DNS, backups, monitoring, CI/CD | everything shares one machine |
| 1 | app and database compete | database on its own server (Supabase: already here) | network round trips expose N+1 queries |
| 2 | one machine is too small | a bigger machine: the right first step for most | a ceiling; still one machine |
| 3 | one app server, or its downtime | load balancer + stateless copies | sessions leave memory; health checks; the balancer itself |
| 4 | slow work blocks requests | job queue + workers | duplicates, dead letters, queue depth |
| 5 | repeated reads | cache with TTL and invalidation | staleness, stampede; must survive the cache being down |
| 6 | media and static traffic | CDN | immutable paths; private media at the edge |
| 7 | database reads | read replicas | stale reads; promotion on failure; writes do not scale |
| 8 | known bursts | autoscaling, or pre-scaling | start-up lag; database connections run out |
| 9 | database writes or size | partition, then shard | cross-shard queries and transactions |
| 10 | losing a whole site | second region | write conflicts; failover by DNS, not by a balancer in the dead site |

For the database, the order inside is the ladder of `KB § PATTERNS/architect/architecture-craft-canon.md` §11
(instance → indexes → cache → query tuning → replica → partition → shard): record the failed rung.
Vertical first for capacity; go horizontal when one machine's downtime is unacceptable.

## 4. Where NoctusAI stands (2026-12-07)

Code: stage 3 (shared packages, one container per product, a schema per product in one Postgres). The missing
piece is the internal import gate (canon §7, §9). Infrastructure: rows 0–2, plus the jobs organ (row 4). So for us
Kafka, Cassandra, Elasticsearch, a service per noun or a second region are over-engineering until a
number says otherwise.

## 5. Anti-patterns

Starting from the technology ("let's use Kafka"). · Drawing the final architecture first, with no break that
explains each box. · Estimating with the maximum, or only per day. · Microservices to fix messy code. · Copying a
big company's design without its load. · Scale before correctness. · Stopping at the happy path (skipping
step 12).

## 6. Sources

- Alex Xu, *System Design Interview*; Martin Kleppmann, *Designing Data-Intensive Applications*.
- Martin Fowler, *MonolithFirst*, *StranglerFigApplication*; Stefan Tilkov, *Don't start with a monolith* (the counter-argument).
- Sam Newman, *Monolith to Microservices*; Eric Evans, *Domain-Driven Design*; Alberto Brandolini, EventStorming.
- Robert C. Martin, *Design Principles and Design Patterns* (2000): the four rot symptoms.
