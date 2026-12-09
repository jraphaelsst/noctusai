---
name: noc-refs-sheet
description: Use when filling a midiasone reference spreadsheet from Drive — "update the Cindy/Priscila sheet", "ONExxxxx links", "atualizar a planilha". Link target differs per sheet.
version: 1.6.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use when filling a midiasone reference spreadsheet from the Drive — triggers "update the Cindy spreadsheet", "feed the Priscila sheet", "fetch the reference links", "atualizar a planilha", "ONExxxxx links", "refs spreadsheet". Resolves each ONExxxxx reference to a Drive folder, counts its videos and writes link + Vídeos count (an Observação for every warning the reader must know: price changes, Vista-unpublished, repeated code, missing code — never a description); on EVERY run also fixes every Código to canonical `ONE<digits>` and fills/normalizes `Imóvel / Valor` (`Condomínio - Preço`) from the Vista CRM — a price that changed in Vista is UPDATED with a dated `valor atualizado…` Observação. The link TARGET differs per sheet — getting that wrong means redoing every row.

# noc-refs-sheet — ONExxxxx references into a midiasone spreadsheet

> Born from N≥2 recurrence at the `Cindy` (2026-08-31, re-run 2026-09-16) and `Priscila`
> (2026-09-17) spreadsheet runs — the second of which was redone end to end because the
> per-sheet link target in §1 was inferred rather than looked up.

🔴 **The one rule that breaks this task: the link target is PER-SHEET, not global.**
Shipping Priscila the Cindy way on 2026-09-17 meant rewriting all 10 rows. **Never infer
the target from the last sheet you touched — look it up in §1, and if the sheet is not
listed, ASK.**

## 0 · Accounts & IDs — the ONE place to change

Every identity and ID this skill depends on lives in this table. The rest of the skill
names **roles** ("the Drive reader", "the sheet writer"), never an email — so moving to a
different account, a service account, or a shared drive is an edit to these rows only.

| Role / ID | Current value | Used for |
|---|---|---|
| **Drive reader** — the claude.ai Google Drive connector | `midiasone12@gmail.com` | search + list the `ONExxxxx` ref folders (§2 steps 3–4) |
| **Sheet writer** — the Chrome profile driving the sheets | `joaoraphaelsst` | read the CSV export + type cells (§2 step 1, §4) |
| **Probe folder** — any folder the Drive reader must be able to list | `2026` = `1360Sml33ieu8OO7V3vYaVKT3VAd1YFYC` | the preflight below |
| **Cindy** sheet | `1PrOwuJVF6Tq-nENfb2KQBRIzU4TT1bi61tQOVwqYOV0`, `gid=0` | §1 |
| **Priscila** sheet | `1pzE7h67ugyN0__iOsHTMdNFeHRlxBowjnM5uZX1JSFY`, `gid=0` | §1 |

A sheet ID missing from this table ⇒ find it once (Drive search `<name> type:spreadsheet`
in the sheet writer's Chrome) and **record it here in the same run** — re-searching every
time is the friction this row exists to remove.

### Preflight — prove the Drive reader is the right account, BEFORE resolving any ref

Run `search_files` with `parentId = '<probe folder>'` (folders only, `excludeContentSnippets`).

- **Children come back** ⇒ the connector can see the tree; proceed.
- **Empty result** ⇒ the connector is on the wrong account. STOP and ask the user to
  reconnect it as the Drive reader (claude.ai → Settings → Connectors → Google Drive, or
  `/mcp` → reconnect). Do **not** fall back to Drive search in the sheet writer's Chrome:
  it surfaces stray files (`REELS ONE8400.mp4`) but not the ref folders, so it yields
  wrong answers rather than none.

Why a probe, not an email check: on 2026-10-19 the connector had silently moved to a
viewer-only account. `get_file_metadata` by ID still worked (owner shown as midiasone12,
but `canAddChildren: false`), while **every** `search_files` — title or `parentId` — returned
`{}` with no error. The probe tests the capability the skill actually needs, so it keeps
working whatever account §0 names next.

## 1 · The per-sheet contract

| Sheet | Columns | Link points at | Why |
|---|---|---|---|
| **Cindy** | `DT PUBLICAÇÃO, Código, Imóvel / Valor, Link do Vídeo, Vídeos, Observação` | the **`VIDEOS` subfolder** | Debora consumes it for video only — images must stay out |
| **Priscila** | `Código, Imóvel / Valor, Link do Vídeo, Vídeos, Observação` | the **whole `ONExxxxx` ref folder** | she needs the photos too |

**Cindy has a date column; Priscila does not.** So the typing run starts at `D<row>` for
Cindy and `C<row>` for Priscila. `Código` + `Imóvel / Valor` are therefore column **B + C**
on Cindy and **A + B** on Priscila. Both are ours to fix on every run (§2a, §2b); this
replaces the pre-2026-10-20 rule "`Imóvel / Valor` is the user's — never fill it".

🔴 **Link whatever the reference HAS (owner's rule, 2026-12-08 — both sheets).** A ref does
not need photos AND videos: photos only or videos only still gets its link. The table above
is the PREFERRED target; when it does not exist, fall back instead of leaving a blank:

| The ref holds | Cindy links | Priscila links |
|---|---|---|
| videos in a `VIDEOS` subfolder (photos or not) | the `VIDEOS` subfolder | the ref folder |
| loose videos, no `VIDEOS` subfolder | the ref folder | the ref folder |
| photos only (no video, or an empty `VIDEOS`) | the ref folder, `Vídeos` = `0` | the ref folder, `Vídeos` = `0` |
| **no folder found, or nothing but empty folders** | **no link**, `0` | **no link**, `0` |

The last row is the ONLY case with a blank link. "Empty" means no file at any depth: prove
it with `'<ref id>' in ancestors and mimeType != 'application/vnd.google-apps.folder'` on
EVERY candidate folder, never from one page of a `parentId` listing. Several photo-only
folders ⇒ link the one filed under a month folder (`ONE6649`: `6-JUNHO` over the
loose copy at the Drive root).

A sheet not in this table ⇒ ask which target it wants before writing anything. Once
Phase C of `projects/one-ops-agents/PROJECT.md` lands, this table is superseded by the DB
registry and this skill points at it instead.

## 2 · Workflow

0. **Preflight** the Drive reader (§0). Empty ⇒ stop and ask for a reconnect.
1. **Read the sheet.** The sheets belong to the sheet writer, not the Drive reader, so the
   connector cannot see them. Open the sheet (ID from §0) in the sheet writer's Chrome and
   fetch: `fetch('/spreadsheets/d/<id>/export?format=csv&gid=0')`.
2. **Take only the rows that need work** — the ones with a `Código` and an empty link,
   including rows an earlier run left blank (the folder may have been filled since).
   Never enumerate every ref in the Drive. **Steps 2a + 2b run on EVERY row, every run —
   including rows whose link is already filled.** Refs are typed by hand, so a run that only
   touches the new rows leaves the old drift in place.
   - **2a.** Fix every `Código` (§2a).
   - **2b.** Fill or normalize every `Imóvel / Valor` from Vista (§2b).
3. **Resolve each ref** via the connector (the Drive reader). The search term must be the
   full `ONExxxxx` token — `title contains '8400'` returns nothing, because Drive matches
   title words by prefix:
   `title contains 'ONExxxxx' and mimeType = 'application/vnd.google-apps.folder'`,
   then `parentId = '<ref id>'` for its children, and `parentId = '<VIDEOS id>'` to count.
   Add `excludeContentSnippets: true` and filter to folders — an unfiltered listing of a
   photo folder floods the context.
4. **Resolve the parent month** (`get_file_metadata` on the ref's `parentId`) — it is how
   you pick between duplicate folders and what you report in chat; it does NOT go in the
   sheet (§4a). Two hierarchies coexist: 2025-style (`Maio`…`Outubro`) under
   `Material 2025`, and 2026-style (`2-FEVEREIRO`, `5-MAIO`, `7- JULHO`) under `2026`.
   Some refs sit outside both, e.g. under `FOTOS DIVERSAS`.
5. **Write the row** — see §4.
6. **Verify** — see §5.

## 2a · `Código` — canonical form, CHECK AND FIX on every run

Canonical form is `^ONE\d+$`: uppercase `ONE` followed by the digits, nothing else
(`ONE9999`, `ONE10000`). Hand-typed variants seen live: `one10118`, `One8400`, and
U+2060 word-joiners before the code (§3).

- **Normalize:** strip whitespace + zero-width/word-joiner characters (`​-‍⁠﻿`),
  uppercase it, and drop any inner space or dash between `ONE` and the digits.
- **Fix it in the sheet, not just in your head.** A check that only reports leaves the
  sheet wrong. Retype every non-canonical cell (typing over a selected cell replaces it).
- **Unfixable** (no `ONE` prefix, no digits, a different prefix): do NOT guess. Leave
  the cell and list it for the user, with the row.
- A row with a date but **no** Código: leave the Código empty and write the Observação
  `data sem código — preencher o Código` (§4a). Clear it once a code is typed.

## 2b · `Imóvel / Valor` — `Condomínio - Preço`, from Vista, on every run

Format: `<Condomínio> - <preço pt-BR>`, e.g. `Quebec Ville - 850.000`,
`Reserva do Moinho - 3.980.000`. Exactly ` - ` (space-dash-space) between the two, `.` as
the thousands separator, no `R$`, no cents. Regex: `^.+ - \d{1,3}(\.\d{3})+$`.

**Source = the Vista CRM**, via `mcp/vista` (`vista.imoveis.get codigo=<ONExxxxx>`):

| Sheet part | Vista field | Rule |
|---|---|---|
| Condomínio | `Empreendimento` | keep only the text before the FIRST ` - ` (drops `- Km 21`, `- Fazendinha - Km 23`). Empty ⇒ fall back to `Bairro`, same rule. |
| Preço | `ValorVenda` | integer reais → pt-BR thousands (`3980000` → `3.980.000`) |

- **Reuse the sheet's existing spelling for a condo it already names.** The user shortens
  some names (`Authentiq`, not `Authentiq Granja Viana`; `Jd das Paineiras`, not
  `Jardim Das Paineiras`). Check the column for the same condo first; only a condo that
  is new to the sheet uses the Vista text, with lowercase connectors (`Parque das Artes`).
- **Empty cell** ⇒ fill it. **Filled but off-pattern** (e.g. `Reserva do Moinho 3.980.000`,
  missing ` - `) ⇒ rewrite it in the pattern, keeping the user's name + price.
- 🔴 **Filled, but the price differs from Vista ⇒ UPDATE it to the Vista price AND leave a
  note** in the Observação (owner's rule, 2026-11-04 — replaces "never overwrite, report
  only"). Keep the user's condo spelling; change only the price. The note, pt-BR, dated:
  `valor atualizado em DD/MM/AAAA: <antigo> → <novo> (Vista)`
  — e.g. `valor atualizado em 04/11/2026: 780.000 → 740.000 (Vista)`. The note is the
  audit trail: the old value must still be readable after the cell changes.
  - The Observação already holds the **user's** text ⇒ append with ` · `, never replace it
    (§4a). It holds **our own** earlier `valor atualizado…` note ⇒ replace that note with
    the new one, keeping the ORIGINAL old value (`780.000 → 720.000`, not a chain).
  - A price that later returns to the sheet's value needs no note — remove our stale one.
  - Report every update in chat too: row, old → new.
- **`VistaRecordUnpublished`** (`ExibirNoSite=Nao`; the API key cannot see the record) ⇒
  leave the `Imóvel / Valor` cell as it is (empty stays empty) and **write the warning in
  the Observação** (owner's rule, 2026-11-27 — a chat-only warning is a warning nobody sees
  later): filled cell ⇒ `não publicado no Vista — preço não conferido em DD/MM/AAAA`;
  empty cell ⇒ `não publicado no Vista — condomínio/preço pendentes`. On each run, refresh
  the date; once the record is published and checked, remove the note. Never invent a
  value, and never "update" a price you could not read.
- 🔴 **Every ref comes back blank (no `Empreendimento`, no `ValorVenda`) ⇒ suspect the
  lookup, not the data.** On 2026-11-04 `/imoveis/listar` began answering "A pesquisa não
  retornou resultados." for every query, so the detail calibrator had no sample record and
  fell to the `["Codigo"]` floor — every `get_imovel` looked successful and empty. Fixed in
  `seed/lib/backend/noctusai_lib/integrations/vista/calibration.py` (the calibrator now
  samples the code being looked up). If it recurs: run `vista.diagnostics.probe`, and
  confirm with `client.detalhes_imovel(<code>, fields=["Codigo","Empreendimento",
  "Bairro","ValorVenda"])` before writing anything. Never blank a cell from an all-empty run.

**Calling it when the `vista` MCP is disabled for the session** (it is off the keep-list
in `settings.local.json`): call the handler directly from the MCP's venv:

```python
# run: SSL_CERT_FILE=/etc/ssl/cert.pem mcp/noctusai/.venv/bin/python <script> ONE8400 ...
import asyncio, sys
sys.path.insert(0, "<repo>/mcp")
from vista.tools.imoveis import get_imovel
async def main():
    blank = 0
    for c in sys.argv[1:]:
        r = await get_imovel({"codigo": c})
        raw = (((r.get("item") or {}).get("base") or {}).get("raw")) or {}
        err = r.get("error", {}).get("error_class") if r.get("error") else ""
        if not err and not raw.get("ValorVenda"):
            blank += 1  # a "successful" record with no price — see §2b
        print(c, err, raw.get("Empreendimento"), raw.get("Bairro"), raw.get("ValorVenda"))
    if blank:
        print(f"!! {blank} record(s) came back with no ValorVenda and no error — "
              "suspect the lookup (§2b), do NOT write these to the sheet")
asyncio.run(main())
```

Run it from the PRIMARY checkout (it reads `mcp/vista/.env` next to the module — a
worktree copy has none and every row comes back `VistaConfigError`).

## 3 · Traps, each of which has cost a redo

- **Duplicate ref folders are the norm, not the exception.** Which one wins depends on the
  sheet: Cindy (videos-only) ⇒ whichever folder HAS the videos; Priscila (whole ref) ⇒ the
  folder holding **both** FOTOS and VIDEOS, if one exists; neither sheet REQUIRES both
  (§1 fallback). Once another folder has been linked, a duplicate that holds only photos
  is noise; mention it in the chat report only. A duplicate that holds **other videos** is a real
  warning, so it goes in the Observação.
- **Sometimes no single folder satisfies the rule.** `ONE10107` has photos in `4-ABRIL` and
  its two videos in a separate `ONE10107 (OPEN H)` folder under `5-MAIO`. Link the main ref
  folder and put the second folder's URL **inside the Observação** — never silently drop it.
- **Videos are often loose at the ref root** with no `VIDEOS` subfolder (`ONE8708`,
  `ONE8132`). Link the ref folder and count the loose videos; no Observação needed.
- **A `.txt` music-license file lives inside `VIDEOS`. It is not a vídeo.** Count
  `mimeType` video files only (§4b).
- **Decoy folders exist.** `VIDEO ERRADO OUTRA CASA - ONE8861 (EXCLUSIVA)` is the wrong
  property. Read folder titles, do not just match the number.
- **Codes carry invisible characters.** Priscila's sheet has U+2060 word-joiners prefixing
  some codes (`⁠ONE8132`). Match on the digits.
- **A link cell can hold a smart chip, not a URL.** The CSV export shows the chip's title
  (`Vídeos - Google Drive`), so a naive `^https?:` test flags it as empty. A non-empty link
  cell is the user's — leave it.
- **The same code can appear on two rows** (Cindy `ONE10602`, rows 4 and 17; `ONE8627`,
  rows 6 and 8). Fill both the same way and **write the Observação on EACH row, naming
  the other row(s)**: `código repetido — também na linha 17` (owner's rule, 2026-11-27 —
  replaces the 2026-10-20 "chat report only"; the reader must see it in the sheet). A
  repeat is often a deliberate re-post, so the note flags it, it does not judge it.
  Deleting a row is the user's call. Rows move ⇒ recompute the line numbers every run.
- **Codes are sometimes lowercase** (`one10846`, `One8400`). Drive search is
  case-insensitive, but the cell itself gets fixed to `ONE10846` (§2a), not just the Observação.
- **A column run can land one row off.** On 2026-10-20 a `Down`×N hop after a `Return`
  chain put the `Imóvel / Valor` values one row high. Start every non-contiguous run from
  a fresh `range=` URL instead of arrow-key hops, and let §5 catch the rest.
- **Navigating away too soon is blocked by a "Leave site?" dialog** while Sheets is still
  saving. Wait about 5 s after the last keystroke before the next `range=` navigation.

## 4 · Writing cells (Chrome — the connector CANNOT write)

`update_file` takes only `title` + `parentId`; there is no cell-write path through the
connector, and the calendar service account does not carry a `spreadsheets` scope.

- Select the first cell by URL, with the range in the **query string too**:
  `.../edit?gid=0&range=C2#gid=0&range=C2` (or `D2` for Cindy). A hash-only change on an
  already-open tab does not reload — the cell looks selected but the grid has no keyboard
  focus and every keystroke is silently dropped. Screenshot to confirm the selection
  before typing.
- Then per row: `type` link → `Tab` → count → `Return`. Only when the row earns an
  Observação (§4a): link → `Tab` → count → `Tab` → Observação → `Return`.
  **`Return` reliably returns to the starting column of the next row**, so rows chain.
- Batch a whole row (or several) through `browser_batch` — it is markedly faster and the
  chaining holds across rows.
- **Typing over a selected cell replaces it**, so a redo is just the same run again.
- 🔴 **Never click grid coordinates to target a cell.** Clicks land one row low and the
  Name Box is unreliable — a click at its coordinates once typed into A1 and clobbered the
  header. The `range=` URL is the only safe targeting.

### 4a · Observação — EMPTY by default; only for an annotation that adds value

The owner's rules (2026-10-20, widened 2026-11-27): the Observação column is for
**warnings, reminders and things the reader must act on**, never a description of what
the row already shows. 🔴 **Every warning you would report in chat ALSO goes in the
sheet** — the owner reads the sheet, not old chats, so a chat-only warning is a lost one.
Descriptions (folder month, link target, video breakdown) stay in the chat report only.

| ✅ Write it (short, pt-BR) | ❌ Never write it |
|---|---|
| `sem vídeo — só fotos no Drive` (linked, §1) · `sem vídeo — pasta não encontrada no Drive` · `sem vídeo — pasta vazia no Drive` | the folder month / hierarchy (`pasta ONE8346 (Outubro)`) |
| a second folder with more videos, with its URL (`vídeos em outra pasta: <url>`) | `link aponta para a subpasta VIDEOS`; the folder holds FOTOS + VIDEOS |
| `não publicado no Vista — condomínio/preço pendentes` | the video breakdown (`YT + REELS, normal e EXCLUSIVA`) |
| a decoy/wrong-property folder nearby (`cuidado: pasta "VIDEO ERRADO…" é outro imóvel`) | loose videos at the root; duplicate photo-only folders |
| `valor atualizado em 04/11/2026: 780.000 → 740.000 (Vista)` — every price §2b updated | |
| `não publicado no Vista — preço não conferido em DD/MM/AAAA` (§2b) | |
| `código repetido — também na linha N` on each repeated row (§3) | |
| `data sem código — preencher o Código` (§2a) | |

- 🔴 **A non-empty Observação is the user's** (e.g. row 7 `Casa de Exclusividade Casa
  Noble - video de parceiros`). Never overwrite or "clean" it; append only with ` · `.
- Several warnings on one row ⇒ join them with ` · ` (e.g. `valor atualizado… · código
  repetido — também na linha 17`).
- Once the warning is resolved (folder found, record published, repeat removed), clear the note you wrote.
  A `valor atualizado…` note is a record, not a warning — it stays (§2b says when it changes).

### 4b · Vídeos — the count column, kept filled on every row

`Vídeos` = the number of **video files** the link reaches. It is the column the reader
sums up, so it must be a bare integer (`2`, not `2 vídeos`) on every row that has a link.

- Count `mimeType` starting with `video/` only. Skip `.txt` music licenses, images, and
  subfolders, and do not count shortcuts twice.
- Count **every variant**: YT + REELS + normal + EXCLUSIVA are separate files and each one
  counts (`ONE8346` → `4`).
- **What to count follows the link target** (§1): the `VIDEOS` subfolder (Cindy), or every
  video in the whole ref folder, subfolders included (Priscila); loose root videos count too.
- **Videos split across folders** (`ONE10107`): the count is the **sum** of both, and the
  second folder's URL goes in the Observação (§4a).
- **Not found / zero videos** ⇒ `0`, plus the matching `sem vídeo` Observação (§4a). Zero
  videos is NOT a reason to drop the link: photos alone still get one (§1). Never leave it blank
  when the row has a code; a blank cell breaks the sum.
- **An existing count that disagrees with the Drive** ⇒ fix it to the Drive count and
  report the old → new value in chat (new videos get added to folders after the fact).

## 5 · Verification — assert BOTH directions

Re-export the CSV (`cache:'no-store'`) and assert programmatically:

1. every expected folder id **is present** on its row, with the right count; **and**
2. every **superseded** id is **gone** from the sheet; **and**
3. every non-empty `Código` matches `^ONE\d+$` (§2a); **and**
3a. every row with a `Código` has an integer `Vídeos` (`^\d+$`, §4b), and every
   Observação you wrote is in the ✅ column of §4a; **and**
3b. every row with a `Código` has a link, unless its Observação says the folder was not
   found or is empty (§1); **and**
3c. every warning in the ✅ column of §4a that applies to a row (unpublished, repeated
   code with the right line numbers, date without code) IS in that row's Observação; **and**
4. every non-empty `Imóvel / Valor` matches `^.+ - \d{1,3}(\.\d{3})+$` **and** sits on
   the row of its own code (compare against the Vista value you fetched, row by row; a
   shifted run passes the regex but fails this check); **and**
5. every price equals Vista's `ValorVenda` (except `VistaRecordUnpublished` rows), and
   every row whose price you changed carries its `valor atualizado…` note — with the
   user's own Observação text still intact in front of it (§2b).

Leg 2 is what catches a half-finished redo. The export lags a few seconds behind the last
edit — re-fetch before calling a cell missing.

## 6 · Depth

`projects/one-ops-agents/PROJECT.md` (the productisation of this procedure; §5 has the
service-account plan that will replace the browser route — when it lands, it becomes the
new Drive reader / sheet writer in §0) · memory
`feedback_agent_drive_access_uses_claude_connector` (which Drive identity can see what,
and why the connector cannot write).
