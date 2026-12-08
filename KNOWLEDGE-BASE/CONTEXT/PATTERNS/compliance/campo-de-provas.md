# Campo de provas — the real-stack testing ground

> A module is **not ready for production until its journeys pass here.** Unit tests, Fakes, JSON goldens and a BFF tested alone
> each prove a layer; nothing in them proves that a person in a browser can do the job. The campo de provas boots the whole
> chain, with invented but realistic data, and has robots do the job the way people do — so the failure happens before release.

## What it is

`tests/campo_de_provas/` — one command (`run.sh all`) and one CI workflow (`.github/workflows/campo-de-provas.yml`, run on
`dev` pushes that touch the stack, and dispatchable by hand). It boots: the Supabase CLI local stack (real Postgres, GoTrue, PostgREST, Storage — as
production uses them), the **real migrations** (core → social-wiring → assistant) applied by `stack/migrate.sh`, the two real
FastAPI apps, the built SPA, and Playwright (desktop + phone width). Sign-ins, the platform token and the BFF's Ed25519 pair are
generated at run time (`stack/seed_world.py`); nothing is committed, nothing is production. Running it needs docker and a few GB
of RAM: it runs on GitHub Actions, not on a small laptop.

## What is real and what is substituted

| Layer | Here |
|---|---|
| Browser, SPA, BFF, social-wiring | real, unpatched (`app.main:app`) |
| Auth | real GoTrue (password sign-in, TOTP factor); users created through its admin API |
| BFF → SW door | real: platform `noc_` token minted by the seed's own `make_product_token_admin`, signed user assertion |
| Postgres, RLS, grants, PostgREST exposure | real migrations on real Postgres (Supabase image) |
| Storage | real Storage API |
| WhatsApp / e-mail / D4Sign / Google / any network | **declared Fake adapters** (`processos_avisos_mode=dry_run`; notices land in the ledger as `simulado`). Left unproven: the vendor wire |
| Timing | CI runner timing, **not** production timing (see Speed) |

## Journeys — how a module gets its own

1. Name the persona **by role** (`stack/seed_world.py PERSONAS`), never by person; invented data only.
2. One `journeys/NN-<name>.spec.ts` per job a person does, through the real UI, on `desktop` and `celular`.
3. After the screen assertion, read what the **database and the event history** recorded (`support/world.ts db()`).
4. The same personas try what they must not reach, on screen and on the API, with strict status codes (`== 403`, never a set).
5. A journey that finds a real product bug is **not bent**: it stays as `test.fail(true, "<reason + file:line>")` (xfail with
   reason) and the bug is reported. Fixing is the owning team's job; the xfail flips red the day it is fixed, so it cannot rot.
6. Retries are off (`retries: 0`): a retry-to-green hides what this ground exists to show.

## Speed

Page and endpoint timings plus **DB round trips** are measured at realistic volume. Round-trip count (and growth with row
count: N+1) is deterministic and fails the run; wall-clock is compared with `deploy/fleet/latency-budgets.json` with a CI
tolerance (runners are noisy) and is **reported as CI timing**. Only production traffic (`noctus.dev.latency_report`) measures
production latency; this ground catches the regressions that need no production to be seen.

## Blocking status

Non-blocking until stable, by being its OWN workflow: the merge queue lands a batch only when the whole `test.yml` run succeeds,
so a job inside `test.yml` blocks every landing whatever its `needs`. No `continue-on-error`: it painted run 47976979580 green over
12 failed journeys. The verdict is the Journeys step ("N passed"). Greens so far: 47975028677 (sales set), 47989653019 (with leads,
40 passed); proof it goes red: 47991651628 (permission check removed). Flip to blocking (a `test.yml` job) after consecutive greens
on unrelated pushes, ids recorded here.

## Composes with

`test-engineering-canon.md` (§5 contracts, §11 E2E) · `test-harness-playbook.md` (§4 real-DB tiers, §8 env the suite owns) ·
`auth-boundary-false-green.md` (strict 401/403) · `KB § PATTERNS/devops/merge-queue.md` (CI) · `KB § PATTERNS/backend/request-path-latency.md` (budgets).
