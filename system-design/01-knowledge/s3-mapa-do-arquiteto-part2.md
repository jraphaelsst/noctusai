# S3 — "O Mapa do Arquiteto" (Renato Augusto), lesson 05: synthesis

Source: S3 in `../00-sources/SOURCES.md`, lesson 05 (phase 3: senior → software architect
→ solutions architect, plus the closing references). Companion insights bank:
`s3-insights-part2.md`. **Our synthesis, not a transcript.** Written 2026-12-04.

Timestamps are `L05 h:mm:ss` and point into the owner's private transcript notebook.
Captions were auto-generated; tech terms are corrected here by context (e.g. "Atabase e
Replication" → database replication, "charding" → sharding, "Endinex" → nginx,
"Sunilman" → Sam Newman, "baroneque/boronex" → bottleneck, "Ace vs Base" → ACID vs BASE,
"Biz Database / Chatly I.O." → Busy Database / Chatty I/O, "Grady Book" → Grady Booch).

**What this lesson is:** the last stretch of the board. It is shorter in topic count but
deeper ("fewer things, more depth"). It splits into two trails: the **software
(application) architect** trail (DDD → Clean Architecture → modular monolith →
microservices → event-driven → serverless) and the **solutions architect** trail (the
non-functional requirements: capacity, scale, consistency, availability, security),
then practice (AWS certification + ByteByteGo system-design problems), and finally the
board's bottom column of blogs, newsletters, people and books.

---

## 1. Framing: levels and types of architect (L05 0:01:30–0:10:30)

| Concept | His definition (our words) | Where |
|---|---|---|
| Three levels of architecture | Application (code and modules), solution, enterprise/corporate. (board) A "Software Architecture" node fans out to three children: levels of architecture, types of architect (software = LLD, solutions = HLD, enterprise), and roles & responsibilities → functional vs non-functional requirements, each with three example requirements | L05 0:01:30–0:02:00 |
| Software / application architect | Owns **LLD** (low-level design): modules, diagrams, Clean Architecture, DDD modelling. Owns the **functional requirements**: decides how a feature is laid out (e.g. split tax calculation into its own service because tax law changes often; add messaging instead of one big transaction). | L05 0:02:30–0:08:00 |
| Solutions architect | Owns **HLD** (high-level design): APIs, microservices, communication patterns between them. Owns the **non-functional requirements**: availability (99.9%), scale (1M concurrent users), performance (200 ms), resilience, fault tolerance. | L05 0:03:00–0:03:30, 0:08:00–0:09:00 |
| Enterprise / corporate architect | Greyed out on the board; rare role, close to a CTO. Not covered. | L05 0:03:30–0:04:00 |
| The overlap | The two roles intersect heavily (microservices, serverless, event-driven), so he advises becoming both. Software architect decides *what* is split; solutions architect decides *how it runs 24/7*. | L05 0:04:00–0:04:30, 0:09:00–0:10:00 |
| In practice | Many companies have no architect title: a squad of seniors or an "architecture squad" plays the role. Doing it well still needs the architecture knowledge. | L05 0:06:30–0:07:30 |
| Hand-off | The software architect should be able to hand the solutions architect a **map** of services/modules (catalog, cart, discount, order…), already modelled. Provisioning in the cloud is the next role's job. | L05 0:53:30–0:54:00 |

He deliberately skips soft-skill clichés (communication, etc.) and stays technical (L05 0:04:30–0:05:00).

---

## 2. Trail A — software (application) architect (L05 0:10:30–1:00:00)

| # | Topic (his order) | Subtopics | Why it matters | Resources he names | Where |
|---|---|---|---|---|---|
| 1 | **Domain-Driven Design** | *Strategic:* ubiquitous language, domain and subdomain (core / supporting / generic), bounded context, context map (e.g. customer–supplier), anti-corruption layer. *Tactical:* entity, value object, aggregate root, repository, domain service, factory. *Discovery tools:* **Event Storming**, Business Model Canvas, User Story Map, Domain Storytelling. (board) Strategic cards: ubiquitous language, domain & subdomains, bounded contexts, context map, plus a "tools" group (EventStorming, Business Model Canvas, User Story Mapping, Domain Storytelling). Tactical cards: entity, value object, aggregate root, repository, domain service, factory. The anti-corruption layer has no card | "The starting point" for any software architect. It fuses business and technique, finds the core of the business, and is the basis for service boundaries, modular monoliths, EDA and event sourcing. Only for complex/large software. | Eric Evans, ***Domain-Driven Design*** ("blue book"); a second, lighter "white" book to read **first** if new to DDD (title not spoken; see §6); a large community DDD GitHub repo with the **DDD Starter Modelling Process** (align → discover → decompose → connect → strategize → organise → define → code; very likely the *ddd-crew* repo); Event Storming credited to **Alberto Brandolini**; his own worked Event Storming board of an old betting system; he promises a DDD playlist | L05 0:10:30–0:36:30 |
| 1a | ↳ Event Storming (worked example) | Events in the past tense; colour legend: actor (dark yellow), command (blue), domain event (orange), entity/aggregate (light yellow), read model (green, e.g. "open contests list"), policy (purple, e.g. "when start date arrives, start contest"); grouping into bounded contexts (betting, payment/financial, email); ACL in front of the payment gateway | Discover events → commands → aggregates → contexts. The events become messages on a broker so modules react instead of being called in sequence. | His own diagram (betting/lottery system) | L05 0:23:00–0:33:00 |
| 1b | ↳ Advanced OO as the base for tactical DDD | Entities = OO; aggregates = composition; value objects = wrapping primitives (Object Calisthenics); business rules live in the entity, not the service class | Without strong OO you cannot do tactical DDD | His Object Calisthenics, SOLID and design-patterns videos (phase 2) | L05 0:34:30–0:36:30, 0:58:30–0:59:00 |
| 2 | **Clean Architecture** | (board) The node is titled **layered architecture**; Clean, hexagonal and onion are its three subtopic cards, with a layer diagram next to Clean. Layer diagram with **entities/domain at the centre**; use cases; DB, UI and web are details at the edge; **dependency inversion** connects layers; alternatives: **hexagonal (ports & adapters)**, **onion** | Decouple the business core from frameworks and databases so you can swap them. Explains why rules sit in entities. Learn it **after** DDD. Easy to learn. | Robert C. Martin (Uncle Bob), ***Clean Architecture*** (*Arquitetura Limpa*); his SOLID video, which opens on Clean Architecture | L05 0:37:00–0:42:00 |
| 3 | **Modular monolith** | Modules from DDD bounded contexts inside one deployable; each module may own its database or its own schema in a shared DB; clients → API gateway → module | His default: start here, never start with microservices. Easier to maintain one codebase and split teams. Without DDD the module boundaries come out wrong and modules end up sharing code. | His video "Microservices, don't fall for it"; **Martin Fowler**'s articles (Monolith First; modular monolith and migration patterns to extract modules into services) | L05 0:42:00–0:45:30 |
| 4 | **Microservices architecture** | API gateway, service discovery/registry, polyglot services and stores (TypeScript/Go/Python; MongoDB/Postgres/Redis), message broker (RabbitMQ, Kafka) vs HTTP between services, consumers/workers; patterns: **circuit breaker, saga, event sourcing**; anti-patterns; team-per-service | It is **distributed systems**: a jump in operational complexity and team distribution. Boundaries come from bounded contexts. Colour-coded as overlapping with the solutions trail. | Sam Newman, ***Building Microservices*** and ***Monolith to Microservices***; **Martin Fowler**'s microservices guide (when to use, benefits, Monolith First, "dragons" when you start with microservices) and the *Microservices* article (with **James Lewis**); **GeeksforGeeks** microservices guide (components, patterns, anti-patterns, real-world examples); Microsoft and AWS architecture blogs; an animated API-gateway gif in the image bank | L05 0:45:30–0:54:00 |
| 5 | **Event-driven architecture (EDA)** | Event source, event broker, event bus, when to use, benefits and challenges, use cases; **event sourcing** (core concepts, components, how it works) | Ties microservices and DDD/Event Storming together; uses messaging heavily | An English EDA book he recommends (title not spoken; he notes a Portuguese one exists from Casa do Código); **GeeksforGeeks** EDA guide and event-sourcing article | L05 0:54:00–0:57:00 |
| 6 | **Serverless** | Lambda-style functions | Easy; learn it alongside cloud/AWS | **GeeksforGeeks** article | L05 0:57:00–0:57:30 |
| 🏆 | "Ultra-complete software architect" | DDD + Clean Architecture + modular monolith + microservices + EDA + serverless; double down on OO | You can stop here or continue to the solutions trail | — | L05 0:57:30–1:00:30 |

---

## 3. Trail B — solutions architect = non-functional requirements (L05 1:01:00–1:44:00)

He summarises the role as "non-functional requirements, that's it" and tells students
to focus only on the purple column headers: each header links to one complete resource
for the whole column, and two end-to-end resources are given at the end (§4).

| # | Column (his order) | Subtopics | Why it matters | Resources he names | Where |
|---|---|---|---|---|---|
| 1 | **Capacity planning** | Latency, throughput, RPS, concurrent requests, resource **utilisation and saturation** (memory/CPU), **error rate**, bottlenecks, demand, computing how many instances a peak needs | **First**, because every scaling decision must come from numbers, not guesses. Black Friday scenario: last year's peak was 100k concurrent requests; "spin up 10 instances behind an LB" without maths is a guess. Worked examples: 1 GB used of 2 GB = 50% utilisation; 6,000 requests per minute = 100 RPS. | One complete capacity-planning article (utilisation, saturation, throughput, latency, error rate, capacity, instance sizing; author/site not spoken) | L05 1:03:30–1:09:00 |
| 2 | **Scalability & performance** | Vertical vs horizontal scaling; **elasticity / auto-scaling**; **load balancer**; **bottlenecks**; database & read strategy: **database replication** (primary + read replicas, log-based or middleware sync), "CQRS" (his name for read/write splitting), **cache strategies**, **sharding**; load and latency reduction: async/queues, CDN; stateless tier; **performance anti-patterns**. (board) The column is a chain: vertical vs horizontal → elasticity → load balancing → bottlenecks → *database & read strategy* (replication, CQRS, cache strategies, sharding) → *load & latency reduction* (async/message queues, CDN) → *performance anti-patterns* (Busy Database, **Improper Instantiation**, Monolithic Persistence, Noisy Neighbor, **Retry Storm**, No Caching). Chatty I/O and the stateless tier have no card | The column where trade-offs start: every fix creates a new problem (replicas → stale reads). | **GeeksforGeeks** vertical vs horizontal, elasticity articles; **nginx docs** (build your own LB: two Docker containers + nginx); AWS ELB/auto-scaling mentioned; **ByteByteGo "Scale from zero to millions of users"** (covers the whole column); **Microsoft performance anti-patterns catalog** (Busy Database, No Caching, Monolithic Persistence, Noisy Neighbor; Chatty I/O skipped as less common); his own cache video and the no-caching diagram in the image bank | L05 1:09:00–1:28:00 |
| 3 | **Data consistency** | Strong / weak / eventual consistency; **CAP theorem**; replication lag window; synchronous write to all copies (and its availability cost); **idempotency** (payment button pressed repeatedly); **ACID vs BASE** (basically available, soft state, eventually consistent) | "Fails candidates in interviews." Choose consistency per data type: product listing can lag; bank balance must be strong. Also drives database choice. | A CAP article in the column; an idempotency article; phase-1 ACID resources | L05 1:22:30–1:36:30 |
| 4 | **Availability, resilience & fault tolerance** | Redundancy (local spares, geographic redundancy across regions/data centres), **failover** (a read replica promoted to writer), **availability "nines"** and SLAs, **zero-downtime deployment**, **graceful degradation** (Mercado Livre: one block down, rest up), **chaos engineering**, **tracing & monitoring**. (board) Nines/SLAs have no card. The technical bank near this column also links circuit breaker, the retry pattern, the rate-limiting pattern, fault tolerance and high-availability design patterns | Availability is often a contractual number; downtime budgets get tiny fast. Monitoring is how you know the capacity plan worked. | **ByteByteGo** back-of-the-envelope page (latency numbers every programmer should know, availability table) | L05 1:36:30–1:43:30 |
| 5 | **Security as an architectural requirement** | VPN, private networks, **WAF**, **DDoS**, SQL injection, encryption (incl. at rest) | "Indispensable" at this level | (column resource; not opened in class) | L05 1:43:30–1:44:00 |

**Downtime numbers he reads out** (L05 1:37:30–1:40:00): 99% ("two nines") ≈ 14.4 min/day,
1.68 h/week, 3.65 days/year; 99.99% ("four nines") ≈ 8.64 s/day, 52.6 min/year; he cites
86.4 ms/day for the highest tier (that is six nines; five nines is 864 ms/day).

Closing argument (L05 1:44:00–1:45:30): microservices without the ability to meet
non-functional requirements make no sense; copying big companies' microservices is folly.

---

## 4. Practice: certification and system design (L05 1:45:30–1:59:30)

| Item | What it is | Why | Where |
|---|---|---|---|
| **AWS Certified Solutions Architect – Associate**, then **– Professional** | The exam guide is his "true definition" of the solutions-architect role: API creation and management, REST, caching strategy, microservice design principles, stateless vs stateful workloads, EDA, CDN/edge accelerators, horizontal/vertical scaling, migrating to containers, load balancing (ALB), multi-tier architecture, serverless (Lambda), designing secure and resilient architectures **from requirements**. Associate first; Professional is the top tier. | Cheap, a strong market signal, and it demystifies the role | L05 1:45:30–1:51:00 |
| **AWS Skill Builder** | AWS's course catalogue: filter by Solutions Architect + exam prep; practice question sets (like driving-school mock tests); a ~4.5 h Solutions Architect course, also in Portuguese ("Design secure architectures", "Design resilient architectures") | Where to learn the whole solutions block | L05 1:51:00–1:53:00 |
| **ByteByteGo system design** | Free: "Scaling a web app" (zero → millions) and estimation pages. Paid (about R$159/year at recording): the book content, 400+ diagrams, Discord, **mock interviews**. Problems listed: design YouTube (worked as an interview: features? clients: mobile/web/smart TV; 5M DAU; 30-min average session; encryption?; max file 1 GB → storage estimate), unique ID generator, rate limiter, distributed message queue, payment system, digital wallet, hotel reservation, URL shortener, email server, web crawler, chat system, S3-like object storage, Google Drive | "System design is the highest-level topic of solutions architecture." Practise by imitating known systems. Architect interviews test this, not design patterns. | L05 1:53:00–1:59:30 |

---

## 5. Board bottom column: references (L05 2:01:00–2:11:00)

| Kind | Named in class |
|---|---|
| Engineering blogs | Microsoft (architecture), AWS, **Netflix** tech blog, **Uber**, **GitHub**, **Stripe**. (board) Also Cloudflare, Meta (engineering.fb.com), Google Cloud, Discord, LinkedIn, Slack, the Azure blog and the Azure Architecture Center patterns catalogue |
| Newsletters | **ByteByteGo** (examples shown: database types, yearly system-design PDFs, Clean Architecture, API vs SDK, good API design, Shopify's stack, SOLID); **Neo Kim**'s newsletter (likely *The System Design Newsletter*); a "Codex" newsletter by **Saurabh Dashora** (likely *System Design Codex*). (board) Confirmed: blog.bytebytego.com, newsletter.systemdesign.one (Neo Kim) and newsletter.systemdesigncodex.com |
| People | **Alex Xu** (ByteByteGo), **Nina Fernanda Durán** (diagram posts: JWT, RAG, API design, rate limiting), **Raul Junco**, **Nelson Djalo** (Amigos Code), **Vaughn Vernon** (DDD), **Neo Kim**, **Martin Fowler**, **Robert C. Martin**, **Sam Newman**, **James Lewis**, **Simon Brown**, **Grady Booch** (UML), **Gaurav Sen** |
| Technical books (recap) | Evans *Domain-Driven Design*; Newman *Building Microservices* and *Monolith to Microservices*; Martin *Clean Architecture*; Fowler *Refactoring*. (board) The book frame also has: Khononov *Learning Domain-Driven Design*; Richards & Ford *Fundamentals of Software Architecture*; Ford, Richards, Sadalage & Dehghani *Software Architecture: The Hard Parts*; **Kleppmann *Designing Data-Intensive Applications***; Alex Xu *System Design Interview* vols 1 and 2; Martin *Clean Code*; Hunt & Thomas *The Pragmatic Programmer* (Amazon BR, mostly the pt-BR editions) |
| Non-technical books | *The Richest Man in Babylon*; *Secrets of the Millionaire Mind*; *Rich Dad Poor Dad*; David Goggins *Can't Hurt Me*; Dale Carnegie *How to Win Friends and Influence People* |

---

## 6. Relevance to our system-design course

### Mapping his phase-3 topics → our modules

| Our module | His topics that feed it | Coverage |
|---|---|---|
| M0 How to think in systems | No perfect architecture; everything is a trade-off; study problems, not tech names; decide from numbers and requirements; complexity budget (DDD/microservices not for "bakery" software); roles LLD vs HLD | **Strong** (mindset) |
| M1 Technical base | Recalls phase-1 HTTP/REST/ACID as prerequisites for the AWS exam; load balancer as a component | Light |
| M2 Requirements & estimates | Functional vs non-functional split; capacity planning (latency, throughput, RPS, concurrency, utilisation/saturation, error rate, instance count); back-of-the-envelope numbers; availability nines; interview clarifying questions (YouTube: DAU, session length, file size → storage) | **Strong**, very concrete |
| M3 Performance & reliability | Vertical/horizontal scaling, elasticity, LB, bottlenecks, caching, CDN, stateless tier, performance anti-patterns, redundancy, failover, SLAs/nines, zero-downtime deploys, graceful degradation, chaos engineering, tracing & monitoring | **Strong** (breadth; depth lives in his linked resources) |
| M4 Data models & storage | Polyglot persistence per service; "how do you choose a database?" answered via consistency needs, not "relational vs not" | Partial |
| M5 Evolution / encoding | Modular monolith → microservice extraction; zero-downtime deployment; Clean Architecture's swap-the-DB/framework goal | Partial (architecture evolution, not encoding) |
| M6 Replication & partitioning | Primary + read replicas, log-based replication, replica promotion on failover, sharding (named only), geographic redundancy | Partial (intro level) |
| M7 Transactions, consistency, consensus | Strong/weak/eventual consistency, replication lag window, CAP, ACID vs BASE, idempotency, saga (named) | Partial; **CAP framed loosely** (see §8) |
| M8 Derived data, batch, stream, events | EDA, event bus/broker, pub/sub, event sourcing, Event Storming events → messages, read models, "CQRS" | Partial (architectural level, not stream processing) |
| M9 End-to-end system designs | ByteByteGo catalogue: YouTube, URL shortener, chat, payments, wallet, hotel reservation, rate limiter, unique IDs, message queue, crawler, S3, Google Drive, email; his betting system; e-commerce Black Friday; bank (core = credit) | **Strong** as a problem bank; overlaps our URL shortener, feed, chat, ticketing |
| M10 Capstone / ADR | "Decide by requirement and number" maps directly to ADR reasoning; hand-off map from software to solutions architect | Indirect |

### Gaps — topics he covers that our curriculum lacks

| Gap | His coverage | Why it matters for system design | Suggested home |
|---|---|---|---|
| **G11 Domain decomposition (DDD strategic)** | Core/supporting/generic subdomains, bounded contexts, ubiquitous language, context maps, ACL | Service and module boundaries are the first HLD decision; wrong boundaries cause chatty, coupled services | New lesson in M0 or M9 ("where to cut a system"), with context-map patterns |
| **G12 Event Storming as a discovery method** | Actors, commands, events, aggregates, policies, read models; events → broker messages | Bridges requirements (M2) to events (M8); a practical workshop format | New lesson between M2 and M8, or an M10 capstone step |
| **G13 Application architecture styles** | Clean / hexagonal / onion, dependency inversion, rich domain model | Out of core system-design scope, but it decides how swappable storage/frameworks are | Optional appendix, linked from M5 |
| **G14 Monolith → modular monolith → microservices** | Monolith First, per-module schema, extraction patterns, team-per-service cost | "Should this be its own service?" is a top interview and real-world question | New lesson in M5 (evolution) or M9 opening |
| **G15 Microservice operational patterns** | API gateway, service discovery/registry, circuit breaker, saga, polyglot persistence | Standard building blocks in every HLD | M3 (circuit breaker), M7 (saga), M9 (gateway/discovery) |
| **G16 Elasticity and cost** | Auto-scaling min/peak/margin instance counts; paying only for peak while it lasts | Makes cost a first-class trade-off (links part-1 G3) | M2 estimates + M3 scaling |
| **G17 Performance anti-patterns catalog** | Busy Database (logic in stored procedures), No Caching, Monolithic Persistence, Noisy Neighbor, Chatty I/O | Fast diagnostic checklist for design reviews | M3 |
| **G18 Resilience techniques** | Graceful degradation, chaos engineering, zero-downtime deploys, failover | M3 names reliability, but not these techniques explicitly | M3 |
| **G19 Observability** | Tracing and monitoring as the proof a capacity plan worked | Closing the loop between estimate and reality | M3 (and M2: validate estimates) |
| **G20 Security as an architectural requirement** | VPN/private networks, WAF, DDoS, SQL injection, encryption at rest | Extends part-1 G2 from app security to infrastructure | Cross-cutting checklist in M9 |
| **G21 Serverless** | Lambda-style functions | A deployment/scale model option in designs | M3 or M9 component choice |
| **G22 The interview format itself** | Clarify features/clients/DAU/session/file size before drawing; mock interviews | Our M9 designs should open with the clarification script | M2 + every M9 lesson |
| **G23 Architect roles and career path** | LLD vs HLD; functional vs non-functional ownership; certification path | Orientation for learners; not core content | Course intro / M0 sidebar |

---

## 7. Open questions / needs the board to confirm

1. **The "white" beginner DDD book.** **Resolved (board):** the DDD node has two book
   covers. The second, beside Evans, is Vlad Khononov's ***Learning Domain-Driven
   Design*** (O'Reilly; pt-BR *Aprenda Domain-driven Design*, Alta Books), whose cover is
   white. It is not a Vernon book. Evans appears in the pt-BR edition (*Domain-Driven
   Design: Atacando as Complexidades no Coração do Software*).
2. **The DDD repository.** **Resolved (board):** the DDD node links
   <https://github.com/RenatoAugustoFS/ddd-starter-modelling-process>, a copy under the
   author's own GitHub account of the DDD Crew's *DDD Starter Modelling Process*
   (upstream: <https://github.com/ddd-crew/ddd-starter-modelling-process>). The
   EventStorming card links <https://www.eventstorming.com/> (Brandolini).
3. **The EDA book.** **Resolved (board):** Adam Bellemare, ***Building Event-Driven
   Microservices*** (O'Reilly), as a cover beside the EDA node. The EDA node's article
   is GeeksforGeeks "Event-Driven Architecture – System Design". **Still open:** the Casa
   do Código Portuguese alternative is not on the board.
4. **Capacity-planning, CAP and idempotency articles.** **Resolved (board):**
   - Capacity planning: Matheus Fidelis's blog post on performance, capacity and
     scalability (<https://fidelissauro.dev/performance-capacidade-escalabilidade/>).
     The latency vs throughput card links AWS's "difference between throughput and
     latency" page. The RPS, concurrency, utilisation/saturation and error-rate cards
     have no links.
   - CAP: GeeksforGeeks "The CAP Theorem in DBMS". The column header and the
     consistency-types card link GeeksforGeeks "Consistency in System Design"; ACID vs
     BASE links AWS's ACID-vs-BASE comparison.
   - **Still open:** idempotency. The card exists but has **no link** on the board.
   - Other column links: scalability → ByteByteGo "Scale from zero to millions of users"
     (plus a newer YouTube video of his); availability → GeeksforGeeks "Availability in
     System Design"; security → GeeksforGeeks cyber-security tutorial; replication →
     ByteByteGo "Data replication"; CQRS → AWS Prescriptive Guidance CQRS pattern; cache
     strategies → AWS "Database caching strategies using Redis"; sharding → AWS "What is
     database sharding"; anti-patterns → Microsoft Azure Architecture Center
     anti-patterns catalogue; most other cards → GeeksforGeeks. Back-of-the-envelope →
     ByteByteGo estimation page, in the technical bank.
5. **Colour legend of phase 3.** **Resolved (board):** dark green = software-architect
   subtopics; orange = microservices, EDA **and** serverless (the distributed-systems
   overlap, indexed as "distributed systems & architectural patterns"); black =
   solutions-architect (NFR) subtopics; red = practice (AWS certification, System
   Design); light grey = enterprise architect/architecture; purple = trail nodes. Full
   legend in part 1 §1.
6. **Exact subtopic boxes per solutions column.** **Resolved (board):** folded into §3
   (marked "(board)"). Capacity: latency vs throughput, compute load (RPS), compute
   concurrency, utilisation & saturation, error rate. Consistency: consistency types, CAP,
   idempotency, ACID vs BASE. Availability: redundancy, failover, zero-downtime
   deployment, graceful degradation, chaos engineering, tracing & monitoring. Security:
   VPN, WAF, DDoS, SQL injection, data encryption. Scalability: the chain in §3, ending
   with six anti-patterns.
7. **Event Storming board colours.** **Still open:** his betting-system Event Storming
   diagram is not on this board (no matching cards or images), so the colours can't be
   checked here.
8. **The image-bank items.** **Resolved (board):** the image-bank frame holds only four
   diagrams (compiled vs interpreted, N+1, no cache vs cache-aside, without vs with async
   processing). The API-gateway animation (`mcss.gif`) sits inline beside the
   microservices node, next to a polyglot-stack sketch (TypeScript/Go/Python with
   MongoDB/Postgres/Redis and RabbitMQ). The Clean Architecture layer diagram and a
   modular-monolith image sit inline beside their nodes. **Still open:** the content of
   these inline images; the export has no titles or text for them.
9. **Phase-3 transition markers.** **Resolved (board):** trophies sit before "Software
   Architecture" (end of phase 2) and after serverless (end of the software trail, start
   of the NFR block). The solutions trail has no trophy. It ends with AWS Certified →
   System Design → a "Congratulations" finish-line image. The ByteByteGo card carries a
   note that the platform has changed its layout and raised its price since recording.

## 8. Notes for our course (where we should be more precise than the lesson)

- **"CQRS" in the lesson means read/write splitting over primary + read replicas.** CQRS
  proper is separate command and query *models* (often with event-driven projections),
  which need not involve database replicas. Teach the two separately and say they often
  appear together.
- **CAP is taught as "pick two of three".** For M7, use the sharper statement: during a
  network partition a system must give up either consistency or availability; outside
  partitions the real trade-off is latency vs consistency (PACELC). Also note "consistency"
  in CAP (linearizability) differs from the C in ACID.
- **Strong consistency is shown as "lock both databases".** In M6/M7, frame it as
  synchronous replication / quorum, with the availability cost he correctly points out.
- **Six nines vs five nines.** The 86.4 ms/day figure is six nines.
