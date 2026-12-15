# meta-ads-analytics-2026-11 — campaign analytics method → API tool → new campaigns UI

> **Durable record** (per `KB § PATTERNS/common/roadmap-tracking.md`). Follow-on to
> [`meta-ads-console-2026-07.md`](meta-ads-console-2026-07.md), the read-only console in social-wiring on
> the System-User token. That roadmap built the plumbing; this one builds the **analysis method** and
> **redesigns the UI** around it. Promote into it, never fork it.

## Origin (2026-11-26, owner request)

The owner asked for:
1. A quality campaign-analysis tool with more metrics, incl. **retention and per-time retention**,
   researched online.
2. **No browser** if an API or MCP route exists, because the method will be consolidated into the app
   "after it's done and refined" to analyse our own campaigns.
3. Order: **skill first** (built during the analysis, validated on a second property), **then the API
   code**, **then the campaigns UI**. The UI is today "only fetched and thrown there". Its layout
   reference is the owner's imovelweb listings panel (`/panel/avisos`), studied for layout, effects,
   transitions, icons and widgets. We take the patterns, not the brand.

## Evolution — Meta Ads Intelligence (2026-12-03)

The owner widened the goal: a complete analysis tool from the whole account down to the ad set,
creative and the video's script structure, with summaries, insights, references, experiments and the
funnel closed through to visit and sale. The working prompt (source of truth for that scope) is
[`meta-ads-intelligence-PROMPT.md`](meta-ads-intelligence-PROMPT.md).

### Owner decisions (2026-12-03)

1. **Decisions first.** The weekly One × Senseys meeting decides which properties rotate in and out of
   the price-band ad sets, on rules nobody wrote down (about 2 weeks in a group, frequency around 2,
   weekly CPL against history, broker capacity, budget concentration). Nothing is recorded outside
   WhatsApp, and several decisions were never followed up. So the first value is a decision ledger plus
   a Thursday brief, ahead of creative and video depth.
2. **The ledger is a generic seed organ** (`noctusai_lib.domain.decisions`: sessions, participants,
   decisions, subjects, append-only events, grading), not a social-wiring table set. Any product with a
   recurring meeting reuses it.
3. **Senseys gets no page access.** They receive the brief as text/PDF only.
4. **The thresholds discussed in the meetings are the starting alerts**, overridable per account
   (`PUT /api/meta/ads/meetings/config`) and recalibrated from the pilot's data, not declared official.

### Intelligence phases

| # | Phase | Status | Exit criteria |
|---|---|---|---|
| **F1** | **Decision ledger + Thursday brief + "Semana por imóvel" tab.** Seed decisions organ; account brief with pacing and score; lifetime backfill; correct period reach (frequency); structure history (ad sets/ads over time, migs 388-389); meeting-brief endpoints with rotation signals (days in group, budget share, frequency, CPL over 3 windows); the tab | ✅ live in prod 2026-12-04 (`d3c4d4324`, social-wiring migs 386-391) | see the pilot below |
| **F1-pilot** | **Shadow pilot, meeting of 2026-12-10.** The meeting runs exactly as today (Senseys on Ads Manager). In parallel, the owner follows on the Semana tab and records each decision spoken (type, properties, reason, owner, due date) and the per-property feedback. Nothing is shown to Senseys and no flow changes. On 2026-12-17 every 10/12 decision gets a status (done / not done / canceled) and the automatic note compares the metric that motivated it | ⏳ 2026-12-10 → 2026-12-17 | decisions recorded ÷ decisions spoken ≥ 90%; 100% of the 10/12 decisions with a status on 17/12; feedback on ≥ 80% of properties with ≥ 5 leads in the week. Met → the page leads the meeting from 2026-12-17; missed → fix what blocked recording, repeat once |
| **F1.5** | **Contract gaps the tab shows honestly today:** an endpoint for the reason vocabularies; agenda questions persisted (today browser-only); timeline and week-over-week delta per property; feedback POST returns the row id | ⏳ after the pilot, ordered by what the pilot missed | the tab has no "not available yet" block left |
| **F2** | **Levels in the engine:** campaign → ad set → ad → creative (grouping one creative across ads) + a creative library by format (broker talking, tour, drone, carousel, promo) | ⏳ | per-level report matches Ads Manager within ±1% on 5 properties |
| **F3** | **Close the funnel:** lead → origin `ad_id` → CRM stages (contact, hand-off to broker, visit, proposal, sale); one monthly lead count reconciling the Meta form and the CRM; cost per visit/sale by campaign and property; pick the stage sent through Conversions API for CRM | ⏳ needs T3 | one monthly count accepted by One and Senseys; ≥ 90% of leads carry their origin `ad_id` |
| **F4** | **Experiments + notes:** hypothesis, variants, verdict with sample size and low-volume confidence | ⏳ | ≥ 2 tests closed with a verdict |
| **F5** | **Creative from the inside:** retention curve × transcript | 🔒 blocked: video source not chosen (owner deferred; Drive folder is the candidate) | a drop at second N maps to what was said/shown at N on 3 creatives |
| **F6** | **Weekly agent:** drafts the agenda on Wednesday night, sends the owner a summary, drafts the follow-up message after the meeting | ⏳ after F1-pilot + F3 | owner uses the draft unedited or lightly edited on 3 consecutive weeks |

Rules for every phase: counts only in reports (no lead personal data, no operator names); Meta stays
read-only; meeting transcripts never enter the repo. Open owner questions are tracked outside this file
and asked in one batch.

## Phases (analytics track, 2026-11)

| # | Phase | Status | Exit criteria |
|---|---|---|---|
| **1** | Skill `noc-meta-ads-report` + KPI catalogue + API extractor (dev-phase script) + `kpi_pack.py`; validated on ONE10449 run #3 and ONE10341 run #4 | ✅ 2026-11-26 (branch `feat/meta-ads-report-skill`) | Both reports produced from the pack; every gap the validation found fixed in code |
| **2** | **API code in the platform:** seed `MetaAdapter` gains ad-level insights with the retention fields (curve, 6 s, ThruPlay, quartiles), window breakdowns and ad set siblings, pinned to Graph v27 (seed default is still v21). social-wiring syncs **ad level daily** (today it syncs campaign level only), plus a KPI service mirroring `kpi_pack.py`. A `noctus.*` MCP tool exposes "property report data" to agents, so the skill calls the tool instead of the dev scripts (resolves the `NOC-REMEDIATE[promote-to-mcp-tool]` markers in `projects/meta-ads-snapshots/`) | 🔨 in progress (2026-11-26, slices below) | Skill v1 runs only on the tool; Fake + Real adapter + factory; tests; quota-aware (dev tier: 600 + 400 × active ads per hour) |
| **3** | **Campaigns UI redesign** in social-wiring: property-first navigation, KPI cards, retention curve, funnel, breakdowns, change timeline, recommendations; layout patterns from the imovelweb panel study | ⏳ after 2 | Owner signs off the mockup; every number on screen comes from the phase 2 service |

## Phase 2 — contract and slices (opened 2026-11-26)

**One engine, two consumers.** The seed owns fetch and KPI computation. The app and the MCP tool are
thin consumers, so the numbers are identical by construction.

| Slice | Owner | Content | Wave |
|---|---|---|---|
| S1 | integrations-engineer | `MetaAdapter.ad_insights` (ad, ad set or campaign level, retention fields, breakdowns, time range or preset, attribution windows) + pure `ads_kpis.py` (port of `kpi_pack.py`). Its `to_dict()` JSON shape **is the contract** for S2b and S3. Graph default set to v25 (behaviour-preserving: v21 is already served as v25) | 1 |
| S2a | backend-engineer | Hierarchy sync is stale: ad sets and ads were synced once on 2026-07-23 (270 of 646 ads). Fix the root cause so it refreshes daily, rate-limit-safe | 1 |
| S4 | tech-lead | Julia's qualified event renamed `JuliaQualifiedLead` (disjoint from the agency's `CRMLead`/`QualifiedLead`/`Lead`, enforced by a test) | 1 |
| S2b | backend-engineer | Daily ad-level insights for ads with recent delivery (re-pull the last 3 days while attribution windows settle) + retention storage + `GET /api/meta/ads/properties` and `/properties/{code}/report?since=&until=` built on `ads_kpis` | 2 |
| S3 | tooling-engineer | `noctus.sw.meta_ads_report(code, since, until, source='live'|'app')`: `live` = seed adapter now, `app` = the S2b endpoint. Same `ads_kpis` either way. The skill then calls the tool instead of the dev scripts | 2 |
| — | — | Future seed (owner, 2026-11-26): **retention × transcript.** Align each creative's curve and its hook/hold rates with its transcript blocks (timestamped words), so a drop at second N maps to what was said or shown at N. Not enough material yet; keep the curve per creative per day so the data exists when it's built | later |

## Findings 2026-11-26 (research, T1 where marked; details in the session reports)

- **Placements (T1, Meta Help Center):** adding placements does not raise cost. The budget is fixed and the
  auction picks the cheapest opportunities, minimising the average cost per result. Meta is gradually
  making **Advantage+ placements the default for the Leads objective, with manual selection removed**.
  Exclusions move to account-level controls. Judge placements by **CPL (qualified) per placement**,
  never by CPM alone (ONE10449: Stories 0 leads; ONE10341: Stories 94% of leads).
- **Learning (T1):** significant edits include targeting, creative, optimisation event, **adding a new
  ad**, **pausing 7+ days**, bid strategy and large budget changes. Learning ends at about 50 results in
  7 days. Duplicates are new objects (inferred: no T1 says they inherit learning). Engagement can carry
  over with "use existing post" or the duplicate-with-engagement checkbox.
- **Conversion leads (T1, Meta dev docs):** one CRM sends every stage (the raw lead included, ≥2–3
  stages) with `lead_event_source` and `event_source=crm`; ≥200 leads a month; daily upload; the
  optimised stage happens within 28 days and converts **1–40%**. Changing the pixel restarts training.
- **Our dataset today:** "Pixel - One Consultoria" (1672630926800214) is **owned by Senseys' business**,
  `is_crm=true`. In the last 30 days, its server events were `CRMLead` 475, `QualifiedLead` 255 and `Lead`
  80, all from one `lead_event_source`. One *Público One* ad set optimises on **`CRMLead`** (every lead), so
  there is no quality signal there. Julia's CAPI sender (wave 13) is built and correct but was **never
  activated**: no config row, 0 events, and **0 Julia contacts in prod** (490 Meta leads in the last 30 days).

### Julia → Meta activation plan (needs owner + Senseys; code side ready after S4)

1. **Julia go-live on Meta leads** (open owner items from 2026-11-13). Without contacts there are no
   signals.
2. **Decide who is "the CRM" for the dataset.** Meta expects one funnel. Either (a) Julia's stages go
   into the same dataset as a separate source (`lead_event_source=Julia`) and ad sets switch their
   optimisation event to `JuliaQualifiedLead`, or (b) Senseys' CRM forwards Julia's verdict as its
   `QualifiedLead` stage. Agree it with Senseys; they own the dataset.
3. **Permissions:** the system-user token must be allowed to send events to the Senseys-owned dataset
   (dataset shared to BM Gilson Tangerino with the right role). Verify with a `test_event_code` send,
   which needs owner approval.
4. **Config:** `julia_avaliacao_config.capi_ativo=true`, `capi_pixel_id=1672630926800214` (prod write,
   owner approval).
5. **Optimisation switch:** after about 7 days of Julia events, and at a qualified rate in the 1–40% band,
   switch ad sets to optimise on `JuliaQualifiedLead`. Expect 2–4 weeks of re-training.

## Finding 2026-12-15 — "history tables stopped after the 04/12 deploy" (branch `feat/meta-ads-sync-volta`)

Checked against prod. `ads_period_reach` was broken from the 2026-12-04 deploy until the 2026-12-08 deploy
(`TypeError`: dates passed where the seed takes ISO strings, fixed in `7c415efa6`). Since then it writes
(2026-12-15 09:23 UTC: `calls=1 rows=17 pending=0`; the 11/12 week brief has 17 reach rows and a frequency per
property). `ads_lifetime_loads` is a one-off backfill that is complete: ONE10341 shows 5/5 ads loaded, and stored
equals live Graph (R$ 2.394,61 / 76 leads). The earlier ≈ R$ 2.332,24 / 76 is R$ 62,37 lower. R$ 45,00 of that
is v2, which first delivered on 04/12. The remaining R$ 17,37 fits a capture taken during 03/12, the last day
Golden November delivered (R$ 21,48 that day); this is inferred, not measured. Leads are unchanged. `ads_object_observations` only
gets a row when an object changes. The defect was the log. The lifetime and reach steps logged only when they
called Graph, and the observation count was never logged, so "nothing due" looked like "dead". Every step now
logs its outcome, zero included, and a stalled lifetime backfill is a WARNING. The 04/12 week still shows no
frequency because its meeting brief was frozen on 06/12, while reach was broken (ADR-1: stored, never
recomputed). The owner decides whether a frozen brief can be refreshed.

## Trigger conditions

| # | Trigger | Signal | Why |
|---|---|---|---|
| T1 | ✅ Phase 1 validated on 2 properties | two reports in `projects/meta-ads-snapshots/reports/` dated 2026-11-26 | method stable enough to code |
| T2 | Insights quota pressure — **FIRED 2026-12-03** (17/2446079 blocked a 5-property live batch; seed now paces ads calls to the dev-tier ad-account score) | `x-fb-ads-insights-throttle` `acc_id_util_pct` > 50 or error 4/17/613 | owner: App Review → "Marketing API Access Tier" → **Upgrade** to Full access (needs 500+ Marketing API calls in the past 15 days and an error rate below 15% over the last 500; Full = ad-account score 9000 with a 60 s block, ads_insights 190000 + 400 × active ads per hour). Then raise `NOC_RL_META_ADS_RPS` / `_BURST` |
| T3 | CRM stage mapping confirmed | owner says which CRM stage is sent as `conversion_lead` | "qualified" becomes trustworthy; cost per qualified lead becomes a headline KPI |
| T4 | Owner wants push alerts | request | subscribe the `creative_fatigue` ad_account webhook |

## Decisions

- **API, not browser, and not Meta's hosted Ads MCP.** The hosted MCP (`mcp.facebook.com/ads`) is OAuth
  per user and suits ad-hoc agent queries. The in-app path is the System-User token the console already
  uses. The browser recipe stays as the UI-parity check.
- **Ad level is the unit.** Properties live in ad names, and ad sets are often shared pools.
- **No blended KPIs across objectives**, and **no cross-property placement rules** (see the 2026-11-26
  reports).
