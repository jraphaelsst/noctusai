# S2 — the expert's (E1) DDIA review video: synthesis

Source: S2 in `../00-sources/SOURCES.md`. Our synthesis, not a transcript.

**What the video is:** a review of *Designing Data-Intensive Applications* (S1) plus an
ad for his course (S3). It has little methodology of its own; its value is the framing
of the beginner→architect shift and a map of the book.

## The beginner→architect shift (the ideas worth keeping)

| # | Idea | The beginner's view it replaces |
|---|---|---|
| K1 | **An application is a data system.** Data comes in, is processed, stored, queried, transformed and sent on to produce more data. | "An app is screens, endpoints, controllers, services, tables." |
| K2 | **Architecture is behavior over time:** how the system behaves as it grows, when it fails, under pressure, and as it evolves without becoming unmaintainable. | "Architecture is the diagram." |
| K3 | **Scalability is a property of a system under a specific load, not a tool.** Ask "scale *what*?": concurrent users, requests per second, stored volume, open DB connections. Each needs different techniques. | "Scaling = load balancer + replicas." |
| K4 | **Architecture starts with questions, not technology.** How many users? Reads and writes per day? Data volume? Acceptable latency? The answers become the functional and non-functional requirements. | "Start by drawing boxes." (His named interview anti-pattern.) |
| K5 | **Measure:** throughput, latency (average vs percentiles: p95, p99), back-of-the-envelope estimates, where bottlenecks form. | "It feels fast." |
| K6 | **Architecture is choosing which pain you accept.** More consistency may cost availability; lower latency may cost temporary consistency; global distribution costs operational complexity. | "Which DB / architecture / tech is the best?" |
| K7 | **Every pattern needs a "based on what?"** Microservices, event-driven, CQRS are answers to specific problems, not defaults. | "Let's use microservices." |
| K8 | **Big companies' "weird" decisions solve problems you haven't met yet.** | "Why did they overcomplicate it?" |
| K9 | **Source data vs derived data.** Source data is born in the transactional part (an order created, a payment approved, a click). Derived data is copied, aggregated, enriched and projected from it (sales reports, anti-fraud, recommendations, dashboards). A large system is a living organism of data in motion. | "One app on top of one database." |

## The book map (DDIA, 1st edition), as he presents it

| Part | Chapters | Core question |
|---|---|---|
| I. Foundations of Data Systems | 1 Reliable, Scalable and Maintainable Applications · 2 Data Models and Query Languages · 3 Storage and Retrieval · 4 Encoding and Evolution | How does one well-built data system work, on one machine? |
| II. Distributed Data | 5 Replication · 6 Partitioning · 7 Transactions · 8 The Trouble with Distributed Systems · 9 Consistency and Consensus | What happens when one machine, or one database, is no longer enough? |
| III. Derived Data | 10 Batch Processing · 11 Stream Processing · 12 The Future of Data Systems | What happens when data generates more data? |

Concepts he flags inside: data models (relational, document, column, graph) and which
problem each solves; indexes and on-disk storage; sync vs async replication; quorum;
Raft; CAP and PACELC; sharding; distributed transactions; race conditions; ACID as a
*problem* to understand, not an interview answer; batch; stream; Kafka, pub/sub, event
logs; event-driven architecture.

## Links to NoctusAI (already practiced, not yet named)

- K9 (source vs derived data) is what noc's **Event-Oriented Architecture** and
  **measurement-by-design** rules already do: every state change records an immutable
  event, and reports and metrics are derived from it. DDIA Part III gives the vocabulary
  and the trade-offs behind it.
- K5 maps to noc's `latency_report` and the `noc-fast-responses` p95 budget.

## Methodology candidates (to formalize in `../02-methodologies/`)

1. **Requirements-first intake:** the K4 question list as a mandatory first step of any design.
2. **"Scale what?" load profile:** K3 as a template naming the load parameters before any scaling proposal.
3. **Trade-off record:** K6/K7 as a required "what we give up" section in every ADR.
