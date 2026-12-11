# Document extraction organ

`noctusai_lib.domain.document_extraction` — the mechanism around "read a stored document and record the outcome". The readers
themselves (ladder, per-type extractors) stay in `noctusai_lib.integrations.documents`; see `KB § PATTERNS/backend/document-extraction-learnings.md`
for how they are measured. First consumer: Social Wiring `card_hub`.

## What the organ owns

| Part | What |
|---|---|
| `states` | `pendente → processando → concluida \| falhou \| descartada` (state machine) + the outcome enum; `VocabularioStatus` maps a product's own column values (`ok` / `sem_dados` / `erro`) to it |
| `registry` | `ExtratorRegistry` — `tipo_documento → extractor`; a replacement honours the same contract (never raise, stamp a terminal status) |
| `fonte` | `Fonte` dataclass — the shape of a product's catalog row; the product keeps its rows and vocabularies |
| `trigger` | `disparar_apos_upload` + `Enqueuer` (Protocol / Fake / BackgroundTasks): enqueue after the response, the document is already `pendente` |
| `sweep` | generic recovery sweep over `AlvoVarredura`: age, attempt cap, exhausted → visible failure, one bad row never stops it |
| `events` | append-only `document_extraction_events`: ids + enums + `custo_usd` + `duracao_ms`. Never document text or personal data |
| `budget` | per-org monthly budget, see below |
| `runner` | `executar_sob_orcamento` — one run under the budget, attributed to `FEATURE_EXTRACAO` |
| `sql` | migration: events, `document_extraction_org_config`, `document_extraction_budget_alerts` (all `tier:org`, service-role only) |

What stays in the product: the apply step (field provenance / conflict review), the storage layout, the `Fonte` rows, the queries
that find sweep candidates, the owner endpoints' placement.

## The monthly budget

- **One meter.** Spend is `public.ai_usage` (the same ledger the org-wide LLM budget reads), filtered to `feature=documento_extracao`, month to date UTC. The organ keeps only the limit and the notices.
- **Default R$ 200 / month / org**; changed per org by the platform owner (`OrcamentoExtracao.definir`).
- **Owner notices** at 80 / 90 / 95 / 100 %, once per threshold per month (claim row = primary key `(org_id, mes, limiar)`, inserted before sending, released if delivery failed). A jump over several thresholds sends one message. Owner only, never a customer.
- **At 100 %** the run executes under `sem_leitura_paga()` (`integrations.documents.leitura_paga`): the free PDF text layer still answers, no vision / LLM call is made, the ladder returns the error `orcamento_esgotado`. The job runner records the document as `pendente` + `extracao_erro='orcamento_esgotado'` and gives the consumed attempt back; the sweep leaves it alone while the org is over budget and re-runs it next month or after the limit is raised.
- **Unknown meter fails closed, loudly**: last fresh verdict, else paid reads refused (`orcamento_indisponivel`) + ERROR log. A deferred document is delayed, never lost.

## Consuming it (a product)

1. Render the migration: `noctus.dev.render_organ_migration organ=document_extraction`.
2. Build `OrcamentoExtracao` with `TableConfigStore`, `LedgerSpendReader(get_core_client)`, `TableAlertStore`, `OwnerLineNotifier(product, kind)`; declare the `kind` in the product's notification kinds.
3. Wrap each run in `executar_sob_orcamento`; emit events from the job runner at every transition.
4. Expose owner-only GET/PUT for the limit (`tier=platform`) and a screen for it (keeper `check_config_sem_tela`).

## Anti-patterns

- A second spend counter. Read the ledger.
- Raising on a budget stop: it is a value (`LeituraTexto.error`), the upload and the document survive.
- Text, names or ids of people in event rows or notices: figures and enums only.
