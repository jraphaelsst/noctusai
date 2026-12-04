# S3 — "O Mapa do Arquiteto" (Renato Augusto), lessons 01–04: synthesis

Source: S3 in `../00-sources/SOURCES.md`, lessons 01 (welcome), 02 (how to use the
roadmap), 03 (phase 1: zero → junior), 04 (phase 2: junior → mid/senior).
**Our synthesis, not a transcript.** Written 2026-12-04.

Timestamps are `L<lesson> mm:ss` and point into the owner's private transcript notebook.
Captions were auto-generated; tech terms are corrected here by context (e.g. "Wasted/ACED"
→ ACID, "cold smells" → code smells, "SC2" → EC2, "Flash" → Flask).

**What the course is:** a career roadmap drawn on a Miro board. A main trail of topics runs
top to bottom, from "how a computer works" to software/solutions architect. Each topic
links to free material the author picked: courses, docs, articles, books, his own YouTube
videos and diagrams. These four lessons cover the board's mechanics and the first two
phases, which are general engineering. The architecture phases come in later lessons
(part 2).

---

## 1. How the roadmap works (L02)

### Board structure

| Element | What it is | Where |
|---|---|---|
| Main trail (purple nodes) | The roadmap itself. Topics run in a fixed order from top to bottom. | L02 04:00 |
| Subtopics | Boxes attached to a purple node: the things to learn under that topic. | L02 04:00 |
| Colour bands | Mark the seniority band visually. Junior is green. | L02 04:30, 07:30 |
| Transition markers | Explicit "you are now moving to the next level" points (shown as trophies at the end of each phase). | L02 04:30; L03 1:14:00; L04 1:01:00 |
| Arrow link on a subtopic | Jumps to one curated resource in a side "bank". A back-link returns to the same spot. Use it for spot study ("I forgot how DNS works"). | L02 05:00–07:00 |
| Link on the purple node | Usually one complete resource that covers the whole column. Use it to study the topic end to end. | L02 07:00–07:30 |
| Left column, "technical bank" | Articles and technical content that the arrows point to. | L02 01:30–02:30 |
| Top area | Training courses, plus an **image bank** of diagrams for quick reference (e.g. caching, interpreter vs compiler). | L02 02:30 |
| Bottom column | Blogs and people to follow. Presented only in the final lesson. | L02 02:30–03:00 |
| Topic index panel | A side summary listing every topic, grouped by phase, for fast navigation. | L04 01:30–02:30 |
| Linked resources | Some resources are chained (A → B, e.g. course → cheat sheet). Do A first, then B. | L03 18:00; L03 37:30 |

**Board structure, checked against the board export (2026-12-04).** The board holds about
860 items: 303 cards, 210 connectors, 135 link previews, 29 embeds (mostly his YouTube
videos), 90 images (books, logos, diagrams), 10 sticky notes and 4 frames. Together they
reference about 190 distinct external resources. Layout, top to bottom:

1. **Top-left frames:** "complete trainings" (the CS50 courses, the Linux playlist, SQLBolt)
   and the **image bank** (four diagrams: compiled vs interpreted, the N+1 problem, no
   cache vs cache-aside, without vs with async processing).
2. **Main trail, centre:** phase 1 → 🏆 → phase 2 → 🏆 → "Software Architecture" (levels,
   types of architect, roles, FR vs NFR) → DDD → layered architecture → modular monolith →
   microservices / EDA / serverless → 🏆 → "Non-functional requirements" (five columns) →
   AWS certification → System Design → "Congratulations" finish line on the far right.
   Each section starts with a **topic index** panel of dark-purple cards that link to the
   nodes.
3. **Left column:** the "technical bank" of article previews (roughly in trail order, with
   back-links to the cards), then a **video catalogue** of his own YouTube videos.
4. **Bottom frames:** references (blogs, newsletters, people) and "books I recommend".

**Colour legend (inferred from the card colours per band):**

| Colour | Meaning |
|---|---|
| Dark purple `#3f00aa` | Topic-index cards (navigation only) |
| Purple `#6631d7` | Main-trail nodes and group headers (47 cards) |
| Teal-green `#019491` | Phase-1 (junior) subtopics: the "junior = green" band |
| Light blue `#659df2` | Phase-2 (mid/senior) subtopics |
| Grey `#b0b0b0` | Optional/advanced phase-1 items (gRPC, GraphQL, HTTP/3) |
| Dark green `#067429` | Software-architect subtopics (levels/types, DDD, layered styles) |
| Light grey `#e7e7e7` | Enterprise architecture / architect (out of scope) |
| Orange `#fe9f4d` | The distributed-systems overlap: microservices, EDA, serverless |
| Black `#1a1a1a` | Solutions-architect (NFR) subtopics |
| Red `#bd0a0a` | Practice: AWS certification and System Design |
| Dark-blue sticky + trophy | "Transition" markers between phases |

**Why the junior band has few arrows (L02 07:30–09:30):** beginners can't use dense
standalone articles. So junior topics point to one complete course each, mostly Harvard
CS50 courses. Deeper phases switch to books, official docs, long articles and
"architecture evolution" diagram articles. He calls this the shift from baby food to solid
food (L02 10:30–12:00).

### Seniority levels and how he defines them

| Level | His definition | Where |
|---|---|---|
| Zero → junior | **Breadth (generalization).** A junior can write code, do CRUD, write SQL, version with Git, understand the web and HTTP, use a framework, build and consume APIs, and run Docker. A junior is **not** expected to write clean, well-designed code or design highly available systems. | L03 1:14:00–1:17:30; L04 00:00 |
| Junior → mid/senior | **Depth (specialization):** code quality, testing, performance, cloud, CI/CD. He groups **mid and senior as one band** on purpose. | L04 00:00–00:30; L04 1:00:00 |
| Mid vs senior | **Same topic list.** Only autonomy, depth and *time of exposure* separate them ("flight hours"). A senior learns a new stack from its docs, alone. Advice for mids: get hands-on and make lots of mistakes. | L04 1:00:30–1:05:00 |
| Programmer → architect | The "complete programmer" at the end of phase 2 is the launch point for architecture. DDD, Clean Architecture and similar topics were held back for that phase on purpose. | L04 1:05:00–1:06:30 |
| Later bands | Software architect, solutions architect, "types of architect" (named in L01/L02; covered in later lessons). | L01 01:00; L02 04:30 |

### Building a study schedule (L02 12:30–15:30)

- The board is view-only at first. **After 7 days** students get a link to duplicate it
  into their own editable board.
- On a card, Miro's side panel holds: a **start date and duration** (e.g. "Linux, one
  week"), a **status** (in progress…), **tags**, **saved links**, a **description**, and
  **checklist items**.
- Colours, fills, background and grid can be changed freely. The board doubles as a
  long-lived reference: command lists, cheat sheets, diagrams.

### His study method

- Don't binge. The roadmap compresses more than 400 h of curation, so take it slowly (L02 16:00).
- **Don't study linearly to mastery.** If a topic is stuck, move on and come back later;
  the next topic often explains the previous one (L03 1:15:30; L04 08:00, 1:04:00).
- Start long books (Clean Code and others) and keep moving through topics while you read
  them (L02 10:30; L04 08:00).
- **Learn by doing.** Install Linux and break it a couple of hundred times. Learn commands
  on demand, the way you learned Windows or Android (L03 18:30–21:00).
- **Official docs first** for tools (Git, Docker, frameworks, MongoDB, RabbitMQ, GitHub
  Actions). The maintainers have the most interest in teaching you (L03 39:30–41:00,
  1:09:30).
- English is no excuse: turn on subtitles or translate the page (L03 11:00, 29:30).
- Use an LLM as a tutor next to the docs: ask it to act as a teacher and set exercises (L03 41:00).
- For design patterns, **know which problem each pattern solves**. Don't memorize
  implementations; look them up when needed (L04 25:30–27:30).

---

## 2. Phase 1 — zero → junior (L03)

| # | Topic (his order) | Subtopics | Why it matters at this level | Resources he names | Where |
|---|---|---|---|---|---|
| 1 | How a computer works | Hardware parts (CPU, RAM, motherboard, HDD/SSD, PSU), binary, computer architecture | Without the base you become a "code writer" who doesn't know where code runs. He refers back to it later (cache, Docker, concurrency). | Harvard **CS50 "Understanding Technology"** (CS50T), hardware lecture, David J. Malan. Watch only that lecture for now; the rest is linked later. | L03 02:30–04:30, 07:30–11:00 |
| 2 | How programs run in memory | Processes in memory, what happens when you launch an app | Base for later architecture topics and for understanding your own runtime | Same CS50T lecture | L03 04:30–05:30 |
| 3 | How processors work | Thread, process, clock, CPU architecture | Prerequisite for concurrency and containers | Same CS50T lecture | L03 05:30 |
| 4 | Operating systems | The OS as the bridge between hardware and software (not "learn Windows/Mac") | "Most programmers don't know this": it sets you apart | Same CS50T lecture | L03 05:30–06:30 |
| 5 | Language architecture (compiled vs interpreted) | Interpreted (Python, JS, Ruby, PHP); bytecode + VM + JIT (Java, C#); native compile (Go, C, C++); speed consequences | Understand what your code becomes | Diagram in the image bank; a Harvard lecture on programming (Scratch, source → compiler → machine code, Python, C) | L03 12:00–15:30 |
| 6 | Linux | Terminal, everyday use | Most servers run Linux; keeps dev close to prod; WSL is no substitute | **Gustavo Guanabara** Linux playlist (Curso em Vídeo) → a 100+ command cheat sheet. Mainly: install it and break it. | L03 16:00–21:00 |
| 7 | Pick a language | Catalog: C#, Python, JS, Ruby, PHP, Java, Go, Rust, C++ | Get hired fast. **Not** Go/Rust/C++ for beginners (no junior market). **Python** recommended, or C#/Java/PHP for steadier markets. **Not JavaScript** (oversupply after the pandemic course boom). A language is a tool, not an identity. | — | L03 21:00–27:00 |
| 8 | Programming logic, algorithms & data structures, paradigms | Variables, types, conditionals, loops; procedural / functional / OO; **OO's four pillars only** (abstraction, inheritance, encapsulation, polymorphism); no SOLID or patterns yet | Algorithms and data structures come up a lot in interviews | Harvard **CS50P** (Python: functions, conditionals, loops, exceptions, libraries, unit tests, I/O); then a Harvard algorithms & data structures course (two linked, the newer a 2025 edition) | L03 27:00–30:30 |
| 9 | Databases (relational + SQL) | Start with SQLite (alternatives: MySQL, Postgres, MariaDB, Oracle); SQL; **CRUD**; relationships and cardinality (1:N); **ACID**; transactions (commit/rollback) | Comes up in interviews. ACID returns later as ACID vs BASE in distributed systems: "learn it now or come back later". | **CS50 SQL** (querying, relating, designing, writing, views, optimizing, scaling); an ACID article; a transactions article; an interactive SQL practice site (films dataset, likely SQLBolt) | L03 30:30–38:30 |
| 10 | Version control | Git; remote repositories; **GitHub** (or GitLab). (board) "Remote repositories" is its own node, with GitHub, GitLab and Bitbucket | Team work on shared code, conflict handling | **Official Git docs**; a list of useful Git commands | L03 38:30–43:00 |
| 11 | Networks & internet — web fundamentals | How the internet works, domain names, **DNS**, **URL anatomy** (scheme, authority, implicit port 80, path; URL vs URI), **HTTP** (marked red: "maybe the most important thing you'll learn"), **client–server**, web server, **HTTP cache**, TCP/IP, IP, UDP vs TCP, ports | "The most important part of everything": 99.9% of systems talk over the web, and it decides interviews | Per-subtopic articles (URL anatomy page, MDN-style); a ~51-minute Harvard lecture covering the whole column | L03 43:00–50:00 |
| 12 | Security | HTTP vs HTTPS (encryption in transit); how login works (password hashing: why not MD5, why **Argon2/Argon2id**); **authentication vs authorization**; **CORS** ("a classic interview question"); cookies, sessions, VPN, firewall | Basic hygiene, and it comes up in interviews. Get the big picture; don't go deep yet. | **Cloudflare** learning page (HTTP vs HTTPS, embedded in the board); Harvard security lecture | L03 50:00–53:30 |
| 13 | APIs & integrations | What an API is (tied to client–server); REST vs RESTful; **JSON**; HTTP methods (GET/POST/PUT/PATCH/DELETE); **status code families** (1xx–5xx); **HATEOAS** (links instead of bloated nested payloads); **pagination, filtering/sorting, API versioning** (v1→v2 so you don't break consumers). Optional, for experienced devs: **gRPC, GraphQL, HTTP/3 (QUIC over UDP)** | Interview staple. His own first interview question was GET vs POST. | Status-code reference table; HATEOAS example (TreinaWeb API); "week 5" of a Harvard course for the whole column | L03 53:30–1:03:30 |
| 14 | MVC framework (+ ORM) | Pick per language: NestJS (JS), Laravel (PHP), Spring Boot (Java), Flask/Django (Python); ORM. (board) The framework list also has Symfony, Ruby on Rails and ASP.NET | Learn it **after** the fundamentals: a framework hides SQL, HTTP and transactions, and you get "lazy" and fail interviews. With fundamentals you master it quickly. | Harvard **CS50W** (Python + JavaScript, Django); otherwise the framework's own docs (he praises Laravel's docs while preferring Symfony's approach) | L03 1:04:00–1:10:00 |
| 15 | Docker | Containerization concepts (how a container "fools" the OS into thinking it runs alone, which needs topics 1–4); image, volume, network, Dockerfile, Compose, registry. (board) Also a "basic commands" card; registry has no card | Ends "works on my machine"; brings dev close to prod; team work | **Official Docker docs**: Get Started → Docker Concepts → The Basics (videos) | L03 1:10:00–1:13:30 |
| 🏆 | Junior checkpoint | What a junior can now do (see §1) | Don't chase perfection, SOLID or Clean Architecture yet | — | L03 1:13:30–1:18:00 |

## 3. Phase 2 — junior → mid/senior (L04)

| # | Topic (his order) | Subtopics | Why it matters at this level | Resources he names | Where |
|---|---|---|---|---|---|
| 1 | More databases: NoSQL | Types: document, **key-value**, **graph**, **search engine**… Only the overview, plus MongoDB hands-on (connection → database → collections) | Know there's more than "Mongo". Learning it should take about two days by now. | A NoSQL-types overview page; **official MongoDB docs** (PyMongo / Motor drivers) | L04 02:30–05:00 |
| 2 | Clean Code principles | Boy-scout rule; small classes, methods and files; comment only when needed; meaningful names; formatting and style; **avoid premature abstraction**; refactor continuously. (board) Also: be consistent; minimise cyclomatic complexity; prefer exceptions to error-code returns; avoid passing booleans and nulls; pure functions; what unit tests are | Moving up in seniority means delivering quality. Held back from juniors on purpose. | ***Clean Code*** (Robert C. Martin), Portuguese edition *Código Limpo*: "practically mandatory". Start it and keep going. | L04 05:00–10:00 |
| 3 | Advanced OO | **SOLID** (SRP, OCP, DIP leads into Clean Architecture); **Object Calisthenics** (9 rules: no `else`, one indentation level, first-class collections, wrap primitives…). (board) All five SOLID principles (SRP, OCP, LSP, ISP, DIP) have their own card and video. The full Calisthenics list: one indentation level, no `else`, wrap primitives, first-class collections, one dot per line, don't abbreviate, small classes (≤ 50 lines), at most two instance variables, no getters/setters | OO underpins DDD, Clean Architecture and modular monoliths later | His own YouTube playlists (SOLID; Object Calisthenics) | L04 10:00–14:00 |
| 4 | Code-quality principles | **DRY** (his example: a duplicated CNPJ validator when the CNPJ format changes), **KISS**, **YAGNI** (premature optimization) | A "regulating valve" against over-engineering right after learning SOLID and patterns. Keep quality high, but perfect code doesn't exist. | His video; ***The Pragmatic Programmer*** (one of his top picks; also covers the Law of Demeter) | L04 14:00–19:30 |
| 5 | Automated tests | **Test pyramid**: unit / integration / functional. Time split for a first pass: **80% unit, 15% integration, 5% functional**. Use the language's xUnit tool (PHPUnit, JUnit…). | Interviews and take-home tests. He attributes to Kent Beck: code without tests can't be called clean. | **Martin Fowler's test-pyramid article**; the test framework's docs | L04 19:30–21:30 |
| 6 | Design patterns | Creational / structural / behavioral: Observer, State, Facade, Strategy (a pile of `if`s that breaks OCP, fixed by polymorphism), Proxy, Chain of Responsibility, Builder (complex constructors), Factory; **Singleton as an anti-pattern** (multithreading, unit tests). (board) The full GoF catalogue in three columns. Creational: Singleton, Simple Factory, Factory Method, Abstract Factory, Builder, Prototype. Structural: Decorator, Facade, Proxy, Adapter, Flyweight, Bridge, Composite. Behavioural: Observer, State, Strategy, Chain of Responsibility, Command, Iterator, Mediator, Memento, Visitor, Template Method. (The board's "structural" and "behavioural" column headers look swapped; Template Method sits in the structural column.) | The edge in a "vibe-coding" market. Know the problem each one solves; don't memorize. | His YouTube patterns playlist; **Refactoring Guru** (catalog with examples per language) | L04 21:30–27:30, 32:30–33:00 |
| 7 | Refactoring techniques | **Technical debt** (causes: business pressure, missing tests, missing docs…); **code smells**; composing methods; organizing data; simplifying conditionals; simplifying method calls | About 90% of your career is legacy code. This is what puts you above average. | ***Refactoring*** (Martin Fowler); **Refactoring Guru** (tech debt, smells, techniques) | L04 27:30–31:00 |
| 8 | Optimization & performance | **Cache-aside pattern** (RAM vs persistent ACID store; be careful what you cache) | Clean code isn't enough. Prod apps must perform. Here the phase-1 "how memory works" topic pays off. | His cache-aside video; **Microsoft docs, cache-aside pattern**; a no-cache vs cache-aside diagram | L04 34:30–37:30 |
| 8b | ↳ Async jobs | Accept the request, publish to a queue, answer at once ("received, we'll confirm"); background workers consume (payment checkout, heavy report → email). Messaging returns later for event-driven architecture. | "A mid/senior must know this"; comes up in most interviews | A complete article on message queues (sync vs async); **RabbitMQ official docs** (Get Started); mentions **Kafka** (more advanced) and **AWS SQS**; sync vs async diagram | L04 37:30–45:00 |
| 8c | ↳ Concurrency & parallelism | Use your language's support | Easy if you learned threads and processes in phase 1 | One long article | L04 45:00–46:00 |
| 8d | ↳ SQL tuning | Query optimization; **the N+1 problem** (query per row in a loop, fixed with a JOIN and proper FKs) | "N+1 knocks candidates out of interviews" | **GeeksforGeeks** SQL-tuning article; Python N+1 example | L04 46:00–49:30 |
| 8e | ↳ CDN | Serving static assets from the edge | Performance | **Cloudflare** docs and video | L04 49:30–50:00 |
| 9 | Cloud provider basics | What the cloud is; **on-prem vs cloud cost** (capex, energy, maintenance vs pay-per-use; sometimes cloud costs more); cross-provider service map (VM: EC2 / Azure VM / Compute Engine; SQL: RDS; object storage: S3 / Blob Storage / Cloud Storage; queues: SQS / Azure Storage Queue / Pub/Sub) | Asked a lot in interviews; cloud makes things easier, not harder | A comparison table of AWS/Azure/GCP services; **AWS Certified Cloud Practitioner** (exam guide; he passed after about 14 days of study; free vouchers are around); **AWS Skill Builder** courses and practice exams | L04 50:00–56:30 |
| 10 | CI/CD pipelines | CI vs continuous delivery vs continuous deployment. Push → test → build → Docker image → registry → deploy to EC2. (board) Tool cards: GitHub Actions, GitLab CI, Azure DevOps Pipelines, Jenkins | Automate integration and deploy | **GeeksforGeeks** CI/CD article; **GitHub Actions official docs** (quickstart, workflow templates) | L04 56:30–1:00:00 |
| 🏆 | "Complete programmer" checkpoint | Mid vs senior = depth and exposure. Mids should push hardest on optimization & performance. | Next: the move to architect (DDD, Clean Architecture, etc.) | — | L04 1:00:00–1:06:30 |

---

## 4. His principles about learning and career (our words)

- **Fundamentals before abstractions.** Hardware/OS → language → SQL → HTTP → *then*
  frameworks. Abstractions hide exactly what interviews and production failures test.
- **Everything is connected, and the roadmap is ordered for that.** Early topics come back:
  memory → cache, threads → concurrency, processes/OS → containers, ACID → ACID vs BASE,
  relationships → N+1 fix, polymorphism → Strategy.
- **Phase 1 is breadth, phase 2 is depth.** Code quality is withheld from juniors on
  purpose; overload kills progress.
- **Seniority = autonomy + depth + exposure time**, not a longer topic list. Seniors learn
  new stacks from docs on their own. Mids should take on real problems and make mistakes.
- **Anti-over-engineering is taught next to patterns.** KISS and YAGNI sit right before
  design patterns so the new tools don't get applied everywhere.
- **Tools aren't identities.** Pick languages by market supply and demand. (He made good
  money with PHP using OO, DDD and Clean Architecture.)
- **Pragmatic about the market.** Interview hot spots are flagged throughout: GET vs POST,
  ACID, CORS, REST, status codes, HATEOAS, unit tests, N+1, async jobs, cloud.
- **Docs are the best teacher for tools.** Curated courses are for fundamentals only.
- **Legacy is the norm.** Refactoring and tech-debt literacy beat greenfield skills.
- **It's a marathon, not a sprint:** pace yourself and protect your mental health (L04 56:00).

---

## 5. Relevance to our system-design course

### Mapping his topics → our modules

| Our module | His topics that feed it | Coverage |
|---|---|---|
| M0 How to think in systems | "Everything connects" framing; fundamentals before abstractions; KISS/YAGNI as an anti-over-engineering stance | Mindset only |
| M1 Technical base | P1 #1–4 (hardware, memory, CPU, OS), #11 (internet, DNS, URL, HTTP, client–server, TCP/UDP, ports, HTTP cache), #13 (HTTP methods, status codes, JSON), #9 (SQL/ACID basics) | **Strong**. His phase 1 is essentially our M1 prerequisites. |
| M2 Requirements & estimates | — | None in L01–04 (L02/S2 say it comes in the architect phase) |
| M3 Performance & reliability | P2 #8 cache-aside, #8b async jobs (load relief), #8d SQL tuning / N+1, #8e CDN; P1 HTTP cache | Partial: performance techniques, no reliability/SLO/percentile measurement yet |
| M4 Data models & storage | P1 #9 relational, CRUD, cardinality; P2 #1 NoSQL types (document, KV, graph, search); SQL tuning | Partial (overview level) |
| M5 Evolution / encoding | P1 #13 JSON, **API versioning** (v1/v2), HATEOAS; gRPC/GraphQL mentioned | Partial (API-level evolution only) |
| M6 Replication & partitioning | Board subtopic "data replication" (failover, redundancy) shown as an example in L02 08:30; content later | Not yet |
| M7 Transactions, consistency, consensus | P1 #9 ACID + transactions (commit/rollback); ACID vs BASE teased for later; P2 #8c concurrency | Foundation only |
| M8 Derived data, batch, stream, events | P2 #8b queues (RabbitMQ, Kafka, SQS, Pub/Sub); event-driven architecture teased for later | Partial (queue-as-load-relief only) |
| M9 End-to-end system designs | His running examples: e-commerce checkout with async payment; Mercado Livre pagination; report generation → email | Example seeds |
| M10 Capstone / ADR | — | None |

### Gaps — topics he covers that our curriculum lacks (important)

| Gap | His coverage | Why it matters for system design | Suggested home |
|---|---|---|---|
| **G1 API design** | REST/RESTful, resources, HATEOAS, pagination, filtering/sorting, versioning, gRPC/GraphQL/HTTP3 | Every system-design interview defines an API. Pagination and versioning are design decisions. | New M1 subsection or M2 "interface definition" step; versioning → M5 |
| **G2 Security basics** | HTTPS/TLS, password hashing (Argon2id vs MD5), authn vs authz, CORS, cookies/sessions, VPN, firewall | Auth and trust boundaries show up in every design; absent from all modules | New cross-cutting module or an M1/M9 checklist item |
| **G3 Cloud & cost** | Managed-service map across AWS/Azure/GCP; on-prem vs cloud cost model | Turns boxes into real components and makes cost a design trade-off | M2 (cost estimates) + M9 (component choice) |
| **G4 Deployment & delivery** | Docker/containers, CI/CD pipelines, registry → deploy | How a design reaches prod; rollout affects evolution and reliability | M3 (reliability) or M5 (evolution: rolling deploys) |
| **G5 OS / concurrency fundamentals** | Processes, threads, clock, memory; concurrency vs parallelism | Underlies latency, thread pools, connection limits, why caches are fast | M1 extension |
| **G6 Caching as a pattern** | Cache-aside, what to cache, HTTP cache, CDN | Our modules mention latency but no module names caching strategies explicitly | M3 (make explicit: cache-aside, write-through, invalidation, CDN) |
| **G7 Async processing / queues as a request-path tool** | Accept-then-process, background workers, broker choice | M8 frames events as derived data. The *request-path* use (load shedding, 202 Accepted) is missing. | M3 or M8 opening |
| **G8 Testing strategy** | Test pyramid, 80/15/5 | Testability of a design; less central to system design | Optional appendix |
| **G9 Code-level design** | Clean Code, SOLID, Object Calisthenics, DRY/KISS/YAGNI, GoF patterns, refactoring, tech debt | Out of scope for system design, but **tech debt** and **YAGNI / over-engineering** belong in M0/M10 trade-off thinking | M0 (YAGNI/KISS), M10 (tech debt in ADRs) |
| **G10 Search engines / graph DBs as stores** | Listed as NoSQL types | M4 should cover the store taxonomy, including search indexes | M4 |

---

## 6. Open questions / needs the board to confirm

1. **Exact subtopic lists per node.** **Resolved (board):** the board's subtopic cards are
   folded into the §2/§3 tables, marked "(board)". Phase-1 web fundamentals and security
   match what he talked through. The web column has **no** TCP/IP, UDP or ports cards;
   those came only from the audio. Phase-2 Clean Code, Object Calisthenics, SOLID, the
   GoF catalogue and the CI/CD tools carry more cards than the lesson mentions.
2. **Exact Harvard course per node.** **Resolved (board):**
   - Fundamentals node (hardware, memory, CPU, OS): CS50 for Technology 2017, week 1
     (<https://cs50.harvard.edu/technology/2017/weeks/1/>).
   - Compiled vs interpreted: **CS50 for Business 2017, week 2**
     (<https://cs50.harvard.edu/business/2017/weeks/2/>), plus the image-bank diagram.
   - Pick a language: CS50P (<https://cs50.harvard.edu/python/>).
   - Algorithms & data structures: **CS50x** (<https://cs50.harvard.edu/x/>). The board
     links only this one; the "2025" he mentions is CS50x's current edition. **Still
     open:** the second algorithms course he spoke of has no board link.
   - Web fundamentals (the ~51-min lecture): CS50 for Technology 2017, week 2.
   - Security: CS50 for Technology 2017, week 4.
   - APIs ("week 5"): **CS50 for Technology 2017, week 5**, not CS50W or CS50x.
   - MVC: CS50W (<https://cs50.harvard.edu/web/>). SQL: CS50 SQL 2024.
3. **Colour legend.** **Resolved (board):** see the legend under §1 "Board structure".
   Junior "green" is the teal of the phase-1 subtopics; phase 2 is light blue. Transition
   markers (dark-blue sticky + trophy) sit after MVC/Docker (phase 1 → 2), after CI/CD and
   performance (phase 2 → architecture), and after serverless (software → solutions trail).
4. **Phase-2 subtopic arrows.** **Resolved (board):** cache-aside, async jobs, concurrency
   & parallelism, SQL optimisation and CDN are light-blue **subtopic cards** connected to
   the single "Optimization & Performance" node. None is its own node, so the 8b–8e
   nesting in §3 is correct.
5. **ACID, transactions, NoSQL-types, message-queue and concurrency articles.**
   **Resolved (board):**
   - ACID: GeeksforGeeks, "ACID properties in DBMS".
   - Transactions: GeeksforGeeks, "Transaction in DBMS".
   - NoSQL types: AWS whitepaper *Choosing an AWS NoSQL database*, section "Types of NoSQL
     databases".
   - Async jobs / queues: Hookdeck's Medium article "An introduction to asynchronous
     processing and message queues"; RabbitMQ docs and tutorials sit in the bank.
   - Concurrency: Oxylabs blog, "Concurrency vs parallelism".
   - Also linked: GeeksforGeeks "SQL performance tuning", a LinkAPI Medium article on the
     N+1 problem, Microsoft Learn "Cache-Aside pattern", Cloudflare "What is a CDN",
     GeeksforGeeks "What is CI/CD", Martin Fowler "The Practical Test Pyramid",
     Refactoring Guru (patterns, smells, tech debt, technique groups), and the AWS Cloud
     Practitioner certification page and exam guide.
6. **SQL practice tool.** **Resolved (board):** SQLBolt (<https://sqlbolt.com>), linked
   from the database-choice cards and the "complete trainings" frame.
7. **Board content not yet covered.** **Resolved (board):** the image bank holds four
   diagrams: compiled vs interpreted, the N+1 problem, no cache vs cache-aside, and
   without vs with async processing (via a RabbitMQ queue). Other diagrams sit inline next
   to their nodes, not in the bank. The bottom "blogs and people" column is mapped in
   part 2 §5.
8. **Architect-phase nodes glimpsed in L02.** **Resolved (board):** data replication =
   the "Database Replication" card under scalability → "database & read strategy";
   ACID vs BASE sits under data consistency; DDD, layered/Clean Architecture, modular
   monolith, microservices, EDA and serverless form the software-architect trail; cloud
   shows up as the AWS Solutions Architect certification; scalability is an NFR column.
   Part 2 §6 maps them against M6–M8.
