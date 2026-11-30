# Open questions & untested actions

## Open

- **Q1** Is there an API path to change a client's broker, bulk-transfer clients, or
  reactivate/rename a user? (Support ticket drafted; unsent/unanswered as of 2026-11-30.)
- **Q2** Does Vista keep a log of the transfers made automatically when a broker is
  deleted/inactivated? (None visible in client history.)
- **Q4** Exact UI control + effects for changing a client's status (path not recorded).
- **Q5** Exact UI menu path for inactivate / reactivate / rename / delete of a user.
- **Q6** Does "Ignorar" on the Repassar confirmation also keep the co-broker's negócios in place?
- **Q7** Can the hidden partner brokers be read through any API relation/field?
- **Q8** `/pipes/listar` answers `[]` although pipes 1/2 hold deals (KB doc §4.8) — unsettled.

## Actions never tested with consent (treat as writes)

Delete a client, merge duplicates, inactivate via bulk action, any bulk status change,
`reloadcache`, `PUT /negocios/etapas`, `POST /contratos/detalhes`, create a listing.

## Answered

- Client `Status` is writable via API (canonical labels only; Vista accepts any string) — 2026-11-30.
- API cannot change a client's broker (`Corretor` PUT → 200, no change) — 2026-11-29.
- Deleting/inactivating a broker moves their clients to the rule's main broker, silently — 2026-11-28.
