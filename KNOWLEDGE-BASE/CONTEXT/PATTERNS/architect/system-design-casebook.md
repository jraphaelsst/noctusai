# System design casebook — worked designs, and what transfers to us

> **Rule.** Before designing a feature that uploads large files, syncs, reserves scarce stock, pushes live
> updates, generates short ids or feeds many readers, read the matching case: take its **mechanism**, not its
> scale. Process: `KB § PATTERNS/architect/system-design-process.md`. Owned by `architect`.
>
> Written 2026-12-07, our synthesis with the corrections already applied. Products are named as exercises;
> these are not descriptions of how those companies work.

## 0. Find the case

| Feature you are designing | Case | Mechanism to take |
|---|---|---|
| large upload, video/photo processing | §1 video platform | bytes direct to storage, explicit states, async processing |
| files on several devices, offline client, change feed | §2 file sync | server-issued cursor, tombstones, resumable upload |
| tracked or public links, public codes | §3 short link | random code + UNIQUE + retry; 302 to count clicks |
| booking, seat, slot, stock, licence | §4 ticket sale | hold with expiry + conditional write; admission sized to the stock |
| dashboard or chat that updates itself | §5 live score | store facts, derive state; snapshot + stream of full state |
| money vs likes in one app | §6 bank vs social | consistency per operation |
| flow across modules (order, payment, invoice) | §7 order flow | react to the precondition; saga step classes |

## 1. Video platform (YouTube exercise)

**Requirements.** Upload a video; watch it. 1 M uploads/day, up to 256 GB each; 100 M daily users × 5 videos =
500 M views/day (5,787/s on average); first pixels in about 400 ms on a weak network.

**The difficulty:** huge uploads, and instant playback. User CRUD is out of scope.

**Entities.** User · VideoMetadata (database: title, size, status, manifest URL) · Video bytes (object storage).
**API.** `POST /videos` (metadata only) → signed part URLs; `GET /watch?v=` → metadata + manifest URL.

| Version | It breaks because | Next |
|---|---|---|
| A · base64 file inside JSON | +33% size, whole file in memory, request-size limit (413) | B |
| B · stream the file through the API | one request open for hours; a drop restarts everything | C |
| C · API signs; browser sends parts **direct to object storage** | upload solved; playing the raw file is slow on a weak network | D |
| D · **transcode** to 2–6 s segments per resolution + a manifest; player picks quality per segment | every segment read hits storage | E |
| E · **CDN** in front of storage | one region, one API server | F |
| F · replicas, managed database, closer regions | — | |

**Write flow.** metadata saved as `pending` → parts uploaded → server confirms completion (`uploaded`) → job
transcodes (`processing`) → `ready` or `failed`. **Read flow.** metadata → manifest from CDN → segments →
quality adapts at each segment boundary.

**Corrections and gaps to design for.** Part size = max(5 MiB, size ÷ 10,000): S3 allows at most 10,000 parts, so
256 GB needs about 26 MB parts. Storage events may repeat: the job is idempotent. `failed` and abandoned uploads
need a state and a clean-up. The dominant number is **egress** (about 5 Tbps under 5 min/view at 3 Mbps), which is
why the CDN is mandatory.

**For us.** Take: metadata/bytes split, states as an E1 log, jobs organ for processing, CDN on immutable paths.
Skip: own adaptive streaming, wide-column store. Multi-GB browser-direct upload is a seed organ change
(`KB § PATTERNS/backend/backend-craft-canon.md` §4.8).

## 2. File sync (Google Drive exercise)

**Requirements.** Upload, download, sync both ways. About 150 TB/day, 35 writes/s: **Postgres is enough**, whatever
the storage volume.

| Version | It breaks because | Next |
|---|---|---|
| A · upload through the server | size, load, no resume | B |
| B · signed multipart to storage; list uploaded parts to **resume** | other devices do not know | C |
| C · device agent watches local files, reuses the upload flow | changes from the cloud do not arrive | D |
| D · agent asks `GET /changes?after=<cursor>` | — | |

**Corrections and gaps.** The cursor is **server-issued and monotonic**, never a client or file timestamp: a date set
while the upload is pending loses changes. Deletions are tombstone events. The storage key is an immutable id,
never `folder/filename` (a same-named file would overwrite). Decide: edit conflicts, the agent re-uploading what
it just downloaded, quota, ownership check on every file. Count the polling: 10 M agents every 30 s is 333,000
requests/s, far above the 35 writes/s.

**For us.** Event tables are already a change feed (EOA §5a). Take the cursor and immutable keys.

## 3. Short link (URL shortener exercise)

**Requirements.** Shorten; redirect; shortest possible code. 1,160 writes/s, 11,600 reads/s, 10 years = 365 billion rows,
36.5 TB. 62⁷ ≈ 3.5 trillion ⇒ 7 characters.

| Way to make the code | Verdict |
|---|---|
| truncated hash of the URL | collides; the same URL cannot have two owners |
| counter → base 62 | unique and short, but **guessable**; scrambling it is not security |
| **random code + UNIQUE + retry** | our choice: about 1.1 tries even in year ten. One conditional insert, no prior read |

Never a Redis counter as the record: a failover can reissue an id and one customer's link replaces another's.
**302**, not 301, so each click reaches us and is recorded.

**For us.** Campaign links: random code, unique index, `link_clicked` event. Private links need high entropy or auth.

## 4. Ticket sale (Ticketmaster exercise)

**Requirements.** Search events, see seats, buy; never sell a seat twice; survive 10 M people for 50,000 seats.

| Problem | Tried | Landed on |
|---|---|---|
| repeated reads | database | cache for event pages |
| text search | `LIKE` | database full-text, then a search index fed from the primary |
| abandoned carts | `reserved` status: locked for ever; cron: late | **hold with expiry** (7 min) |
| 10 M arrivals | scale everything | **waiting room**: a deliberate bottleneck sized to the stock |

**The idea worth keeping:** serve the scarce thing, not the crowd. Ask "what is scarce?" and admit at that rate.

**Corrections and gaps.** "ACID" alone does not stop a double sale: a **conditional write** does. In Postgres, no cron or Redis needed:

```sql
UPDATE assentos SET held_by = :user, hold_expires_at = now() + interval '7 minutes'
 WHERE id = :id AND status = 'livre' AND (hold_expires_at IS NULL OR hold_expires_at < now())
RETURNING id;   -- no row: someone else has it
```

Confirm with another conditional update that checks the owner. The hold can expire **during payment**: the
late payment webhook finds the seat gone ⇒ refund path. Webhooks are idempotent.

**For us.** Visit slots, therapy appointments, licence seats, launch forms.

## 5. Live score (World Cup exercise)

**Requirements.** Score and events of a match, live, to millions.

| Version | It breaks because | Next |
|---|---|---|
| A · ingest → log → consumer → database; score rebuilt per request | slow reads; one consumer | B |
| B · consumer group, **partition by match** (order kept inside a match) | still rebuilt per request | C |
| C · second consumer keeps the **current score** as a projection | clients must poll | D |
| D · **snapshot on load, then SSE** pushing the full state | fan-out | E |
| E · more stream nodes | — | |

**Keep:** store facts, derive state · partition key = the thing whose order matters · independent consumers on one
log · push the **full state**, so a lost message heals at the next.

**Corrections and gaps.** A projection handles every event that changes it, **including reversals** (an annulled goal must
remove the goal). Redelivery must not count twice. A change between snapshot and stream is lost unless the
stream resumes from the snapshot's version. The hard number is fan-out: 2 KB to 10 M people is 160 Gbit per goal.

**For us.** Event table + projection in one transaction, then the SSE bus (`KB § PATTERNS/common/realtime-sse-bus.md`). No broker.

## 6. Bank vs social network (choosing consistency)

| | Likes, comments | Balance, transfer |
|---|---|---|
| Network between copies fails | stay available; a like may show late | refuse rather than answer wrong |
| Normal day | fast: confirm on one copy | consistent: pay the wait |
| Class | PA/EL | PC/EC |

Both exist inside one app: decide **per operation**. A stale copy causes double spending only if the *decision* reads it:
check and debit on the primary, in one transaction. → `KB § PATTERNS/architect/database-selection.md`

## 7. Order flow (events and saga)

- **React to the precondition, not to the first thing that happened.** Shipping reacts to `nota_emitida`, not `pedido_criado`:
  goods cannot travel without an invoice.
- **Class each step.** *Compensable* (reserve stock) → *pivot*, no return (payment) → *retryable*, never undone (invoice,
  message). Pivot as late as possible. Prefer `pagamento_pendente` to cancelling.
- **Style.** Orchestrate long flows with money; choreograph independent side effects. → EOA §5b, backend canon §6.6
- Save and publish are two writes: always the outbox.

## 8. Sources

- AWS S3 docs (multipart limits, event notifications); YouTube Help (maximum upload size).
- Martin Kleppmann, *Designing Data-Intensive Applications*; Chris Richardson, *Microservices Patterns* (saga step classes).
- PostgreSQL docs (explicit locking, conditional updates); WHATWG HTML (server-sent events); RFC 9110 (301/302).
- Capacity figures are exercise inputs recomputed by us, not measurements of those companies.
