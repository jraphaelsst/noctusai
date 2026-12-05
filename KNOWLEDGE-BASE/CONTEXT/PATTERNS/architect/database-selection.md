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
   consistency be set per operation?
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

## 4. Rules that hold whatever the store

1. **Decisions read the source of truth.** Anything that authorizes money, stock, slots or
   permissions reads the primary inside the writing transaction (`SELECT … FOR UPDATE` or a
   conditional update), never a replica, cache or projection (EOA §5 rule 9).
2. **Replica reads are opt-in per query** and carry read-your-writes routing for the author
   (stick to the primary for N seconds after a write, or compare the LSN).
3. **A second store is fed by events, never by dual-write.** Use the transactional outbox
   or CDC from the primary. The new store is derived data and can be rebuilt.
4. **Never pick a distributed database without the numbers that need it.** Postgres on one
   primary handles far more than our load. Vertical scale, indexes, partitioning and replicas
   come first.
5. **Shared database ≠ shared model.** Bounded contexts stay separate by schema + seam
   inside one Postgres until a measured trigger moves one out (`architecture-craft-canon.md`
   §8; products already read only their own schema + `public`).

## 5. NoctusAI defaults and triggers (2026-12-05)

| Context type | Store now | Move only when (measured) |
|---|---|---|
| Money, billing, contracts, sale-process streams, permissions, agent state | Supabase Postgres, primary reads | Never off a PC/EC store. Scale up, then partition. |
| Append-only events (`*_events`, `es_events`), messages, logs | Same Postgres, time-partitioned when large | Table > ~100M rows or write p95 over budget for 7 days |
| Dashboards, reports, cross-product analytics | Postgres SQL aggregates | Report p95 > 2 s on SQL with indexes ⇒ a columnar store fed by the outbox |
| Read-heavy screens | Primary | Primary CPU > 70% sustained with indexes done ⇒ a read replica + read-your-writes routing |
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
