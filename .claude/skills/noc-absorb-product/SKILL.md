---
name: noc-absorb-product
description: Use when folding a seed-workspace into noc as a product — "absorb the X workspace", "bring the sibling repo in". The 10-gate procedure.
version: 1.0.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use when folding an externally-developed seed-workspace into noc as a product — triggers "absorb the X workspace", "bring the sibling repo in", "fold it into noc as a product". The 10-gate end-to-end procedure.

# noc-absorb-product — the 10-gate absorption

An absorption is a methodology-epoch merge: bring the source in, audit completeness, interrogate before deleting anything, scaffold + full seed-reconcile, port pilot-first, refactor to the house container shape, retire only when the user signs off.

> **Two flavors.** A **sibling seed-workspace** (built *for* noc, outside it) → the 10 gates below as-is. A **foreign production platform** (a real third-party app that knows nothing of noc) → run the **learning-absorption refinement first**: absorption is **seed-capability-uplift, not product-port** — the foreign platform is a *teacher*; its proven capabilities become hardened **seed organs**; the new `<slug>-noc` product is the *last consumer* (born consuming them, drift-free by construction via `check_canonical_organ_consumption`); the whole fleet gains. Front-load a **learning phase**: deep diagnose → **neutral** per-capability compare (don't assume they're better OR worse) → **salvage the idea behind the bad code** (a "noc supersedes" verdict is on the CODE, not the FUNCTIONALITY — decrypt the rationale, fix the execution, absorb the functionality) → re-confirm value → seed-uplift → pilots → fleet. → `KB § GUIDES/absorb-seed-workspace.md` ("learning-absorption refinement").

## Workflow (gates)

1. **Snapshot** the source repo state.
2. **Bring source in-home** (under noc, not referenced externally).
3. **Completeness audit** — what ships vs what's claimed. Hunt contradictions: `noctus.dev.absorb_check action=contradictions path=<product>`, then read the behaviour claims against the code; each one ends fixed in the document or as an owner question. → `KB § PATTERNS/common/reverse-engineering-craft.md` §3b
4. **Interrogate before delete** — `noctus.dev.scaffold_interrogate`; extract durable knowledge to KB/memory FIRST.
5. **Scaffold** the product shell (`noctus.dev.scaffold_product`).
6. **Full seed-reconcile** — every structural bone flows through the seed; divergent shapes resolve via back-compat-defaulted seed seam params (never degrade the consumer, never fork in-product, never silent-schema-migrate).
7. **Port + pilot-first** — prove on canonical pilots before fan-out.
8. **Consumer-adapt** — wire through named seams; ship the consume-side `KB § INTEGRATIONS/<x>.md` in the SAME project (R1).
9. **Teardown** — salvage-before-delete; recovery pointer to the ledger.
10. **Container-refactor** to the house single-container model + user-gated retirement.

## Guardrails
- Divergent container architecture MUST refactor to the house shape (one container, `serve_spa`, `FROM noctus-seed-*-base`). No fleet carve-out.
- Absorbed shape ⊥ seed contract (DDL cols / registered URL / security control) → extend the seed primitive with a back-compat default; N≥3 ⇒ MUST formalize.
- `noctus.dev.promote_from_seed_workspace` for promotion-manifest items.

## Depth
`KB § GUIDES/absorb-seed-workspace.md` (the 10 gates) · `KB § PATTERNS/architect/absorbed-product-seed-shape-seam.md` · `KB § PATTERNS/devops/containerization.md §12a`.
