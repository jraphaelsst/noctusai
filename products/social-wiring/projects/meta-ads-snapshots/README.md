# meta-ads-snapshots: Meta Ads browser-agent data capture (dev phase, SQLite)

The browser-driven path for capturing Meta Ads Manager data per property (`ONExxxxx`), so a weekly
report agent can work quickly and precisely.

**Default path (2026-11-28):** the MCP tool `noctus.sw.meta_ads_report` (seed `MetaAdapter` + the `ads_kpis` engine,
or the social-wiring report endpoint). It replaced `extract_api.py` and `kpi_pack.py` (in git history). This folder now
holds the reports and the browser fallback.

**Procedure:** skill `noc-meta-ads-report` (`.claude/skills/noc-meta-ads-report/`, with the KPI catalogue in `kpis.md`).
**Read first:** `KNOWLEDGE-BASE/CONTEXT/PRODUCTS/social-wiring/META-ADS-MANAGER-MAP.md`. It covers the
hierarchy, UI, URL grammar, data wiring, metric traps, browser lessons and the promotion map to `030_meta_ads.sql`.

| File | Role |
|---|---|
| `extract_bundle.js` | **Fallback / UI-parity check.** In-page, read-only Graph v22 pull for one property. Starts a background job; poll `window.__jobStatus`, then download the bundle (ask the user first). |
| `load_bundle.py` | Loads a bundle into SQLite as one `extraction_run`. Append-only facts; refuses partial bundles. |
| `schema.sql` / `ui_columns.sql` | Snapshot schema, plus the UI-column ↔ API-field dictionary. |
| `screens/` | Reference screenshots of every level, preset and panel (2026-10-06). |
| `reports/` | Property reports. `ONE10449-2026-10-06.md` is the **canonical template**; `ONE10449-2026-10-14.md` is the first **weekly run-over-run** update (run #2 vs #1). |

Data lives **outside git**: tool runs in `~/.noctusai/meta-ads/runs/<CODE>-<date>.json`; the legacy SQLite store
(runs #1–4, and the browser fallback) in `~/.noctusai/meta-ads/meta_ads.sqlite` and `raw/`.

```bash
python3 load_bundle.py ~/Downloads/meta_ads_ONE10449_<date>.json ~/.noctusai/meta-ads/meta_ads.sqlite --scope-value ONE10449
```

The in-app path (daily ad-level insights stored by social-wiring, served by
`GET /api/meta/ads/properties/{code}/report`) is `source="app"` of the same tool; roadmap
`project-history/roadmaps/meta-ads-analytics-2026-11.md` (Phase 2, S2b/S3).
