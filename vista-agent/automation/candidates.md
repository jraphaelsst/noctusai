# Automation candidates

Ideas tied to what is known. None built. Repo conventions: a new automation is a
`noctus.dev.*` / `mcp/vista` tool, seed-first with Fake+Real+factory (`noc-mcp-tool`,
`noc-verify-seed`); Vista data writes go through the adapter with `motivo` + note, writes OFF
by default (`VISTA_MCP_ALLOW_WRITES`). Self-branch before writing.

## Blockers

1. **Broker transfer has no API** (api.md trap 3, Q1). Any transfer automation is UI-driven
   (Chrome MCP) until Vista answers the support ticket. Per-batch consent + read-back stay.
2. **Partners are invisible to the API**; audits of partnerships need the UI.
3. **No client delta sync** (`DataAtualizacao` unusable) — "what changed" needs history or scans.

## Candidates

| # | Automation | Data source | Write? | Notes |
|---|---|---|---|---|
| 1 | **Broker-offboarding guard**: before inactivating/deleting a broker, list their clients + partnerships and block until repassed | `CorretorCliente` read + UI partner check | No (guard); transfer = yes | Prevents the ~897-client silent move |
| 2 | **Transfer runner + verifier**: batch Repassar with pilot, ≥500 ms, read-back diff | UI runner + API read-back | Yes (per-batch consent) | `playbook/snippets/fire-and-forget.js` |
| 3 | **Stale-filter auditor**: compare `Corretor` filter vs `CorretorCliente` relation | API reads | No | Found 103 of 1,345 mismatched |
| 4 | **No-broker lead sweeper**: daily list of new clients without a broker | `/clientes/listar` by `DataCadastro` | No (list); assign = yes | Intake broker code 107 |
| 5 | **Lead-flow report**: created/with-realtor counts per week | `/clientes/listar` | No | Nov: 524 created, 488 with realtor |
| 6 | **Bulk status changer** (proven 2026-11-30: 773 inactivated) | `atualizar_cliente` PUT | Yes | Canonical labels only (Vista accepts any string); count the written label after; ndjson reversal log |
