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

## 7 · Open items

- `NOC-REMEDIATE[pipeline-board-organ]`: `WorkBoard` is a `KanbanBoard` wrapper over list rows (read-only, or movable through pass-through
  `onMove` / `isCardDraggable` / `cardFooter`); the moving pieces are the pipeline organ's: `MotivoMoveDialog` (with `requiredMessage`) for the
  reason of a back-move, `MoveToMenu` (in `cardFooter`) as the keyboard alternative to the drag; the product owns its policy and write
  (sales: `politicaDoQuadro` + `etapa_movida_manualmente`); unify with `PipelineBoard` when the funnel organ takes a list-backed mode.
  The sales board uses it first, the leads board is next.
- Not gated by a repo keeper (a regex on class names would be noisy); the test locks the kit itself.
