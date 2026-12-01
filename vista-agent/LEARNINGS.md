# LEARNINGS — append-only

`YYYY-MM-DD · area · fact · [observado] | [confirmado pelo usuário]`. Newest last. Then fix
the affected `knowledge/` file in place. No client PII, ever.

- 2026-11-28 · broker removal · Deleting OR inactivating a Vista broker moves ALL their
  clients to the main broker of the distribution rule, silently. ~897 clients moved in the One
  cleanup (494 + 401 + 2 from three accounts). Nothing is written to client history for it. ·
  [observado]
- 2026-11-28 · history · Only the UI "Repassar" transfer writes history ("X substituído por Y").
  Re-selecting already-moved clients writes cosmetic "X substituído por X" lines. · [observado]
- 2026-11-29 · API/clientes · `CorretorCliente` via the API shows only the MAIN broker;
  secondary/partner brokers are hidden. The `Corretor` filter is broader than the relation
  (`Corretor=16` + Ativo = 1,345, of which 103 were with other brokers) — confirm via the relation. · [observado]
- 2026-11-29 · API/clientes · Changing a client's broker by API is impossible: PUT
  `/clientes/detalhes` with `Corretor` → 200 "Ok" and NO change; `CorretorCliente` /
  `CodigoCorretor` / `Corretor_Codigo` → "campo não disponível". Support ticket drafted.
  Conflicts with KB §4.8 ("client edits PERMITTED") only in scope: permission passes, the
  broker field is not writable. · [observado]
- 2026-11-29 · API/clientes · `DataAtualizacao` is an invalid client field (request hangs).
  Old records with a duplicated phone answer any PUT with 400 "gera duplicidade … Fones".
  History `Pendente` is always "Nao". A full-history scan of 17,674 clients was feasible. · [observado]
- 2026-11-29 · API/usuarios · `listar_usuarios` returns at most 10 rows and does not page;
  `listar_corretores` returned the 24 active brokers. · [observado]
- 2026-11-29 · UI · Bulk transfer = results toolbar arrow menu → "Repassar clientes a outro
  corretor"; selection persists across searches ("Desmarcar todos" between batches);
  confirmation lists "Corretores afetados" with "Ignorar" per co-broker. Select a grid row by
  clicking its FIRST td (the checkbox does not register). · [observado]
- 2026-11-29 · UI · Clicks before the record loaded left a stuck overlay and a "Leave site?"
  dialog; Vista returned 502 for a stretch and logged the UI session out. Owner rule: ≥500 ms
  between actions. `javascript_tool` awaits die at ~45 s → fire-and-forget loops + poll. · [observado] [confirmado pelo usuário]
- 2026-11-30 · outcomes · 824 + 3 pilot clients repassed to the owner's broker (86), verified
  per batch by read-back; 3 co-broker cases left with the co-broker on purpose; 8 partnerships
  of a departed broker checked intact; 36 November no-broker leads → broker 107 (35 verified,
  1 no longer found). · [observado]
- 2026-11-30 · docs · KB `vista.md` corrected in place (§4.3 `/usuarios/listar` capped at 10
  rows, no paging; §4.8 client-edit paragraph states the Corretor / duplicate-phone limits). · [observado]
- 2026-11-30 · API/status · Client `Status` IS writable via `VistaClient.atualizar_cliente(codigo,
  {"Status": ...}, motivo=, autor=)` (PUT, dated note in Observacoes; read-back confirms). Vista
  accepts ANY string: "Inativo" was stored as a stray status. Canonical: Ativo 18,376 · Inativado
  25,913 · Já alugou 123 · Já comprou 302 - write the exact label, then count it. 773 clients
  bulk-inactivated (sequential, 500 ms, retry 502 with backoff, ndjson log, duplicate-phone
  records reported not forced). `/clientes/listar` throws intermittent nginx 502 - retry. · [observado]
