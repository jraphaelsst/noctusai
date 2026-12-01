# Agenda + Tarefas: functional and UX spec (social-wiring)

> **What this is.** OUR behaviour spec for the social-wiring Agenda (calendar) and Tarefas (tasks) surfaces, written so the frontend engineer can build and test against it. It was derived from a read-only, owner-authorised walkthrough of a market-leading calendar app on 2026-11-30 (`[private study: google-calendar]`, screenshots and raw measurements live only in `_private-studies/google-calendar/`, outside git). Nothing here is the reference app's code, markup, styles, icons or copy: it records **behaviour, interaction states, timings and geometry**, re-expressed for our platform. Visual identity (colours, icons, type) comes from our seed tokens and `@noctusai/lib` organs, never from the reference.
>
> **Evidence tags.** **C** = observed and measured in the walkthrough. **I** = inferred / not exercised this run (verify in our own build, do not treat as a measured requirement).
>
> **Conventions.** px are CSS px at 100% zoom on a 1680 px wide viewport. Durations are approximate wall-clock observations. Text examples are in pt-BR because that is our product language.

---

## 0. Scope and principles

1. One surface, two kinds of item on the same grid: **Evento** (has start + end, guests, busy/free) and **Tarefa** (has a scheduled date, optional time, optional deadline, a done state, a list). Both are created from the same gesture and the same quick-create popover, switched by a tab. **C**
2. Every write is **optimistic**: the grid shows the result immediately and a toast confirms; reversible writes carry **Desfazer** in the toast. **C**
3. Anything that would notify other people (guests) asks first, with an explicit **Não enviar** option, and the item does not visually commit until the answer. **C**
4. Measurable by design (platform rule): every create / move / resize / complete / uncomplete / delete / undo lands as an append-only event row (see §12).

---

## 1. Overall layout (desktop)

| Region | Geometry | Contents | Tag |
|---|---|---|---|
| Top bar | full width, ~64 px tall | menu toggle, product name, **Hoje** pill button, prev/next chevrons, period title ("Nov. – dez. 2026") + small week-number badge ("Semana 49"), right side: search, help, settings, **view switcher** pill (dropdown), segmented toggle **Agenda / Tarefas** (two icons), apps, avatar | C |
| Left rail | ~256 px wide, collapsible via menu toggle | **+ Criar** button (elevated, rounded, with caret for a menu), mini-month, "Pesquisar pessoas" field, booking-pages section, **Minhas agendas** (checkbox list, each with its colour), **Outras agendas** (+ add, collapse) | C |
| Main canvas | the rest; rounded white card (~16–24 px radius) on a tinted page background | the active view | C |
| Right rail | ~56 px icon strip | side-panel launchers (Tarefas, notes, contacts, maps), "+" to add, collapse chevron at bottom | C |
| Side panel (when open) | ~300 px wide, **pushes** the canvas (grid columns narrow; nothing is overlaid) | e.g. Tarefas panel (§9) | C |

Mini-month: 7 columns + a leading week-number column (tinted background); today is a filled circle (24 px) in the primary colour with white text; the current visible range is highlighted when hovering; prev/next chevrons. **C**

Calendar list: checkbox in the calendar's colour; unchecked = hidden from the grid. Hover reveals a kebab (options). Creating a task while the "Tarefas" calendar is hidden **auto-checks it** so the new item is visible. **C** (we should do the same, and tell the user via the toast).

### View switcher
Dropdown items with single-key hints: **Dia (D)**, **Semana (W)**, **Mês (M)**, **Ano (Y)**, **Programação (A)**, **4 dias (X)**; then toggles: *Mostrar fins de semana*, *Mostrar eventos recusados*, *Mostrar tarefas concluídas* (all on by default). **C** The chosen view is in the URL (`/r/week`, `/r/month`, `/r/week/2026/11/8` …) so reload and back/forward restore it. **C**

---

## 2. Week view grid (the core surface)

### 2.1 Geometry

| Element | Value | Tag |
|---|---|---|
| Hour row height | **48 px** (day column = 24 × 48 = 1152 px + 1 px border) | C |
| Time gutter | ~48 px label column + ~9 px gap before the first day column (columns start ~57 px right of gutter start) | C |
| Hour labels | "HH:00", 24 h, right-aligned in the gutter, vertically centred on the hour line; the 00:00 label is omitted | C |
| Timezone label | small "GMT-3" above the gutter, aligned with the all-day row | C |
| Day columns | equal width; 7 × ~182 px at 1680 px viewport; 1 px vertical separators | C |
| Day header | weekday abbreviation (small caps, ~11 px) above a large date number (~25 px); **today** = date in a filled circle (46 px) primary colour, white text, weekday in primary colour | C |
| All-day row | between header and grid; one 24 px lane per stacked all-day item; grows as items are added (1 → 2 lanes observed); separated from the grid by a 1 px line with a subtle shadow when the grid scrolls under it | C |
| Scroll | only the time grid scrolls; header + all-day row stay fixed. On load the grid is pre-scrolled to show the working morning (observed scrollTop ≈ 56 px at 02:00 local, i.e. near the current hour) | C/I |
| Hour lines | 1 px light grey; no visible half-hour lines | C |

### 2.2 Now-line
- **2 px** line in a red accent, spanning **only today's column**. **C**
- **12 px** filled dot centred on the column's left edge (margin-left −6 px). **C**
- Moves with time (I: update at least once per minute). In the 4-day and schedule views the same line/dot appears (schedule view: across the full row width above the current item). **C**

### 2.3 Event card (timed)

| Property | Value | Tag |
|---|---|---|
| Height | `duration_minutes / 60 × 48 − 2` px (1 h = 46, 1 h 30 = 70, 4 h = 190) — a 2 px gap separates back-to-back events | C |
| Width | column width **− 12 px right gutter** (169 of 182) so the user can always click empty column space to create beside an event | C |
| Radius | **6 px** | C |
| Fill | solid calendar/event colour, white text | C |
| Content | line 1 title (13–14 px, medium), line 2 "HH:MM – HH:MM" (12 px). Long titles wrap; the time line follows the title | C |
| Short events (≤ 30 min) | title and time on ONE line ("Título, 07:00"), truncated with ellipsis | I (seen for tasks; verify for events) |
| Resize handle | invisible **8 px** strip at the bottom edge, cursor `ns-resize` | C |
| Past events | no dimming in this account (reference has an optional "dim past events" setting). We: dim past events to ~60% opacity, configurable | C/I |
| Declined events | shown or hidden per the view toggle | C |

### 2.4 Overlap / stacking (concurrent events in a day column)
Observed cascade layout: **C**
- Events that do not overlap get the full card width.
- Overlapping events **cascade**: the first keeps the left edge at a narrower width; each subsequent concurrent event is **indented** (~30–35% of the column) and drawn **on top** (z-index increments 5 → 6 → 7), with a 1 px white outline so the stacked edges stay legible.
- Example (182 px column, three overlapping: 10:30–13:00, 10:30–12:00, 11:30–13:00): widths 96 / 112 / 104 px at x offsets 0 / 56 / 65 px.
- Same start time: the shorter or later-sorted one is indented; text of the lower card remains readable in the uncovered left strip.

Our rule (to implement deterministically): sort by start, then by longer duration first; compute overlap groups; within a group, card *i* gets `left = i × indent` with `indent = min(col_width × 0.3, 56 px)` and `width = col_width − left − 12`, z-index ascending.

### 2.5 All-day items
24 px tall chips with 4 px radius, solid colour, single-line title; multi-day items span columns. A task **deadline** appears here as a pale-tinted chip with a target icon and the prefix "Data de conclusão:" (struck through once the task is done). **C**

---

## 3. Creating on the grid

### 3.1 Click (no drag)
Single click on an empty slot creates a **1-hour draft** starting at the clicked 30-min-aligned slot (observed: click at ~07:15 → 07:00–08:00) and opens the quick-create popover. **C**

### 3.2 Drag to create

| Aspect | Behaviour | Tag |
|---|---|---|
| Snap | **15 min** (start rounds down to the 15-min cell under the press; end rounds to the 15-min cell under the pointer) — observed drag 05:00 → pointer at ~06:40 produced **05:00 – 06:45** | C |
| Minimum | 15 min (I: a 0-px drag = click = 1 h default) | I |
| Ghost during drag | full column width (no 12 px gutter), solid calendar colour, 6 px radius, **elevation shadow** (≈ 0 6 10 / 0 1 18), text "(Sem título)" + live "HH:MM – HH:MM" that updates on every snap | C |
| Direction | dragging upward from the press point extends the start backwards (I) | I |
| Cross-day | timed drag stays in its column (I: multi-day timed creation is done in the editor) | I |
| On release | ghost stays as the draft block (with shadow) and the **quick-create popover** opens beside it | C |
| Cancel | Esc or click-away discards the draft; no toast | C/I |

### 3.3 Quick-create popover
- **557 × ~547 px**, radius **28 px**, light surface, elevation shadow; placed beside the draft (left of it when it would overflow right); has a drag handle (≡) at top-left to reposition it and a close (×) at top-right. **C**
- Title input "Adicionar título" with a 2 px primary underline when focused; autofocused. Typing **live-updates the draft block's title** on the grid. **C**
- **Tabs (pill style):** **Evento** | **Tarefa** | **Agendamento de horários** (booking pages — out of our first scope). Active tab = tinted pill. **C**
- Footer: **Mais opções** (text button → full editor, carrying everything typed) and **Salvar** (filled pill). **C**

**Evento tab rows** (icon + text, each row clickable to expand inline): **C**
1. Date/time summary "Quinta-feira, 3 de dezembro 07:00 – 08:00" + sub-line "Fuso horário · Não se repete".
2. Adicionar convidados → expands to a guest input (§3.4).
3. Adicionar videoconferência (we: Meet/Jitsi link generator; I).
4. Adicionar local.
5. Adicionar descrição ou anexo.
6. Calendar owner + colour dot, sub-line "Ocupado · Visibilidade padrão · 3 notificações".

**Tarefa tab rows** (switching tabs keeps the title): **C**
1. Date/time with **default duration 30 min** (07:00 – 07:30) and "Não se repete". The draft on the grid **changes shape** to a slim task chip (circle icon + "Título, 07:00").
2. **Adicionar prazo** → becomes "Data de entrega" with a date chip prefilled to **the next day** after the scheduled date, removable (×).
3. Adicionar descrição.
4. **List selector** (dropdown, default "My Tasks" / our "Minhas tarefas").
5. Calendar line "Livre · Particular" (tasks are free/private by default).
6. Only **Salvar** (no "Mais opções").

### 3.4 Guests
- Typing shows an autocomplete dropdown of matching contacts (avatar, name, email); a typed full email is offered as an entry; **Enter** commits it as a guest row. **C**
- On first guest: the organiser is listed first ("Organizador", with accepted check), then guests; each row shows optional/visibility controls on hover and a remove ×; guests whose free/busy cannot be shown get an asterisk and footnote. **C**
- A **"Encontrar um horário"** button appears under the date line. **C**
- **Permissões de convidados** (collapsible summary "Convidar outras pessoas · Ver lista de convidados") expands to three checkboxes: *Modificar evento* (off), *Convidar outras pessoas* (on), *Ver lista de convidados* (on). **C**
- Adding the first guest **auto-adds a video-conference link** (account setting) with copy and remove actions. **C** (we: make this a per-org setting, default off.)
- The popover grows to the viewport height and becomes internally scrollable; footer stays pinned. **C**

### 3.5 Save
- No guests: saves immediately; toast **"Evento salvo · Desfazer · ×"**. **C**
- With guests: a modal asks **"Enviar e-mails de convite para os convidados?"** with **Voltar para a edição · Não enviar · Enviar** (primary). The draft does not commit until answered. **C**
- Task save: toast **"Tarefa criada · ×"** (no undo on create). **C**

---

## 4. Full editor ("Mais opções")

Route: a full-page editor (`/eventedit`), replacing the grid; × at top-left cancels (no confirm when nothing was typed; I: confirm "Descartar alterações?" when dirty), **Salvar** at top. **C**

| Section | Fields and behaviour | Tag |
|---|---|---|
| Title | large underlined input | C |
| When | start date · start time **até** end time · end date; **Fuso horário** link; **Dia inteiro** checkbox (hides times); **Repeat** dropdown | C |
| Time pickers | list dropdown in **15-min steps**, current value highlighted, scrolled to it; the **end** list shows durations relative to start: "17:00 (30 min)", "17:15 (45 min)", "17:30 (1 h)", "18:00 (1,5 h)"… Free typing accepted | C |
| Repeat options | Não se repete · Todos os dias · Semanal: cada {weekday} · Mensal no(a) {ordinal} {weekday} · Anual em {dia mês} · Todos os dias da semana (seg–sex) · Personalizar… (options are generated from the selected date) | C |
| Custom recurrence modal | "Repetir a cada" [n ▲▼] [dia/semana/mês/ano]; weekday toggles D S T Q Q S S (event's weekday preselected, filled circle); **Termina em**: Nunca (default) / Em {date, default start + 3 months} / Após {n, default 13} ocorrências; Cancelar / Concluir | C |
| Timezone modal | checkbox "Usar fusos horários de início e de término separados"; start TZ field; end TZ field (disabled unless separate); "Usar fuso horário atual"; Cancelar / OK | C |
| Tabs | **Detalhes do evento** / **Encontrar um horário** (side-by-side availability of guests) | C |
| Details tab | conference link; location (with place autocomplete, I); **notifications**: rows of [Notificação ▾ (Notificação / E-mail)] [number] [minutos / horas / dias / semanas ▾] [×]; defaults observed 30 min, 1 h, 1 dia; "Adicionar notificação" appends a row; calendar selector; **colour** picker (24 swatches in 2 rows + "Padrão" = calendar colour + custom); **Ocupado / Livre**; **Visibilidade padrão / Público / Particular** (+ help icon); rich-text description (bold, italic, underline, ordered/unordered list, link, clear formatting, attachment) | C |
| Guests column (right) | "Adicionar convidados" input, permissions checkboxes (same three as §3.4) | C |

---

## 5. Event detail popover (click an existing event)

- Opens anchored beside the card; header icon row: **Editar** (pencil) · **Excluir** (trash) · **Opções** (kebab) · **Fechar** (×). **C**
- Body: colour square + title (~22 px), date line "Sábado, 5 de dezembro · 07:00 – 08:45"; "Convidar por link" pill; conference link with copy; guests summary "2 convidados · 1: sim, 1: pendente" + copy-emails and email-guests icons, then the guest list; notifications list ("30 minutos antes / 1 hora antes / 1 dia antes"); owning calendar. **C**
- Footer RSVP: "Você vai?" **Sim / Não / Talvez** pills + expander. **C**
- Kebab menu: Imprimir · Duplicar · Copiar para {other calendar} … · Publicar evento · Alterar proprietário. **C**
- Esc or click outside closes. **C**

## 6. Move and resize

| Interaction | Behaviour | Tag |
|---|---|---|
| Drag body | original card stays in place at **50% opacity**; a full-width ghost with elevation shadow follows the pointer, keeping the grab offset; its time label updates live; snap **15 min**; can change day column | C |
| Drag task chip | same, task keeps its 30-min nominal block; observed drop landed on 05:45 (15-min snap) | C |
| Resize | grab the bottom 8 px strip (`ns-resize`); ghost grows/shrinks in 15-min steps with live "HH:MM – HH:MM"; I: minimum 15 min; top-edge resize not offered | C/I |
| Drop, no guests | commits immediately; toast "Evento salvo/atualizado · Desfazer"; tasks: **"Tarefa atualizada · ×"** (no undo) | C |
| Drop, with guests | modal **"Enviar e-mails de atualização para os convidados atuais?"** with optional message textarea and **Cancelar · Não enviar · Enviar**. Until answered the card shows at the OLD position; **Cancelar reverts** the move/resize entirely | C |

## 7. Delete

- From the detail popover trash or **Backspace/Delete** on a selected event. **C**
- No guests: deletes at once, toast **"Evento excluído · Desfazer · ×"**. **C**
- With guests: modal **"Enviar e-mails de cancelamento?"** + optional message + **Voltar para a edição · Não enviar · Enviar**. **C**
- Deleted events go to a **Lixeira** (recoverable ~30 days, I); undo restores in place. **C/I**
- Tasks: delete has **no confirmation**; toast "Tarefa excluída · Desfazer". **C**

## 8. Toasts (snackbar)

| Property | Value | Tag |
|---|---|---|
| Position | bottom-centre of the canvas for calendar actions; bottom-right **inside the Tarefas panel** for panel actions | C |
| Look | dark surface, white text, ~268 × 44 px, 4–8 px radius; action link in a light-primary colour; close × | C |
| Enter / exit | **100 ms** fade/slide transition each way | C |
| Lifetime | **≈ 10 s** visible for calendar toasts with Undo (measured 10.2 s from show to hide start); panel toasts ≈ 4 s | C |
| Messages seen | Evento salvo · Evento excluído · Tarefa criada · Tarefa atualizada · Tarefa concluída · Tarefa não concluída (after undo) · "2 tarefas concluídas" (parent + subtask) · Tarefa excluída | C |
| Undo | restores the previous server state and shows the inverse toast ("Tarefa não concluída") | C |
| Stacking | a new toast replaces the current one (I) | I |

## 9. Tarefas

### 9.1 On the calendar grid
| State | Rendering | Tag |
|---|---|---|
| Timed task | slim chip **22 px** tall (= 30-min block − 2), 6 px radius, task colour fill, white **hollow circle** icon + title (+ ", HH:MM" while untitled/compact) | C |
| Untimed task (date only) | chip in the **all-day row**, same colour, circle icon | C |
| Deadline | separate pale chip in the all-day row of the deadline date, target icon, "Data de conclusão: {title}" | C |
| Hover on circle | circle shows a check preview | C |
| Click circle | completes in place (no popover): chip turns **pale tint**, title **struck through**, icon becomes a check-circle; deadline chip also struck; toast "Tarefa concluída · Desfazer" | C |
| Click chip body | task detail popover: edit · delete · kebab · ×; title; "Sexta-feira, 4 de dezembro · 05:45 – 06:15"; deadline; list name (link); calendar; Livre; Particular; footer button **Marcar como concluída** (toggles to **Marcar como não concluída**, and a "Conclusão: {date}" line appears) | C |
| Completed visibility | governed by the view toggle "Mostrar tarefas concluídas" | C |
| First-use tip | a one-time coach-mark explained "click the circle to complete" — we can show the same once per user | C |

### 9.2 Tarefas side panel
- Header: small "TAREFAS" overline, list name with dropdown (switch list), open-in-full-view icon, ×. **C**
- **Adicionar uma tarefa** row (primary icon) + list kebab. Clicking inserts an **inline editable row at the top**: "Título", "Detalhes", quick chips **Hoje** · **Amanhã** · clock (date/time picker), repeat icon. **No Save button: it autosaves** — the item appears on the grid as soon as it has a title and a date. **C**
- Each row: hollow circle, title, meta chips (clock "qui., 3 de dez., 07:00"; target "Data de conclusão: sex., 4 de dez."); on hover/focus a drag handle (⋮⋮) on the left, kebab and **star** on the right. **C**
- Row kebab: Adicionar prazo · **Adicionar uma subtarefa** · Adicionar anexo · Excluir · (lists) ✓ current list · Nova lista (move between lists). **C**
- **Subtasks**: indented **32 px** under the parent with their own circle; Enter after a subtask opens the next sibling subtask input; Esc cancels an empty one. **C**
- **Completing a parent completes all its subtasks** (cascade): both strike, toast "2 tarefas concluídas · Desfazer", then after **~0.5–1 s** the rows collapse out of the active list into **Concluídas (n)**. **C**
- **Concluídas (n)** collapsible section pinned at the panel bottom: struck titles, check icon, "Concluída em: seg., 30 de nov." sub-line, trash on hover; subtasks are listed flat there. **C**
- **Deleting a completed parent does NOT delete its completed subtasks** (they stay as separate rows) — we should cascade or ask; our decision: cascade with one undo. **C (reference) / decision (ours)**
- List kebab: **Ordenar por** Minha ordem (default) · Data · Prazo · Marcadas com estrela recentemente · Título; Renomear lista; Excluir lista (disabled for the default list, with reason); Imprimir lista; Excluir todas as tarefas concluídas; Marcar tarefas antigas como concluídas (disabled when none); Atalhos do teclado. **C**
- Star: toggles a filled star in the primary colour; starred tasks appear under "Com estrela" in the full view. **C**

### 9.3 Tarefas full view (toggle in the top bar)
- Left nav: **Todas as tarefas** (selected, tinted pill), **Com estrela**, **Listas** (checkbox per list with open-count badge), **+ Criar nova lista**. **C**
- Canvas: one card per visible list (title, kebab, "Adicionar uma tarefa", rows, "Concluída (n)"). **C**
- **Sort by Data**: rows are grouped under small date headers ("qui., 3 de dez."), and the date is dropped from each row's chip (only "07:00" remains). I: headers for "Atrasadas", "Hoje", "Amanhã", "Sem data". **C/I**

---

## 10. Other views (summary)
- **Dia**: one column, same 48 px rows; events span the full width. **C**
- **4 dias**: 4 columns starting today; now-line visible. **C**
- **Mês**: 6-week grid with week-number column; timed items as "• HH:MM Título" (colour dot), all-day/multi-day as solid bars; overflow "Mais N"; today's date in a filled circle. **C**
- **Programação**: agenda list grouped by date (big day number + "DEZ., TER." label), rows "colour dot · time range or Dia inteiro · title"; now-line above the current/next item. **C**
- **Ano**: 12 mini-months in a 4 × 3 grid with week numbers; today circled. **C**

## 11. Keyboard shortcuts (must-have subset; full list observed)

| Key | Action | Tag |
|---|---|---|
| `?` or Ctrl/Cmd+`/` | shortcuts dialog (searchable, grouped: Navegação, Visualizações, Ações, Aplicativo) | C |
| `k`/`p`, `j`/`n` | previous / next period | C |
| `t` | today | C |
| `g` | go to date | C |
| `1`/`d`, `2`/`w`, `3`/`m`, `4`/`x`, `5`/`a`, `6`/`y` | day, week, month, custom (4 days), schedule, year | C |
| `c` | create event (opens editor) | C |
| `q` | quick-create (all-day) ; `Shift+c` quick-create (timed) | C |
| `e` | edit selected | C |
| `Backspace`/`Delete` | delete selected | C |
| `z` or Ctrl/Cmd+`z` | undo last action | C |
| Ctrl/Cmd+`s` or Ctrl/Cmd+`Enter` | save (editor) | C |
| `Esc` | close popover / back to the calendar | C |
| `/` | focus search | C |
| `s` | settings | C |

Shortcuts must be ignored while focus is in a text field. **C/I**

## 12. Data we record (measurable by design)
Append-only `agenda_eventos` / `tarefa_eventos` rows (actor, at, from → to): `evento_criado`, `evento_movido`, `evento_redimensionado`, `evento_editado`, `evento_excluido`, `evento_restaurado`, `convite_enviado|nao_enviado` (enum outcome of the guest modal), `tarefa_criada {origem: grade|painel|editor}`, `tarefa_agendada`, `tarefa_concluida {origem: circulo|popover|painel}`, `tarefa_reaberta`, `tarefa_excluida`, `desfazer {acao_ref}`. Metrics enabled: creation path share, time-to-complete, undo rate per action, guest-notification opt-out rate.

---

## 13. State tables

### 13.1 Drag-to-create
| State | Visual | Exit |
|---|---|---|
| idle | empty slot, pointer cursor | press → pressing |
| pressing (<4 px move) | nothing yet | release → click-create (1 h draft); move → dragging |
| dragging | ghost (full width, shadow, live time, 15-min snap) | release → draft; Esc → idle |
| draft | ghost persists + quick-create popover | Salvar → saved; Mais opções → editor; Esc/×/outside → idle (discarded) |
| saved | normal card (12 px right gutter, no shadow) + toast "Evento salvo · Desfazer" | Desfazer → idle (removed) |

### 13.2 Move / resize
| State | Visual | Exit |
|---|---|---|
| grabbed | original 50% opacity; ghost full width + shadow | move → dragging |
| dragging | ghost follows, live time, 15-min snap | release → committing; Esc → idle (I) |
| committing (no guests) | card at new place, toast with Desfazer | Desfazer → old place |
| asking (guests) | modal; card shown at OLD place | Não enviar/Enviar → committed; Cancelar → old place, no write |

### 13.3 Task completion
| From | Trigger | To | Toast |
|---|---|---|---|
| open | click circle (grid/panel) | done (strike, pale, check icon; panel row moves to Concluídas after ~0.5–1 s) | "Tarefa concluída · Desfazer" (≈10 s grid, ≈4 s panel) |
| open (has subtasks) | click parent circle | parent + all subtasks done | "N tarefas concluídas · Desfazer" |
| open | popover "Marcar como concluída" | done | "Tarefa concluída" (no undo) — ours: add Desfazer for consistency |
| done | Desfazer within lifetime | open | "Tarefa não concluída" |
| done | popover "Marcar como não concluída" / click check | open | "Tarefa não concluída" |

### 13.4 Delete
| Item | Confirmation | Toast |
|---|---|---|
| event, no guests | none | "Evento excluído · Desfazer" |
| event, guests | cancellation-email modal (Voltar / Não enviar / Enviar) | same, after answer |
| task | none | "Tarefa excluída · Desfazer" |

---

## 14. Acceptance checklist (frontend engineer)

Layout and grid
- [ ] Week view hour row is 48 px; event height = minutes/60 × 48 − 2.
- [ ] Event cards leave a 12 px right gutter; clicking that gutter creates a new draft.
- [ ] Card radius 6 px; title + time on two lines for ≥ 45 min.
- [ ] Now-line: 2 px, today's column only, 12 px dot at the left edge, updates at least every minute.
- [ ] Today header: date number in a filled primary circle.
- [ ] All-day row grows one 24 px lane per stacked item.
- [ ] Overlapping events cascade (indent + z-order), every card stays clickable.
- [ ] Header and all-day row stay fixed while the grid scrolls; initial scroll lands near the current hour / working morning.
- [ ] View is reflected in the URL; reload restores view and date.

Create
- [ ] Single click → 1 h draft at the 30-min slot + quick-create popover.
- [ ] Drag → 15-min snapped ghost with live "HH:MM – HH:MM"; release opens the popover.
- [ ] Typing in the title live-updates the draft on the grid.
- [ ] Evento / Tarefa tabs switch fields; Tarefa default 30 min; the draft becomes a task chip.
- [ ] Adding a guest shows autocomplete; Enter commits; permissions checkboxes default (off, on, on).
- [ ] Saving with guests asks Voltar / Não enviar / Enviar; "Não enviar" sends nothing (assert no outbound notification job).
- [ ] Esc / click-away discards the draft with no write.

Editor
- [ ] Time lists in 15-min steps; end list shows relative durations.
- [ ] Repeat presets are generated from the chosen date; custom modal has interval, weekdays, ends (never / on date default +3 months / after N default 13).
- [ ] Notifications: add/remove rows; type (in-app/e-mail) × number × unit (min/h/dias/semanas).
- [ ] Colour, Ocupado/Livre, visibility (padrão/público/particular), all-day, timezone modal.

Move / resize / delete
- [ ] Move ghost at full width with shadow; original at 50% opacity; 15-min snap; cross-day allowed.
- [ ] Bottom 8 px resize handle with ns-resize cursor; 15-min steps.
- [ ] With guests, move/resize asks; Cancelar fully reverts.
- [ ] Delete without guests is immediate with "Desfazer"; with guests asks first.
- [ ] Every reversible toast has Desfazer, lives ≈ 10 s, 100 ms in/out; Undo restores exactly.

Tasks
- [ ] Timed task = 22 px chip with circle; untimed = all-day chip; deadline = pale chip with target icon.
- [ ] Clicking the circle completes in place (strike + pale + check) with Undo; the popover is not opened.
- [ ] Panel: inline add with Hoje / Amanhã / date-time chips, autosave, appears on the grid immediately.
- [ ] Subtasks indent 32 px; completing a parent completes its subtasks and the toast counts them.
- [ ] Completed rows move to a collapsible "Concluídas (n)" with "Concluída em" dates and per-row delete.
- [ ] Sort options: minha ordem, data (grouped by day headers), prazo, estrela, título; sort is persisted per list.
- [ ] Star toggles; "Com estrela" filter lists starred tasks.
- [ ] Creating a task while the Tarefas calendar is hidden re-enables it and says so.

Keyboard
- [ ] `?` opens a searchable shortcuts dialog; the §11 subset works and is ignored inside inputs.

Recording
- [ ] Each action above writes its §12 event row in the same transaction as the state change.

---

## 15. Deliberate differences from the reference (our decisions)
1. Deleting a parent task cascades to its subtasks (one undo restores all).
2. "Marcar como concluída" from the popover also offers Desfazer.
3. Auto-adding a video link on first guest is an org setting, default off.
4. Past events dim by default (setting).
5. Booking pages ("Agendamento de horários") are out of this first scope.
