# social-wiring — applied-migration state

> **Source of truth.** `../migrations-applied.json` (the applied ledger) is authoritative for
> which migration files are applied. The `## NNN — … — [NOT] APPLIED` status on each heading
> below is **written by** `noctus.dev.record_applied_migrations` (same commit as the ledger) and
> **checked by** keeper `check_applied_md_ledger_parity` — do not hand-edit a status; record the
> migration instead. Numbers below the ledger's first entry (255) predate it.
>
> **Why this file exists.** Before that ledger existed, the
> migration file headers were wrong *in both directions*: `048` and `050` both
> carried "not applied" notes long after they were applied, and a 2026-08-18 audit
> could only infer their state from commit messages. A header is written once, at
> authoring time, and nothing updates it when the migration actually runs — so it
> records an *intention*, not a fact.
>
> 🔴 **The live database is the only source of truth.** This file is a convenience
> record, not an authority. Verify with a query before you rely on it — the snippet
> at the bottom is there so nobody has to invent one.
>
> `social-wiring` runs against the **prod Supabase project, which dev shares**.
> Applying anything here is a production change and therefore the user's decision,
> never an agent's.

## State as of 2026-08-18

| Migration | Applied | Verified how |
|---|---|---|
| `001`–`047` | ✅ (assumed; predates this record) | not re-verified |
| `048_clientes_person_layer.sql` | ✅ | live: `clientes`, `cliente_touches`, `cliente_merges` all exist |
| `049_imoveis_place_name_collision_fix.sql` | ❓ not verified | — |
| `050_cliente_revisao_rejeitadas.sql` | ✅ | live: `cliente_revisao_rejeitadas` exists |
| `051_olx_portal_leads.sql` | ✅ | live: `olx_leads`, `olx_lead_events`, `leads.external_lead_id` all exist |
| `054_negociacoes_venda_collapse.sql` | ✅ **2026-08-18** | probe + apply + post-verify (below) |
| `056_card_hub_core.sql` | ✅ **2026-08-18** | probe + apply + post-verify (below) |
| `057_card_hub_documentos.sql` | ✅ **2026-08-18** | probe + apply + post-verify (below) |
| `058_clientes_inactivity_sweep.sql` | ✅ **2026-08-18** | probe + apply + post-verify (below) |

`052` and `053` are claimed by branches not yet on `dev` (`feat/imovelweb-portal-leads`,
`feat/grupo-olx-multitenant-receiver`) — **the numbers are taken, the migrations are not
applied.** This is exactly why `noctus.dev.next_migration_number` checks every local branch
and not just the directory.

## The 2026-08-18 apply

Each migration got a `BEGIN … <migration> … probe … ROLLBACK` dry run against the **live**
schema first, then a real apply, then a post-apply verification query. In order:
`054` → `056` → `057` (all depend on `048`'s `clientes`).

**`054` — collapse.** The dry run predicted 451 rows collapsing into 1 010 visible cards
out of 1 461 total, with `open_hidden_behind_closed = 0`. The real apply matched exactly,
and a post-check confirmed `chained_survivors = 0` (no survivor is itself collapsed) and
that the row total was **unchanged at 1 461** — nothing was deleted, which is the whole
design.

Worth recording because it contradicts the roadmap's headline number: the roadmap measured
**125** duplicate pairs on 2026-08-07; the real collapse was **451 rows across 322 groups**.
Not a defect — identity resolution has since attached ~10 200 clientes, so repeat-contact
people now share a `cliente_id`. Checked before applying: **0 groups span more than 30 days**
(206 of 322 collapse within one hour; 232 are the classic mixed lead+campaign double-trigger).
So no genuinely separate, months-apart negotiation was folded. **A future one could be** —
see the D17 note below.

**`056` — card core.** 7 tables, RLS enabled on every one, 2 policies each. Probe confirmed
the dependencies (`public.current_org_id()`, `lead_corretores`, `pipeline_stages`) all resolve.

**`057` — documents, LGPD.** 3 tables + the private storage bucket. Post-verify: bucket
`public = false`, 5 object-level storage policies, 9 document types of which **7 active** —
`rg` and `cpf` are seeded `ativo = false` and refused by construction until the LGPD
data-category intake in `LGPD-WARNINGS.md` is resolved by a human.

**`058` — D16 inactivity.** Two nullable columns on `clientes` + the per-org
`clientes_inactivity_config` table. Schema-only: **the migration changes no data.**

🔴 **But the SWEEP it enables will, and the number is large.** Measured on the live data at
apply time, against the ratified 180-day threshold:

| Threshold | Clientes still active | Swept inactive | % swept |
|---:|---:|---:|---:|
| 30 days | 381 | 9 823 | 96 % |
| 90 days | 1 515 | 8 689 | 85 % |
| **180 days (D16, ratified)** | **3 072** | **7 132** | **70 %** |
| 365 days | 5 498 | 4 706 | 46 % |
| 730 days | 9 086 | 1 118 | 11 % |

Total 10 204 clientes; contact history spans 2024-03-19 → 2026-08-18. Today **0** are
inactive and **0** are manually archived, so the first sweep tick is a step change from
nothing to 7 132.

**Nothing has happened yet** — the scheduler runs inside the deployed container and this
code is not deployed. The window to change the threshold (via `PUT /api/settings/
clientes-inactivity`, or by seeding a `clientes_inactivity_config` row) is **before the
first deploy**. Raised with the user 2026-08-18; 180 stays the ratified default until they
say otherwise. Recorded here because "70 % of the board disappears on first tick" is not
something anyone should discover from the UI.

## 🔴 Open item this apply surfaced

**D17 vs. the collapse rule.** `054` collapses on `cliente_id` alone, with no time or
deal-identity dimension. Today that is safe (no group spans >30 days). But D17 says a person
*accumulates* negotiations over time and closed ones stay as history — so a customer who
bought in 2024 and negotiates again now would have two legitimately distinct deals folded
into one board card. The card dialog does list every negotiation (`CardResumo.negociacoes`),
so nothing is lost or invisible; but the **board face** shows one card, and a second *open*
deal for the same person currently renders nowhere on the board. Revisit when the first
multi-month group appears — the query under "Verify" will find it.

## Verify (do this rather than trusting the table above)

```sql
SELECT
  (SELECT count(*) FROM information_schema.columns
     WHERE table_schema='social_wiring' AND table_name='negociacoes_venda'
       AND column_name IN ('substituida_por','colapsada_em'))            AS mig054,
  (SELECT count(*) FROM information_schema.tables
     WHERE table_schema='social_wiring'
       AND table_name IN ('cliente_notas','cliente_tags','cliente_tag_links',
                          'cliente_membros','cliente_lembretes',
                          'cliente_checklists','cliente_checklist_itens'))AS mig056,
  (SELECT count(*) FROM information_schema.tables
     WHERE table_schema='social_wiring'
       AND table_name IN ('cliente_documento_tipos','cliente_documentos',
                          'cliente_documento_acessos'))                  AS mig057;
-- expect 2 / 7 / 3

-- Has a multi-month collapse group appeared? (the D17 watch item)
SELECT cliente_id, count(*) AS n, max(created_at) - min(created_at) AS span
FROM social_wiring.negociacoes_venda
WHERE cliente_id IS NOT NULL
GROUP BY cliente_id HAVING count(*) > 1 AND max(created_at) - min(created_at) > INTERVAL '30 days'
ORDER BY span DESC;
```

**Keep this file updated in the same commit that applies a migration.** If that ever feels
like a chore worth automating, it is — a `noctus.dev.*` tool that diffs `migrations/` against
the live `information_schema` would remove the guesswork permanently.

## 061_atendimento_agendamentos.sql — APPLIED 2026-08-19

Verified against the live database before and after.

**Before:** table absent, `cliente_lembretes.agendamento_id` absent, 1 cliente
with a `data_entrega`.
**After:** table + 2 partial indexes + RLS (org-scoped SELECT for
`authenticated`, ALL for `service_role`); `cliente_lembretes.agendamento_id`
added; backfill produced exactly 1 agendamento
(`4d4abc19…`, 2026-08-20 15:00Z, lembrete 60min) with its pending reminder
re-pointed at it (`dispara_em` 14:00Z). Confirmed by query, not inferred.

**`clientes.data_inicio` / `data_entrega` / `lembrete_minutos_antes` /
`entrega_concluida` / `recorrencia` are now DEPRECATED as inputs.** Nothing
reads them to decide anything: `PATCH /api/clientes/{id}/datas` and
`services.patch_datas` were removed in the same commit, so the ONLY writer is
`agendamentos_service._sync_mirror`, which keeps `data_entrega` +
`lembrete_minutos_antes` as a derived cache of the soonest UPCOMING appointment.
That cache exists solely so the Clientes board's due pill (drawn from the
clientes LIST endpoint, not the card) stays correct without repointing that
query at a join across atendimentos → agendamentos for a thousand-row board.

Not dropped, deliberately: a dropped column is the one migration that cannot be
undone by re-running anything, and these still hold real values.

**Follow-up, still open:** repoint the clientes list query at
`atendimento_agendamentos` and retire the mirror. And
`NOC-REMEDIATE[reminder-delivery]` — reminders are scheduled correctly and
NOTHING DELIVERS THEM; the marker moved from `patch_datas` into
`agendamentos_service._sync_lembrete` when the former was removed.

---

## 067_documento_checklist.sql — applied 2026-08-21

> Applied to the live DB as `065_documento_checklist` before a parallel
> session's `065_campanhas.sql` reached `dev`. The FILE was renumbered to
> 067 (`check_migration_number_collision` caught the clash at integrate);
> the recorded Supabase migration keeps its original name, which is
> harmless — the DDL is `IF NOT EXISTS` and the table already exists.

`social_wiring.cliente_documento_checklist` created on the live database; RLS
enabled with both policies (org-scoped SELECT for `authenticated`, full access
for `service_role`), plus the unique `(cliente_id, item_key)` the upsert relies
on. Verified by querying `pg_class`/`pg_policies`, not assumed from a clean exit.

**The table stores TICKS, not the checklist.** The six required fields (Nome
Completo, Email, Data de Nascimento, Gênero, RG, CPF) are identical for every
client by definition, so the list lives in
`card_hub/documento_checklist_service.ITENS` and every card renders the same
one. Only "has this client provided it yet" is per-client data.

Materialising the six as rows per client was the obvious alternative and was
rejected: it turns the DEFINITION into data, so adding a seventh field would
need a backfill across every existing client, and until it finished, cards
created before and after would show different checklists.

Consequences worth knowing:

* `item_key` is identity, the label is presentation — renaming an item is a
  one-word code edit that every card picks up with ticks intact.
* No backfill was needed or run; a client with zero rows correctly reads as six
  unticked items.
* Retiring a key leaves its rows inert rather than deleting them, so an
  accidental retirement is reversible.

---

## 068 + 069 — found ALREADY APPLIED on 2026-08-24

> 🔴 **This file said nothing about them, and they were live.** They were
> authored on 2026-08-22 and reported as "file only, not applied". A direct
> query of the live database on 2026-08-24 found every object present. This
> is precisely the drift the header at the top warns about, caught by doing
> what the header says: verify against the database, never against a note.

They also do **not** appear in `supabase_migrations.schema_migrations`, so
they were applied as raw SQL rather than through `migration.apply` — the same
thing that happened to `067` (recorded there under its old name `065`). The
recorded history is therefore not a reliable index of what has run; the
catalog queries below are.

Verified present by querying `information_schema.columns`, `pg_constraint`
and `pg_indexes` — not inferred from a clean exit:

* `clientes`: `nome_completo`, `email`, `data_nascimento`, `genero`, plus
  `data_nascimento_origem` / `_documento_id` / `_em` / `_confirmado_por` /
  `_confirmado_em`.
* `cliente_documento_checklist.concluido` renamed to `concluido_manual`,
  nullable, no default — the derived-checklist shape.
* `cliente_documentos`: all seven `extracao_*` columns from 068 plus
  `extracao_descartada_em` / `_por` from 069.
* `cliente_documentos_extracao_status_check` covering
  `pendente|processando|ok|sem_dados|erro`.
* `cliente_documento_acessos_acao_check` widened to include `extract`.
* `idx_sw_cliente_documentos_sugestao_pendente`.

`cliente_documento_tipos` confirms `rg` and `cpf` at
`categoria_lgpd='identidade'`, `retencao_dias=1825`, `identidade=true`.

**Data shape at the time (10.255 clientes):** `nome` populated on 10.150 rows;
`nome_completo`, `email`, `data_nascimento` and `genero` populated on **zero**.
The four columns 068 added were empty across the board — which is why the
"Nome Completo" checklist item could never tick for anybody, and why 071
changed the derivation to read a name-shaped `nome` as well.

## 071 + 072 — applied 2026-08-24

`071_cliente_nome_oficial.sql`

* `clientes.nome_oficial` + `_origem` / `_documento_id` / `_em` /
  `_confirmado_por` / `_confirmado_em`.
* `cliente_documentos.extracao_nome` / `_confianca` / `_rotulo`, and COMMENTs
  on 068's unprefixed `extracao_confianca` / `extracao_rotulo` recording that
  they describe the BIRTHDATE (they cannot be renamed — 068 is applied).
* `idx_sw_cliente_documentos_sugestao_nome_pendente`.
* `social_wiring.normalizar_nome(text)` — IMMUTABLE, so it can be indexed;
  `unaccent` is not marked immutable and would have foreclosed that.
* `social_wiring.vw_nome_conferencia` with `security_invoker = true`, so the
  caller's RLS applies. Without it the view runs as its owner and hands every
  org's names to any authenticated reader.

🔴 **The document's name is held BESIDE the registration's, never merged into
it.** An earlier draft overwrote `nome_completo` and kept the displaced value
in a `_anterior` column. Rejected: overwriting answers "how accurate is our
registration data?" exactly once, destructively, per row. Two columns keep the
question answerable across the whole base at any time, and
`vw_nome_conferencia` is that surface.

`072_extracao_retry.sql`

* `cliente_documentos.extracao_tentativas` (NOT NULL DEFAULT 0), backfilled to
  1 for rows already in a terminal state so the sweep does not read them as
  never-attempted. Rows stranded in `pendente`/`processando` stay at 0 on
  purpose — they get their full retry budget, which is the recovery this is
  for.
* `idx_sw_cliente_documentos_extracao_pendente`, partial on the two
  non-terminal states.

Backfill touched 0 rows: only 1 document existed and it had no extraction.

---

## 073–078 — backfilled 2026-08-25

These landed on the live database between 2026-08-24 and 2026-08-25 and were
recorded in `social_wiring.schema_migrations` (the machine ledger) but not
here. Backfilled on contact rather than left silent; row counts below were
read from the live database at backfill time, not reconstructed.

`073_atendimento_compradores_e_checklist.sql` · `074_cliente_vinculo.sql`
— a second buyer on a deal, modelled as an edge table onto `clientes` rather
than a person table of its own, plus the checklist fields that gate the move.

`075_imovel_dados_cartorio.sql` — `imovel_dados` (matrícula number, registry
number, prefeitura) + `imovel_documentos` (matrícula, guia IPTU). Deliberately
NO access log and no retention clock: a matrícula is a public registry
document about a property, not personal data. 0 rows at backfill.

`076_imovel_dados_para_registry.sql` — corrective. 075 FK'd `imovel_dados` to
`imoveis`, the disposable Vista mirror, so a delisted property would have
taken its authored cartório data with it. Measured before the fix: 1062 of
3017 registry imóveis (35%) were already absent from the mirror, and they were
the SOLD ones. Repointed to `imovel_registry`, which is permanent.

`077_atendimento_negociacao.sql` — `negociacao_defaults` (org-level split) +
`atendimento_negociacao` (PK = atendimento_id, CHECK that the internal split
sums to 100). Named `atendimento_negociacao`, not `negociacoes`: migration 060
records the owner's own decision to rename away from that word after it
collided with a funnel stage name. 0 rows at backfill.

`078_atendimento_financiamento.sql` — `atendimento_financiamento` (three-valued
`situacao`) + `atendimento_documentos` + `atendimento_documento_acessos`.
Unlike 075, LGPD-complete: an imposto de renda is a person's declared income,
so every content read appends to the access log. `retencao_ate` shipped NULL
pending the owner's decision — answered by 079. 0 rows at backfill.

## 079 — `079_documento_retencao_politicas.sql`

* `documento_retencao_politicas`: the controller-owned retention policy,
  two-tier (`org_id IS NULL` = platform default, an org row overrides it).
  Moves retention off `cliente_documento_tipos.retencao_dias`, where only a
  migration could change it, onto a table the Settings screen edits.
* Seeded 17 platform rows: 9 for the `cliente` surface, **copied by SELECT
  from the live `cliente_documento_tipos`** rather than retyped, and 8 for the
  `atendimento` surface (the recommendation — 10y for the pacto/certidão set,
  5y for the comprovante de residência, 2y for the FGTS set; rationale on each
  row's `motivo` and in `LGPD-WARNINGS.md`).
* Verified against the live database after apply: all 9 cliente values are
  `IS NOT DISTINCT FROM` their catalogue counterparts, so this migration
  changed no effective retention for any existing document.
* `cliente_documento_tipos.retencao_dias` kept as a one-release rollback path
  and COMMENTed as superseded. No data changed on that table.

Touched 0 existing rows.

## 080 — `080_vw_lead_corretor_contagem.sql`

* `vw_lead_corretor_contagem` — lead count per broker, grouped in the
  database, `security_invoker = true` (same posture as `vw_nome_conferencia`).
* Replaces an N+1 in `dimensions_service.list_corretores_with_lead_count`:
  29 brokers meant 30 sequential PostgREST round trips. Measured in prod on
  2026-08-25, `GET /api/leads/corretores` was the slowest endpoint the
  container served — 3343ms / 2083ms / 1828ms in one 25-minute window, against
  a p50 of 6.4ms — and the app shell fetches it on every page.
* The counting was never the bottleneck: `idx_sw_leads_org_corretor` already
  covers every one of those counts. The round trips were.
* Verified against the live database after apply: 29 brokers, **0 divergences**
  between the old per-broker COUNT and the view, 12.087 leads attributed.

A view — no table created, 0 rows touched.

## 081 — `081_portal_roi_vendas_da_negociacao.sql`

* `vw_portal_roi` now counts won deals from the funnel, not only the
  manually-typed `lead_vendas` rows. Attribution runs
  `atendimento_negociacao → atendimentos.lead_id → leads.origem_id`; a sale is
  `status='aceita' AND closed_at IS NOT NULL`, which is the pair
  `pipeline/routers/boards.py` sets on accepting a proposal and the only
  definition of "won" the codebase has.
* Why it was empty: `lead_vendas` and `lead_campanhas` both held **0 rows**.
  The ROI screen showed 13.379 leads and 0 vendas because the sale had to be
  typed a second time, in a place nobody goes.
* Verified against the live database after apply: the attribution path
  resolves for **1.282 of the 1.284** atendimentos that carry a lead
  (all currently attributed to "Meta Ads (Leads)"). The 7 already-won deals
  are NOT attributable — 5 carry no `lead_id` at all and 2 have leads that
  predate `origem_id` — so the screen fills as deals close from here, not
  retroactively. Stated rather than implied: this wiring is correct and its
  history is empty.
* The two vendas sources are summed and must stay disjoint; there is no shared
  key that could detect a deal entered in both. Safe today (`lead_vendas` is
  empty) — see the migration header before building a manual-entry UI for it.

A view — no table created, 0 rows touched.

## 082 — `082_roteiros_visitas.sql`

✅ **APPLIED + VERIFIED 2026-08-26** (user go-ahead given after the row counts
were stated). Verified live immediately after: `roteiros` 6 columns, `visitas`
10, `visitas_registry_fk` → `imovel_registry` ON DELETE CASCADE, RLS enabled on
both with 4 policies, 4 indexes, and `vw_imovel_visita_contagem` queryable.
Zero existing rows touched — every statement was a CREATE.

* `roteiros` + `visitas` — the qualificação → visita funnel gets a real object.
  A visit used to be an agendamento with `tipo='visita'`: one property, no
  order, not printable, and — the reason this exists — not countable.
* `visitas.status` is three-valued (`pendente` / `realizada` / `nao_realizada`),
  never a boolean. "Hasn't happened yet" and "didn't happen" are different
  facts; merging them files every future visit under "did not".
* 🔴 **`visitas (org_id, codigo)` FKs to `imovel_registry (org_id,
  codigo_canonical)`, NOT to the `imoveis` mirror** — the same ruling 063 made
  and 076 had to re-make after 075 got it wrong. The mirror holds only ACTIVE
  Vista listings and 1062 of 3017 registered imóveis (35%, prod 2026-08-25)
  have already left it. A mirror FK would reject a third of the catalog at
  INSERT and delete visit history on delist — i.e. destroy exactly the
  2024→2028 record the FK was asked for. `test_migration_082_roteiros_visitas
  .py::TestFKTargetsTheRegistry` holds it shut.
* `vw_imovel_visita_contagem` — per-imóvel visit counts, `security_invoker =
  true` (071/080 posture), grouped on the registry código so a sold imóvel
  keeps its history. Written WITH the tables rather than after an N+1 is
  discovered (080's lesson, applied early).
* The CHECK on `atendimento_agendamentos.tipo` is deliberately NOT narrowed:
  live rows carry `'visita'`, and a migration that rejects data which already
  exists is a break, not a cutover. The Agendar button stops OFFERING it.
* No `proprietario_*` column: Vista exposes no owner data (D1, user-ratified
  2026-08-25), and a column nothing can write is a placeholder side. Its
  destination when a source exists is `imovel_dados` (075).

## 052 — `052_imovelweb_portal_leads.sql`

✅ **APPLIED + VERIFIED 2026-08-26.** Landed out of numeric order: the file was
authored 2026-08-18 on `feat/imovelweb-portal-leads` and merged today, long
after 053–082 had shipped. The slot was reserved and still free, so it kept its
number rather than being renumbered — renumbering would have broken every
reference in the project's own docs and tests.

* `imovelweb_lead_events` (the durable delivery inbox, PK = vendor eventId),
  `imovelweb_leads` (the lossless ledger) and `imovelweb_agencies` (the
  tenant-resolution key). All three created EMPTY; RLS on, 6 policies,
  8 indexes.
* Checked against prod BEFORE applying, because this migration is **not**
  purely additive — unlike 082 it touches two live tables:
  - `ALTER TABLE leads ADD COLUMN IF NOT EXISTS external_source/external_lead_id`
    — already present (051 added them), so a no-op.
  - `CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_leads_org_external_lead` — already
    existed (051), so a no-op. Had it NOT existed, a unique index over 13.478
    live leads could have failed on a duplicate; verified first rather than
    attempted.
  - `integration_accounts_provider_check` is DROPPED by dynamic lookup and
    re-ADDed one value wider (`+ imovelweb`). Verified beforehand that the
    providers actually in use are `gmail, meta, n8n, youtube` and that
    **0 rows** would violate the new list. Confirmed after: `leads` still
    13.478 rows, `integration_accounts` still 5.
* 🔴 **Applying it does NOT make the integration live**, and that separation is
  the point. The receiver 401s every delivery while no secret is configured
  (`bypass_when_unset=False`), and the MCP connector is not registered in
  `.mcp.json`. What applying it DOES buy: the two new scheduled jobs
  (`imovelweb_leads_retry` */15, `imovelweb_reconcile` hourly) find an empty
  queue and no-op cleanly. Without the tables they would have queried a missing
  relation every fifteen minutes forever — swallowed by the jobs' own
  `except`, so not fatal, but permanent error noise in prod.
* Gate 2 (live traffic) still needs vendor credentials — see
  `projects/imovelweb-portal-leads-ingestion/HANDOFF.md` §1.

## 105–112 — applied 2026-09-14 (owner-approved, ahead of the certidões TRF3/CENPROT release)

✅ **APPLIED + VERIFIED 2026-09-14** via `noctus.dev.migrate_product social-wiring confirm=true`
(which records each file in `social_wiring.schema_migrations`). `103` was already live
(`cliente_documento_tipos` held `certidao_casamento`), so the tool's pending set was exactly
`105`→`112`.

**Why now.** The `dev` tip being promoted reads columns these migrations create — e.g.
`_process_single_certidao` selects `resultado_origem, confirmado_por` (107). Deploying that image
without them would have broken certidão processing, including the TRF3/CENPROT fixes the release
existed to ship.

**Probe before.** Per-migration `information_schema` probes showed every object from 105–112
absent. Each file was scanned for data-touching statements first:
* `105` — `UPDATE api_tokens SET expires_at = now() + 365 days WHERE expires_at IS NULL`: 1 live
  token in prod at the time.
* `107`, `109`, `111`, `112` — `DROP CONSTRAINT IF EXISTS` + re-`ADD` (idempotent);
  `111` also relaxes `imovel_documento_acessos.documento_id` to NULLable under the new
  `um_alvo` CHECK (existing rows carry `documento_id`, so they satisfy it).
* `108` — `DROP POLICY IF EXISTS` + `CREATE POLICY`.
* No `DROP TABLE`, `DELETE` or `TRUNCATE` in any of the eight.

**Post-verify (15/15 present):** `api_token_audit` + `api_tokens.expires_at` and no live token left
without expiry (105) · `atendimento_contratos`, `atendimento_contrato_versoes` (106) ·
`certidao_resultados.resultado_origem`, `.confirmado_por`, `certidao_resultado_acessos` (107) ·
`org_testemunhas` (108) · `matricula_atos`, `matricula_extracoes.codigo` (109) ·
`cliente_documentos.extracao_estado_civil` + the `certidao_nascimento` document type (110) ·
`imovel_documentos.retencao_ate` (111) · `atendimento_contrato_versoes.contexto_sha256` (112).

**PostgREST.** None of the eight files ends with a schema reload, so
`NOTIFY pgrst, 'reload schema';` was run once after the apply — without it the API would not see
the new columns until PostgREST restarted.

## 113 — applied 2026-09-14 (owner-approved, ahead of the ABNT formatting release)

✅ **APPLIED + VERIFIED 2026-09-14** via
`noctus.dev.migrate_product social-wiring target=113_transcricao_formatacao.sql confirm=true`
(recorded in `social_wiring.schema_migrations`). The dry run's pending set was exactly `113`.

**Why before the deploy.** The formatting release reads and writes these columns
(`matriculas` and `certidoes` transcript routes, `RESULTADO_COLUNAS_SEM_TEXTO`). The file is
additive and idempotent (`ADD COLUMN IF NOT EXISTS` only, no data touched), so applying it
while the previous image still runs is harmless — that image never selects the new columns
by name, and `texto_extraido` starts NULL on every existing row.

**Post-verify (4/4 present, `information_schema.columns`):**
`matricula_extracoes.formatacao` jsonb NOT NULL default `'[]'` ·
`certidao_resultados.formatacao` jsonb NOT NULL default `'[]'` ·
`certidao_resultados.texto_extraido` text NULL ·
`certidao_resultados.tem_transcricao` boolean, `is_generated = ALWAYS`.

**PostgREST.** `NOTIFY pgrst, 'reload schema';` run once after the apply.

**Follow-up (not done by this apply).** The 5 matrículas whose `texto_extraido` still carries
literal `**bold**` / `<u>` markers keep `formatacao = '[]'` until re-transcribed — see the
migration header and `NOC-REMEDIATE[transcricao-formatacao-backfill]`.

## 114–128 — applied 2026-09-16 (owner-approved)

- **114–118** (contract F6 data wave): present in the live schema before the F6 deploy. The `supabase_migrations` ledger is incomplete for this product, so this was confirmed by probing the tables and columns each file creates.
- **119** `cliente_identidade_ativacao` and **120** `contrato_versao_docx_artifact`: applied before the image that writes `docx_storage_path` was deployed (`9e22d7e7`).
- **121–128** (edição-fotos R1: jobs, `llm_usage`, `fotos_*`, buckets, `status_pagina`): applied after core `046`.
  - **123 failed on first apply** with 42P01: `fotos_lote_visivel` was created before `fotos_lotes`. The script rolled back whole, so nothing was half-applied. It was fixed in `71d279e5` and re-applied cleanly, followed by 124–128.

All were applied one file per request (each request is one implicit transaction) and recorded in `social_wiring.schema_migrations`.

## 215 — org_imobiliarias (signing companies per org) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (projects/signing-companies/CONTRACT.md). Creates `org_imobiliarias`, adds `atendimento_contratos.imobiliaria_id`, backfills the org's current company as registry entry #1 and points every existing contract at it, org-picker RLS, acting-audit attach, `status_pagina('imobiliarias')`. Applying it is the tech-lead's + owner's call; apply BEFORE deploying the image that reads it.

## 216 — cliente_origens_excluidas (tombstones for deleted clientes) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (owner decision "mark as deleted, keep leads"). Creates `cliente_origens_excluidas` (UNIQUE (origem_tabela, origem_id), org-picker RLS, acting-audit attach). `excluir_cliente` writes one tombstone per touched source; `run_backfill` skips tombstoned sources. Apply BEFORE deploying the image that reads/writes it (the new code writes the table on every cliente delete).

## atendimento_propostas (file: `*_atendimento_propostas.sql`) (proposta = offer snapshot) — APPLIED as 222 (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (projects/sw-lead-to-contract/CONTRACT.md §4.1). Creates `atendimento_propostas` (status CHECK, `valor_proposto > 0` CHECK, partial UNIQUE one `aceita` per atendimento, org-picker RLS, acting-audit attach). Apply BEFORE deploying the image that reads/writes it.

## 219 — visita_feedback (visitas.nao_realizada_motivo/realizada_em, roteiros.feedback_status/feedback_em/hora_visita) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (sw-lead-to-contract CONTRACT §3.1). Additive columns + CHECKs + a partial index; no new table. Apply BEFORE deploying the image that reads/writes them.

## 224 — cs_cerebro (Segundo Cérebro: brains, answers, imports, extractions, profile bio) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (projects/core-studio-build/specs/cerebro-contract.md §2 + §10). Creates `cs_brain_templates`/`cs_brain_questions` (seeded from `cerebro_templates.py`), `cs_brains`, `cs_brain_answers`, `cs_brain_imports`, `cs_extractions`, `cs_extraction_targets`, `cs_marca_perfil`, `cs_brain_append()`, the private `social-wiring-cerebro` bucket and `status_pagina('media-creation-cerebro','desenvolvimento')`. `transcricao_id` columns are plain uuids until `social_wiring.transcricoes` exists (`NOC-REMEDIATE[fk-transcricoes]`). Requires 217. Apply BEFORE deploying the image that reads/writes it.

## 226 — imovel_captacao_manual (manual captação + deal refs on imovel_dados + `imoveis_catalogo` view) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (projects/sw-lead-to-contract/CONTRACT.md §8, S6). Creates `imovel_captacao` (FK → `imovel_registry`, org-picker RLS, acting-audit attach), adds `imovel_dados.processo_atual_numero/drive_folder_url/drive_folder_id` (+ Drive-URL CHECK) and the `imoveis_catalogo` view (`security_invoker`, Vista ∪ manual). Apply BEFORE deploying the image that reads it (the list route reads the view).

## 227 — campanha_veiculacoes_nivel_not_null (218's nivel CHECK let NULL through for meta_ads) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (fix-forward of 218, caught post-deploy by `verify_db_guards` probe `social_wiring.campanha_veiculacoes.meta_requires_nivel`). Recreates `campanha_veiculacoes_nivel_valido` with `nivel IS NOT NULL` on the meta_ads arm — a CHECK passes on NULL, so `nivel IN (...)` alone never refused a missing level. Pre-check refuses if any meta_ads row already has nivel NULL (prod table was empty at authoring). No image dependency — apply any time.

## 225 — transcricoes (shared voice transcription: table, reservar_transcricao quota RPC, private sw-transcricoes bucket, cs_* transcricao_id FKs) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-09 (projects/core-studio-build/specs/transcription-contract.md S3). Requires 224. Apply BEFORE deploying the image that reads/writes it. The kill switch `transcricao_habilitada` ships OFF.

## 229 — cs_geracao (Geração: Meu Perfil columns, taxonomies, Biblioteca, Headlines, Roteiros, Chat, Treinamentos, library transcription lane) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (projects/core-studio-build/specs/geracao-contract.md §2, BE-0). Adds `cs_marca_perfil.nichos/profissoes/apresentacao_magnetica/ctas`; creates `cs_nichos`/`cs_profissoes`/`cs_formatos_video`/`cs_treinamentos` (seeded from `geracao_taxonomias.py`), `cs_perfis_monitorados`, `cs_virais`, `cs_biblioteca_referencias`, `cs_headline_lotes`, `cs_headlines`, `cs_roteiros`, `cs_chat_conversas`/`cs_chat_mensagens`, `cs_memorias`, the private `sw-biblioteca` bucket and 10 `status_pagina(media-creation-*, desenvolvimento)` rows. Adds `transcricoes.origem` and `reservar_transcricao_biblioteca()`, and REDEFINES `reservar_transcricao()` so every voice counter sees only `origem=usuario`. Requires 217, 221, 224 and 225. Apply BEFORE deploying the image that reads/writes it; `predeploy_check` `schema_drift` fails until applied. Library ingestion stays OFF (`biblioteca_ingestao_habilitada`, default OFF) until the security review is recorded.

## 233 — cs_biblioteca_optouts (Biblioteca de virais opt-out / deletion registry) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (projects/core-studio-build/specs/geracao-contract.md §9.3, BE-OPTOUT). Requires 229. Platform-wide `cs_biblioteca_optouts` (UNIQUE normalized handle, `origem` email|dpo|admin), RLS on with a service_role-only policy, `REVOKE ALL` from authenticated/anon. Apply BEFORE deploying the image that reads/writes it; `predeploy_check` `schema_drift` fails until applied.

## 238 — clientes_email_proveniencia (email provenance quintet for the ficha cadastral e-mail) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10. Adds `clientes.email_origem/_documento_id/_em/_confirmado_por/_confirmado_em` (nullable, idempotent). Apply BEFORE deploying the image that writes them; `predeploy_check` `schema_drift` fails until applied.

## 239 — spawn_funil_card_sem_descarte_silencioso (org-scoped meta-lead unique + no silent card drop + funil_card_anomalias) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (prod incident: 6 funil cards silently dropped by `ON CONFLICT DO NOTHING` against the GLOBAL `uq_sw_atendimentos_meta_lead`). Replaces that index with `uq_sw_atendimentos_org_meta_lead (org_id, meta_ads_lead_id)`, creates `funil_card_anomalias` (RLS: org select, service_role all), and redefines `spawn_funil_card()` without DO NOTHING (same-org collision handled + recorded; other violations raise). Apply BEFORE deploying; `predeploy_check` `schema_drift` fails until applied. After apply: backfill the 6 lost cards.

## 241 — cs_esteira (Esteira de reels: cs_posts, cs_equipe, `esteira` pipeline CHECK widening, post card hub, cs_rebind_roteiro, status_pagina) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (projects/core-studio-build/specs/esteira-contract.md §2, BE-0). Widens `pipeline_stages`/`pipeline_movimentos` pipeline CHECK to include `esteira` and the `papel` CHECK to gravacao/postado/cancelado; creates `cs_equipe`, `cs_posts` (composite FKs on `(id, marca_id)` to `cs_headlines`/`cs_roteiros`, `ON DELETE SET NULL (col)`), `UNIQUE (id, marca_id)` on both library tables, `cs_headline_lotes.post_id`, the generated `cs_post_*` card hub + private `sw-esteira` bucket, `cs_rebind_roteiro()` (service_role only), and 3 `status_pagina` rows (the legacy `media_creation` row is untouched; A-3 deactivates it in wave 3). Requires 034, 087, 224, 229. Apply BEFORE deploying the image that reads/writes it; `predeploy_check` `schema_drift` fails until applied; then run `verify_db_guards` for `_SW_241_PROBES`.

## 242 — cs_legenda_geracoes (durable counter for the Esteira AI-caption daily cap `legendas_dia_usuario`) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (esteira-contract.md §5.3, BE-2). One row per caption generation (model reached), `post_id` ON DELETE SET NULL (deleting a post does not refund quota), index `(org_id, user_id, created_at DESC)` for the rolling-24h count, RLS: own-org SELECT + service_role ALL. No CHECK/UNIQUE/trigger, so no GuardProbe. Requires 241. Apply BEFORE deploying the image that reads/writes it; `predeploy_check` `schema_drift` fails until applied.

## 244 — contacts.email_optin + email_confirmed_at (email-marketing P1b(d) double opt-in) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (`projects/email-marketing-p1b-CONTRACT.md` § (d)). Additive + idempotent: `email_optin TEXT NOT NULL DEFAULT 'not_required'` with the named `contacts_email_optin_check` (`not_required|pending|confirmed`, added only if absent) and `email_confirmed_at TIMESTAMPTZ`. Existing rows (incl. WhatsApp contacts — `contacts.status` is untouched) become `not_required`. Apply BEFORE deploying the image that reads/writes it (the campaign/automation send gate selects `email_optin`); `predeploy_check` `schema_drift` fails until applied; then run `verify_db_guards` for `social_wiring.contacts_email_optin_check`.

## 243 — automation_enrollments.pause_reason + paused_at (email-marketing step executor) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10. Additive + idempotent (ADD COLUMN IF NOT EXISTS). The step executor records why it paused an enrollment (webhook step, malformed config, missing template/list); Automações shows it; re-enrolling clears it. No CHECK/UNIQUE/trigger, so no GuardProbe.

## 245 — DROP the retired legacy `mailing` schema — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (owner decision: retire legacy mailing; value harvested into email_marketing). REQUIRES core 077 (removes `mailing` from authenticator's pgrst.db_schemas) applied FIRST — 245 refuses while `mailing` is still exposed (dropping an exposed schema can break PostgREST's schema reload for every product). Prod `mailing`: 16 tables, 0 rows except status_pagina 9; no outside dependency. Snapshot (catalog + every row): `~/.noctusai/private/incidents/2026-10-10-mailing-teardown/`. Order at release: `migrate_product core sha=<blessed>` → `migrate_product social-wiring sha=<blessed>`.

## 246 — status_pagina_media_creation_desativado (retire the legacy Criação de mídia page, A-3) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-10 (esteira-contract.md §A, A-3, FE-Z). Sets `status_pagina.media_creation` to `desativado`; no data touched (legacy posts/brand-kit tables + routers stay). Requires 241. Apply together with the image that ships the `/media-creation` → Carrosséis/Branding redirect.

## 248 — link_clicks: drop ip_address + user_agent (LGPD — clicks store nothing personal) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-11 (owner decision relayed by noc-0: click tracking must store no IP and no user agent). Destroys any captured values with the columns. The writer stopped sending them in the same commit. Between apply and the new image going live, an old-image click insert would fail; harmless in practice because prod sends no marketing email yet (Resend webhook secret + frontend base URL unset), so no tracked links exist.

## 250 — cs_roteiros.estrutura (Roteiro Avançado: beat order) — APPLIED (seen in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-11 (owner decision "both structures"). Additive + idempotent: `estrutura TEXT NOT NULL DEFAULT 'corestudio'` (every existing row was generated with the CoreStudio order, so the default is the truthful backfill) with the named `cs_roteiros_estrutura_check` (`corestudio|metodo`, DROP IF EXISTS + ADD). Requires 229. Apply BEFORE deploying the image that reads/writes it (create/reprocessar insert `estrutura`); `predeploy_check` `schema_drift` fails until applied; then run `verify_db_guards` for `social_wiring.cs_roteiros_estrutura_check`.

## 252 — status_pagina_lais (nav keys `lais_conversas` + `lais_configuracoes` for the Lais group) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-13 (owner decision: WhatsApp leaves "Conexões" and becomes the "Lais" chatbot group, /lais/conversas + /lais/configuracoes). Inserts both rows copying the CURRENT `whatsapp_chat` status (guard: refuses if that row is absent); `whatsapp_chat` row kept (/whatsapp-chat now redirects). ON CONFLICT DO NOTHING; no CHECK/UNIQUE/trigger, so no GuardProbe. Requires 014. Apply together with (or before) the image that ships the Lais nav group — until applied, the two Lais nav items stay hidden (routes still reachable directly).

## 253 — cs_roteiros.estrutura value rename (corestudio→cta_inicio, metodo→cta_final) — APPLIED (verified in prod social_wiring.schema_migrations 2026-10-13)

Authored 2026-10-13 (owner decision "no leftovers from Core"). Drops `cs_roteiros_estrutura_check`, rewrites existing rows, sets the default `'cta_inicio'`, re-adds the same-named CHECK (`cta_inicio|cta_final`). Idempotent. Requires 250. Apply BEFORE deploying the image that reads/writes the new values (create/reprocessar insert `cta_inicio`/`cta_final`); until then an old-values DB rejects them. Then run `verify_db_guards` for `social_wiring.cs_roteiros_estrutura_check`. (Renumbered from 252 at integrate: 252 was taken by `status_pagina_lais`.)

## 254 — extracao_leitura_resultados (model-routing learning loop) — APPLIED (applied in prod by noc-0 release 8cdea6928, 2026-10-14)

Authored 2026-10-13 (owner direction: route each document/field to the measured best model, conciliate only doubtful reads, learn from outcomes). New table, one row per critical field of a routed identity read: model, trust-gate verdict + reasons, fallback ran, agreement, outcome, cost, and the later human resolution. Fingerprints only (24-bit), never values. RLS mirrors 138 as converted by 211 (own-org SELECT via current_org_id_for('social_wiring'), service_role ALL). Additive + idempotent; the writer (`card_hub.leitura_resultados`) logs and continues while the table is absent, so apply order vs image is free — apply BEFORE relying on the recalibration export.

## 257 — status_pagina: CoreStudio pages to producao — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-14 (owner decision: Esteira + the media-creation pages leave 'desenvolvimento'). Moves 11 rows still in 'desenvolvimento' to 'producao' (dashboard, chat, cerebro, esteira, headlines-gerar/-sugeridas/-favoritas, perfil, pesquisa, pesquisa-extrair, roteiros). Keeps biblioteca + minha-biblioteca (Biblioteca ingestion is an open owner topic) and treinamentos (no lesson has a video yet). Idempotent; requires 241. Apply order vs image is free (data-only, the nav reads it at request time).

## 256 — cs_research_variables.corestudio_id → referencia_id — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-14 (owner decision "no leftovers from Core"). Pure rename, guarded on the old name (idempotent). No runtime code selects the column, so apply order vs image is free. 217 stays immutable; `test_pesquisa` compares 217 against the seed rendered with the pre-rename name.

## 258 — lais_agente_roteamento (Julia routing fields + snapshot table) — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-14 (Lais slice W1, contract `projects/julia/specs/julia-agent-contract.md` §5 / §10.1 H3 / §11.1 / §11.4). Adds `whatsapp_connections.agente_leads_ativo|agente_leads_key|agente_leads_ativado_em|agente_handoff_notificar_user_id`, `whatsapp_chats.agente_pausado|agente_conversation_id`, the snapshot table `lais_agente_chats_preexistentes` (PK `(connection_id, chat_id)`, RLS own-org select + service_role) and two CHECKs on `whatsapp_connections` (`agente_leads_ativo` ⇒ non-empty `authorized_numbers`; ⇒ `ativado_em` + `key`). Additive + idempotent (replayed twice on PGlite by pre-commit). Apply BEFORE deploying the image that reads these columns: the stores read them defensively (an un-migrated row is "Julia off"), but the new `/api/lais/agente` routes write them. 255 (the privacy notice) is independent. Julia stays OFF until the owner switches a connection on — and the switch needs the agents side (A2) live.

## 259 — status_pagina: Lais › Agente (`lais_agente`) — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-14 (Lais slice W2). One `status_pagina` row (`lais_agente`) copying the status of `whatsapp_chat` at apply time (same rule as 252), so the new `/lais/agente` nav item shows. Idempotent (`ON CONFLICT DO NOTHING`), no CHECK/UNIQUE/trigger. Apply with (or before) the image that ships the page; until then the nav item is simply hidden (the route itself still works by URL).

## 265 — condomínios master list — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-14. Adds `condominios`, `condominio_aliases` (unique `(org_id, alias_normalizado)`), append-only `condominio_eventos` (trigger refuses UPDATE/DELETE), the `condominio_imoveis` resolution view (`security_invoker`; manual `imovel_dados.empreendimento_manual` wins over the Vista mirror) and the `status_pagina` row `condominios` = `producao`. RLS: own-org SELECT + service_role; no authenticated writes (the API writes through the admin client). Additive + idempotent; nothing on the Vista mirror is written. Apply BEFORE deploying the image that mounts `/api/condominios`; until applied the page's calls 500 (tables absent) and the nav item is hidden (no status_pagina row). After applying, an admin clicks "Gerar sugestões" once.

## 297 — data-subject requests registered for a human — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-21. `julia_solicitacoes_titular` (org, lead `contato_id`, chat, LGPD `tipo`, `trecho_lead` <= 500, `recebida_em`, `prazo_em`, `status` aberta|em_analise|atendida|negada|cancelada, `decidido_por/em`, `motivo_decisao`, admin-notice status/error) — backend-only (RLS service_role, REVOKE anon/authenticated) — plus the `status_pagina` row `julia_opt_outs` (copies `julia_leads`). Replaces the removed keyword auto-erase: Julia registers a request through `POST /api/julia/ferramentas/solicitacao-titular`; an admin decides. Idempotent, forward-only. Apply BEFORE deploying the image that mounts `/api/julia/opt-outs` and the tool route; until applied the Opt-outs page's request tab and the tool 500 (table absent) and the nav item is hidden (no status_pagina row).

## 299 — participação decision (descartado_*) + obrigacoes_vendedor_local — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-21 (contract scoring, deal 857). Adds `cliente_empresa_participacoes.descartado_por|descartado_em` (the Empresas section's "Não é do vendedor" — survives a Crednet re-read; `confirmado_*` already existed since 167) and `atendimento_negociacao_termos.obrigacoes_vendedor_local TEXT NOT NULL DEFAULT 'onus'` (vocabulary `onus|certidoes` enforced by the PUT body + service + generator gate, no DB CHECK). Additive + idempotent. Default `onus` keeps every existing contract byte-identical. Apply BEFORE deploying the image that mounts `PATCH /api/clientes/{cliente_id}/empresas/{empresa_id}/participacao` and writes the new termos key (an un-migrated DB 500s those writes).

## 302 — certidao_resultados.emitida_em_origem — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-22. Adds `certidao_resultados.emitida_em_origem TEXT` (NULL = printed/registry/typed; `metadados_pdf` = date inferred from the PDF CreationDate when a CENPROT/Serasa consulta text carries no date). Additive + idempotent. Apply BEFORE deploying the image that reads/writes it (`RESULTADO_COLUNAS_SEM_TEXTO` selects it; an un-migrated DB 500s the partes read).

## 303 — natureza_transmissao_ampla — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-22. Widens two CHECK vocabularies: `matricula_ato_detalhes.natureza` (+ `adjudicacao`, `integralizacao`, previously lumped under `outro`) and `imovel_dados.ultima_transferencia_manual_natureza` (+ `doacao`, `partilha`, `adjudicacao`, `integralizacao`). Additive, idempotent. Apply BEFORE deploying the image whose reader types those natures (an un-migrated DB rejects the detalhes insert of an adjudicação/integralização act).

## 304 — repair_cancelado_manual_humano — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-23. Data repair: manual-origin consultas' human-filled resultados that `cancelar_processamento` had flipped to `erro` / "Cancelado manualmente pelo usuário." go back to `pendente` (erro_mensagem NULL). Scoped to manual, non-excluded consultas/resultados with evidence; recomputes nothing. Idempotent. Readers already treat such rows as `pendente`, so applying is not a deploy prerequisite; apply to clear the 23 damaged prod rows.

## 305 — natureza_cessao_direitos — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-23. Widens `matricula_ato_detalhes.natureza`'s CHECK with `cessao_direitos` (a compromissário's cession of promise rights, previously `outro`; NOT a transfer of ownership). Additive, idempotent. Apply BEFORE deploying the image whose reader types that nature (an un-migrated DB rejects the detalhes write of such an act).

## 306 — imovel_campos_manuais — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-24 (owner directive: no imóvel field is upload-only). Adds `imovel_dados.descricao_imovel_texto` (+ `_confirmado_por/_em`, the typed IMÓVEL: description that wins in the contract), `imovel_dados.ultima_transferencia_manual_transmitentes TEXT[]` (typed sellers; widens the 152 `_confirmado` CHECK to count a non-empty list, refuses names next to `sem_registro`), and the new table `imovel_certidoes_manuais` (CND IPTU / condomínio / matrícula certidão typed with no file; RLS select-own-org + service_role). Additive, idempotent. Apply BEFORE deploying the image that reads it: `documentos_service.certidoes` (imóvel page + contract loader) queries `imovel_certidoes_manuais`, so an un-migrated DB fails that read.

## 307 — certidao_consulta_manual_sem_documento — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-24 (F86). `certidao_consultas.documento` DROP NOT NULL + CHECK `origem='manual' OR documento non-empty` — a manual cell holder (certidão PDF upload) may be created for a party without CPF/CNPJ; an automatic consulta still requires it. Forward-safe, idempotent (every existing row satisfies the CHECK). Apply BEFORE deploying the image whose `garantir_celula` accepts a party without document (an un-migrated DB 500s that insert instead of the old 422).

## 308 — contrato_especificacoes — APPLIED (recorded in migrations-applied.json)

Authored 2026-10-24 (owner direction: contract specifications are selectable and scope the readiness). Adds `atendimento_contratos.especificacoes TEXT[]` + `especificacoes_versao INTEGER` (both NULL = legacy mode, readiness follows the derived switches). No CHECK — the vocabulary is the versioned code catalogue `contrato_gerador/especificacoes.py`, validated on write. Additive, idempotent. Apply BEFORE deploying the image that mounts `PUT /api/clientes/{cliente_id}/contratos/{contrato_id}/especificacoes` (an un-migrated DB 500s that write; reads tolerate the absent columns via `row.get`).

## 314 — julia_catalogo_fonte — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-03 (julia-v3, CONTRACT 12.7). New table `julia_catalogo_config(org_id PK, fonte 'vista'|'espelho' DEFAULT 'espelho', updated_by, updated_at)`: which catalog Julia's listing tools read per org. RLS service-role only (julia_* lockdown, 289). A missing row = `espelho`, so applying it changes nothing until `PUT /api/julia/catalogo-fonte` flips an org. Apply BEFORE deploying the image: the tools read the config row on every call (an un-migrated DB 500s the three listing tools). After deploy, the operator sets the One org to `vista`.

## 315 — imovel_notas — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-03 (owner direction: mirror + owned overlay with CRUD on what is ours). New table `social_wiring.imovel_notas` (internal notes per imóvel, FK to `imovel_registry`, RLS own-org select + service_role). Additive, idempotent. Apply BEFORE deploying the image that mounts `GET/POST /api/imoveis/{codigo}/notas` and `PATCH/DELETE .../notas/{nota_id}` (an un-migrated DB 500s those routes; no other route reads the table).

## 316 — imoveis_sync_execucoes — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-03 (Vista outage fallback). New table `imoveis_sync_execucoes`: one row per Vista imóveis refresh run (path listar|detalhes, status, counts, call counts), service-role only. Additive, idempotent. Apply BEFORE deploying the image: the scheduled refresh and `POST /api/imoveis/sync` write/read it (an un-migrated DB 500s the sync endpoints).

## 317 — vista_divergencias — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-04 (TRANSITIONAL, removable). `imovel_campo_conflitos.notas JSONB` (the drift note) + `vista_divergencias_config(org_id, ativa, destino_user_id)` (per-org flag `divergencia_vista_ativa`, missing row = OFF; the One org seeded ON). Additive, idempotent. Apply BEFORE deploying the image: the sync reads the flag row (an un-migrated DB logs the failure and skips divergences — the sync itself is unaffected).

## 318 — julia_linha_roteamento — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-04 (CONTRACT julia-line SW-A). `conversation_messages.origem` (lead|julia|humano|interno, NULLABLE, no backfill), `whatsapp_chats.categoria` (lead|equipe, default `lead`), and DROP of CHECK `whatsapp_connections_agente_exige_autorizados` (Julia no longer needs `authorized_numbers`). Additive/idempotent. Apply BEFORE deploying the image: the webhook writes `origem` / `categoria` (an un-migrated DB fails the inbound insert, which is logged and processed anyway, but the staff/echo rules need the columns).

## 319 — credentials_hide_encrypted_tokens — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-04 (Julia-line S8, owner: the platform-delivered agents token must be unreachable from the browser). Revokes the table-wide SELECT on `social_wiring.credentials` from anon/authenticated and re-grants only the non-secret columns, so `encrypted_tokens` is service-role only. Idempotent; no schema change. Safe before or after the image (the backend reads through the service-role client).

## 321 — whatsapp_connections_session_unique_hide_secrets — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-04 (Julia go-live hardening). `UNIQUE (base_url, session_name) WHERE transporte='waha'` on `social_wiring.whatsapp_connections` (one WAHA session = one line across orgs; the create route answers 409 `sessao_ja_vinculada`) and REVOKE of the table-wide SELECT from anon/authenticated with a column-level re-grant that leaves out `webhook_token` and `encrypted_api_key` (service_role only). **OPS before applying:** the migration aborts loudly if two WAHA lines already share a session; check first with `SELECT base_url, session_name, count(*) FROM social_wiring.whatsapp_connections WHERE transporte='waha' GROUP BY 1,2 HAVING count(*)>1;` and resolve by hand (nothing is merged silently). Apply BEFORE deploying the image (the create route relies on the index as its race backstop; without it the route-level check still holds). Idempotent.

## 323 — julia_permitidos — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-05 (owner: "add the allowlist with a switch on/off, so I can set my own number so she only replies to me at first"). Adds `social_wiring.julia_permitidos` (per-org allowlist, UNIQUE (org_id, numero), service-role-only RLS) and `julia_protecao_config.permitidos_ativo boolean NOT NULL DEFAULT false`. Additive and idempotent; safe before or after the image (the previous image ignores both). Apply BEFORE the image that reads them: without the table, a switch that is ON fails CLOSED (no number is Julia's).

## 345 — imobshot_card_transition_log — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-15 (EOA debt: 344's hand-written `imobshot_eventos`). Renders the seed `transition_log` for the card (`imobshot_card_events` + the `imobshot_card_*` RPCs + the shared `transition_log_erasures`), copies every `imobshot_eventos` row into it (same id / timestamps / actor / detail; an unmappable row or a count mismatch ABORTS the migration, nothing copied), re-points 344's three service-only functions at the primitive (same names and signatures) and makes `imobshot_eventos` read-only (NOT dropped: a later contract migration drops it one release after 345 is verified in prod, `NOC-REMEDIATE[imobshot-eventos-contract]`). **Apply AFTER 344 and BEFORE the image that reads them** (344 is itself not applied in prod yet: apply 344 then 345 in order; the previous image has no ImobShotAI code, so there is no N-1 hazard). 344 is untouched. Forward-only, idempotent.

## 346 — imobshot_eventos_contract — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-15. CONTRACT step of the 344/345 expand-migrate-contract: drops the legacy `imobshot_eventos` table, its trigger and `imobshot_eventos_append_only()`. A guard RAISES (nothing dropped) if any legacy row id is not already in `imobshot_card_events`. **Apply AFTER 345 (applied and verified in prod), any time before or with the next SW image**; no code reads the legacy table. 344/345 untouched. Forward-only, idempotent.

## 349 — imovel_historico_vista_escrita — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-15 (re-cut v3 of the 2026-11-04 Vista sync-and-history work; the WhatsApp digest and its `destino_user_id` are KEPT, owner option 1). ADDs `vista_escrita_ativa boolean NOT NULL DEFAULT false` (the owner's switch to edit Vista), and creates the append-only `imovel_historico` (UPDATE/DELETE revoked + seed GUC carve-out guard trigger; DELETE only for a future LGPD erasure that sets `social_wiring.imovel_historico_expurgo`). Apply BEFORE deploying the image: the sync writes `imovel_historico` and the config reads `vista_escrita_ativa`. Idempotent.

## 362-366 — CoreStudio criação pipeline (M-A..M-E) — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-19 (criacao-pipeline-contract.md). 362 `cs_criacao_posts` (cs_posts criação state/CTA/fontes, hashtags cap 5, papel CHECK, **per-org data step: Gravação -> Criação role `criacao`, Roteiro/Edição/Pronto roles, inserts Aprovação final**), 363 `cs_criacao_jobs` (measured step ledger + `cs_criacao_passo_registrar`), 364 `cs_post_eventos_criacao` (event vocabulary), 365 `cs_consentimentos_voz` (append-only voice/avatar consent; LGPD flag), 366 `cs_criacao_cotas` (US$15/month quota + events + spend view). **Apply 362 TOGETHER with the S5 image** (the previous image gates on role `gravacao`, which the data step renames to `criacao`); 363's RPC needs 364 before its first call; 366 needs 363. Run `predeploy_check` first. Forward-only, idempotent.

## 367 — cs_chat_proposta_publicacoes — APPLIED 2026-11-19 (prod, steward, release 3a23eb3f9)

Authored 2026-11-19 (criação pipeline S9). Creates `cs_chat_proposta_publicacoes` (the validated `### Publicação` block of a chat proposta: legenda, exactly 5 hashtags, primeiro comentário, CTA objective/justification, fontes) and WIDENS the `cs_fluxo_eventos.tipo` CHECK with `opcoes_selecionadas`, `publicacao_gerada`, `publicacao_invalida`, `publicacao_falhou`. Additive; **apply BEFORE deploying the image** (the chat writes the table and the new event names; an N-1 image ignores both). Requires 352/358. Forward-only, idempotent.

## 373 — cs_direcao_producao — APPLIED (owner-gated)

Authored 2026-11-27 (project diretor-edicao-reels: approval of headline AND roteiro starts the Diretor de Edição's production). Widens `cs_posts.criacao_rota` with `reel_dirigido` and `cs_post_eventos.tipo` with `direcao_solicitada` / `direcao_recusada` (364's list kept), adds the partial UNIQUE index `cs_post_eventos_direcao_solicitada_uq` and the service-role-only definer RPC `cs_direcao_evento` (the idempotent writer of the two events). Additive and backward compatible (an N-1 image ignores it); **apply BEFORE the image that calls the trigger**, only through `predeploy_check` → `migrate_product`, and not before the owner opens the window (the trigger is also off by default: `direcao_gatilho_ativo`). Requires 362, 364. Forward-only, idempotent.

## 375 — whatsapp_chat_titulos_pelo_nome — APPLIED (recorded in migrations-applied.json)

Authored 2026-11-28. Data-only, idempotent backfill of `whatsapp_chats.title` for 1:1 chats whose title is still a placeholder (NULL, the JID, bare digits): the person's name (julia_contatos / linked contacts), else `+phone`; an @lid chat nothing can resolve gets NULL (the API shows "Contato sem número", never LID digits). Real names and groups untouched. Apply with the image (code already hides ids on read).

## 386 — ads_report_runs_scope_account — APPLIED (recorded in migrations-applied.json)

Authored 2026-12-03 (roadmap meta-ads-analytics-2026-11, slice A: the account weekly brief). Widens `ads_report_runs.scope_kind` CHECK (384) with `'account'` so `POST /api/meta/ads/account/runs` can keep the account report as a run (same immutable row + `created` event through `ads_report_run_create`). Pure widening, idempotent; **apply BEFORE the image that serves the account-run route** (an N-1 image never writes `'account'`). Requires 384.

## 414 — processo_sem_imovel — PENDING (apply BEFORE the image)

Authored 2026-12-10. Redefines `processo_indice_apply` so `imovel_vinculado` sets `imovel_codigo` on the index row (a sale may be registered without a property). Idempotent (CREATE OR REPLACE). Apply with `migrate_product` before deploying the image.

## 420 — imobiliaria_parceira — PENDING (apply BEFORE the image)

Authored 2026-12-11. Partner agencies (`imobiliaria_parceira` + append-only `imobiliaria_parceira_eventos`, function `imobiliaria_parceira_cadastrar`), nullable `imovel_captacao.parceira_id` (same-org FK) and two trailing columns on `imoveis_catalogo` (`parceira_id`, `parceira_nome`). Additive and idempotent; apply with `migrate_product` before deploying the image.

## 442 — certidao_eventos — PENDING (apply BEFORE the image)

Authored 2026-12-21. Permanent, append-only history of every consulta and certidão (`certidao_eventos`, seed fact log), written by triggers on `certidao_consultas` / `certidao_resultados`, plus `acao` / `acao_por` / `acao_em` on both tables (who cancelled, reprocessed or restored). Seeds one `estado_inicial` row per existing consulta and certidão. The new code writes `acao*`, so apply with `migrate_product` before deploying the image. Additive and idempotent.

## 443 — registros_excluidos — PENDING (independent of the image)

Authored 2026-12-22. Append-only `registros_excluidos` (seed fact log): an AFTER DELETE trigger on 68 business tables (cliente, lead, atendimento and everything their delete cascades to, empresa, permuta, imóvel notes and papers, contact lists) keeps the whole deleted row with its cliente / atendimento / lead / empresa. Drops the foreign keys that made `empresa_eventos` refuse a delete (RESTRICT) and made `permuta_qualificacao_eventos` vanish with its subject (CASCADE). No code reads or writes it yet, so it can be applied at any time with `migrate_product`. Additive and idempotent.
