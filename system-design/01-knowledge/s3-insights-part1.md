# S3 — S3 (curso pago do especialista), lessons 01–04: insights bank

Source: S3 in `../00-sources/SOURCES.md`, lessons 01–04. Companion to
`s3-expert-course-part1.md` (which holds the topic list and resources).
**Our synthesis, not a transcript.** Written 2026-12-04.

This bank keeps the advice, opinions, judgment and real-experience stories. Sales talk
and filler are left out. One row per insight, in our own words.

- **Source** `L03 47:00` means lesson 03 at 47:00 in the private notebook.
- **Type** is one of: technical judgment · trade-off · anti-pattern · career · learning method · real-world story.
- **Where it goes:** M0–M10 = our modules; "Course meta" = our how-to-study guide;
  "New lesson needed: …" = no module covers it yet; "Appendix" = outside system-design
  scope, but worth a pointer.
- Lines marked *(his claim)* are opinions or factual claims we have not verified.

---

## A. How to learn (method)

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-01 | Pace yourself. A dense curated roadmap can't be absorbed in one sitting. Block out study time and go topic by topic. | Compressed material overloads you if you binge it. Steady blocks beat bursts. | learning method | L02 16:00; L01 02:30 | Course meta |
| I1-02 | Use two modes: **spot study** (one subtopic to patch a gap) and **full-column study** (one complete resource for the whole topic). | Experienced people want gaps closed; beginners need continuity. One map serves both. | learning method | L02 05:00–07:30 | Course meta (how to use our module map) |
| I1-03 | Match the material to the learner's maturity. Beginners get complete guided courses. Later levels get books, official docs, long articles and diagram-driven "architecture evolution" pieces. | A dense standalone article on an abstract topic confuses a beginner. Guided courses limit people once they're advanced. | learning method | L02 08:30–12:00 | Course meta; M0 (choosing sources per module) |
| I1-04 | **Don't study linearly to mastery.** When you're stuck, move to the next topic and come back. The next topic often explains the one before. | Getting stuck on one topic stalls all progress. Understanding often arrives later, from a neighbouring topic. | learning method | L03 1:15:30–1:16:00; L04 08:00–08:30; L04 1:04:00 | Course meta |
| I1-05 | Start long books and keep moving through topics while you read them. Don't hold the roadmap until the book is done. | Books take weeks. Making them a blocking step kills momentum. | learning method | L02 10:30–11:00; L04 08:00–09:00 | Course meta (reading list as background track) |
| I1-06 | Learn tools **on demand and by doing**. You never took a course on Windows or Android, and you learned to drive by driving. Install Linux and use it for real. | Practical fluency comes from solving real small needs, not from memorizing lists. | learning method | L03 18:30–21:00 | Course meta; M10 (capstone as learning-by-doing) |
| I1-07 | Expect to break things (he says a couple of hundred times for Linux), and expect frustration and giving up for a while. That *is* the learning process. | Normalizing failure keeps learners going through the frustrating phase. | learning method | L03 18:30; L03 20:00 | Course meta |
| I1-08 | For tools and frameworks, **the official docs are the best teacher**. The maintainers have the most interest in you learning their tool. | Docs are current and complete, and looking for a course for every trivial tool wastes time. | learning method | L03 39:30–41:00; L03 1:09:30–1:10:00 | Course meta; M0 (primary sources habit) |
| I1-09 | Use an LLM as a personal tutor next to the docs. Ask it to act as a teacher and to set exercises. | Docs give the truth; the tutor gives practice and explanations. | learning method | L03 41:00 | Course meta |
| I1-10 | Language is not a blocker. Most good material is in English, and subtitles or page translation are enough. | Waiting for content in your own language cuts you off from most of the best material. | learning method | L03 11:00–12:00; L03 29:30–30:00 | Course meta |
| I1-11 | For a junior, a broad overview of a topic is enough; don't go to the bottom of everything. Deeper security or HTTP knowledge comes at the architect stage, if it's needed at all. | Trying to master everything early stalls the whole path. Depth comes when there's a reason for it. | learning method | L03 52:30; L03 1:15:00–1:16:30 | Course meta; M1 (state the depth expected) |
| I1-12 | Quality is a maturing process. Learn the principles now; they become habits over time. Don't try to apply all of them at once. | People who learn principles all at once freeze. Habits form through repeated small use. | learning method | L04 09:00–09:30 | Appendix (code-level design) |
| I1-13 | Keep the roadmap as a **long-lived reference**: cheat sheets, command lists, diagrams you come back to. Not a course you finish once. | A reference you return to keeps paying off long after the study is done. | learning method | L03 42:30–43:00; L04 37:00 | Course meta (our KB doubles as reference) |
| I1-14 | Keep diagrams for quick recall of how a pattern works (e.g. no cache vs cache-aside, sync vs async). | One diagram restores a mental model faster than re-reading text. | learning method | L02 02:30; L04 37:00; L04 43:00 | Course meta; every module ships a diagram |
| I1-15 | Career building is a marathon. Save energy and look after your mental health. | Burnout ends careers faster than gaps in knowledge do. | career | L04 56:00 | Course meta |
| I1-16 | Experienced people gain from re-reading the basics. You confirm what you know and find the piece you skipped. | Gaps in the basics surface later as failures in architecture work. | learning method | L03 01:30–02:00; L03 33:30–34:00 | Course meta; M1 (diagnostic self-check) |

## B. Fundamentals first, and how they come back

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-17 | Don't start with a programming language. Start with how a computer works. Otherwise you become a code writer with no idea where the code runs or how parts talk to each other. | System thinking needs a model of the machine below the code. | technical judgment | L03 02:30–03:30 | M0; M1 |
| I1-18 | The **OS is the bridge between hardware and software**. Understanding it (not "learning Windows") sets you apart, because many working programmers don't. | It explains processes, memory and scheduling, which sit under every performance question. | technical judgment | L03 05:30–06:30 | New lesson needed: M1 "machine & OS primer" |
| I1-19 | The fundamentals return all through the roadmap. He keeps pointing back to say "this is why we learned that". The order is chosen so later topics stand on earlier ones. | It motivates learning foundations, and it is a teaching technique worth copying: explicit back-references. | learning method | L03 04:00–04:30; L03 1:16:00 | M0; Course meta (add "builds on" links per lesson) |
| I1-20 | **Memory → cache:** knowing RAM is far faster than persistent storage makes cache-aside obvious rather than magic. | It turns a pattern into a consequence of physics, which is the kind of reasoning system design needs. | technical judgment | L04 36:00–36:30 | M1 (latency numbers) → M3 (caching) |
| I1-21 | **Processes/OS → containers:** to really understand Docker you need to know how it makes a process believe it runs alone on the machine. | Container behaviour (isolation, limits) only makes sense on top of OS concepts. | technical judgment | L03 1:11:00–1:11:30; L03 1:16:00 | New lesson needed: deployment & delivery |
| I1-22 | **Threads and clock → concurrency/parallelism:** with CPU basics in place, concurrency is easy to pick up. | Concurrency bugs and throughput limits come from the execution model. | technical judgment | L04 45:00–46:00 | M1 → M7 |
| I1-23 | **ACID now → ACID vs BASE later.** Skip ACID as a junior and you'll have to come back for it when you reach distributed consistency. | Distributed consistency trade-offs are defined against ACID guarantees. | technical judgment | L02 09:30–10:00; L03 33:00–33:30 | M1 (ACID) → M7 (consistency) |
| I1-24 | **Table relationships → the N+1 fix.** The cure for N+1 is the JOIN and foreign-key basics from the start. | A performance problem solved by a beginner's tool shows that basics matter at scale. | technical judgment | L04 48:30–49:00 | M4 |
| I1-25 | Languages sit on a speed spectrum. Interpreted languages add a layer (slower). Bytecode plus a VM with JIT sits in the middle. Native compilation (Go, C, C++) is fastest. | Runtime choice affects latency and CPU cost per request. It's a real input to capacity estimates. | trade-off | L03 12:30–14:30 | M1; M2 (capacity: CPU cost per request) |
| I1-26 | **Frameworks hide the fundamentals.** Starting with a framework (and its ORM) means you never learn SQL, transactions or HTTP. It makes you lazy and it shows in interviews. | Abstractions hide exactly what production failures and interviews test. | anti-pattern | L03 1:04:00–1:06:30 | M0; M1 |
| I1-27 | With the fundamentals in place, frameworks are quick to master and they make you fast. The framework isn't the problem; skipping the base is. | It's a nuanced position: use abstractions, but not as a substitute for understanding. | trade-off | L03 1:06:00; L03 1:07:30–1:08:00 | M0 |
| I1-28 | The ORM wears down your SQL skill. Keep writing and optimizing SQL by hand from time to time. | Slow queries are diagnosed in SQL, not in ORM calls. | anti-pattern | L03 1:07:30; L03 1:06:30 | M4 |
| I1-29 | OO basics (the four pillars) must come before frameworks, because almost every mainstream framework is object-oriented. | Without them, framework code reads as magic. | learning method | L03 1:07:00–1:07:30 | Appendix |
| I1-30 | Concepts first, mechanics second. Learn *how HTTP works* (over TCP, IP) before *how to use HTTP methods to build APIs*. | Mechanics without a model lead to cargo-cult API design. | learning method | L03 54:30–55:00 | M1 |

## C. Web, HTTP and API judgment

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-31 | Networks and the web may be the most important fundamentals of all. Nearly every system communicates over the web, and learning it well is what makes you stand out. | System design is mostly about components talking over a network. | technical judgment | L03 43:00–45:00 | M1 |
| I1-32 | **HTTP is the single protocol to know well.** It is how APIs and services talk to each other. | Every request path in a design is an HTTP (or HTTP-like) exchange. | technical judgment | L03 47:00–47:30 | M1 |
| I1-33 | Be able to explain what happens, step by step, when you type a domain and press Enter: DNS, URL parts, port, server. | It's the canonical end-to-end walkthrough that tests whether the base fits together. | technical judgment | L03 45:00–46:30; L03 48:00 | M1 (opening exercise); M9 warm-up |
| I1-34 | HTTPS exists so data in transit isn't exposed. It's the basic layer of security on the web. | Without it everything is readable on the wire. | technical judgment | L03 48:30; L03 50:30–51:00 | New lesson needed: security basics |
| I1-35 | Login isn't "store the email and password and compare". Passwords must be hashed with a modern algorithm (**Argon2/Argon2id**, never **MD5**). | Leaked databases with weak hashes expose every user. | technical judgment | L03 51:00–51:30 | New lesson needed: security basics |
| I1-36 | **Authentication ≠ authorization.** Being logged in doesn't mean you may reach the admin area; roles decide access. | Mixing the two up is one of the most common access-control bugs. | technical judgment | L03 51:30–52:00 | New lesson needed: security basics; M9 (each design states its authz) |
| I1-37 | **CORS** is basic, and a frequent interview question about calling one origin's API from another. | Browser-side cross-origin rules shape how front ends and APIs are deployed. | technical judgment | L03 52:00 | New lesson needed: security basics |
| I1-38 | JSON is the default language between APIs (about 90%+ of cases, he says), but other formats exist. | Format choice affects payload size, speed and schema evolution. | trade-off | L03 54:00–54:30 | M5 |
| I1-39 | Know the meaning of each status-code family: 2xx success, 3xx redirect, 4xx client fault, 5xx server fault (e.g. database down). | Correct codes let clients and monitors tell "retry" from "fix your request". | technical judgment | L03 56:00–57:00 | M1; M3 (errors and retries) |
| I1-40 | **HATEOAS:** return links to related resources instead of nesting every child (e.g. a course with all its lessons). Responses stay small, and clients fetch only what they need. | It trades fewer bytes per response for extra round trips; that balance is a design decision *(trade-off framing is ours)*. | trade-off | L03 57:00–59:30 | New lesson needed: API design |
| I1-41 | **Never return a full collection.** A marketplace with millions of products can't send them in one response. Paginate for performance and UX. | Unbounded responses choke the server, the network and the client. | technical judgment | L03 1:00:00–1:00:30 | New lesson needed: API design; M3 |
| I1-42 | Do filtering and sorting in the API, not on the client after fetching everything. | It keeps payloads small and puts the work where the index is. | technical judgment | L03 1:00:30–1:01:00 | New lesson needed: API design |
| I1-43 | **Version your API.** Once clients depend on an endpoint, changing it breaks all of them. Ship v2 next to v1 and update the docs. | Backward compatibility is a contract with consumers you don't control. | technical judgment | L03 1:01:00–1:01:30 | M5 |
| I1-44 | gRPC, GraphQL and HTTP/3 aren't for juniors, but experienced devs should know them: some senior interviews ask about them. | Know the alternatives to REST and when they fit. | career | L03 1:01:30–1:02:00 | New lesson needed: API design (alternatives) |
| I1-45 | HTTP/3 runs on QUIC over UDP. Classic HTTP uses TCP because TCP is reliable and UDP can lose packets. *(His claim: HTTP/3 is used a lot in IoT and VR.)* | Transport choice is a reliability/latency trade-off; QUIC moves reliability into user space. | trade-off | L03 1:02:00–1:03:00 | M1 |

## D. Data and SQL

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-46 | Start with **SQLite**: there's nothing to install, so a beginner can focus on SQL itself. | Remove setup friction from the first contact with a database. | learning method | L03 31:00–31:30 | M4 (lab setup) |
| I1-47 | Don't skip CRUD, relationships and cardinality (e.g. one customer → many purchases). Many people jump ahead and pay for it later. | Data modeling starts with entities and cardinalities. | technical judgment | L03 31:30–33:00 | M4 |
| I1-48 | ACID is one of the most asked interview topics, and many programmers can't explain it. Know what each letter guarantees and how commit/rollback work. | Transactional guarantees are the base for every consistency discussion. | technical judgment | L03 33:00–35:30 | M1; M7 |
| I1-49 | Early exposure to schema design, views, optimization and scaling (beyond the junior requirement) pays off hugely later. | Depth seeded early shortens the senior learning curve. | learning method | L03 37:00–37:30 | M4 |
| I1-50 | NoSQL is more than document stores. Know the types (key-value, graph, search engine…). At first, the overview is enough; no implementation needed. | Store choice starts from the access pattern, which needs the taxonomy. | technical judgment | L04 02:30–03:00 | M4 |
| I1-51 | By the mid level you have "learned to learn": a new database like MongoDB takes about two days of hands-on work with the docs. | Learning speed is itself a seniority signal. | career | L04 05:00 | Course meta |
| I1-52 | SQL is a sensitive spot for performance; query tuning is its own skill. | The database is the usual bottleneck in a typical web app. | technical judgment | L04 46:00–46:30 | M4; M3 |
| I1-53 | **N+1:** fetch a list, then run one query per row in a loop. It wrecks performance and knocks candidates out of interviews. Fix it with a JOIN. | One page can trigger hundreds of round trips; latency multiplies with data size. | anti-pattern | L04 46:30–49:00 | M4; M3 |

## E. Code quality and avoiding over-engineering

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-54 | A junior's job is to deliver simple things (CRUD, small features) quickly. Don't judge yourself on code quality yet; Clean Code and SOLID come later. | Overloading beginners with quality rules slows the core learning. | career | L03 1:17:00–1:17:30; L04 06:00–06:30 | Course meta |
| I1-55 | **Boy-scout rule:** every time you touch code, leave it a little cleaner than you found it. | Small continuous improvements stop decay without big rewrites. | technical judgment | L04 06:30–07:00 | M10 (evolution habits) |
| I1-56 | Right after learning principles, there's a trap: inventing abstractions everywhere. Keep code as simple as possible and avoid premature abstraction. | Unneeded abstraction is complexity you pay for on every read. | anti-pattern | L04 07:30–08:00 | M0 |
| I1-57 | You write code for other humans to read, not for the machine. | Maintainability is a team property. | technical judgment | L04 35:00 | Appendix; M0 (operability/maintainability) |
| I1-58 | **SRP:** one class or module, one responsibility (a report generator shouldn't also send the email). This avoids huge files that are hard to maintain. | The same cohesion logic later shapes service boundaries. | technical judgment | L04 11:00–11:30 | Appendix; M9 (boundaries) |
| I1-59 | SOLID is about object orientation, not only readability. OCP and DIP are the bridge into Clean Architecture. | It links code-level design to architecture-level layering. | technical judgment | L04 11:30–12:30 | Appendix |
| I1-60 | *(His opinion)* Object Calisthenics rules are controversial, but worth it. He hasn't written an `else` in years, and he says avoiding it improves readability and control flow. | Strong opinions are useful as constraints to train with, less so as laws. | technical judgment | L04 12:30–13:30 | Appendix |
| I1-61 | **DRY story:** a validator for CNPJ (Brazil's company ID) gets duplicated across the codebase. When the format changes, every copy must be found and fixed, and the one you miss becomes a hidden bug. | Duplicated rules turn one change into many, and partial fixes cause bugs. | real-world story | L04 14:30–16:00 | M0; M5 (one source of truth for rules) |
| I1-62 | **KISS is a regulating valve.** Right after learning SOLID and Object Calisthenics, people get paranoid and apply them everywhere. KISS holds that back. | It names the predictable over-engineering phase and gives an antidote. | anti-pattern | L04 16:30–17:30 | M0 |
| I1-63 | **YAGNI:** don't install the gate before you've built the wall. Premature optimization is the root of much software trouble. | Building for imagined needs costs now and often guesses wrong. | anti-pattern | L04 17:30–18:30 | M0; M2 (design for stated load, not imagined load) |
| I1-64 | He deliberately teaches DRY/KISS/YAGNI *before* design patterns, so the mindset of "only when needed" is in place before the tools arrive. | Teach restraint before power. We should copy this ordering. | learning method | L04 24:30 | Course meta (put YAGNI before scaling patterns) |
| I1-65 | For design patterns, know **which problem each solves**. Look up the implementation when you need it. Memorizing them all stalls your career and makes you feel useless. | Recognizing a problem is the scarce skill; implementations can be looked up. | learning method | L04 25:00–27:30 | M0 (patterns = problem → solution); M9 |
| I1-66 | **Story:** he knows Builder fixes bloated constructors, but couldn't write one from memory. He re-checks the reference each time, and that's fine. | Even experts look things up; what matters is knowing when to reach for it. | real-world story | L04 27:00–27:30 | Course meta |
| I1-67 | Strategy = polymorphism replacing a chain of `if`s that breaks the open/closed principle. Patterns, principles and OO pillars are one connected web. | Knowing the connections lets you derive patterns rather than memorize them. | technical judgment | L04 25:30–26:30 | Appendix |
| I1-68 | **Singleton is an anti-pattern** (trouble with multithreading and unit tests), but you'll meet it in legacy code, so know it. | Global shared state couples everything and blocks testing. | anti-pattern | L04 32:30–33:00 | Appendix; M7 (shared mutable state) |
| I1-69 | Keep the quality bar high, but perfect code doesn't exist. Don't chase the most elaborate solution. | Perfectionism costs delivery and adds complexity. | trade-off | L04 31:30–32:00 | M0 |
| I1-70 | Design-pattern knowledge is a differentiator now, when vibe coding means many people don't understand the basics. | When generated code is everywhere, judgment and fundamentals are the scarce skill. | career | L04 22:30 | M0 |
| I1-71 | **About 90% of a career is spent in legacy code**, not greenfield. Refactoring skill is what puts you above average. | Most design work is evolving an existing system, not drawing a new one. | real-world story | L04 28:00–28:30 | M5; M10 |
| I1-72 | **Tech debt:** you trade quality for speed now, intending to come back. In practice almost nobody does, so it compounds and gets paid in production bugs. | Debt is a legitimate trade-off only if repayment is planned. | trade-off | L04 28:30–29:00 | M10 (record debt in ADRs) |
| I1-73 | Common causes of tech debt: business pressure, not understanding the consequences, tight coupling, missing tests, missing docs, poor team communication. | Naming the causes helps prevent them at the process level. | technical judgment | L04 30:30–31:00 | M10 |
| I1-74 | Learn **code smells** so you can spot a problem at a glance and already know its usual fix (e.g. stacked `if`s on one parameter → polymorphism). | Fast diagnosis is pattern recognition; a catalog speeds it up. | technical judgment | L04 29:30–30:00 | Appendix |
| I1-75 | Testing: on a first pass, spend about **80% on unit tests, 15% on integration, 5% on functional**, using your language's xUnit tool. | It follows the pyramid: many cheap fast tests, few expensive slow ones. | technical judgment | L04 19:30–21:30 | New lesson needed: testing strategy (or Appendix) |
| I1-76 | He credits Kent Beck with the idea that code without tests can't be called clean, however good it looks. Missing tests also cause tech debt. | Tests make change safe, and safe change is what keeps code clean over time. | technical judgment | L04 20:00–20:30; L04 30:30 | M10 |

## F. Performance and asynchronous work

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-77 | Clean code isn't enough. A beautiful app that collapses in production has failed. Performance is part of the job. | Shifts the focus from code aesthetics to runtime behaviour, which is the system-design lens. | technical judgment | L04 34:30–35:30 | M3 |
| I1-78 | **Cache-aside is the first performance technique to learn.** Put a RAM cache in front of the persistent, ACID-bound database. | Memory reads are far faster than disk-backed transactional reads. Without a cache, every request hits the DB. | technical judgment | L04 35:30–37:30 | M3 |
| I1-79 | Be careful **what** you put in a cache; not every piece of data belongs there. | Caching the wrong data gives stale reads or wasted memory. Choosing what to cache is the real design decision. | trade-off | L04 36:30–37:00 | M3 |
| I1-80 | **Async jobs:** accept the request, put a message on a queue, answer at once ("received, we'll confirm"). A background worker does the slow part (payment, heavy report) and notifies the user by email or in the app. | Holding a connection during slow work doesn't scale with millions of concurrent users. Decoupling frees the request path. | technical judgment | L04 37:30–45:00 | M3 (request path); M8 |
| I1-81 | **E-commerce checkout story:** processing card payments inside the request, with millions of shoppers at once, would leave everyone on an endless spinner. That's why big marketplaces confirm payment asynchronously. | It's a concrete scale argument for async design that learners have seen as users. | real-world story | L04 38:00–40:00 | M9 (design: checkout/payments) |
| I1-82 | The background worker can live on a different server. It listens to the queue and takes as long as it needs, because no client is waiting on it. | Separating the request tier from the worker tier lets each scale on its own. | technical judgment | L04 44:30–45:00 | M3; M9 |
| I1-83 | In the async-job case the queue is used only for **load relief**. The same tool later serves event-driven architecture, which is a different purpose. | Same infrastructure, different design intent. Mixing them up muddles the design. | technical judgment | L04 43:00 | M8 (distinguish task queue vs event log) |
| I1-84 | Start messaging with RabbitMQ. Kafka is more advanced; SQS is the managed cloud option. Async jobs come up in most mid/senior interviews. | A sensible learning order among brokers; the choice depends on the use case. | trade-off | L04 37:30–38:00; L04 42:00–42:30 | M8 |
| I1-85 | Static files belong on a CDN, close to users. | Serving static assets from the edge takes load off origin servers and cuts latency. | technical judgment | L04 49:30–50:00 | M3 |
| I1-86 | **Advice to mid-level devs:** push hardest on optimization and performance; it gives your career an outsized boost. | Performance work is visible, valued and rare. | career | L04 1:02:00 | Course meta; M3 |

## G. Cloud, environments and delivery

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-87 | Most servers run Linux, so developing on Linux keeps your environment close to production. He dismisses WSL as a substitute for beginners. | Dev/prod parity cuts "works here, fails there" problems. | technical judgment | L03 16:00–17:00 | New lesson needed: deployment & delivery |
| I1-88 | Docker ends "works on my machine": versions match production, and you no longer install everything locally. | Reproducible environments are a precondition for reliable deploys. | technical judgment | L03 1:10:00–1:11:00 | New lesson needed: deployment & delivery |
| I1-89 | Docker is learned over time. Get the basics (image, volume, network, Dockerfile, Compose) and grow from there. | Trying to master a large tool before using it stalls you. | learning method | L03 1:12:00–1:12:30 | Course meta |
| I1-90 | **Cloud vs on-prem cost:** on-prem means buying racks and paying for power and maintenance. Cloud is pay-per-use and usually cheaper, but some scenarios get more expensive or complex. | Cost is a design input, and "cloud is always cheaper" is false. | trade-off | L04 50:30–51:00; L04 54:30–55:00 | New lesson needed: cloud & cost (or M2 estimates) |
| I1-91 | Learn the service equivalents across AWS, Azure and GCP (VM, managed SQL, object storage, queues). Cloud exists to make things simpler, not harder. | Turning boxes into concrete managed services is part of a real design. | technical judgment | L04 51:00–53:00 | New lesson needed: cloud & cost; M9 |
| I1-92 | **Certification story:** he passed AWS Cloud Practitioner after about 14 days, against the common "you need 6 months" advice. The entry exam is mostly memorization, it costs little (free vouchers are around), and it helps a CV. | Entry certifications are cheap signal; don't over-invest in them. | real-world story | L04 53:30–56:00 | Course meta |
| I1-93 | CI/CD turns a push into an automated test → build → image → registry → deploy pipeline. It's simpler than it looks: start with GitHub Actions. | Automated delivery is how a design actually reaches production safely and repeatably. | technical judgment | L04 56:30–1:00:00 | New lesson needed: deployment & delivery |
| I1-94 | Git and remote repositories replace emailing files or USB sticks, and they manage simultaneous edits and conflicts. | Shared, versioned source is the base of team work. | technical judgment | L03 39:00; L03 41:30–42:00 | Appendix |

## H. Language choice and the job market

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-95 | Beginners shouldn't start with Go, Rust or C++: there's no junior market for them, whatever people promise. | Pick the first language for employability, not hype. | career | L03 21:30–22:00 | Course meta |
| I1-96 | His pick for a first language is **Python**: an easy, readable syntax, lots of junior openings, and AI/automation demand. Java, C# and PHP are the stable, less volatile alternatives. | It weighs speed of learning against market size. | career | L03 22:00–24:00; L03 25:30–26:00 | Course meta |
| I1-97 | **Supply and demand:** he avoids recommending JavaScript to beginners. The pandemic-era course boom produced a flood of JS juniors competing for the same jobs. | Job markets are crowds; a popular entry path means more competition. | career | L03 24:00–26:30 | Course meta |
| I1-98 | **Technology is a tool, not a love.** He earned well with PHP on object-oriented, DDD and Clean Architecture systems. Disdain for a language usually comes from outdated internet talk. | Architecture quality comes from design, not the language. | real-world story | L03 22:30–23:30 | M0 |
| I1-99 | **Consulting observation:** in companies he advises, some openings stay unfilled for lack of qualified people in mainstream languages. | Shortage at the qualified end coexists with a glut at the entry end. | real-world story | L03 26:00–26:30; L03 23:30–24:00 | Course meta |

## I. Seniority, responsibility and growth

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-100 | Junior = **breadth** (generalist); mid/senior = **depth** (specialist). The way you study changes with it, from guided courses to books and docs. | Each level needs a different learning diet. | career | L04 00:00–00:30; L02 10:30–12:00 | Course meta |
| I1-101 | Mid and senior share the same topic list. **Only autonomy, depth and exposure time** separate them, so he draws one combined band. | Seniority isn't a checklist; it's accumulated practice. | career | L04 1:00:00–1:01:30 | Course meta |
| I1-102 | **Advice to mids:** it's time to make lots of mistakes. You learn more from errors than from getting it right. Drop the need to do everything "properly" first. | Fear of error is the main thing that keeps a mid from becoming a senior. | career | L04 1:01:30–1:02:00; L04 1:03:30 | Course meta; M10 (capstone tolerates iteration) |
| I1-103 | **Senior story:** told to build a performance-critical module of an in-house payment gateway in Go, a real senior opens the Go docs, codes, tests and struggles until it clicks. No course-hunting. | It defines seniority as the ability to learn on your own under real demand. | real-world story | L04 1:02:30–1:03:30 | Course meta |
| I1-104 | **Flight hours:** a new pilot starts as co-pilot; hours in the air make the captain. Seniority comes the same way: hands-on depth with real technology, not toy portfolio projects. | Passive study doesn't produce judgment; exposure does. | career | L04 1:04:30–1:05:00; L04 1:01:30 | Course meta; M10 |
| I1-105 | The senior is the person who takes on responsibility and finds a way through hard problems. | Ownership, more than knowledge, is the senior signal. | career | L04 1:02:30; L04 1:04:30 | Course meta |
| I1-106 | As you advance you'll be asked to interview candidates and design technical tests. Knowing what a junior must deliver is needed for that. | Senior responsibilities include setting the bar for others. | career | L03 01:00–01:30 | Course meta |
| I1-107 | **Hiring observation:** from his consulting on hiring, a "complete programmer" (quality, tests, performance, cloud, CI/CD) is rare. He can count the ones he's met on one hand. | Breadth plus depth together is the real differentiator in the market. | real-world story | L04 1:05:00–1:05:30; L04 34:00 | Course meta |
| I1-108 | Architecture topics (DDD, Clean Architecture…) are held back on purpose until the programmer foundation is complete. | Architecture built on weak engineering basics turns into diagrams with no grounding. | learning method | L04 1:05:30–1:06:00 | M0; Course meta (state the prerequisites) |
| I1-109 | Responsibility grows with seniority, and the way you study changes with it. | Prepares learners for the shift from consuming to self-directing. | career | L02 16:30 | Course meta |

## J. Interview hot spots (as he flags them)

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I1-110 | **Story:** his own first interview opened with "what's the difference between GET and POST?". Fundamentals get tested before frameworks. | Interviews probe the layer frameworks hide. | real-world story | L03 1:05:30 | M1 |
| I1-111 | His recurring interview list: algorithms and data structures, ACID, CORS, REST/RESTful, status codes, HATEOAS, unit tests, N+1, async jobs, cloud basics. | A ready checklist for interview-prep exercises. | career | L03 27:30; L03 33:00; L03 52:00; L03 54:00; L03 57:00; L04 20:00; L04 38:00; L04 46:30; L04 53:00 | Course meta (interview drill sheet); M9 |

---

## Gaps this bank adds to the part-1 list

These rows point to "new lesson needed" and confirm the part-1 gaps:

- **API design:** I1-40 to I1-44
- **Security basics:** I1-34 to I1-37
- **Cloud & cost:** I1-90, I1-91
- **Deployment & delivery:** I1-21, I1-87, I1-88, I1-93
- **Machine/OS primer:** I1-18
- **Testing strategy:** I1-75

They also suggest a short **"Course meta: how to study"** page, since a large share of
the advice is about learning method and career.
