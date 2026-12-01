# Operations runbooks

Every write below needs the user's explicit per-action consent, with the scope stated (how
many clients, from whom, to whom). Codes only, no names/phones. Rate limit: ≥500 ms between
actions. Procedure learned in the One cleanup, 2026-11-28→30 [observado].

## 1. Bulk transfer of clients between brokers ("Repassar")

The API cannot do this (`api.md` trap 3); the UI can, and only the UI writes history.

1. **Build the list** by API (read): clients to move, with their *current* broker confirmed
   through the `CorretorCliente` relation (not the `Corretor` filter — it is broader).
2. Split into batches (the cleanup used batches; start with a **pilot of ~3** and verify).
3. UI: Clientes → Pesquisar; search by Código (one batch at a time) with Status widened if
   inactive clients are included. Select rows (click the first td). Check the count.
4. Toolbar arrow menu → **Repassar clientes a outro corretor** → choose the target broker.
5. On the confirmation screen read "Corretores afetados". To keep a co-broker linked, set
   **Ignorar** for it (the client still moves to the target; the co-broker is not removed —
   `ui-map.md`). Note the count of negócios that change.
6. Confirm (per-action consent given for this exact batch). Wait for completion.
7. **Read back by API**: for every code in the batch, `CorretorCliente` == target. Record
   mismatches (e.g. cases deliberately ignored) — do not retry blindly.
8. **"Desmarcar todos"** before the next batch (selection persists across searches).
9. Re-selecting clients already moved writes harmless but noisy "X substituído por X" history.

For hundreds of clients, drive the grid with an in-page runner (fire-and-forget; see
`playbook/browser.md` and `playbook/snippets/fire-and-forget.js`), with ≥500 ms between actions,
and poll progress. Result of the first run: 824 + 3 pilot clients moved, verified per batch;
3 co-broker cases intentionally left.

## 2. Add a partner (secondary) broker to a client

Client record → **Corretores** panel → "+" → "Corretor" → pick the broker → confirm. If the
broker is already linked the UI shows "Corretor já está Associado" (no change). Partners are
**invisible to the API** — verify in the UI panel, not by read-back through `CorretorCliente`.

## 3. Change a client's status (Ativo / Inativado / Já alugou / Já comprou)

- **API (works, observed 2026-11-30):** `VistaClient.atualizar_cliente(codigo, {"Status": "<label>"},
  motivo=..., autor=...)` = `PUT /clientes/detalhes`; it also writes the dated note in
  `Observacoes`. Use the **exact canonical label** — Vista accepts any string (`"Inativo"` was
  stored as a bogus new status). After the run, count the labels you wrote via `listar_clientes`
  filter `Status=…` (canonical = expected count; any stray label = 0).
- Bulk inactivation runbook (773 clients of one broker created before a cutoff; the owner kept
  that broker's leads from 2026-10 onward): list by API, sequential PUTs with 500 ms spacing,
  retry on 502 with backoff, per-code ndjson log (codes + old/new status) kept for reversal,
  duplicate-phone records (`400 ... duplicidade`) are REPORTED, never forced, then a read-back count.
- UI path for the same change not recorded (Q4). Intermittent 502s on `/clientes/listar` reads
  are normal: always retry.

## 4. Read-back verification (every write batch)

API read of the same codes: broker via `CorretorCliente`, status via `Status`, history via
`historicos` (look for the "substituído por" line for transfers). 100% of the batch, not a
sample. Summarise as counts + the list of codes that differ. Never print names/phones.

## 5. Removing or retiring a broker (user) — DO THIS FIRST

Deleting **or inactivating** a user moves ALL of that user's clients to the main broker of
the distribution rule and writes nothing to history (cost: ~897 clients moved unintentionally).

1. List the broker's clients (API) and their partnerships (UI — API hides partners).
2. Repassar them (§1) to the intended broker(s) **before** touching the user.
3. Verify the broker now holds zero clients (read-back).
4. Only then inactivate/delete, with consent. Alternative used for a departed broker's
   account: inactivate → reactivate → **rename** it (e.g. into a shared support account)
   instead of deleting; the owner sets the password/invite (never the agent).

## 6. Cleaning one broker's remaining clients (2026-12-01 run)

Per client, by API: open negócios (`listar_negocios(codigo_cliente=…)`, status "Em aberto") and
imóveis owned (`listar_imoveis(filter_={"CodigoProprietario": k})` — the filter works). Clients
with neither → Inativado (§3 runbook, per-code log for reversal); clients with imóveis or open
negócios → Repassar (§1) to the person who will evaluate them case by case. Exclude known
duplicates and fresh leads (leave them for normal routing). Result: 96 inactivated, 25 repassed.

## 7. Leads without a broker

Query clients created in the window with no broker, review, then repassar to the intake
broker (code 107 in the 2026-11 run). Expect some codes to vanish (merged/deleted) — report
them as "no longer found", don't treat as failure.
