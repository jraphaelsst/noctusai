# Database selection — choose by required behavior, per bounded context

> **Rule.** A data store is chosen per bounded context, by the behavior each **operation**
> needs when the network fails (PA vs PC) and when it doesn't (EL vs EC), plus its access
> pattern and its measured load. Data shape ("relational vs NoSQL") alone is never the
> reason. Today the default is our one Supabase Postgres. A second store is a one-way door:
> it needs a measured trigger and a decision record. Owned by `architect`.
>
> Written 2026-12-05 from the owner's system-design study, checked against the public
> sources in §8 (Abadi 2012, Kleppmann, vendor documentation).

## 1. Vocabulary (precise versions)

- **CAP:** during a network partition, a replicated store either refuses some requests
  (stays **C**onsistent, i.e. linearizable) or answers with possibly stale data (stays
  **A**vailable). Partitions are not optional, so "CA" is not a choice for a distributed
  system, and "pick 2 of 3" is the wrong reading.
- **PACELC (Abadi, 2012):** if **P**artition, choose **A** or **C**; **E**lse, choose
  **L**atency or **C**onsistency. The ELC half applies every day: each synchronous copy adds
  write latency.
- **Classify the configuration, not the product.** The same Postgres is PC/EC when reads go
  to the primary, and PA/EL for reads routed to an async replica. Cassandra at ONE is PA/EL;
  at QUORUM reads plus QUORUM writes it overlaps quorums, but it is still last-write-wins
  by timestamp unless you use lightweight transactions.
- **The C in CAP ≠ the C in ACID.** CAP's C is about replicas agreeing, ACID's C is about
  invariants holding.

## 2. The procedure (run it per bounded context)

1. **Name the context and its operations.** Take them from the Event Storming / context map
   (`architecture-craft-canon.md` §8). One row per command and per query.
2. **Mark each operation's consistency need:**
   - **Strong:** money, stock or slot reservation, permission/authorization, "may this
     transition happen", uniqueness. A stale read here is a bug.
   - **Read-your-writes:** the author must see their own change at once; others may lag.
   - **Eventual:** feeds, counters, likes, dashboards, search, recommendations, analytics.
3. **Write the access pattern:** point lookups by key · relational joins and ad-hoc filters ·
   append-only time-ordered · full-text or vector search · large scans and aggregates (OLAP).
4. **Size it with peaks** (back-of-the-envelope): reads/s and writes/s at peak, data volume
   at 1 and 3 years, latency target (p95/p99), regions. No numbers means no new store.
5. **Pick the PACELC class per operation group,** then the store whose **default** matches.
   Bending a store against its grain needs a documented, supported mechanism (step 6).
6. **Read the store's mechanism** (WAL streaming, Raft, Paxos, quorum, Sentinel). Answer:
   what happens to an acknowledged write on failover? How are conflicts resolved? Can
   consistency be set per operation? If yes, set it per operation (balance strict, profile
   relaxed) before adding a second store. Primer: §3b.
7. **Price the operations:** managed vs self-hosted, backups and point-in-time recovery,
   upgrades, LGPD erasure by subject, RLS/tenancy, and who on the team can run it.
8. **Record it** (one-way door): an ADR block (`architecture-craft-canon.md` §3) with
   drivers = the steps 2–4 table, ≥2 options, the PACELC class chosen, what we give up, a
   fitness function (§6) and a revisit trigger.

## 3. Map of common needs → store family

| Need | Default family | Examples | Watch out |
|---|---|---|---|
| Transactions, joins, money, permissions, event store (E1/E2) | Relational, single primary | **Postgres (Supabase) — our default** | Replica reads are stale; shard only with a tool (Citus) or a distributed SQL engine |
| Relational + multi-region writes + strong consistency | Distributed SQL (Raft/Paxos) | CockroachDB, YugabyteDB, Spanner | Write latency across regions; cost |
| Massive write throughput, key-based access, always-on | Wide-column, leaderless | Cassandra, ScyllaDB | Model per query; LWW conflicts; no joins |
| Flexible documents, per-entity aggregates | Document, leader-based | MongoDB | Cross-document invariants; read/write concern settings |
| Key-value at scale, serverless | Managed KV | DynamoDB | `ConsistentRead` per read; access-pattern-first design |
| Cache, rate limits, ephemeral locks | In-memory | Redis | Async replication loses writes on failover; never the system of record |
| Analytics and aggregates over many rows | Columnar OLAP | ClickHouse, BigQuery | Not for OLTP; fed by CDC or the outbox |
| Search / vectors | Derived index | Postgres FTS/pgvector first, then a search engine | Derived data: rebuildable from the source |
| Deep relationship traversal (fraud rings, social graph) | Graph | Recursive SQL first, then Neo4j | A second store for a few hops is rarely worth it |
| Cluster configuration, leader election | Coordination | etcd | Not an application database |

### 3a. Examples by kind of app (start here, then run §2)

**Examples, never a lookup rule:** one app spans several rows (a shop has orders, carts and search). "At
scale" applies only with the numbers of step 4; "ours" is the answer until then.

| App or data | Need | At scale | Ours |
|---|---|---|---|
| Bank, fintech, payments, balances | consistent always | CockroachDB, Spanner, Postgres | Postgres, primary |
| Stock, orders, prices, bookings | consistent always | CockroachDB, Postgres | Postgres, conditional write |
| Typical web app, ERP, CRM, CMS, SaaS | relations + consistency | Postgres | Postgres |
| Catalog with attributes that vary | flexible fields | MongoDB; Cassandra if global | Postgres `jsonb` |
| Cart, profile, history by key | available + fast | DynamoDB | Postgres |
| Likes, comments, feed | available + fast | Cassandra, ScyllaDB | Postgres |
| Sensors, time series, telemetry, clicks | massive writes | Cassandra, ScyllaDB | Postgres, time-partitioned |
| Leaderboard, session, rate limit, cache | fast, losable | Redis, DynamoDB | Redis, never the record |
| Text search, log search | derived copy | Elasticsearch | Postgres full-text (`KB § PATTERNS/backend/postgres-search.md`) |
| Fraud, recommendation, social graph | relationships | Neo4j | recursive SQL, pgvector |
| Reports and analytics | large scans | ClickHouse, BigQuery | rollup/projection in Postgres |
| Photos, videos, files | bytes | object storage + CDN | Supabase Storage, metadata in Postgres |

Worked contrast, likes vs balance: `KB § PATTERNS/architect/system-design-casebook.md` §6.

### 3b. Replication mechanisms in one line each

The question for any store: *if the machine that confirmed my write dies now, is the write still there?*

| Mechanism | How | Consequence |
|---|---|---|
| WAL streaming (Postgres) | primary ships its log to standbys; async by default | async failover can lose the last writes; `synchronous_commit` is set per transaction |
| Quorum (Cassandra, Riak) | any copy accepts; R + W > copies makes reads overlap writes | still last-write-wins: one of two concurrent updates is lost |
| Raft / Paxos (CockroachDB, Spanner, etcd) | an elected leader; a majority confirms | safe failover; every write waits for a majority |
| Async + failover (Redis Sentinel) | replica promoted when the primary dies | confirmed writes can be lost |

### 3c. If a shard key is ever needed

Last rung of the ladder only. Key = high cardinality, present on most tables, keeps one owner's rows together, spreads load by
**behaviour** rather than row count (by date, every write hits the newest shard). For us that is `org_id`. Route by a
deterministic hash, generate ids outside the database, plan resharding, give a celebrity tenant its own silo. Small lookup
tables have one owner copy, replicated outward.

## 4. Rules that hold whatever the store

1. **Decisions read the source of truth.** Anything that authorizes money, stock, slots or
   permissions reads the primary inside the writing transaction (`SELECT … FOR UPDATE` or a
   conditional update), never a replica, cache or projection (EOA §5 rule 9).
2. **Replica reads are opt-in per query** and carry read-your-writes routing for the author
   (stick to the primary for N seconds after a write, or compare the LSN).
3. **A second store is fed by events, never by dual-write.** Use the transactional outbox
   or CDC from the primary. The new store is derived data and can be rebuilt.
4. **Never pick a distributed database without the numbers that need it.** Postgres on one
   primary handles far more than our load. Walk the one scaling ladder first, in its order:
   `KB § PATTERNS/architect/architecture-craft-canon.md` §11.
5. **Shared database ≠ shared model.** Bounded contexts stay separate by schema + seam
   inside one Postgres until a measured trigger moves one out (`architecture-craft-canon.md`
   §8; products already read only their own schema + `public`).

## 5. NoctusAI defaults and triggers (2026-12-05)

| Context type | Store now | Move only when (measured) |
|---|---|---|
| Money, billing, contracts, sale-process streams, permissions, agent state | Supabase Postgres, primary reads | Never off a PC/EC store. Scale up, then partition. |
| Append-only events (`*_events`, `es_events`), messages, logs | Same Postgres, time-partitioned when large | Table > ~100M rows or write p95 over budget for 7 days |
| Dashboards, reports, cross-product analytics | Postgres SQL aggregates | Report p95 > 2 s with indexes ⇒ a rollup/projection first (`KB § PATTERNS/architect/measurement-by-design.md` §3); still slow ⇒ a columnar store fed by the outbox |
| Read-heavy screens | Primary | Primary CPU > 70% sustained with indexes, cache and query tuning done (ladder rungs 1–4) ⇒ a read replica + read-your-writes routing |
| Search / semantic | Postgres FTS / pgvector | Relevance or latency measured insufficient |
| A context that must run in another region or survive a full-region outage | — | Owner decision + ADR; consider distributed SQL |

Each trigger is read from `noctus.dev.latency_report` / Supabase metrics, never from a
feeling.

## 6. Fitness functions

- Every new datastore appears in `KB § 05-INFRASTRUCTURE.md` with its ADR link.
- Money and permission reads touching a replica or cache are a review finding (EOA rule 9).
- A store fed by dual-write (app writes both) is a review finding: it must use the outbox
  or CDC.

## 7. Anti-patterns

"We need NoSQL because it's faster." · Choosing by the brand's marketing class instead of
the configuration. · Calling one Postgres "CA". · Read replicas added without a stale-read
plan. · Splitting the database before splitting the model. · Redis as the record for
anything that must not be lost. · A distributed DB for 35 writes/s.

## 8. Sources

- Daniel Abadi, "Consistency Tradeoffs in Modern Distributed Database System Design",
  IEEE Computer, 2012 (PACELC).
- Martin Kleppmann, *Designing Data-Intensive Applications*, ch. 5, 7, 9; and "Please
  stop calling databases CP or AP" (2015).
- Eric Brewer, "Spanner, TrueTime and the CAP Theorem" (Google, 2017).
- Cassandra docs (consistency levels, lightweight transactions); MongoDB docs (read and
  write concern); DynamoDB docs (`ConsistentRead`); Redis docs (replication, Sentinel).
- Engineering blogs on partitioned Postgres: Instagram (2012), Notion (2021), Figma (2024).
