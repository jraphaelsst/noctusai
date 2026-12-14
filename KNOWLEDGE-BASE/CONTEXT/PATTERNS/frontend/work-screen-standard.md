# Work-screen standard — one calm look for every work/operation screen

> **Rule.** Any screen where people work through items (a list of cases, tasks, requests, orders)
> is built on the seed **work-screen kit** (`@noctusai/lib/components`: `WorkScreen`, `WorkHeader`,
> `WorkList`, `StagePill`, `StageBar`, `NextStepCard`, `WorkDrawer`, ...) and its look
> (`@noctusai/lib/components/workscreen/workscreen.css`). Never a per-product copy of the look, never a
> bigger size "for this one screen". The sizes are locked by `workscreen.test.tsx`.
> → `seed/lib/frontend/src/components/workscreen/` · organ `WorkScreen.organ.yaml` · first consumer:
> the assistant product's Processos de venda screens.

## 1 · Why

The users are older and not technical. They want one thing at a time, compact, calm: 16 px text,
46 px controls, colour that carries status. The owner rejected, twice, screens that were
"exaggerated": huge icons, big tiles, big centred avatars, large cards, everything on one page.
The approved look became the standard so the next module starts from it instead of re-deriving it.

## 2 · When it applies

Any **work / operation screen**: lists of items with a stage, a person and a deadline, their detail
page, the forms they open, their summary (Painel). **Not** marketing pages, chat/inbox surfaces
(`inbox-chat-surface.md`) or media surfaces: they keep their own organs.

## 3 · Anatomy (top to bottom)

1. **Sidebar**: the shell's navy sidebar, one link per module (no nested menus).
2. **Header** (`WorkHeader`): 30 px title (26 px phone) and ONE primary button at the right.
3. **Tabs** (`SectionTabsPage`, underline): real URLs; the first tab is "Minhas tarefas" with its count.
4. **Toolbar**: search, filters (46 px fields) and the `ViewSwitch` Lista / Kanban.
5. **List** (`WorkList` + `WorkRow` + `WorkCell`): spreadsheet-like, grouped under a coloured
   `StagePill` heading. Seven columns: what to do, person/subject, value, stage pill, thin
   `SegmentedProgress` (8 px), who (`WorkAvatar` 30 px), deadline (`DeadlineText`). Cards only below
   860 px (phones). The board (`WorkBoard`) shows the same rows, read-only.
6. **Detail page**: `BackLink`, `DetailTitle`, thin `StageBar` (12 px), subtabs, then
   `DetailColumns`: ONE tinted `NextStepCard` beside a small `FactsBox`.
7. **Forms** open in a right side `WorkDrawer` (max 440 px, bottom sheet on a phone) with few
   fields and the main action + Cancel under them; a short yes/no is a `WorkDialog`.
8. **Painel**: `FigureGrid` with four `FigureTile`s (number 22-30 px) and plain `BarRow` bars.
9. **States**: `QueryStates` (skeleton, then error, then empty, then content; a refetch never blanks).

## 4 · Size limits (`WORK_SIZES`, locked by test)

| What | Limit |
|---|---|
| Body / secondary text | 16 px / never below 14 px |
| Title | 30 px (26 px phone) |
| Controls (button, field, select) | 46 px high |
| Touch targets (switch, choice pill) | 44 px |
| Avatar | 30 px, everywhere |
| Row progress / stage bar | 8 px / 12 px |
| Drawer | max 440 px wide |
| Figure number | 22-30 px fluid |
| Page column | max 1320 px |

## 5 · Do / Don't

- Do put status in colour **and** a word (pill dot + label); never colour alone.
- Do keep one primary button per header and one next-step card per case.
- Do route every form through the drawer; do ask before leaving a dirty one.
- Don't draw **icon-circle rows** (a big round icon at the start of each row).
- Don't use **tiles over 46 px** as buttons, or a grid of big tiles as navigation.
- Don't use a **hero avatar** or a **centred single-column profile**; the person is a 30 px disc.
- Don't open **several panels at once** (accordions, side panels, drawers stacked).
- Don't put **everything on one page**: split into tabs/subtabs, one subject each.
- Don't enlarge a size here to fit content; shorten the content or move it to its own tab.

## 6 · Recipe for a new module

1. `@import "@noctusai/lib/components/workscreen/workscreen.css"` in the product CSS (once).
2. Root the page in `WorkScreen`; header via `WorkHeader`; tabs via `SectionTabsPage` (underline).
3. Keep the domain in the product: the status map (code to colour and word), the deadline words,
   the data hooks. Feed `StagePill color`, `SegmentedProgress segments`, `QueryStates renderError`.
4. Compose list / board / detail / drawer / painel from the kit; give the kit your `testId`s only
   if existing tests need them.
5. Read hooks return `showSkeleton` / `isRefreshing` (`lying-loading-state.md`); writes use
   cache writes (`mutation-cache-writes.md`).
6. Run the kit lock test and screenshot at 1440 and 390, light and dark.

## 7 · Screen DoD — the fixed minimum every delivered screen arrives with

Owner rule (2026-12-10): a screen is delivered working, simple and mobile-first like the `assistant` product, and every endpoint and every operation on it is proven by automated tests — nobody opens a browser to find out. The instance that made it a rule: on 2026-12-09 assistant "Novo lead" did nothing in prod (a 422 with `campos[]` that no part of the screen showed; unit tests had proven only the cache write, and no journey had ever opened the drawer).

A screen is done when ALL hold. `Gate` says what stops a miss today; **not yet** items are the checklist's honour system until the named step lands (the build triad: construction + gate + telemetry; steps follow `project-history/` "screen delivery standard").

| # | Minimum | Construction | Gate today |
|---|---|---|---|
| 1 | **One look: the WorkScreen kit** — list / detail / drawer form (`WorkScreen`, `WorkHeader`, `SectionTabsPage`, `WorkList`, `WorkDrawer`), sizes from `WORK_SIZES` | §3–§6 | the kit's own lock test (`workscreen.test.tsx`); a screen that skips the kit: **not yet** (step 3, sibling of `check_canonical_organ_consumption`) |
| 2 | **Every read says its state**: skeleton while loading, error with retry, empty only when truly empty, never `isLoading` | `QueryStates`, `showSkeleton` / `isRefreshing` — `lying-loading-state.md` | `check_silent_refusal` rule A (empty-over-error) blocks; `check_lying_loading_state` only **warns** (3 awake hits are label-ternary false positives; flips to blocking when they are cleared or the shape narrowed — step 2) |
| 3 | **Every write fills every cache entry it touches** and a queued job hands off to polling | `useCacheWriteMutation`, `createCrudHooks` — `mutation-cache-writes.md` | `check_mutation_invalidate_only`, `check_stale_after_write`: blocking |
| 4 | **Every server refusal is shown, on its field** (a 422 `campos[]` marks each named field, the sentence sits at the form, the first marked field is in view); uploads likewise | `useRecusaDoFormulario` + `<RecusaDoFormulario>` / `aplicarRecusaAoFormulario` (`@noctusai/lib/form-refusal`); `useUploadDocumento` + `<UploadErro>` — `silent-refusal.md` | `check_silent_refusal` rule C `form_submit_refusal_unrendered` (a form submit whose failure nobody observes): blocking **ratchet** — existing awake-product hits are baselined, new ones refuse |
| 5 | **A draft says it is unsaved** and asks before it is lost | `useUnsavedChanges` / `UnsavedChanges` | **not yet** (no precise static rule) |
| 6 | **Works at phone width (390 px)** — the drawer becomes a sheet, targets stay 44 px, nothing scrolls sideways | the kit's breakpoints (`workscreen.css`) | campo de provas `celular` project proves it for the assistant journeys; other products and a screen with no journey: **not yet** (steps 3–4) |
| 7 | **Every action has a test that presses it and asserts the END state** (the body sent, the list/cache updated, the refusal shown) — a handler with no pressing test is not done | `montar` + `gestos` + goldens harness (assistant), `click-path-audit` step 7 | **not yet** — handler→test ratchet and endpoint→screen→test coverage matrix are step 2 |
| 8 | **Every screen has a real-stack journey** in the campo de provas, desktop + phone | `tests/campo_de_provas/` (`campo-de-provas.md`) | non-blocking workflow; journey-per-screen guard is **not yet** (step 3) |
| 9 | **Settings need a screen** — an owner/admin config write is edited from a page, never by hand in the DB | `product-internal-wiring.md` §2c | `check_config_sem_tela`: blocking ratchet |
| 10 | **pt-BR plain copy**: what happened + what to do; no snake_case keys, no stack text | the product's code → sentence table (`falhaDoUsuario` in assistant) | review only |

The engineer DoD (`common/engineer-operating-discipline.md` §8) and the dispatch brief's `### Before returning` block (`BEFORE_RETURNING_BLOCK`) point here: a slice that adds or changes a screen is not done until this table holds, and its return says which rows are covered by which test.

## 8 · Open items

- `NOC-REMEDIATE[pipeline-board-organ]`: `WorkBoard` is a `KanbanBoard` wrapper over list rows (read-only, or movable through pass-through
  `onMove` / `isCardDraggable` / `cardFooter`); the moving pieces are the pipeline organ's: `MotivoMoveDialog` (with `requiredMessage`) for the
  reason of a back-move, `MoveToMenu` (in `cardFooter`) as the keyboard alternative to the drag; the product owns its policy and write
  (sales: `politicaDoQuadro` + `etapa_movida_manualmente`); unify with `PipelineBoard` when the funnel organ takes a list-backed mode.
  The sales board uses it first, the leads board is next.
- Use of the kit is not gated by a repo keeper yet (a regex on class names would be noisy; a structural keeper is step 3 of the screen standard, §7 row 1); the test locks the kit itself.
