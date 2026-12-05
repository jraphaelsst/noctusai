# S3 — S3 (curso pago do especialista), lesson 05: insights bank

Companion to `s3-expert-course-part2.md`. Every row is **our own wording** of an
opinion, judgment call, warning or story from lesson 05 (phase 3: senior → architect).
Timestamps (`L05 h:mm:ss`) point into the owner's private transcript notebook.
Written 2026-12-04. Sales talk and filler skipped.

**Types:** technical judgment · trade-off · anti-pattern · career · learning method · real-world story.

Where a row says the lesson is loose or wrong, the correction is ours.

---

## A. Roles: what an architect is and is not

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-01 | Split the architect's work by requirement type: functional requirements drive application/low-level design; non-functional ones drive solution/high-level design. | A clean way to decide which questions belong in which diagram; it also mirrors how interviews separate "what does it do" from "how does it hold up". | technical judgment | L05 0:05:00–0:09:00 | M2 (requirements: FR vs NFR) |
| I2-02 | The two roles overlap so much (microservices, EDA, serverless) that it pays to learn both rather than specialise early. | Boundary decisions (software side) and scaling decisions (solutions side) constrain each other; one without the other produces designs that can't run. | career | L05 0:04:00–0:04:30, 0:09:00–0:10:00 | M0 sidebar on architect roles |
| I2-03 | The software architect decides *what* gets split; the solutions architect decides how it runs 24/7. The first should hand the second a ready "map" of services. | Gives a concrete deliverable for the domain-modelling step and a clear interface between design phases. | technical judgment | L05 0:10:00, 0:53:30–0:54:00 | M10 (capstone: deliverable sequence) |
| I2-04 | Many companies have no architect title; a group of seniors or an architecture squad does the job. A senior coder without architecture knowledge in that seat does poorly. | Architecture is a skill set, not a job title; learners should expect to practise it before being given the title. | career | L05 0:06:30–0:07:30 | Course intro |
| I2-05 | A feature that sounds simple ("total with freight, discount and taxes") may not fit one transaction; it may need messaging or a separate tax service, because Brazilian tax rules change constantly. | Volatility of a rule is a reason to isolate it; this is a boundary heuristic, not just a performance one. | technical judgment | L05 0:06:00–0:06:30 | New lesson needed: "where to cut a system" (M0/M9) |
| I2-06 | Basic features stay at developer level; the architect steps in when a feature touches money, payment gateways or other high-stakes integrations. | Reserve architectural effort for high-risk, high-coupling spots. | technical judgment | L05 0:06:00, 0:08:00 | M0 (where to spend design effort) |
| I2-07 | The senior → architect step has fewer topics than earlier phases but far more depth; the climb is steeper, not longer. | Sets expectations: progress here is measured by depth of understanding, not checklist size. | learning method | L05 0:00:00–0:00:30, 0:57:30–0:58:00 | Course intro |

## B. Domain modelling (DDD, Event Storming)

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-08 | DDD is *design*, not *development*: it is about modelling architecture from the business, not about code folders or a framework. | The most common misreading of DDD is a directory layout; the value is in boundaries and language. | anti-pattern | L05 0:10:30–0:11:00, 0:16:30 | New lesson needed: domain decomposition |
| I2-09 | Start DDD with strategic modelling (business, language, contexts) and only then do tactical modelling (entities, aggregates). | Tactical patterns applied without boundaries just decorate a big ball of mud. | learning method | L05 0:11:00–0:14:00 | New lesson needed: domain decomposition |
| I2-10 | DDD is for complex, large-company software; applying it to a few CRUD endpoints is pointless. | Matches the method's cost to the problem's complexity; over-modelling is a real cost. | trade-off | L05 0:12:30–0:13:00 | M0 (complexity budget) |
| I2-11 | Find the core domain by asking where the business makes its money and concentrates its rules: in e-commerce it is orders/checkout, not reporting. | Core domains deserve the best people, the strongest consistency and their own services; generic ones can be bought or simplified. | technical judgment | L05 0:16:30–0:17:30 | M9 (identify the core before drawing) |
| I2-12 | Bank example: credit, loans, Pix and cards are the core; a shopping or telemedicine add-on in a banking super-app is a different, lower-importance domain. | Shows that one product can hold domains of very different criticality, which should be designed and resourced differently. | real-world story | L05 0:17:30–0:19:30 | New lesson needed: domain decomposition |
| I2-13 | The same word meaning different things in different departments (a "limit" as per-transaction limit in compliance vs credit limit in lending) signals a bounded-context boundary. | Language conflicts are a cheap, reliable detector of where to cut a model. | technical judgment | L05 0:19:30–0:21:00 | New lesson needed: domain decomposition |
| I2-14 | Context maps (customer–supplier, anti-corruption layer…) describe team and service relationships and later become the communication patterns between modules or microservices. | Integration style should follow the relationship, not be chosen ad hoc. | technical judgment | L05 0:21:30–0:22:30 | M9 / M5 (service integration) |
| I2-15 | Event Storming is the single most useful modelling tool he knows: it prepares you for EDA, microservices and event sourcing. | One workshop yields events, commands, aggregates and boundaries at once. | learning method | L05 0:15:30–0:16:00, 0:23:00–0:23:30 | New lesson needed: Event Storming (between M2 and M8) |
| I2-16 | Write events in the past tense and chain them ("customer registered" → "welcome email sent" → "email confirmed" → "access granted"); each step reveals the next question. | Past-tense facts force you to discover what must happen next and who reacts. | learning method | L05 0:25:00–0:26:00 | M8 (events as facts) |
| I2-17 | Once a fact is published ("contest created"), the producer should not care who reacts; email, billing and others subscribe. Ten interested systems cost the producer nothing. | Decoupling by events keeps the core module small and stops it from orchestrating everything. | trade-off | L05 0:26:00–0:26:30, 0:29:00–0:29:30 | M8 |
| I2-18 | Chaining every side effect procedurally inside a service class or controller holds the request open and tangles modules. | A concrete smell that tells you to move side effects to events/queues. | anti-pattern | L05 0:27:30–0:28:00 | M3 (async request path) / M8 |
| I2-19 | War story: on re-reading his old betting-system board he realised "contest" should not be its own context; it belongs inside the betting context as part of an aggregate. | Even experts get first-pass boundaries wrong; refinement is part of the method, and there is often no single right answer. | real-world story | L05 0:30:30–0:31:30 | New lesson needed: domain decomposition (exercise: refine boundaries) |
| I2-20 | Put an anti-corruption layer between your payment context and an external payment gateway. | Keeps a vendor's model from leaking into your core and makes the vendor replaceable. | technical judgment | L05 0:32:00–0:32:30 | M9 (payments design) |
| I2-21 | Policies ("when the start date arrives, start the contest") are automated actors; read models ("open contests list") are separate from the write side. | Early exposure to the command/query split that later shows up as CQRS and projections. | technical judgment | L05 0:27:00–0:27:30 | M8 (read models / projections) |
| I2-22 | Very few people know DDD deeply; even after years he still learns it. Treat it as lifelong study, not a sprint. | Sets realistic expectations and makes DDD depth a differentiator. | career | L05 0:33:30–0:34:00 | Course intro |
| I2-23 | Read a lighter introductory DDD book first; going straight to Evans' blue book overwhelms beginners. | Order of reading affects whether learners give up. | learning method | L05 0:33:00 | Reading list |

## C. Application architecture (OO, Clean Architecture)

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-24 | Tactical DDD is pure object orientation; you cannot do it without advanced OO (composition, value objects wrapping primitives). | Explains why phase-2 OO topics are prerequisites, not detours. | learning method | L05 0:34:30–0:35:30 | Appendix (application architecture) |
| I2-25 | Business rules belong in entities, not in service classes; anaemic entities plus fat services mean DDD wasn't understood. | Rules close to data stay consistent and testable; scattered rules drift. | technical judgment | L05 0:35:30–0:36:00 | Appendix (application architecture) |
| I2-26 | Clean Architecture's goal is to protect the business core from technology: if the framework or database dies, the rules survive and can be migrated. | Frames swappability as the real payoff of layering and dependency inversion. | trade-off | L05 0:37:30–0:38:30 | M5 (evolvability) / appendix |
| I2-27 | The database, the UI and even the web are details; entities and use cases should not know about HTTP or request objects. | Forces a design where storage choice is a late, reversible decision. | technical judgment | L05 0:40:00–0:40:30 | M0 / appendix |
| I2-28 | Some practitioners move ORM annotations out of entities into external mapping config so the domain stays framework-free. | A concrete, cheap tactic for keeping the domain pure. | technical judgment | L05 0:39:30 | Appendix |
| I2-29 | Learn Clean Architecture after DDD; it is easy, but the "why" (domain at the centre) only clicks once you know DDD. The real gold is DDD and Event Storming. | Sequencing advice; prevents learning layers as ritual. | learning method | L05 0:37:00–0:37:30, 0:41:30 | Reading list |
| I2-30 | Moving from CRUD thinking (tables, ORM, relations) to business thinking is the mindset shift that marks an architect. | Names the cognitive jump that interviews and real design reviews test. | career | L05 0:40:00 | M0 |

## D. Monolith, modular monolith, microservices

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-31 | Never start with microservices; start with a (modular) monolith and extract modules later using migration patterns. | Microservices cost a lot before they pay; early boundaries are usually wrong (see I2-19). | trade-off | L05 0:42:00–0:44:00, 0:50:30 | New lesson needed: monolith → microservices (M5) |
| I2-32 | Without DDD, a modular monolith gets cut wrongly: modules share code, depend on each other and stop being independent. | Modularity is a property of boundaries, not of folders. | anti-pattern | L05 0:42:30–0:43:00 | New lesson needed: monolith → microservices (M5) |
| I2-33 | In a modular monolith each module can own its database or just its own schema inside a shared database. | A cheap intermediate step toward data ownership without a distributed system. | trade-off | L05 0:42:30, 0:44:30 | M4 / M5 |
| I2-34 | Microservices are distributed systems: "a different world" from everything before, with no magic in them. | Resets expectations: network, consistency and operations problems arrive together. | technical judgment | L05 0:47:30, 0:48:00 | M9 opening |
| I2-35 | Polyglot services and databases are allowed, but each choice multiplies operational complexity and requires a dedicated team per service. | Organisational cost is part of the architecture cost (Conway's law in practice). | trade-off | L05 0:48:30–0:49:00 | M9 / M10 (ADR cost section) |
| I2-36 | Choose each service's technology and store by the team's knowledge, the business rule and the shape of the data. | Gives three explicit criteria instead of fashion. | technical judgment | L05 0:48:00 | M4 (store selection) |
| I2-37 | Services can talk over HTTP or via a broker with consumers; this choice is a design decision per interaction. | Sync vs async between services drives coupling and failure propagation. | trade-off | L05 0:49:00–0:49:30 | M8 / M3 |
| I2-38 | Talking about microservices without being able to meet non-functional requirements is meaningless; copying big companies' architectures is folly. | The cost of distribution is only justified by measured needs. | anti-pattern | L05 1:44:30–1:45:00 | M0 |
| I2-39 | Once you can model microservices, the next question is always operational: how will each one scale, survive failure and be provisioned? That is the solutions trail. | Bridges design to operations; a services diagram without NFR answers is incomplete. | technical judgment | L05 0:52:30–0:53:30 | M9 (every design must answer NFRs) |
| I2-40 | Different services receive different load (the cart may get far more traffic than the catalogue), so they must scale independently. | Independent scaling is one of the few concrete benefits of splitting; use it as a justification test. | trade-off | L05 0:53:00 | M3 |

## E. Capacity, scale, performance

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-41 | Capacity planning comes first; every scaling and performance decision must be computed, because guessing is wrong every time. | Numbers make designs defensible and comparable. | technical judgment | L05 1:04:00–1:05:00 | M2 |
| I2-42 | Black Friday scenario: told last year's peak was 100k concurrent requests, "ten instances plus a load balancer" without a calculation is a guess, not a design. | A ready-made exercise for turning a business event into an estimate. | real-world story | L05 1:05:00–1:06:00 | M2 (exercise) |
| I2-43 | Throughput means nothing without error rate: 1,000 req/s with half of them failing is not capacity. | Prevents optimising a vanity metric. | technical judgment | L05 1:06:30 | M3 (SLIs) |
| I2-44 | Measure utilisation and saturation of memory/CPU in production, not just request counts. | Saturation is what predicts the next bottleneck. | technical judgment | L05 1:06:30 | M3 |
| I2-45 | Elasticity: size a baseline, a peak and a safety margin (e.g. 2 normal, 5 at peak, 7 with margin), let auto-scaling move between them, and stop paying for idle peak capacity after the event. | Ties capacity planning to cost and automation. | trade-off | L05 1:12:00–1:14:00 | M2 / M3 (new elasticity section) |
| I2-46 | Build a load balancer yourself (nginx in front of two containers of your API) instead of relying only on a managed cloud LB. | Hands-on practice makes the concept concrete and vendor-independent. | learning method | L05 1:14:30–1:15:30 | M3 (lab) |
| I2-47 | Every solution introduces a new disadvantage; from the architect level on, everything is a trade-off. | The core habit of system design: name the cost of each fix. | trade-off | L05 1:15:30–1:16:00 | M0 |
| I2-48 | After scaling the app horizontally, the shared database is the first thing to break: you just moved the load one layer down. | Classic bottleneck migration; teaches to follow the load through the stack. | technical judgment | L05 1:16:30–1:17:30 | M3 / M6 |
| I2-49 | Putting business logic in the database (stored procedures, functions) is a costly anti-pattern (Busy Database): the DB is a scarce resource, while app servers scale out. | Keeps the hardest-to-scale component doing only storage work. | anti-pattern | L05 1:26:30–1:27:00 | M3 (anti-patterns catalog) |
| I2-50 | Know the performance anti-patterns as a checklist (no caching, busy database, monolithic persistence, noisy neighbor) and check your design against them when scaling. | A fast review tool; you need to recognise them, not memorise them. | technical judgment | L05 1:26:00–1:28:00 | M3 |
| I2-51 | Sharding is a much more advanced technique than replication; give it serious study rather than reaching for it early. | Signals the complexity jump of partitioning. | trade-off | L05 1:25:30 | M6 |

## F. Data consistency and distributed data

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-52 | Read replicas create a window where a just-written row is not yet readable; that window *is* eventual consistency, and it is a bottleneck/risk you must choose consciously. | Makes an abstract term concrete through a single write-then-read flow. | trade-off | L05 1:22:00–1:23:00, 1:29:30–1:30:30 | M6 / M7 |
| I2-53 | Pick consistency per data type: a new product appearing seconds later is fine; a bank balance must be strongly consistent. | Consistency is a per-entity requirement, not a system-wide switch. | technical judgment | L05 1:30:30–1:31:00 | M7 |
| I2-54 | Read/write splitting is easy in code (frameworks support a write and a read connection); the hard part is the consistency reasoning behind it. | Don't confuse ease of setup with ease of correctness. (Our note: he calls this "CQRS"; CQRS proper is separate models.) | technical judgment | L05 1:28:30–1:29:00 | M6 |
| I2-55 | Forcing strong consistency by updating all copies before acknowledging works, but if a copy is down the write fails. | The CAP/availability cost shown in one sentence. | trade-off | L05 1:32:00–1:32:30 | M6 / M7 (sync replication) |
| I2-56 | Answering "how do you choose a database?" with "relational if I need relations, NoSQL if not" fails interviews; the choice depends on consistency and distribution needs. | Reframes store selection around guarantees, not data shape alone. | anti-pattern | L05 1:33:30–1:34:00 | M4 / M7 |
| I2-57 | Any time you keep the same data in two places you are in CAP territory and must give something up. | A simple trigger for when distributed-data reasoning applies. (Our note: state CAP as the partition-time C-vs-A choice, plus PACELC.) | technical judgment | L05 1:34:00–1:34:30 | M7 |
| I2-58 | Study tech to solve problems, not to recite names: "CQRS is cool" is not a reason; are you willing to live with eventual consistency? | Requirement-first thinking is the core of design judgment. | technical judgment | L05 1:31:00–1:31:30 | M0 |
| I2-59 | Idempotency: pressing "pay" repeatedly must not charge the card again. | The canonical motivating example for idempotency keys. | technical judgment | L05 1:34:30–1:35:00 | M7 (idempotency) / M9 payments |
| I2-60 | Eventually consistent (BASE) is not "worse" than ACID; it is a deliberate choice to reach a goal such as availability. Skipping ACID in phase 1 makes this step painful. | Removes the stigma and shows the dependency on fundamentals. | trade-off | L05 1:35:00–1:36:30 | M7 |

## G. Availability and resilience

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-61 | Availability is often a contract with the client; the number of nines sets your downtime budget, and at four nines that is under 9 seconds a day. | Converts an abstract SLA into an engineering budget. | technical judgment | L05 1:37:00–1:40:00 | M2 / M3 |
| I2-62 | A bank cannot stop for days to upgrade a server; high-availability businesses force redundancy and careful deploys. | Real-world anchor for why availability shapes the whole design. | real-world story | L05 1:39:00 | M3 |
| I2-63 | Redundancy: keep spare instances (local) and other regions (geographic) so that a dead node or even a burnt data centre doesn't take you down. | Separates local from geographic redundancy and their different failure scopes. | technical judgment | L05 1:24:00–1:25:00, 1:37:00 | M3 / M6 |
| I2-64 | Deployments themselves cause downtime; zero-downtime deployment techniques exist because deploys eat the availability budget. | Ties delivery practice to the SLA. | technical judgment | L05 1:41:00–1:41:30 | M3 / M5 (rolling deploys) |
| I2-65 | Failover example: with one writer and several read replicas, a replica can be promoted to writer if the writer fails. | Concrete leader-failover story for M6. | technical judgment | L05 1:41:30–1:42:00 | M6 |
| I2-66 | Graceful degradation: in a large marketplace, if checkout or the catalogue fails, only that block goes down and the rest keeps working. | Isolation of failure domains is a design goal, not luck. | technical judgment | L05 1:42:00–1:42:30 | M3 |
| I2-67 | Chaos engineering: deliberately hammer the system to learn its limits instead of discovering them in an incident. | Proactive limit discovery complements capacity planning. | technical judgment | L05 1:42:30–1:43:00 | M3 |
| I2-68 | After you scale and provision, you only know it worked by tracing and monitoring. | Closes the loop: estimate → design → measure. | technical judgment | L05 1:43:00 | M3 (observability) |
| I2-69 | Security is an architectural requirement, not a later add-on: private networks/VPN, WAF, DDoS protection, SQL injection defence, encryption at rest. | Puts security among the NFRs a design must answer. | technical judgment | L05 1:43:30 | Cross-cutting checklist in M9 |

## H. Practice, interviews and career

| ID | Insight | Why it matters / reasoning | Type | Source | Where it goes |
|---|---|---|---|---|---|
| I2-70 | Use the AWS Solutions Architect exam guide as the definition of the role: almost everything in it (REST, caching, stateless vs stateful, EDA, CDN, scaling, containers, LB, multi-tier, serverless) appeared earlier in the roadmap. | A public, concrete syllabus that ends the "what does a solutions architect really do?" debate. | career | L05 1:46:30–1:50:30 | Course intro / M9 checklist |
| I2-71 | The exam asks you to design architectures "based on requirements"; the recurring question is always "where are the numbers, what problem are we solving?" | Requirement-first is how real certification and real work are judged. | technical judgment | L05 1:50:30–1:51:00 | M2 / M10 |
| I2-72 | Take the Associate certification before the Professional; use practice exams like driving-school mock tests to gauge readiness. | Ordering and self-assessment advice. | learning method | L05 1:52:00–1:52:30 | Optional career sidebar |
| I2-73 | Learning without practice leaves you stuck; system design is where you practise solutions architecture. | Justifies an exercise-heavy course. | learning method | L05 1:53:00–1:53:30 | M9 framing |
| I2-74 | System-design practice starts with clarifying questions (key features, clients, daily active users, session length, encryption, max file size) and each answer changes the architecture: one user vs 5M users are different systems. | The opening script of every design interview; estimates (e.g. storage from file size) follow from it. | learning method | L05 1:54:30–1:56:00 | M2 + every M9 lesson |
| I2-75 | Practise by imitating known systems (YouTube, URL shortener, hotel booking, crawler, payments), the way front-end learners clone real pages. | Concrete targets beat abstract "scale to N users" drills. | learning method | L05 1:57:00–1:58:00 | M9 |
| I2-76 | A personal library of reference diagrams for common solutions saves years: you start from a known shape. | Pattern libraries speed design and teach vocabulary. | learning method | L05 1:58:30 | M9 (diagram library) |
| I2-77 | Architect interviews no longer ask about design patterns or CRUD; they ask you to design systems. | Re-targets study effort at this level. | career | L05 1:59:00 | Course intro |
| I2-78 | Follow engineering blogs of companies operating at scale (Netflix, Uber, GitHub, Stripe) to see patterns as they are invented. | Keeps knowledge current beyond books. | learning method | L05 2:01:00–2:01:30 | Reading list |
| I2-79 | Don't wait to understand every term: rewatch the lesson while studying a topic, and it will click once you have context. | Spiral learning reduces the stall from dense material. | learning method | L05 0:00:30–0:01:00, 0:45:00 | Course intro (how to use the course) |
| I2-80 | English is no barrier: translate articles/PDFs to read them, then switch the page back to English to read the code. | Practical tip for non-native readers using English-only sources. | learning method | L05 0:54:30–0:55:00, 0:56:00–0:56:30 | Course intro |
| I2-81 | Reading broadly (not only tech) grows vocabulary, communication and soft skills, which architects need. | Architects persuade and explain; reading feeds that. | career | L05 2:09:30–2:10:00 | Optional career sidebar |
