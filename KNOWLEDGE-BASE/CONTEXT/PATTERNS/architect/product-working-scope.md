# Product working scope — which products we touch, and where

> **The catalog is the working guide.** `public.products.ativo` +
> `public.products.deploy_scope` are not decoration on an admin screen — together
> they are the standing answer to "may I edit this product's code, and which
> environment does that work target?" Set in the UI by the user; read by every
> agent before touching a product.

> **Ownership (D31, 2026-11-09):** maintained by agent `product-manager` (records the owner's decisions, keeps this doc accurate); the OWNER decides each product's state, no agent does. Path kept under `architect/` because CLAUDE.md points here.

---

## 1 · The three states

| `ativo` | `deploy_scope` | What it means for our work |
|---|---|---|
| `true` | `live` | **Work it in PROD.** Flow: `predeploy_check` + CI green → bless → promote → `deploy_pull`/`deploy_image` → prod smoke. |
| `true` | `dev` | **Work it, but it has NOWHERE to deploy right now.** 🔴 The dev fleet is DORMANT (2026-08-11) — this is a PARKING state, not a workflow: land the code on the `dev` branch and stop. Do not invent a substitute environment, and do not promote it. → `KB § PATTERNS/devops/dev-fleet-dormant.md` |
| `false` | (forced `dev`) | **IGNORE.** Do not touch this product's code at all. |

`deploy_scope` is stored **INTENT**, deliberately distinct from
`GET /api/products/deployment-status`, which probes whether a container is
reachable *right now*. Intent answers "where do we work this?"; the probe answers
"is it up?". Conflating them makes "running in prod but we've stopped shipping
there" inexpressible — exactly the state a wind-down needs. Both are shown in the
admin UI, and a disagreement between them is surfaced, never silently reconciled.

**Depth of work is unchanged.** Scope selects the *destination*, not the rigour:
a `live` product still earns prod only by passing the full gate first
(`KB § GUIDES/production-deploy.md § 0.1`). A `dev`-scoped product runs the same
gates and then **stops at the `dev` branch** — since 2026-08-11 there is no dev
fleet to deploy it to, so `ativo`+`dev` parks work rather than routing it.

## 2 · Two invariants, enforced not trusted

- **I1 — an inactive product can never be `live`.** DB `CHECK`
  (`products_inactive_never_live`) on `public.products`, so *every* writer obeys
  it, not just the one that goes through FastAPI.
- **I2 — a reactivated product always lands in `dev`.** It has not been
  re-validated in prod, so returning it straight to `live` would silently
  re-expose it. Promotion back to `live` is a separate, explicit human action.

Consequence: **deactivating a live product demotes it to `dev` in the same
write.** Not a convenience — a two-step "demote then deactivate" leaves a window
where a crash strands the row in the combination I1 forbids.

## 3 · Where the rules live (one path each)

| Axis | Endpoint | Refuses |
|---|---|---|
| status | `POST /api/products/{id}/activation` | 404 unknown product |
| scope | `POST /api/products/{id}/deploy-scope` | **409** when setting `live` on an inactive product |

`ativo` and `deploy_scope` are **deliberately absent from `PATCH /api/products/{id}`**.
`ProductUpdate` is a `StrictHttpModel`, so sending either returns 422 — that is
what makes the dedicated endpoints the only path and keeps the transition rules
in one place. `DELETE /api/products/{id}` is retained as a legacy alias and
delegates to the same helper.

Presentation fields split the same way: **Nome / Descrição / Cor** are
human-owned and editable in the admin modal; **icone / url_base / slug** are
SYSTEM-owned (scaffolder + url-roster tooling) and are not offered on edit —
hand-editing them is how the catalog drifts from the fleet it describes.

## 4 · Surfaces

- **`/admin/products`** — the single catalog + control surface. Sectorized into
  the three buckets (spaced cards, one per bucket), each row carrying the Status
  and Deploy toggles, a colour palette popover, an edit icon, licence count, and
  the container-mismatch warning.
- **Dashboard cards** — admin-only inline toggles for quick changes. Admins also
  *receive* inactive products from `/api/auth/me` (role-branched there), so a
  deactivated product still renders — dimmed, non-launchable — and can be
  reactivated in place. Non-admins never see those rows.

Both consume `products/core/frontend/src/components/ProductStateControls.tsx`,
which also owns `bucketOf` / `BUCKETS`. A hand-rolled third copy would let the
rules drift between surfaces, and a guide that disagrees with itself is worse
than no guide.

> **Retired: `/admin/product-control`.** A separate control board existed briefly
> and was merged into `/admin/products` (2026-08-10) — it was a strict subset
> apart from two things, both carried over: the container-mismatch warning and
> the per-bucket counts. Two pages doing the same job is drift waiting to happen.

## 4a · Auditing

Every transition writes to `public.audit_logs` via `app.services.audit_service`:
`product.activated` · `product.deactivated` · `product.deploy_scope_changed`,
each recording BEFORE and AFTER `{ativo, deploy_scope}` — the interesting part
of a deactivation is what it was demoted *from*. A refused (409) change writes
nothing, because nothing changed. The write is best-effort: an audit failure is
logged loudly but never rolls back a transition the operator already saw succeed.

## 4b · Enforced at the deploy/migrate ACTION, not just at verification (2026-09-17)

**The incident.** A real prod deploy ran `noctus.dev.deploy_image
product='erp-imobiliario' confirm=True` and then applied a migration to `erp`.
`erp-imobiliario` was `ativo=false, deploy_scope='dev'` — exactly the row §1's
table says to IGNORE. `deploy_image` reported `status: "deployed"`, healthy,
swap-verified — none of its gates (snapshot-verify, PROD-PIN ancestry,
swap-verify) ever asked "should this be touched at all?", only "did the touch
land cleanly?". The mistake surfaced only afterwards, when `noctus.dev.deploy_verify`
classified `erp` as `skipped_inactive` — a rule `deploy_verify` (and
`predeploy_check`) already honoured, that the actual deploy/migrate ACTIONS did
not.

**The fix.** `noctus.dev.deploy_image` and `noctus.dev.migrate_product` now
BOTH refuse — `status='refused_catalog_scope'`, `exit_code=1`, nothing
touched — before doing anything else, unless the product resolves as
`ativo=true AND deploy_scope='live'` in the catalog (or `core`). Both compose
the SAME catalog-roster resolution `deploy_verify` already used
(`deploy_verify._resolve_live_products`, via the shared
`mcp/noctusai/tools/noctus/dev/_catalog_scope_guard.py`) rather than a second
hand-rolled catalog read. Fail-closed: when the catalog is unreachable and the
checked-in `build-scope.txt` fallback is unavailable too, the guard resolves
`in_scope=False` — "cannot tell" is never "allowed". Escape hatch:
`allow_inactive=True` on both tools — legitimate only for a deliberate,
supervised reactivation, and the resolved `catalog_scope` verdict rides on the
returned payload either way, never silently.

A secondary tell in the same incident — `erp-imobiliario`'s pulled `:latest`
was built from a revision behind `origin/prod`, because `build-scope.txt`
only rebuilds `ativo=true+live` products — needed **no separate check**.
`deploy_image`'s existing PROD-PIN ancestry guard stays scoped to "not ahead
of prod" (staleness-behind-tip is the documented normal steady state for a
genuinely live product too, since a product's image only rebuilds when ITS
OWN files or `seed/` changed). Once `refused_catalog_scope` blocks an
inactive/dev-scope product from reaching the deploy path at all, its
permanently un-rebuilt image can never be pulled onto prod in the first
place — the catalog-scope guard is what closes this, not a "revision ==
prod tip" assertion (which would wrongly refuse routine, healthy re-deploys
of live products). See `KB § PATTERNS/devops/prod-deploy-safety-gates.md`.

**Sanctioned non-product services (2026-10-09).** Infra containers that are not
catalog rows (first: `transcriber`, `noctus-transcriber`) can never satisfy
`ativo AND live`. They are admitted by ONE declarative allowlist,
`deploy/fleet/services.txt` (one slug per line; hand-maintained by design, unlike
the catalog-generated scope files; the review of the line IS the sanction). It is
consumed ONLY by `deploy_image` (guard passes via
`check_catalog_scope(include_services=True)`; health probe, auto-rollback,
swap-verify and ancestry guard all still apply) and `deploy_verify` (roster
includes it; absent container = `missing`). NOT consumed by `migrate_product`,
schema exposure, build/active scope. No escape-hatch flag; everything not in the
catalog-live set or `services.txt` stays refused exactly as above.

## 4c · Asleep products leave EVERY gate, not just deploy (2026-09-22)

**The friction.** §4b closed the deploy/migrate ACTIONS, but the TEST/CHECK side
never asked the catalog: `test.yml` matrices, pre-commit keepers, `gate_sweep`,
`run_all_tests`, `smoke_fleet` all walked `products/*`. A `seed/**` change
therefore re-tested `therapy-platform`, `erp-imobiliario`, … — products the user
had put to sleep — and each of their reds blocked live work and cost a
fix-and-rerun on code nobody was working on. `ativo=false` said "don't touch";
the gates touched it anyway.

**The mechanism.** One catalog read (`build_scope._active_catalog_rows`) now
generates TWO checked-in files:

| File | Set | Who reads it |
|---|---|---|
| `deploy/fleet/build-scope.txt` | `ativo AND deploy_scope='live'` + core | image builds, deploy guard, smoke |
| `deploy/fleet/active-scope.txt` | `ativo` (any scope) ∧ on-disk + core | every CI test job, keeper, hook, `gate_sweep`, `run_all_tests`, `build_parallel`, `smoke_fleet`, predeploy roster legs |

`live ⊆ active` by construction (pinned by `test_product_scope.py`). Every
consumer goes through `tools/noctus/dev/product_scope.filter_active` (Python)
or parses the file in the `changes` job (CI) — never a hand-written slug list.
**Fail toward coverage:** a missing `active-scope.txt` checks everything and
warns; losing the file never silently turns gates off.

**Asleep ≠ deleted.** Code stays on disk; its last image keeps running if it was
in the fleet. CI matrix entries stay in `test.yml`, so waking a product needs no
workflow edit, but each product matrix carries `exclude: fromJSON(asleep_matrix)`
(`ci_scope.py --asleep-matrix`): **an asleep product starts no runner at all**
(2026-12-08, owner). Before, each one booted a machine only to skip itself: 27 empty
jobs per run, with the real suites queued behind them. Seed tests that walk the
fleet filter through `is_awake` (`seed/lib/backend/tests/_active_products.py`).

**Wake or sleep a product = flip the toggle. Nothing else.** Migration 051 puts
a statement-level trigger on `public.products` (INSERT/DELETE/UPDATE OF `ativo`,
`deploy_scope`) that sends the full resulting sets to GitHub as a
`repository_dispatch` (`product-scope-changed`, token in Supabase Vault as
`github_product_scope_dispatch_token`). `.github/workflows/sync-product-scope.yml`
regenerates both files with the shared generators and commits them to `dev` as
`noctus-scope-bot`; if a product WOKE, it dispatches the full `test.yml` suite so
the woken product gets its checks at once — expect accumulated drift to surface
there, and fix it as the first slice of the reactivation. Both toggle surfaces
(`/admin/products` and the dashboard cards) go through one hook,
`useProductStateActions`, and the trigger catches any other writer too.

**Prove it:** `python mcp/noctusai/cli.py --product-scope-report [slug]` — per
product, every gate surface's own listing code says `checked`/`skipped`; verdict
`awake`/`asleep`, `MIXED` (a gate ignores the scope) or `STALE` (file ≠ live
catalog: the dispatch has not landed yet, or failed — check the workflow run and
`net._http_response`). Structural guards in CI: the report runs over the real
repo (`MIXED` too when a product matrix lacks the `exclude`), and every `products/` walk in the toolkit and the seed tests must carry a
`# product-scope: active|all — reason` marker. Manual fallback:
`--refresh-build-scope` (needs the Supabase env).

## 4d · Absorption SOURCE — a fourth state, orthogonal to ativo/inativo (2026-11-12)

A product on the absorption list (today `erp-imobiliario` -> social-wiring, `igig` -> orbity, `therapy-platform` -> nosnolimiar,
`community` -> nosnolimiar) is an absorption SOURCE until it is erased (ladder step A6): **no change, refinement or fix** to its
code, migrations, docs or data, and **never a reference, pilot or model** for new work (reference the canon or the seed). The
only writes allowed are the ladder's own steps (A1 salvage, A5 decouple, A6 retire) on a branch named `absorb-<source>-<step>`
(`feat/` prefix accepted). Its findings are carried as absorption input and closed `accepted (erased)` at A6 — fix-on-contact does
not apply to a source. The ERP template `templates/product-erp/` and the canons are never sources.
The per-product keepers do not judge a source either (`compliance._active_product_dirs` leaves the ledger's sources out,
2026-12-29): a red there is one nobody may fix, and it blocked every commit in every worktree the day `community` woke.

**One registry, derived.** `noctus.dev.absorption_log kind=lifecycle slug=<source> stage=absorb_only canon=<canon>` (owner's
decision; `stage=done` ends it); `noctus.dev.absorption_status stage=absorb_only` lists it. No gate keeps a slug list — each
calls `absorption_sources.derive_sources`: the PreToolUse guard `claude-guard-absorption-source.py` (WRITE end, names the canon),
keeper `check_absorption_source_frozen` (COMMIT end, deletions pass), keeper `check_absorption_pilot_is_canon` (ledger + organ
sidecars), and a warn-only reference lint in `engineer_brief_compose` / `engineer_output_linter`. Every fire is a gate-fire row
(`gate_alignment walls`). Roadmap: `project-history/roadmaps/crm-cms-erp-vertical-seeds-2026-11.md` Phase 5a.

## 4e · Off means ZERO work (owner, 2026-12-08)

The owner built the switch so that nobody spends anything on a product that is off. It was then obeyed in pieces: each surface
decided for itself what "asleep" meant, and a report asked those same surfaces whether they complied. The rule, for people and code:

1. **Zero, on four axes.** No **edits**, no **machine time** (a job that starts in order to skip itself is work), no **attention**
   (not in a to-do list, a findings count, a report or a proposal), no **blocking** (its red never stops awake work).
2. **Awake-only is the default for anything new.** A new check, job, scan, report or list covers awake products. Including asleep
   ones needs a written reason (`# product-scope: all — <reason>`); the only accepted kinds are the shared live database's
   security, an owner directive, and inventories that check nothing.
3. **Prove the result, not the intention.** A gate that reports on itself proves nothing. Look at what really happened: the jobs
   GitHub started, the findings a session was handed, the files in the commit. This holds for EVERY switch the owner sets.
4. **The owner states it once.** A violation is our bug: fix it at the root with a gate, in the same change, without being asked.
5. **Only the owner wakes a product.** Drift found at wake-up is the first slice of the reactivation, never a reason to peek earlier.

| Axis | Who enforces it |
|---|---|
| Edits | PreToolUse `claude-guard-absorption-source.py` (write) + `check_asleep_product_frozen` (commit, run by `--check-absorption-source-frozen`). Allowed: `absorb-*`, or `owner-<slug>-*` when the owner ordered that change in words (quote it in the commit). Judged on `origin/dev`, so editing the list locally wakes nothing |
| Machine time | the matrix `exclude` in `test.yml`; `--product-scope-report` reads the jobs the last `dev` run really started (daily, skill `noc-daily-ops`) |
| Attention | the session-start hook names the asleep products to every session and subagent and drops their findings; `process_cost` drops them too |
| New code | `test_product_scope.py` refuses an unmarked `products/` walk anywhere in the toolkit, `scripts/` and the seed tests; `test_asleep_means_zero_work.py` pins all of the above |

**Standing exceptions:** migration-SQL security keepers (the database is live whatever the switch says) and the access-tier scan
(an explicit owner directive: "asleep code is still served the day it wakes"); neither may hand its asleep rows out as work.

## 4f · Waking a product: its old debt is recorded, never a fleet-wide wall, never hidden (2026-12-29)

The day the scope bot woke adconnect, commerce, community and dev-team, every full-tree keeper judged their OLD debt (adconnect
alone: 10 `user_metadata` authz reads, 5 silent refusals, 4 organ re-implementations) and refused every commit that staged product
code, in every worktree, for changes that never touched them. Point 5 of § 4e says drift found at wake-up is the first slice of
the reactivation: it is that product's work, not the next committer's, and it must not disappear either. The **wake-debt ratchet**
(`noctus.dev.wake_debt`, CLI `--wake-debt`):

| Leg | What |
|---|---|
| Construction | `scope_settle.settle_scope_artifacts` (the scope bot and `--refresh-build-scope`) runs every keeper RAW once for each product that WOKE and writes the per-(keeper, file) counts into `deploy/fleet/woken-debt-baseline.json`, in the same commit as the wake. A slept product's entry is dropped. A keeper that cannot run is listed `unmeasured` (the bot prints a warning) — that debt is NOT baselined and still blocks. |
| Ratchet | `compliance` wraps every `check_*`: an issue in a baselined file is hidden while that file's count is <= its baseline; one more and every issue of the file shows (per file, so moved lines never re-red). `--wake-debt lower --wake-debt-confirm` shrinks it after a fix; `check_wake_debt_baseline` (pre-commit when the file is staged; warn-only shadow until promoted) flags growth or a product entry no wake explains. `NOCTUS_WAKE_DEBT_RAW=1` shows the raw debt. |
| Visibility | every baselined (product, keeper, file) is a row of the findings ledger `wake-debt` (scanner = the baseline), owned by the product; a SECURITY-class keeper's row is `class=security`, severity high, and says "route to the security agent". `--wake-debt file --wake-debt-confirm` files them (one store write; the bot runs it after the wake commit); `check_findings_ledgers` fails while a baselined item has no row. |
| Telemetry | each keeper call that hides something prints `[wake-debt] <keeper>: N item(s) ...` (SECURITY flagged) and records gate event `wake-debt` (warn). |

An absorption SOURCE (§ 4d) is not recorded: the keepers do not judge it at all (`_active_product_dirs`, and the full-tree
`check_migration_guard_has_probe` skips it too); its gaps are absorption input for the canon. Admitting SECURITY-class debt to the
baseline is a deliberate loosening (owner-visible): it stops blocking unrelated work, but never stops being an open high finding.

## 5 · Before you touch a product

```sql
SELECT slug, ativo, deploy_scope FROM public.products ORDER BY slug;
```

`ativo = false` → stop (it is asleep — no gate checks it either, § 4c). `deploy_scope = 'dev'` → do the work, land it on the
`dev` branch, do **not** promote — and note there is no dev fleet to deploy to
while it is dormant. `deploy_scope = 'live'` → the full pipeline applies.

Migration: `products/core/backend/migrations/042_product_deploy_scope.sql`.
Related: `KB § PATTERNS/architect/git-branch-model.md` (dev vs prod lines) ·
`KB § GUIDES/production-deploy.md` (the dev-validate gate that both scopes obey).
