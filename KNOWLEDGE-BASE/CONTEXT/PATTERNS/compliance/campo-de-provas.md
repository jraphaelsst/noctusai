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

**Read the Journeys line (the job), never the workflow label** a run shows: the old shape painted a run "success" over failed journeys, and a
403 from the GitHub API during a watch is a rate limit, not a red run. A push to `test/campo-de-provas-*` runs ONE device with
`--max-failures=1` (minutes); `workflow_dispatch` runs both devices; a newer push on the same branch cancels the run in progress.

### Sales (Processos) journeys, `journeys/10-12`

Driven through the BFF by the ficha's own `passos_possiveis` (`support/venda.ts`; the order of the happy path is the product's), read back
from `processo_indice`, `es_events` and the stored files (signed-URL bytes compared). The contract approval uses a real TOTP factor on the
persona's GoTrue account (RFC 6238 code), so the second-factor step-up is the production one. Runs: 47993851057/47995122274 (red: harness,
no responsibles seeded; index has no `fase`), 48000484802 (red: a real bug, below), 48005585346 (desktop, 7 passed), 48008657991 (BOTH devices, 14 passed: cash + financed sale to
closed, contract returned then approved with TOTP, refusal/withdrawal/cancel/reopen with the property freed).
Bug found: reopening a cancelled sale did not check the property (two sales of one property in progress), `domain.py _h_reaberto`; fixed
with a red test in `test_rev6_regras.py`.

Journeys `13` (same-instant accepts) and `14` (the whole sale by clicking, desktop only, `support/telas.ts`): run 48047034040 = 33 passed, 3 skipped
(14 on the phone, by design). Three product bugs came out of them, each with its own commit:
1. Two accepts of one property in the same instant both returned 200 (`service._ctx` read `ocupado`, then appended to another stream): migration 408
   (`processo_indice.ocupa_imovel` + partial UNIQUE index inside es_append's transaction; the loser answers 409 `imovel_ja_com_proposta_aceita`).
2. Reopening a cancelled sale onto a property already sold (above).
3. Approving a contract could not be finished by clicking: the seed framework's api client had no `onMfaVerified`, so after the code prompt the retry
   carried the old aal1 token (403 twice, a 200 `mfa/verify` between). `createSupabaseMfaVerifiedHandler` stores the aal2 pair first.
The open counter ("todos") agrees with the list rows at every step (register, accept, cancel, reopen); the "57 vs 58" was the expectation, not the
counter: accepting one proposal retires EVERY other open proposal of that property, including ones the volume data already holds.
Journey `14` now also runs on the phone (taps the tab instead of typing the URL: the phone shows another row of tabs), and journey `15`
(`15-uso-do-dia-a-dia.spec.ts`, branch `test/campo-de-provas-uso`) covers daily use on both devices: the broker list of the proposal wizard (own
organisation's staff only), double click (one proposal, one `proposta_aceita`), session ended mid-step (nothing stored, the person comes back and
finishes), the responsible changing hands (grant swapped through the REST API; the cases' events untouched; her own "Minhas tarefas" now lists the
case), search by name/code/nonsense, paging ("Mostrar mais" adds rows, none repeated; the test tops the volume up from its own spare properties
CP0041-CP0080), the kanban (same caption as the list, columns by stage; cards are not links), and L17 (second tab).
L17 verdict: the second tab DOES ask the organisation again (the pin is memory-only); the first tab is NOT reset (it keeps its screen, also after a
reload). Overdue is unproven: the API refuses a deadline in the past, `es_events` is append-only and the service clock has no seam.
Names are per device (`info.project.name`): the phone once found the desktop's sale by name.



## Composes with

`test-engineering-canon.md` (§5 contracts, §11 E2E) · `test-harness-playbook.md` (§4 real-DB tiers, §8 env the suite owns) ·
`auth-boundary-false-green.md` (strict 401/403) · `KB § PATTERNS/devops/merge-queue.md` (CI) · `KB § PATTERNS/backend/request-path-latency.md` (budgets).
