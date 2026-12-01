# Browser playbook — driving Vista with Chrome MCP

Learned in the 2026-11 cleanup. Read before the first browser action. Generic Chrome-MCP
quirks (tab group, close tabs, output filter blocking query-string-like text, masking PII)
are in `quintoandar-agent/playbook/browser.md` — they apply here too.

## Setup

- Load Chrome tools in ONE ToolSearch; `tabs_context_mcp` first; the **user logs in** inside the
  MCP tab group (never ask for or type credentials).
- Confirm you see Vista's logged-in home before acting.

## Timing and failures

- **≥500 ms between actions** (owner rule) and wait for the record/page to finish loading.
  Clicking early left a stuck overlay and a "Leave site?" dialog. Never trigger native
  dialogs; if "Leave site?" appears, stop and ask.
- **Outages happen**: Vista served 502 "invalid response from the upstream server" for a
  stretch and logged the UI session out. Stop, tell the user, resume only after they re-login.
- **`javascript_tool` awaits time out at ~45 s.** Long loops: define `window.__run(codes)`
  fire-and-forget, return immediately, then poll `window.__prog` (see
  `snippets/fire-and-forget.js`). Never `await` the whole loop.
- Tool failing 2–3× ⇒ stop and ask.

## Grid interaction

- Select a row by clicking its **first td**; the checkbox itself does not register.
- Selected rows have class `imovel_selecionado`; selection **persists across searches** —
  "Desmarcar todos" between batches. Verify the selected count before confirming.
- Row class `cli-<b64>` encodes the client code (`=` as `7abc8`); Código search input name is in
  `knowledge/ui-map.md`.
- After every write batch: API read-back (`knowledge/operations.md` §4).

## PII

Mask names, phones, e-mails before printing anything; report codes and counts only.
