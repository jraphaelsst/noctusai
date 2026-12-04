# S1 · DDIA ch. 1 — Reliable, Scalable and Maintainable Applications: synthesis

Source: S1 (`../00-sources/SOURCES.md`), chapter 1, pp. 1–21 of our edition.
Our synthesis in our own words; page numbers point back to the book.

## The frame: you are a data-system designer

- Most applications are **data-intensive, not compute-intensive**: the hard part is the
  amount of data, its complexity and how fast it changes, not CPU (p. 1).
- They are assembled from standard building blocks: **database** (store, find again),
  **cache** (remember expensive results), **search index** (find by keyword or filter),
  **stream processing** (hand a message to another process, asynchronously),
  **batch processing** (crunch accumulated data periodically) (p. 1).
- The category lines are blurring (a store used as a queue, a queue with database-grade
  durability), and one tool rarely covers everything, so the work is split across tools
  and **glued together by application code** (p. 2).
- The moment you glue a cache, a search index and a queue around a primary database
  behind one API, you have built a **new, special-purpose data system**, and its
  guarantees (e.g. "the cache is invalidated on every write") are now **your**
  responsibility. You are a data-system designer, not only an app developer (pp. 2–3, fig. 1-1).
- Non-technical forces shape every design too: team skills, legacy dependencies,
  delivery timeline, risk tolerance, regulation (p. 3).

## The three concerns

| Concern | Working definition | The question it asks |
|---|---|---|
| **Reliability** | keeps working correctly (right function, required performance) even when things go wrong | what happens when it fails? |
| **Scalability** | there are reasonable ways to cope as data, traffic or complexity grow | what happens when it grows? |
| **Maintainability** | many people, over time, can work on it productively | what happens over the years? |

## Reliability

- **Fault ≠ failure.** A *fault* is one component deviating from its spec; a *failure* is
  the whole system stopping serving the user. Faults can't be driven to zero, so design
  **fault tolerance that stops faults from becoming failures**: reliable systems from
  unreliable parts (p. 5).
- Only *certain* fault types can be tolerated: name which ones you cover (p. 5).
- **Inject faults on purpose** (e.g. randomly killing processes, Netflix's Chaos Monkey)
  so the recovery path is always exercised; many critical bugs live in poor error handling (p. 5).
- **Prevention beats tolerance where no cure exists**, e.g. security: leaked data can't be un-leaked (p. 5).

| Fault class | Nature | Main defenses |
|---|---|---|
| Hardware (disk, RAM, power, cable) | random, mostly **uncorrelated**; at scale it's constant (10k disks ⇒ ~1 dies/day) | redundancy per component; increasingly **software** tolerance of losing whole machines, which also enables rolling patches with no downtime (pp. 5–6) |
| Software (systematic) | **correlated** across nodes ⇒ causes more outages: a bad input crashing every instance, a runaway process eating a shared resource, a slow or corrupt dependency, **cascading failures** | question your assumptions, test, isolate processes, let them crash and restart, measure and monitor in prod, **self-checks of the system's own guarantees** (pp. 6–7) |
| Human (operators, devs) | the **leading cause** of outages in one study of large services (config errors), with hardware at only 10–25% | APIs that make the right thing easy (but not so tight people bypass them); sandboxes with real-like data; tests at every level; **fast recovery** (rollback, gradual rollout, recompute data); telemetry; training (pp. 7–8) |

- Reliability matters outside "critical" software: lost productivity, legal risk,
  revenue, reputation, and duty to users' data. Cutting it (prototype, thin margins) is
  legitimate **only as a conscious decision** (p. 8).

## Scalability

- "X is scalable" is meaningless. Scalability is the question: **if the system grows in
  this particular way, what are our options?** (pp. 8–9)

### Describing load: load parameters

- First describe today's load with a few numbers, the **load parameters**: requests/sec,
  read/write ratio, simultaneously active users, cache hit rate… The right ones depend
  on the architecture; sometimes the average matters, sometimes a few extreme cases (p. 9).
- **The Twitter case (Nov 2012 published data)**, the canonical worked example (pp. 9–11):
  - Post tweet ≈ 4.6k req/s average, >12k peak. Read home timeline ≈ 300k req/s.
  - The challenge isn't write volume, it's **fan-out**: each user follows many and is followed by many.
  - **Approach 1, work at read time:** store tweets globally; on read, join follows → tweets and merge. Reads got too expensive.
  - **Approach 2, work at write time:** keep a per-user timeline cache ("mailbox"); on post, push the tweet into every follower's cache. Reads become cheap. It works because reads outnumber posts by ~2 orders of magnitude.
  - Cost of approach 2: ~75 followers on average turns 4.6k tweets/s into ~345k cache writes/s, and accounts with >30M followers turn one tweet into >30M writes, against a 5 s delivery goal.
  - **Final answer: hybrid.** Fan-out on write for most users; celebrity tweets are fetched at read time and merged.
  - Lesson: the **distribution of followers per user** is the key load parameter. **Averages hide the tail.**

### Describing performance

- Two ways to ask: (a) raise load, keep resources: how does performance change? (b) raise load: how many more resources keep performance flat? (p. 11)
- **Throughput** (records/s, job duration) matters for batch; **response time** matters for online systems (p. 11).
- **Response time ≠ latency.** Response time is what the client sees (service time + network + queueing). Latency is the time a request waits to be handled (p. 12).
- Response time is a **distribution**, not a number. Variation comes from context switches, lost packets and retransmits, GC pauses, page faults, even rack vibration (p. 12).
- **The mean is a poor "typical"**: it doesn't say how many users felt it. Use **percentiles** (pp. 12–13):
  - **p50 (median):** half the requests are faster than this.
  - **p95 / p99 / p999:** the tail. "p95 = 1.5 s" means 5 in 100 requests take ≥1.5 s.
- **The tail is often your best customers.** Amazon sets internal targets at p999 because the slowest requests often belong to customers with the most data (most purchases). It reports +100 ms ⇒ −1% sales, and stops at p999 because p9999 cost more than it returned (p. 13).
- Percentiles define **SLOs/SLAs** (e.g. "up" means p50 < 200 ms and p99 < 1 s, 99.9% of the time) (p. 13).
- **Queueing drives the tail.** A few slow requests block the ones behind them (**head-of-line blocking**), so **measure on the client side**. A load generator must not wait for responses before sending more, or it understates queues (pp. 13–14).
- **Tail amplification:** when one user request fans out to N backend calls, one slow call makes the whole request slow, so the more calls, the more users hit the tail (p. 14, fig. 1-5).
- Computing percentiles in monitoring: rolling windows; approximations (forward decay, t-digest, HdrHistogram). **Never average percentiles** across machines or time; merge histograms (p. 14).

### Coping with load

- **An architecture built for one load level rarely survives 10×.** Expect to rethink at each order of magnitude (p. 15).
- **Scale up** (vertical, bigger machine) vs **scale out** (horizontal, many machines, "shared-nothing"). Real systems mix them pragmatically: a few strong machines can beat many tiny VMs on cost and simplicity (p. 15).
- **Elastic** (auto-adds resources) vs **manual** scaling. Elastic helps with unpredictable load; manual is simpler with fewer surprises (p. 15).
- **Stateless** services are easy to spread; **stateful** data systems become much more complex when distributed. Classic default: keep the database on one node (scale up) until cost or availability forces distribution (p. 16).
- **There is no generic scalable architecture** ("magic scaling sauce"). 100k req/s of 1 kB and 3 req/min of 2 GB have the same throughput and need completely different designs (p. 16).
- A scalable architecture is a **bet on which operations are common and which are rare**. Wrong bet ⇒ wasted or harmful effort. **For an early-stage or unproven product, iterating fast on features usually beats scaling for a hypothetical load** (p. 16).

## Maintainability

- Most of software's cost is **after** launch: fixing, operating, investigating, migrating, adapting, paying debt, adding features. Design so we don't create legacy ourselves (p. 16).

| Principle | Means | Concretely |
|---|---|---|
| **Operability** | make it easy for operations to keep it running | visibility (monitoring); automation and standard-tool integration; no dependence on a single machine; documentation and a predictable "if I do X, Y happens" model; good defaults that can be overridden; self-healing with manual control available; **no surprises** (pp. 17–18) |
| **Simplicity** | make it easy for new engineers to understand | remove **accidental complexity** (from the implementation, not the problem); symptoms: state explosion, tight coupling, tangled deps, inconsistent naming, perf hacks, special cases; the main tool is **good abstraction** (like SQL hiding storage, concurrency and crash recovery) (pp. 18–19) |
| **Evolvability** | make change easy | requirements always move; agility applied at the level of the **whole data system**, not just a file; tightly linked to simplicity and abstractions (pp. 19–20) |

## Requirements vocabulary (from the summary)

- **Functional requirements:** what it does (store, retrieve, search, process…).
- **Non-functional requirements:** general properties: security, reliability, compliance, scalability, compatibility, maintainability (p. 20).

## Methodology seeds (→ `../02-methodologies/`)

1. **Load-profile template.** Name the load parameters, give today's numbers, the shape of the distribution (where the tail is), and the expected growth per order of magnitude. Answers "scale what?"
2. **Performance target spec.** Targets expressed as percentiles (p50/p95/p99) measured client-side, never means. Fan-out calls listed, because they amplify the tail.
3. **Fault inventory.** For each component: which hardware, software and human faults we tolerate, how (redundancy, isolation, restart, rollback), and which we deliberately don't.
4. **Read-time vs write-time work.** Decide where to pay for a computation using the read/write ratio and the distribution (the Twitter decision), with a hybrid for outliers.
5. **Conscious corner-cutting.** Any reliability or scalability shortcut is written down as a decision with a trigger to revisit, never left implicit.

## Links to NoctusAI

- Methodology seed 2 ≈ `noc-fast-responses` p95 budgets + `latency_report`. Check that they measure client-side and never average percentiles.
- Human-error defenses ≈ noc's gates, keepers, merge queue, `deploy_image` auto-rollback, and the dormant dev fleet with prod-first plus rollback. The "don't restrict so much that people bypass" warning is the same idea as the bypass-rationalization rule.
- "Self-checks of the system's own guarantees" ≈ keepers and watchdogs.
