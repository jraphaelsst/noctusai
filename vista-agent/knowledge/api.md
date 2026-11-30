# Vista REST API — what the operator needs, and the proven limits

Canonical depth (auth, `pesquisa` convention, envelopes, every endpoint, write contracts,
LGPD, adapter): `KNOWLEDGE-BASE/CONTEXT/INTEGRATIONS/vista.md`. Tools: `mcp/vista/README.md`
+ `mcp/vista/tools/`. This file holds only what changes an operator's decisions. Dates are
when observed; conflicts with the KB doc are listed at the bottom (live observation wins).

## Access

- One key per tenant (`?key=`), stored in the repo's credential store / `.env` — never here.
  Errors can echo the key (KB doc §3): never paste raw error bodies.
- Operator path in the repo: `mcp/vista` tools (writes OFF unless `VISTA_MCP_ALLOW_WRITES=1`)
  or the seed adapter (`noctusai_lib.integrations.vista`). Python scripts used the client
  `vista.tools._common.client()` with the repo venv and `mcp` on `sys.path`.
- Honour the owner rate limit: ≥500 ms between calls. An upstream outage returns 502
  "invalid response from the upstream server" and also logs the UI session out. [observado]

## Reads that work (clients and brokers)

| Need | Call | Notes |
|---|---|---|
| List clients | `/clientes/listar` (`vista.clientes.list`) | `fields, filter, order, page, page_size`; response carries `total`, `paginas`. [observado] |
| Valid client fields seen | Codigo, Nome, DataCadastro, Status, VeiculoCaptacao, FonePrincipal, Celular, EmailResidencial, Corretor, and relation `{"CorretorCliente":["Codigo","Nome"]}` | Full catalog: `/clientes/listarcampos` (91 fields + relations). |
| **Invalid** client field | `DataAtualizacao` | The request hangs / times out. The `CorretorCliente` relation has no date sub-fields. [observado 2026-11-29] |
| Client history | relation `historicos` (`vista.clientes.history`) | `Pendente` is always "Nao" — pending follow-ups are not tracked there. Full-history scan of 17,674 clients was feasible. [observado] |
| Brokers | `/corretores/listar` (`vista.corretores.list`) | 24 active brokers; rows are `{Codigo, Nome}` only. |
| Vista users | `/usuarios/listar` (`vista.usuarios.list`) | **Max 10 rows, does not page.** Not a complete user roster. [observado 2026-11-29] |

## Traps that have already cost time

1. **`CorretorCliente` shows ONLY the main broker.** Secondary / partner brokers on a client
   are hidden from the API. To know partners you must read the UI Corretores panel. [observado]
2. **The `Corretor` FILTER is stale/broader than the relation.** `Corretor=16 + Status=Ativo`
   returned 1,345 clients, 103 of which were really with other brokers. Always confirm the
   current broker through the `CorretorCliente` relation, never the filter alone. [observado]
3. **Changing a client's broker by API is NOT possible.** `PUT /clientes/detalhes` with
   `Corretor` returns **200 "Ok" and nothing changes**; `CorretorCliente`, `CodigoCorretor`,
   `Corretor_Codigo` → "campo não disponível". Use the UI "Repassar" (operations.md §1). A
   support ticket asking for an API path was drafted (open question Q1). [observado 2026-11-29]
4. **Duplicate phones block edits.** Old records with a duplicated phone answer any PUT with
   `400 "A edição deste cadastro gera duplicidade. Campos de duplicidade: Fones"`. [observado]
5. **A 200 is not proof of a write** on this API (also KB doc §4.7: "read the message, not
   the status"). After any write, read the record back.
6. **Intermittent 502 (nginx HTML page) on `/clientes/listar` reads** — retry with backoff is
   mandatory in every read loop. [observado 2026-11-30]
7. **No client delta sync**: `DataAtualizacao` is unusable, so "what changed since X" needs
   `historicos` or a full scan.

## Writes that exist (all need consent; see KB doc §4.7/§4.8 for contracts)

- Client edit: `PUT /clientes/detalhes?cliente=<code>` with `cadastro={"fields":{…}}` — permission
  passes (empty-probe 2026-11-04), the note rule applies (`Observacoes`, reason + dated line).
  Adapter: `VistaCRMAdapter.atualizar_cliente`. **Broker is not writable through it** (trap 3).
- **Client `Status` IS writable via API** [observado 2026-11-30]: seed
  `VistaClient.atualizar_cliente(codigo, {"Status": <label>}, motivo=, autor=)` (PUT
  `/clientes/detalhes`; writes a dated note in `Observacoes`); read-back confirms. **TRAP:
  Vista accepts ANY string** — "Inativo" returned OK and was stored as a new non-canonical
  status (1 record). Canonical labels (counts 2026-11-30 via `listar_clientes` filter
  `Status=`): `Ativo` 18,376 · `Inativado` 25,913 · `Já alugou` 123 · `Já comprou` 302. Write
  the exact canonical label, then count the value you wrote: a stray value must be 0.
- Lead create `POST /lead` · property edit `PUT /imoveis/detalhes` · photos `POST|PUT|DELETE
  /imoveis/fotos` (DELETE touches live listings) · `/clientes/anexos` POST.
- `/reloadcache` flushes Vista's cache — side-effecting, ask first.

## Conflicts with the KB doc (live observation wins)

- KB §4.8 said client edits are "PERMITTED". True for permission; but the operator observed
  that the broker field is silently not applied and old duplicate-phone records are rejected.
  KB §4.8 now carries both limits. [fixed 2026-11-30]
- KB §4.3 said "10 rows on this tenant" as if the roster size; it is a hard cap with no paging. [fixed 2026-11-30]
