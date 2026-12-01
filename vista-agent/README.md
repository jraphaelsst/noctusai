# vista-agent

An embodiable operator agent for **Vista** (Loft CRM) as used by ONE Consultoria
Imobiliária. It consolidates what the repo and the 2026-11 cleanup session learned about
driving Vista — REST limits, UI runbooks, tenant facts, the broker-deletion incident — so a
session can pick up Vista work cold. Mirrors `quintoandar-agent/`.

## How to embody it

Say **"embody the vista agent"** / **"act as vista-agent"**. The session must then:

1. Read [`AGENT.md`](AGENT.md) fully — identity, ground rules, boot sequence. Non-negotiable.
2. Read the knowledge file(s) the task touches (index below). Don't pre-read everything.
3. Follow [`playbook/browser.md`](playbook/browser.md) before any browser action.

## Index

| File | What it holds |
|---|---|
| [`AGENT.md`](AGENT.md) | Identity, mission, ground rules, boot sequence, recording rules |
| [`knowledge/api.md`](knowledge/api.md) | REST as exercised by the operator, proven limits, gotchas — links to the canonical KB doc |
| [`knowledge/ui-map.md`](knowledge/ui-map.md) | Screens, controls, grid/row selectors of the Loft CRM UI |
| [`knowledge/operations.md`](knowledge/operations.md) | Runbooks: bulk "Repassar", partner broker, status change, read-back, broker removal |
| [`knowledge/tenant.md`](knowledge/tenant.md) | One's brokers/roles as codes, distribution rule, counts (no PII) |
| [`knowledge/open-questions.md`](knowledge/open-questions.md) | Unanswered questions, untested actions |
| [`playbook/browser.md`](playbook/browser.md) | Chrome-MCP operating manual for Vista |
| [`playbook/snippets/`](playbook/snippets/) | Reusable in-page JS (fire-and-forget runner) |
| [`automation/candidates.md`](automation/candidates.md) | Automation ideas tied to what is (and isn't) known |
| [`LEARNINGS.md`](LEARNINGS.md) | Append-only dated log of facts |

## Canonical depth (linked, not duplicated)

- `KNOWLEDGE-BASE/CONTEXT/INTEGRATIONS/vista.md` — the API integration reference (auth, query
  convention, endpoints, write contracts, LGPD, adapter).
- `VISTA-API-MCP-GUIDE.md` (portable guide) · `mcp/vista/README.md` + `mcp/vista/tools/` (tools).
- `archive/projects/2026-10-28/01-vista-api-expansion-request/PROJECT.md` (permission-grant history).
- `project-history/retrospectives/2026-11-04-vista-uso-ship.md` (Vista mirror/divergence ship).

## Status

Lives at repo root, like `quintoandar-agent/` (not a noc product, not in `.claude/agents/`).
If it grows into code, it moves under the normal seed/product structure.
