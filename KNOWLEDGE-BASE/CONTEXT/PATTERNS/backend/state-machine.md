# State machine: declare the edges once, derive everything else

> Seed primitive `noctusai_lib.domain.state_machine` (2026-12-04). Self-contained. Pure and
> I/O-free. Adoption by the organs is a later wave; nothing is migrated yet.

## 1. Why

An entity that moves through states needs four answers: *is this move legal*, *which moves are
legal from here*, *what does the test check*, and *what does the database enforce*. Hand-written,
each lives in its own place (a frozenset of pairs, a `legal_next` helper, a test fixture, a
trigger) and they drift. Ten active hand-written tables exist today (metas status, jobs, photo
editing, payments subscription, commerce order, outbox, editorial workflow, routines, and two in
social-wiring) in four incompatible shapes: `(from, to)` pair sets, `from -> {to}` maps,
`(from, event) -> to` maps, and the editorial `Transition` row carrying actor guards.

This primitive takes ONE declaration and derives all four answers.

## 2. The declaration

```python
from noctusai_lib.domain.state_machine import Edge, StateMachine

ORDER = StateMachine("order", states=OrderStatus, edges=(
    Edge("charge_created",   "created",         "pending_payment"),
    Edge("payment_confirmed","pending_payment", "paid"),
    Edge("approved", "review", "done", requires="review", guards=("not_author",)),
    Edge("created", None, "draft", requires="edit", tags=("creates_version",)),
))
```

- **Edge = (source, event) -> target.** The name is the EVENT (what happened), never the target
  state or the producer: it is the same name the append-only event row records
  (`KB § PATTERNS/architect/event-oriented-architecture.md`). `(source, event)` is unique, so an
  event is deterministic from a given state; the same event may leave several states.
- **`source=None`** means "does not exist yet" (a creation edge). `None` is never a target and
  never a declared state.
- **Self-loops** are real edges (`running -> running` for a lease heartbeat, a partial refund).
- **Enums and strings are interchangeable;** everything is stored and returned as `str`.
- **Construction refuses** a duplicate `(source, event)`, an edge touching an undeclared state, and
  a `None` target. A bad declaration fails at import, not at the first request.

### Guards are names, not code

| Field | Meaning | Supplied at decision time |
|---|---|---|
| `requires` | one grant/role the actor must hold | `grants=` |
| `guards` | named predicates the caller evaluates (`not_author`, `has_motivo`) | `facts=` (the ones that hold) |
| `tags` | free labels for the consumer (`creates_version`) | not checked |

The machine never interprets a guard; it only refuses the edge when a declared one is not
reported true. Business meaning stays in the organ.

## 3. What is derived

| Call | Answer |
|---|---|
| `can_transition(state, event)` | is the edge declared (structural only) |
| `apply(state, event)` | the target, or `InvalidTransition` |
| `decide(state, event, grants=, facts=)` | `Decision(allowed, code, to_state, edge, failed_guard)`; check order: unknown event, illegal transition, missing grant, failed guard |
| `legal_events(state)` / `legal_targets(state)` | what the UI may offer from here (unknown state raises) |
| `is_legal_pair(a, b)` | any edge `a -> b` (for callers that only know two states) |
| `terminal_states` | states with no outgoing edge, derived so it cannot drift |
| `unreachable_states(initial)` | declaration typos |
| `render_edge_sql(machine, table=, schema=)` | an idempotent `INSERT ... ON CONFLICT DO NOTHING` of `(machine, from_state, event, to_state)` rows: data, never logic |

`StateMachine.from_pairs(name, pairs)` adopts a legacy `(from, to)` table by synthesising events
named `<from>__<to>`. It keeps today's behaviour, but a real event name is the goal: rename
the edges when the organ adopts the machine.

## 4. Testing

`assert_machine_exhaustive(machine, expected=..., initial=...)` checks that every declared edge is
accepted and lands on its target, and that every undeclared `(state, event)` pair over
(creation + states) x events is refused by `can_transition`, `apply` and `decide`. Pass `expected`
written out independently of the declaration, otherwise the test only restates the table.
`initial=` also asserts every state is reachable.

## 5. What this is not

- **Not wired into `transition_log`.** That organ writes the state row and the event row in one
  transaction (`KB § PATTERNS/backend/transition-log.md`). Whether it should consume the edge set
  (and whether the database should refuse illegal edges via `render_edge_sql`) is an owner
  decision, held. Until then the renderer only emits data.
- **Not an event store** and not a workflow engine: no persistence, no side effects, no timers.
- **Not a place for business rules.** A guard is a name; the organ computes its truth.

## 6. Adoption

Pilots: metas, jobs, photo_editing (pair-shaped; use `from_pairs` first, then name the events).
Editorial / routines are the richest shape (actor guards, creation edge); the primitive was
checked against all of them in `tests/domain/state_machine/test_covers_existing_shapes.py`
without touching an organ. A keeper for new hand-written tables is planned.

## 7. Public sources

Mealy/Moore-style transition tables are textbook; the event-named, guard-by-name shape follows the
event-oriented practice described in the transition-log and event-store docs of this KB.
