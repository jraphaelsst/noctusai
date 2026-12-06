# Contract -- weekly One x Senseys meeting (frontend "Semana" tab) -- F1-C2

> Backend of the roadmap `meta-ads-intelligence`, slice F1-C2. Consumer: the Ads "Semana" tab (FE slice). Code:
> `app/modules/meta_ads/routers/meeting_router.py`, `services/meeting_service.py`, `services/meeting_brief_service.py`.
> Migrations: `390_decisions.sql` (seed decisions organ, rendered), `391_ads_meeting_brief.sql`.

## Ground rules

- **Prefix** `/api/meta/ads/meetings`. **Tier `org` on every route**: an admin of the selected org, or the platform service key naming
  `?org_id=` (`require_org_admin_or_platform_service`). No route is public. Senseys gets NO page access: it receives the two text exports.
  No marketing-role gate exists in the product today, so org admin is the gate (open question to the owner).
- Auth: no credential = `401`; a person who is not org admin = `403`; a person naming another org = `403`; the service key without `org_id` = `422`.
- **Stored data only.** The brief never calls Graph. Numbers come from `ads_insight_snapshots` / `ads_period_reach` / structure history.
- **Strict bodies** (`extra="forbid"`): an unknown field is `422` (the client can never send a metric value).
- **Week** = Fri -> Thu in the ad account timezone (`week_start` must be a Friday; configurable weekday). A future week is `422`. The current week is
  allowed and flagged partial (`frequency.partial_window`, `coverage`).
- **Money** is integer cents. **Percentages** are numbers in percent (`66.67`). Dates are ISO `YYYY-MM-DD`.
- **LGPD**: no lead, no person, no broker name in any response or export. Leads per broker is F3. A decision owner is a party (`senseys|one|ambos`) plus an optional role.
- **Errors**: `{ "detail": ... }` for FastAPI validation; organ/service errors `{ "code", "message", "details" }`: `reuniao_ja_aberta` 409,
  `vocabulario_invalido` 422, `grupo_obrigatorio` 422 (`details.groups`), `gatilho_indisponivel` 422, `sem_leads` 422, `not_found` 404, transition conflict 409.

## Records / Metrics (measurement by design)

Records: meeting = `dec_sessions` + `ads_meeting_snapshots` (brief as seen, ADR-1: never recomputed); decision = `decisions` + append-only
`decision_events` (opened, marked_done, marked_not_done, cancelled, graded, follow_up_overdue); lead-quality verdict = `ads_meeting_feedback`
(append-only, `supersedes_id`); config = `ads_meeting_configs` (versioned, append-only).
Metrics enabled: decisions per kind/reason/party; time to done; share overdue; grade distribution (improved/worsened/unchanged/insufficient_data) per
kind; quality (bom/misto/ruim) per property and reason; alerts-fired vs decision-taken per week.

## Endpoints

### GET `/brief?week_start=YYYY-MM-DD[&org_id=]` -> 200
Frozen snapshot when the week's meeting exists (`meeting.snapshot=true`), else built now. Never writes.
```
{ schema: "noctus.meta-ads-meeting-brief/v1",
  week: {start, end, days, timezone, timezone_source},
  config: {version, fingerprint, thresholds: {frequency_warn, frequency_red, days_in_group_warn, spend_share_group_pct, hook_rate_min_pct,
           min_spend_cents, min_days_in_group, cpl_target_cents, cpl_target_by_code, leads_objective, decisions_lookback_days, week_start_weekday}},
  source: {live_graph:false, generated_at, ...}, coverage: {status: "complete"|"partial", ...},
  totals: {spend_cents, attributed_spend_cents, leads_spend_cents, leads, cpl_cents, ...},
  properties: [ {property_code, key_source: "roster"|"ad_name", key_flags: [], 
     group: {campaign_id, campaign_name, adset_id, adset_name, properties_in_group},
     first_day_in_group, days_in_group, group_spend_cents, group_spend_share_pct,
     week: {spend_cents, leads, cpl_cents, link_ctr_pct, hook_rate_pct, days_with_data},
     life_in_group: {spend_cents, leads, cpl_cents, ...},
     frequency_period, frequency: {value, basis: "ad"|"worst_ad", reason, partial_window, ads:[{ad_id, frequency_period}], ads_missing_reach},
     metrics: {cpl_cents, leads, frequency_period, link_ctr_pct, hook_rate_pct, group_spend_share_pct},
     guard: {no_chance_yet}, alerts: [{code, severity: "info"|"warn"|"red", numbers:{...}}], previous: {...}|null } ],
  other_objectives: [{property_code, objective, spend_cents, group}], unattributed: {spend_cents, ads:[{ad_id, name, spend_cents}]},
  previous_week_start, alerts_summary,
  meeting: null | {id, week_start, captured_at, snapshot:true},
  decisions: {as_of, open, overdue:[id], due_for_review:[id], items:[DecisionItem]} }
```
Alert codes: `rotation_frequency` (warn >= 1.8, red >= 2.0; period frequency only; null + reason when no period reach), `days_in_group` (>= 14), `cpl_above_band`
(needs a per-org target), `spend_concentration` (>= 60% of group spend, >= 2 properties), `hook_low` (< 20%, video rows only), `no_chance_yet`
(spend < R$20: suppresses rotation/CPL/hook alerts). Every alert carries the numbers that fired it. Errors: 422 (not a Friday / future week).

### GET `/config` -> 200 `{version, fingerprint, thresholds}` (version 0 = defaults)
### PUT `/config` body `{overrides: {<field>: value}}` -> 200 same shape, version+1 (append-only; unknown/invalid field -> 422)

### POST `` (open meeting) body `{week_start, participants?: [{role, party?}]}` -> 201
Freezes the brief, holds the session, grades due decisions from stored metrics, flags overdue ones.
`{meeting:{id, week_start, week_end, held_at, config_version, config_fingerprint}, housekeeping:{graded:[id], flagged_overdue:[id]}}`. One per (org, week): second -> 409 `reuniao_ja_aberta`.

### GET `` -> `{data:[{id, week_start, week_end, captured_at, config_version, config_fingerprint}]}` (newest first, `limit` 1..100)
### GET `/{meeting_id}` -> `{meeting, decisions:[DecisionItem], feedback:{<property_code>:{id, quality, reason, created_at}}}`; unknown -> 404

### POST `/{meeting_id}/close` -> 200 `{id, status:"encerrada", closed_at, closed_by}`; already closed -> 409 `reuniao_ja_encerrada`; unknown -> 404
### POST `/{meeting_id}/reopen` -> 200 `{id, status:"aberta", closed_at:null, closed_by:null}`; not closed -> 409 `reuniao_nao_encerrada`
Lifecycle = append-only `ads_meeting_events` (`closed` / `reopened`, actor, time; migration 402); the state is the LATEST event, never a column. `meeting` in the brief / detail carries `status: aberta|encerrada`, `closed_at`, `closed_by`. While `encerrada`: new decisions and feedback -> 409 `reuniao_encerrada`; `recap.txt` starts with `REUNIÃO ENCERRADA em <data>`. Outcomes of decisions already made are NOT blocked (grading happens in later meetings).

### POST `/{meeting_id}/decisions` -> 201 DecisionItem
Body: `{kind, reason_code, owner_party: senseys|one|ambos, owner_role?, property_code?, group_id?, due_on?, text? (<=500), trigger_metric?}`.
Kinds: manter, trocar_imovel, trocar_criativo, mover_grupo, pausar, mudar_verba, novo_grupo, testar_formato, pedir_material, pedir_acesso,
corrigir_cadastro, acao_comercial. Subjects: property (+ its group), or the account. The trigger snapshot is captured SERVER-SIDE from the stored
brief (metric from `trigger_metric` or derived from the reason: frequencia/rodizio -> frequency_period, custo -> cpl_cents, concentracao_verba ->
group_spend_share_pct); an auto-derived metric with no value stores no trigger; a requested one with no value is 422 `gatilho_indisponivel`.
Property in several groups without `group_id` -> 422 `grupo_obrigatorio`.

### POST `/decisions/{decision_id}/outcome` body `{outcome: done|not_done|cancelled, note?}` -> 200 DecisionItem; a second outcome -> 409

### POST `/{meeting_id}/feedback` -> 201 body `{property_code, quality: bom|misto|ruim, reason: perfil_errado|mcmv_faixa|nao_responde|agendou_visita|so_pesquisando|sem_retorno|outro}`
Append-only; a repeat for the same property sets `supersedes_id`. Property needs >= 1 lead in the meeting's brief else 422 `sem_leads`.

### GET `/{meeting_id}/recap.txt` -> 200 `text/plain` ("pingos nos is": composition per group + decisions + One's quality verdicts)
### GET `/agenda.txt?week_start=` -> 200 `text/plain` (alerts with numbers + pending/overdue decisions)

### DecisionItem
`{id, session_id, kind, reason_code, text, owner_party, owner_role, due_on, review_on, status: open|done|not_done|cancelled|graded, created_at,
subjects:[{kind: imovel|grupo|conta, ref}], trigger:{metric, value, window, source, captured_at, definition_version}|null,
overdue, follow_up_flagged, due_for_review, grade:{grade, delta, delta_pct, after_value, after_window, reason}|null, grade_preview:{...}|null}`
`grade_preview` is a read-only evaluation shown only for a done decision past its review date; the persisted grade is written when a meeting opens.

## Side effects
Only `POST` routes write: open (session, snapshot, grading/flag events), close/reopen (lifecycle event), decision (decision + opened event), outcome (event), feedback (row), PUT config (row). No call to Meta. No notification.

## Frontend notes
Order of use in the tab: GET brief -> (meeting day) POST open -> POST decisions during the meeting -> outcomes as work completes -> feedback by One -> recap/agenda text for Senseys.
Show `frequency.reason` instead of a number when `frequency_period` is null. Show the partial-week badge when `frequency.partial_window` or `coverage.status = partial`.
