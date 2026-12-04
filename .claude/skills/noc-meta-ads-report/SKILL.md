---
name: noc-meta-ads-report
description: Use when the owner wants a Meta Ads campaign analysed — "analyse the ONExxxxx campaign", "meta ads report", "relatório de campanha", "ad performance".
version: 0.6.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use when the owner wants a Meta Ads campaign, ad set or property analysed — triggers "analyse the ONExxxxx campaign", "how is ONExxxxx doing", "meta ads report", "campaign report", "weekly ads report", "relatório de campanha", "analisar campanha", "como está o anúncio do ONE…", "ad performance", "retention / hook rate of our ads", "compare this run with the last one". Tool-first — `noctus.sw.meta_ads_report` (live Graph via the seed MetaAdapter, or the social-wiring app endpoint; one KPI engine) → saved run JSON → run-over-run report with a scorecard of past recommendations.

# noc-meta-ads-report — per-property Meta Ads report

One property (`ONExxxxx`) per run. Each run's tool result is saved as a JSON snapshot, so every report
compares itself with the previous one and grades the last report's recommendations.

**Read first:** `KNOWLEDGE-BASE/CONTEXT/PRODUCTS/social-wiring/META-ADS-MANAGER-MAP.md` (hierarchy and
metric traps) and `kpis.md` in this folder (every formula). The numbers come from ONE engine,
`noctusai_lib.integrations.meta.ads_kpis` (its docstring is the result contract, schema
`noctus.meta-ads-kpis/v1.1`); the tool only fetches. Run snapshots live in
`~/.noctusai/meta-ads/runs/` (outside git). Reports go to
`products/social-wiring/projects/meta-ads-snapshots/reports/`.

## Workflow

0. **Resolve the scope.** The property code lives in the **ad name**, not the campaign name. A campaign
   or ad set can be a shared pool for several properties, so ad level is the unit. The account is
   `META_AD_ACCOUNT_ID` in `.env` (One Consultoria) unless the owner names another (`ad_account_id=`).
   Find the previous run: the newest `~/.noctusai/meta-ads/runs/<CODE>-*.json` (runs #1–4, before the
   tool, are in the legacy SQLite store `~/.noctusai/meta-ads/meta_ads.sqlite`, loaded by
   `load_bundle.py`), and read the latest `reports/<CODE>-*.md` §7, which holds the recommendations you
   will grade.

1. **Pick the window.** The window is the period the owner cares about now: the current burst of
   delivery, or the day after the last run. Find it from the previous run's `report.daily` if unsure.
   Never let a window span two different ad set configurations without saying so.

2. **Fetch (read-only, about 2 min).** Call `noctus.sw.meta_ads_report(code="<CODE>", since="<YYYY-MM-DD>")`
   (`until` empty = today). `source="live"` (default) reads Graph with the System-User token;
   `source="app"` reads the social-wiring endpoint (stored daily insights) — same engine, same numbers.
   A result with `error` is a stop: `meta_graph_error` with `rate_limited: true` means wait
   `retry_after` seconds; anything else, report it. Check `len(report.ads)` against Ads Manager. Save
   the whole result as `~/.noctusai/meta-ads/runs/<CODE>-<date>.json`.
   **Several properties (a meeting brief, a weekly sweep):** read them with `source="app"` (no Graph
   quota, seconds each; `org_id` is required with the service key) and spot-check the biggest ones
   `live`, one after the other. The live budget is Meta's **ad-account score**: at our development
   tier, 60 reads per ~300 s per ad account, and hitting it blocks the account for 300 s (code 17 /
   subcode 2446079), the app's own sync included. One live report costs ~11 reads (more with several
   ad sets), and the seed paces ads calls to stay under the score, so a live batch is slow by design
   (~1–2 min per property after the first two). On the first `rate_limited` error, **stop the
   whole batch** and wait `retry_after` before any other live call: every call inside the block is
   scored and extends it.

3. **Lifetime breakdowns (only if needed).** With a window, `report.breakdowns` covers the window only
   (lifetime breakdowns silently mix in old delivery). For lifetime placement / age, call the tool again
   without `since`.

4. **Read the result.** `report` holds: lifetime by objective (`objectives_lifetime`) · per ad (`ads`,
   with retention in `ads[].video`) · per-objective window funnel (`objectives_window`) · daily series
   (`daily`) · window breakdowns (`breakdowns`) · fatigue (`fatigue`) · pool per ad set (`pools`). Beside
   it: `activity` (account change log since `since`, default 30 days) and `adsets` (status, daily budget,
   optimisation goal, targeting). **Every number in the report comes from this output.** The two
   derived ones the tool does not give: Δ vs the previous run = this run's `ads[].spend` / leads minus
   the saved previous run's, matched by `ad_id`; activity since the previous run = `activity` filtered
   to `occurred_at` after the previous `captured_at` (call with `since` = the previous run's date if
   the window starts later). If you need any other number, add it to the engine (`ads_kpis.py`, a seed
   change; log it in step 7) rather than improvising arithmetic.

5. **Diagnose.** Answer these questions in order. Each one maps to a part of the result.
   1. What changed since the last run (`activity`, `adsets`)? Did anything reset learning?
   2. Per objective: spend → impressions → link clicks → leads. Which step leaks (CPM, link CTR,
      click → lead)?
   3. Retention: hook (1 s / 3 s), hold, and where the curve drops. Is the problem attention or the call
      to action?
   4. Who is the spend going to (placement, age × gender, window only)? Are there buckets with CPM 2× or
      more and 0 leads?
   5. Fatigue: `fatigue[].signals` and the frequency / CTR change per ad.
   6. Grade every recommendation from the last report: done, partly done or not done, and what effect it
      had.
   7. **Pool:** is each ad set exclusive to the property or shared (`pools[].kind`)? If shared, ad set
      numbers belong to the pool, and the property's spend depends on winning the CBO auction.
   8. **"Qualified" leads** (`conversion_leads` result) are CRM events sent back to Meta. If they are ≥90%
      of form leads (`qualified_share_pct`), the CRM is sending an early stage. Say so; don't call them
      qualified.
   Tie every claim to a number and state sample size. At n < ~5 leads, lead conclusions are hypotheses;
   retention and CTR conclusions rest on impressions and are firmer.

6. **Write** `reports/<CODE>-<YYYY-MM-DD>.md` with the template sections in order: 1 Summary
   (lifetime vs since last) · 2 Structure / what changed · 3 Timeline (BRT; say "operator" or "Meta", no
   personal names — `activity[].actor_name` is never copied) · 4 Investment and outcomes per ad ·
   5 Video retention · 6 Audience and placement (window) · 7 Scorecard + recommendations + next report
   date · 8 Data caveats. Write it in English for the repo; the owner gets a short summary in chat.
   Lifetime rollups are always **per objective**. Money is in major units and rates are 0–100 floats,
   unrounded; format them (pt-BR) when writing. **Before saving, re-check every number in §1 and §7
   against the tool output.** In run #3 a hand-computed CPL included another objective's lead and was
   off by R$ 28.

7. **Refine (every run).** Anything that surprised you (a missing field, a wrong default, a trap) goes
   into the engine or the tool, `kpis.md`, the canon doc's §5, or this file's *Lessons*, in the same
   branch. A lesson that stays only in the chat is lost.

**Fallback (no token, or a UI-parity check):** the browser recipe `extract_bundle.js` →
`load_bundle.py` (SQLite) in `products/social-wiring/projects/meta-ads-snapshots/`. It has no KPI pack
any more; read its numbers through the canon doc's field map.

## Account brief (the weekly meeting)

One call replaces the per-property loop and the hand-written SQL: `noctus.sw.meta_ads_account_report(since=<monday>, save_run=True)`
(`source="app"`, stored data, seconds, no Graph quota; `org_id` defaults to env `META_ADS_ORG_ID`). Read it
top-down: `totals` (spend; **CPL = Leads-objective spend ÷ its form leads**, never blended; active campaigns now) →
`flags` (worst first; each cites its numbers and sample; thresholds in `report.thresholds`) → `status_changes`
(campaign pauses/reactivations in the window, the #1 meeting topic; no actor) → `properties` (window vs
lifetime CPL, link CTR, click→lead, CPM, hook 3 s, coverage) → `uncoded` (spend of ads without a ONE code).
`save_run=True` keeps the run, so next week's brief diffs against it (`ads_kpis.diff_account_reports`).
**Spot-check** the 2–3 biggest or most flagged properties with the per-property tool, `source="live"`, one after
the other (stop the batch on the first `rate_limited`). `coverage.status` other than `complete` means the numbers
are lower bounds: say so in the brief. `source="live"` on the account tool is for when stored data is stale: 4
account-wide reads, and the first Graph error returns `error` + `incomplete: true` with no report.

## Guardrails

- **Read-only.** GET requests only. Never change campaigns. Recommendations are for the owner to apply.
- **Token hygiene.** The tokens come from `.env` and stay inside the tool: never printed, never in a
  result or an error (the tool scrubs Graph error messages), never in a saved run file.
- **Attribution.** If an ad set's attribution setting differs from the last run's, say so in §2 and do
  not compare lead counts across the change (the report's KPIs use each ad set's own setting; a fixed
  `7d_click` view is not in the engine yet). Never compare across Meta's 2026-03-17 measurement change.
- **No blended CPL** across objectives (form leads vs profile visits vs clicks).
- **No cross-property rules.** Stories gave ONE10449 0 leads and ONE10341 94% of its leads. Judge every
  placement, age or creative rule per property, from that property's own data.
- **Personal data.** Lead contents (names, phones) never go in reports. Counts only.

## Lessons (append-only, newest last)

- 2026-10-06/14 (browser runs #1–2): property code is in the AD name · `actions:lead` can double-count ·
  rankings are `UNKNOWN` under ~500 impressions · daily rows skip zero-delivery days. See the canon doc §5–6.
- 2026-11-26 (run #3, first API run): the system-user token works (no browser) · `results` is absent for
  lead ads and the 2 s continuous field is omitted, so leads come from `lead_grouped` and 2 s views from
  the curve · v22 is silently served as v25, so pin v27 · `CONTAIN '10449'` can over-match, so filter with
  `\bONE<digits>\b` · lifetime breakdowns mislabel a recent window, so pull `--window-since` too · a
  traffic ad in the window inflated link CTR 6×, so the window funnel must be per objective.
- 2026-11-26 (ONE10341 run #4, validation): the procedure ran unchanged from extract to load, and the pack
  surfaced 4 more gaps, now fixed in code: a wrong column (`object_snapshot.level`), identical ad names
  across campaigns (labelled with campaign and id), CBO budgets live on the campaign, and ad set
  exclusivity (`adset.ads{name,effective_status}` → `Pool`) · `conversion_leads` = Meta's "Leads
  qualificados" (CRM events), now reported as qualified and cost per qualified, with a 96%-of-leads sanity
  check · a first run shows activity since the window.
- 2026-11-28 (S3 of the analytics roadmap): the dev scripts became `noctus.sw.meta_ads_report`; the KPI
  pack's arithmetic lives in the seed engine (`ads_kpis`), shared with the app's report endpoint, so a
  report and the in-app numbers can no longer disagree. Gaps vs the old pack, still open: the ad set's
  attribution setting, learning stage and bid strategy, and the campaign (CBO) budget are not in
  `adsets` yet (the seed `AdSet` does not carry them) — read them in Ads Manager until it does.
- 2026-12-03 (Senseys brief, 13 properties): a 5-property live batch was blocked after the first
  property: code 17 / subcode 2446079 "User request limit reached" = the **ad-account score** limit
  (Marketing API "Ad Account Level API-Level Limits": read = 1 point, decay 300 s, dev tier max 60,
  300 s block). Our transport paced all Graph calls at 3/s, read no wait for this error (v25 sends
  no Retry-After) and retried 6 times INTO the block, then the next property started at once. Fixed
  in the seed: Ads API calls pace on their own `meta_ads` bucket sized to the score, and 17/2446079
  carries the documented block as its wait (`MetaRetryLater`, never retried inline). Method lesson:
  multi-property views come from `source="app"`; live is for spot checks. The live check also found
  that the app's lifetime numbers miss ads that stopped delivering (ONE10341: app R$ 1.686 / 60 leads
  vs Meta R$ 2.332 / 76): lifetime from `app` is a floor until older ads are backfilled.
