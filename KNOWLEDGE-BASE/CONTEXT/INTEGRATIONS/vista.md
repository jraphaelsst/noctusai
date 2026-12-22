# Vista CRM API — Authoritative Reference (NoctusAI)

> **Purpose.** This is NoctusAI's authoritative reference for the Vista Software /
> Loft CRM REST API. It folds three sources into one document so we never
> re-derive what we already know:
>
> 1. **Public docs** at `https://vistasoft.com.br/api/` (deep-documents
>    `/imoveis` + `/clientes` only; other families appear in the navigation but
>    have no spec).
> 2. **Live probe results** against the user's tenant
>    `oneconsu-rest.vistahost.com.br` — most recent re-probe 2026-10-26/27
>    captured in the §8 change log.
> 3. **Adapter behavior** as implemented in
>    `seed/lib/backend/noctusai_lib/integrations/vista/` (canonical platform
>    home, FORMALIZED 2026-05-03 — both the ERP showcase and the in-repo MCP
>    server consume from there).
>
> **Why this lives in KB.** Project folders (`projects/vista-api-mcp/`) are
> deleted when the project closes; this doc is durable. It is the single
> source of truth for: (a) any future agent walking into Vista work cold,
> (b) the in-repo Vista MCP server build, and (c) the portable repo-root
> `VISTA-API-MCP-GUIDE.md` (re-authored from this doc when the user
> needs to ship it to an external-environment agent).
>
> **Status legend** — used per endpoint and per field:
>
> - ✅ **live-200** — confirmed reachable on this tenant; fields verified.
> - 🔒 **live-401** — endpoint exists but this tenant's key is unauthorized.
>   The MCP target tenant may have permission.
> - ❌ **live-404** — endpoint not exposed on this tenant. Public docs may
>   advertise it; a different subscription tier may expose it.
> - 📖 **doc-only** — appears in public docs (vistasoft.com.br/api) but never
>   live-probed because we don't need it yet.
> - ❓ **referenced** — mentioned in public-doc nav with no spec body. We have
>   not probed it. An MCP that targets a tenant with permission MUST verify
>   the shape before relying on it.

> ### 🟢 2026-10-26/27 — CURRENT STATE (read this first)
>
> A live probe on key `…644c` found the "full access" grant **landed** and a
> large surface this doc had never seen. Where an older section below says
> "denied", "🔒 401" or "❌ absent", the **2026-10-26 row/§ 4.8 wins**; the
> older text is kept as history (change-log style).
>
> - **Granted:** `/corretores/listar` → 200 (new `{items, meta}` envelope);
>   owner data (`proprietarios` on `/imoveis/detalhes`) → 200;
>   `/imoveis/fotos` write and `/clientes/anexos` write → **permitted**;
>   `/lead` still permitted. § 9 Tier 1 is **fully satisfied**.
> - **New families exist** (under names/params we never tried): `negocios` +
>   `pipes`, `agenda`, `proprietarios`, `contratos`, `destaques`,
>   `finalidades`, `listarcampos`, `status`, `reloadcache`, `vendas` (500) —
>   § 4.6 / § 4.8.
> - **History is NOT absent** — it is a field *relation* (`prontuarios`,
>   `historicos`), not a route — § 4.2 correction block.
> - 🔴 **Rule:** before concluding a field/relation/family is absent, check
>   `/<family>/listarcampos`; a 404 on a guessed name proves nothing.

---

## 1. Authentication

| Item | Value |
|---|---|
| Auth method | Single API key per tenant, sent as `?key=<API_KEY>` query param on every request |
| Required header | `Accept: application/json` |
| Bearer / OAuth / cookie | **Not used** |
| Tenant URL shape | `https://<tenant-slug>-rest.vistahost.com.br` (this tenant: `oneconsu-rest.vistahost.com.br`) |

Where the key lives in NoctusAI:

- **social-wiring (since 2026-11-03): the database, per org — NOT `.env`.** Owner: "our keys are to be stored in the db, not .env". The credential is a record in the seed `CredentialStore` (Fernet-encrypted; SW backs it with `social_wiring.credentials (org_id, provider)`), provider `"vista"` (`credential_resolvers.VISTA_PROVIDER`), bundle `{base_url, api_key}` plus the non-secret `chave_final` (last 4), `verificado_em`, `verificado_por` (they ride inside the encrypted bundle: that table has no free-form metadata column). Every adapter is built per org through `VistaCredentialResolver` → `get_vista_adapter_for_org`; **there is no `.env` fallback** — an org with no record gets 503 `Vista não configurada para esta empresa`. The settings screen (Settings › Chaves API › “Vista CRM”, org admin) and `GET|PUT|DELETE /api/integracoes/vista` + `POST …/testar` manage it; the key is write-only (never returned or logged; only `chave_final`), the base URL must match `^[a-z0-9-]+\.vistahost\.com\.br$` (https, no port/path — SSRF guard) and the key is live-checked (`/corretores/listar`, one row) before it is stored. We hold exactly ONE Vista key (`…644c`).
- **One-time move after deploy (no migration copies env secrets):** an org admin opens Settings › Chaves API › Vista CRM, enters the tenant address + the key, and saves; “Testar conexão” confirms. Until then the nightly sync skips the org (logged) and the listing tools answer `catalogo_indisponivel`. After storing it, `VISTA_BASE_URL` / `VISTA_API_KEY` can be removed from the product's environment (social-wiring no longer reads them; `deploy/fleet/env.fleet.keys` never listed them).
- Other consumers (`mcp/vista`, the dev MCP server; `erp-imobiliario`, asleep): backend `.env` (root, gitignored): `VISTA_BASE_URL`, `VISTA_API_KEY`, read via `ERPSettings.vista_base_url` / `vista_api_key`.
- **Never** prefixed with `VITE_` — the browser must never see the key. The
  frontend calls `/api/vista-showcase/*` and the ERP backend proxies upstream.

If the key is missing the adapter raises a typed error at request time (not at
import time, per the FastAPI dep-factory pattern in
`KB § CONTEXT/PATTERNS/backend/backend.md § FastAPI dependency factories with module-level
injection`). This keeps the router import-safe.

**Client wiring details** (`noctusai_lib/integrations/vista/client.py`):

- **`VistaClient(base_url, api_key, *, timeout_seconds=15.0, http_client=None)`**
  — `__init__` is lenient: it never raises, even on missing/empty config.
  Only `_request()` raises `VistaConfigError`. Callers can construct the
  client at module-import time without a Vista key in the env.
- **`client.configured: bool`** — read-only property. `True` iff both
  `base_url` and `api_key` are non-empty. The router uses this to render
  a "not_configured" tab status without making a Vista call.
- **`DEFAULT_TIMEOUT_SECONDS = 15.0`** — surfaces as HTTP 504 from the
  router (`VistaTimeout` → 504). Constructor takes a `timeout_seconds`
  override.
- **`http_client: Optional[httpx.AsyncClient]`** — injected for tests. If
  `None`, each request opens its own short-lived `httpx.AsyncClient`.

---

## 2. Query convention — the `pesquisa` parameter

Most endpoints take a single `pesquisa=<URL-encoded JSON>` query parameter
carrying a structured request:

```json
{
  "fields": ["Codigo", "Cidade", {"Corretor": ["Nome", "Email"]}],
  "filter": {"Bairro": "Centro", "ValorVenda": [250000, 500000]},
  "advFilter": {"Or": {"...": "..."}, "And": {"...": "..."}},
  "order": {"DataAtualizacao": "desc"},
  "paginacao": {"pagina": 1, "quantidade": 50}
}
```

### `fields`

Array of strings (column names) plus optional nested-relation objects of the
shape `{"<RelationName>": ["SubField1", "SubField2"]}`. Documented nested
relations:

- `Corretor` → `Nome`, `Fone`, `Email`, `Creci`
- `Agencia` → `Nome`, `Fone`, `Endereco`, `Numero`, `Complemento`, `Bairro`, `Cidade`
- `Foto` (on **`/imoveis/detalhes`**) → `Codigo`, `Foto`, `FotoPequena`, `Destaque`, `Tipo`, `Descricao`

> 🔴 **Corrected 2026-09-16 — this row previously read `fotos` (lowercase) on
> `/imoveis/listar`. Both halves were wrong** and the error was live-proven:
>
> - `{"fotos": [...]}` on `listar` → `400 "Origem fotos e campo Foto não está
>   disponível"` — **byte-identical in shape to a made-up relation name** (control
>   probe: `{"naoExiste":["Xyz"]}` → `"Origem naoExiste e campo Xyz não está
>   disponível"`). `fotos` is not a relation.
> - `{"Foto": [...]}` on `listar` → `400 "A tabela Foto não está disponível **para
>   este método**"` — a *different* message: the table is real, the method is wrong.
> - `{"Foto": [...]}` on **`detalhes`** → `200`. ✅
>
> **Live-verified on production 2026-09-16** with the ERP's own key (`…644c`):
> `CA2830` returns **28 photos**. The gallery read needs **no portal key** — `…bced`
> is required for photo *writes* (§ 4.7), not reads.
>
> ⚠️ **The payload is a DICT keyed by photo code, not a list** — same shape trap as
> `Corretor` (§ 4.1). Normalize with `list(d.values())` before iterating; indexing
> `[0]` on the raw response silently yields a key string.
>
> Entry keys: `Codigo`, `Foto` (full URL), `FotoPequena` (thumb), `Destaque`
> (`"Sim"` on exactly one), `Tipo`, `Descricao`. `FotoDestaque` on `/imoveis/listar`
> returns only that one cover photo — it is a *cover* field, not a gallery.

- `Video` (on **`/imoveis/detalhes`**, 2026-11-27) → `Codigo`, `VideoCodigo`, `Data`, `Descricao`, `DescricaoWeb`, `Destaque`,
  `ExibirNoSite`, `ExibirSite`, `Video`, `Tipo` (per `listarcampos`). Live sample: `{"Video": "9cgV72Lq9gs", "Tipo": "youtube",
  "Destaque": "Nao", "ExibirNoSite": "Sim", "Data": "2025-08-01"}` — `Video` is the bare YouTube id (a full URL also occurs).
  **Writing the relation — contract derived 2026-12-16 (Vista swagger + NON-mutating live probes).** Vista's own API doc
  (`https://sandbox-rest.vistahost.com.br/doc/`, the swagger framed by `vistasoft.com.br/api` → "API List e Teste", operations
  `post_rest_imoveis_videos_post` / `put_rest_imoveis_videos_put` / `delete_rest_imoveis_videos_delete`) documents the route:
  - **Add:** `POST /imoveis/videos?imovel=<c>` with `cadastro={"fields":{"Video":"https://...","Destaque":"Nao","ExibirNoSite":"Sim"}}`
    (several at once: `{"fields":{"Videos":[{...},{...}]}}`). No `Tipo` in the documented payload — the seed no longer sends one.
  - **Edit one entry:** `PUT /imoveis/videos?imovel=<c>&codigo_video=<key>` with `cadastro={"fields":{"Destaque":"Nao",
    "ExibirNoSite":"Sim","DescricaoWeb":"..."}}`. **Which key `codigo_video` matches — 🟡 pending live confirmation (2026-12-16).**
    🔴 PROVEN not the tenant `Codigo`: on prod (22:57 UTC, ONE8048, resend via `noctus.sw.imovel_video_youtube_reenviar`)
    `codigo_video=11458` `{Destaque:Nao, ExibirNoSite:Nao}` answered `200 Ok` and the read-back showed the entry unchanged
    (`ExibirNoSite=Sim`) — the same silent no-op as `999999` (Q2). 🟡 The likely key is the entry's per-listing **`VideoCodigo`**
    (`1` on ONE8048) passed as the QUERY param (the FIELD `VideoCodigo` is a different thing and is refused, Q2c). The seed sends
    `VideoCodigo` first and, only when the read-back shows no change, the tenant `Codigo` — max two attempts, never DELETE, an
    attempt whose key equals another entry's other key in the same listing is skipped; the result's `detalhe` names the key that
    worked ("endereçado por VideoCodigo 1"). First successful live run = the proof; record it here. Seed: our identity for the
    entry stays `ImovelVideo.id_vista` (`Codigo`); `ImovelVideo.codigo` is `VideoCodigo`.
  - **Delete:** `DELETE ...&video=<Codigo>` — irreversible ("não pode ser desfeita"); the seed never calls it.

  **Probe table (prod, One tenant, 2026-12-16).** Every probe was built to be rejected or to name nothing — invalid URLs, an entry
  code that does not exist — and the relations of ONE11066 / ONE8048 were read back unchanged afterwards (`Video: []` /
  the one entry `11458` byte-identical). The sandbox key now answers `Permissão Negada` on every route, so the sandbox could not be used.

  | # | request (`showInternal=1&showSuspended=1` on all) | answer | reading |
  |---|---|---|---|
  | P0 | POST, no `imovel` | `401 Você deve informar o código do imóvel` | missing-param 401, not a denial |
  | P1 | POST `{"Video":"notaurl","Destaque":"Nao","ExibirNoSite":"Nao"}` | `400 O video 0 informado (notaurl) não é uma URL válida.` | a single `Video` is item 0 of a collection |
  | P2 | POST `{"Videos":[{"Video":"notaurl",...}]}` | same `video 0` 400 | the documented list form parses |
  | P3 | POST `{"Videos":[{"Video":"notaurl-a"},{"Video":"notaurl-b"}]}` | `400 ... video 0 ... (notaurl-a)` | stops at the first bad item |
  | P4 / Q9 | POST `{"Video":"notaurl","Tipo":"youtube"}` / `"Tipo":"naoexiste"` | same `video 0` 400 | `Tipo` not validated first |
  | P5 | POST `{"video1":"notaurl"}` (the fotos-style keyed shape) | **`200 {"status":200,"message":"Ok","Codigo":"ONE11066"}`**, nothing created | 🔴 Ok with no `Video` key = nothing done |
  | P6 | POST `{"Video":"notaurl","CampoInexistente":"x"}` | same `video 0` 400 | unknown fields not rejected before the URL check |
  | P7 | POST `fields` = a list | **`200 Ok`**, nothing created | 🔴 same silent shape |
  | Q8 | POST on a code that does not exist | `404 O código do imóvel informado não foi encontrado.` | |
  | Q1 | PUT `{"Destaque":"Nao"}`, no `codigo_video` | `400 Você deve informar o código do vídeo` | the entry is a QUERY param |
  | Q2b | PUT `&video=999999` | same 400 | the param is `codigo_video`, not `video` |
  | Q2c | PUT `&codigo_video=999999` `{"VideoCodigo":"1"}` | `400 Os campos informados: VideoCodigo são inválidos` | PUT fields ARE whitelisted |
  | Q2 | PUT `&codigo_video=999999` `{"Destaque":"Nao"}` (no such entry) | **`200 {"status":200,"message":"Ok"}`** | 🔴 Ok for an entry that does not exist |
  | Q4 | PUT `&codigo_video=abc` | **`200 Ok`** | 🔴 same |
  | Q5 | PUT on a code that does not exist | `404 O código do imóvel informado não foi encontrado.` | |
  | Q6 | PUT `&codigo_video=999999` `{}` | `400 Você deve informar os dados no indice "fields"` | |
  | L1 | **live write** 22:57 UTC: PUT ONE8048 `&codigo_video=11458` `{"Destaque":"Nao","ExibirNoSite":"Nao"}` | **`200 Ok`**, read-back unchanged (`ExibirNoSite=Sim`) | 🔴 the tenant `Codigo` is NOT the key |
  | L2 | **live write**: POST `{"Video":"https://www.youtube.com/watch?v=...","Destaque":"Sim","ExibirNoSite":"Sim"}` on ONE10520 / ONE11066 / ONE11120 | `200`, read-back shows the NEW entry, `Destaque=Sim`, shown | ✅ the documented add works |

  Prod evidence before the fix: a bare id was refused (`O video 0 informado (5jvpJejFATs) não é uma URL válida.`, ONE11066); the
  full watch URL + `Tipo` answered with no error, our code reported success, and the relation read back `Video: []` on ONE11066
  and ONE10520 — a SILENT failure; `PUT {"VideoCodigo":"1",...}` was refused (Q2c).

  **🔴 RULE — on `/imoveis/videos`, `200 Ok` is not evidence.** P5/P7/Q2/Q4 prove Vista answers Ok when it did nothing. The seed
  therefore PROVES every relation write by reading the relation back (`VistaClient.ler_relacao_videos`, one `GET /imoveis/detalhes`):
  `cadastrar_video_imovel` reads before + after and requires a NEW entry (an `id_vista` absent before) holding the video id;
  `ocultar_video_imovel` / `destacar_video_imovel` refuse an entry that is not there (no PUT sent), skip one already in the wanted
  state, and require its flags after each keyed attempt (`VideoCodigo`, then `Codigo`).
  **🔴 Read-after-write lag — the relation read is EVENTUALLY consistent (prod 2026-12-17 18:41 UTC, ONE8048).** POST
  `cwfhcLutJsw`; the immediate `GET /imoveis/detalhes` did NOT list it (we raised "nada foi criado", outcome `relacao_parcial`,
  retried); a read a minute later showed it (`VideoCodigo 2`, `Destaque Sim`, `ExibirNoSite Sim`). The earlier "nothing created"
  on ONE10520 / ONE11066 may be the same lag. So every read-back is a **bounded re-read** (`VistaClient._reler_relacao`):
  re-read after each wait of `RELEITURA_ESPERAS = (2, 3, 4)` s (≤ 4 reads, 9 s) until the write shows, and only then
  `VistaWriteNotApplied` (its message names the re-read count). The PUT flag check re-reads the same way BEFORE falling back to
  the second key — a lagged read must never cause a write by the wrong key. Waits are the `dormir=` seam (`VistaClient` /
  `VistaRESTAdapter`); tests inject a recorder, never sleep. **Idempotency:** `cadastrar_video_imovel` reads first and, when the
  relation already holds this video (an addressable entry), never POSTs again (that would create a DUPLICATE) — it promotes the
  entry (`_alterar_video`) or, already featured + shown, writes nothing (`detalhe` "já estava na lista"). The planner
  (`_alvo_relacao`) already plans `destacar` instead of `incluir` for a present video; the social-wiring resend/retries
  (2/10/60 min) re-plan from a fresh Vista read, so a landed-but-lagged add is found, not re-added. Still never DELETE.
  Simulators: `seed/lib/backend/tests/integrations/vista/_vista_sim.py` `VistaSim(atraso_leituras=N)` (wire level, the Real
  client) and `FakeVistaAdapter.atrasar_leitura_videos(code, N)` (consumer level): the N reads after a relation write show the
  old relation.
  **Step order (2026-12-16, after ONE8048):** `aplicar_relacao` ADDS (or promotes) the current video FIRST, then hides the others;
  every step runs on its own, so a failed hide never skips the add (on ONE8048 the hide ran first, raised, and the add of
  `cwfhcLutJsw` never ran). Each step is a pt-BR line in `relacao_passos`; any failure ⇒ `relacao=falhou`, `relacao_erro` = every
  line ("novo vídeo X incluído em destaque; vídeo antigo 11458 não foi ocultado: VistaWriteNotApplied: ..."), `relacao_parcial`
  when at least one step landed — social-wiring then says the list was "atualizada só em parte", and a duplicity-refused root with a
  partial relation is carried (`raiz_erro`), not raised.
  Anything else raises **`VistaWriteNotApplied`** (a `VistaUpstreamError`, pt-BR reason naming listing + entry/video); a body
  `status >= 400`, a `207` or a per-item message list (the fotos 207 shape) raises `VistaUpstreamError` with Vista's message
  (`_escrever_videos`). `aplicar_relacao` turns either into `relacao=falhou` + the reason; social-wiring records it in the outcome
  detail ("... a lista de vídeos do imóvel no Vista não foi atualizada (VistaWriteNotApplied: ...)"), and ONE10520's
  duplicity-refused root + failed relation is now the root refusal (`falhou_permanente`), never the false "Lista de vídeos atualizada".
  **Still unproven:** the SUCCESS body of a POST (Vista's swagger shows none; a valid URL creates data, so no probe sent one) and
  why the full-URL+`Tipo` POST created nothing on 2026-12-16 (the documented payload without `Tipo` is what the seed sends now;
  the read-back says the truth either way) — the POST itself is now proven (L2). Still unproven: the PUT key (L1 rules out
  `Codigo`; `VideoCodigo` is the hypothesis). Next live run = the ONE8048 re-send (add `cwfhcLutJsw` first, then hide the old
  entry): read its outcome detail — "endereçado por VideoCodigo 1" proves the key; "não foi ocultado ... tentativas: ..." means
  neither key works and the hide needs the Vista UI.
  A 40-sample probe found videos on ~45% of listings, all YouTube. **Not** a root field: the imóveis sync never sees it.
  Seed read: `VistaCRMAdapter.list_imovel_videos(codigo) -> list[ImovelVideo]` (`parse_imovel_videos`: dict-or-list,
  ordered by `VideoCodigo`); it asks `{"Corretor": ["Codigo"]}` along ONLY so `VistaRecordUnpublished.payload_keys` tells an
  unpublished listing (`["Corretor"]`) from an unknown code (`[]`) — both propagate, unlike `list_imovel_fotos`. Consumer:
  social-wiring `imovel_videos_vista_import_service` (→ `imovel_video_youtube`, `origem='vista'`).
  Live shape (ONE8048, 2026-12-16): dict-keyed by `VideoCodigo`, each entry carrying its own tenant-wide `Codigo`
  (`{"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": "kgRwdAQrer8", ...}}`); an empty relation is `[]`. A multi-entry record
  is not yet observed live — the parser accepts dict and list.

> **Public-doc warning.** "Caso você não informe os campos que quer utilizar, a
> API retornará apenas o código." — without explicit `fields`, only the primary
> id comes back. Always pass `fields` explicitly.

> **Per-field permissions.** A field absent from `fields` is silently skipped.
> A field that the tenant's key cannot read returns `400 "Campo X não está
> disponível"` — see Phase 1 results for `/usuarios` and `/agencias`. The MCP
> tool must surface this as a typed `VistaFieldNotAvailable` error.

### `filter` operators

| Operator | Shape | Meaning |
|---|---|---|
| equality | `{"Bairro": "Centro"}` | exact match |
| range | `{"ValorVenda": [250000, 500000]}` | between (inclusive of bounds, per public-doc examples) |
| comparison | `{"ValorVenda": [">", 250000]}` | `>`, `<`, `>=`, `<=`, `like`, `!=` |
| list | `{"Status": ["ATIVO", "DISPONIVEL"]}` | IN — semantics confirmed empirically; tested against `/imoveis/listar` |

#### ✅ Delta sync — SOLVED, and it needs nothing from Vista

Long carried as an open Tier-4 ask ("existe filtro de alterados desde
`DataAtualizacao`?"). It exists and it works — `filter` already does it, in
both shapes, **confirmed live 2026-08-21** against `/imoveis/listar`:

```jsonc
{"filter": {"DataAtualizacao": [">=", "2026-08-01"]}}   // 826 of 1,943
{"filter": {"DataAtualizacao": ["2026-08-01", "2026-08-31"]}}  // 826 — range form
{"order":  {"DataAtualizacao": "desc"}}                  // newest-first cursor
```

So a `/imoveis` refresh does **not** need the 39-request full crawl the
support request assumed; it needs one filtered page-walk over what actually
changed. The adapter still full-crawls — an open improvement, not a
blocker.

**This does NOT extend to `/clientes`**, which exposes no `DataAtualizacao`
at all (§ 4.2) — 42,960 rows, full crawl only. Check for the field before
assuming delta sync on any family.

### `paginacao`

```json
{"pagina": 1, "quantidade": 50}
```

- `quantidade` max is **50** (server-side cap, confirmed live). The
  adapter enforces this client-side too: `listar_imoveis` clamps via
  `min(page_size, DEFAULT_PAGE_SIZE)` (`client.py:216`).
- Add `&showtotal=1` (top-level query, not inside `pesquisa`) to receive
  `total` and `paginas` in the response envelope. **The adapter only
  sends this on `/imoveis/listar`** (where `listar_imoveis` passes
  `showtotal=True`); `/usuarios/listar`, `/agencias/listar`, and
  `/imoveis/listarConteudo` are called without it. If you need pagination
  metadata for those, extend the helper.

### `order`

```json
{"DataAtualizacao": "desc"}
```

Object whose keys are field names and whose values are `"asc"` / `"desc"`.

### `advFilter`

Nested boolean composition with `And` / `Or`. Public docs are thin on this;
treat as power-user. Our adapter does not expose it in v1.

### Top-level (NOT inside `pesquisa`) parameters

Some endpoints require ID parameters at the top level, **not** inside
`pesquisa`. Confirmed live:

| Endpoint | Top-level param | Example |
|---|---|---|
| `/imoveis/detalhes` | `imovel=<Codigo>` | `?imovel=CA2830&pesquisa=...&key=...` |
| `/clientes/detalhes` 🔒 | `cliente=<Codigo>` | (per public docs; not live-verified) |
| `/imoveis/fotos` 🔒 | `imovel=<Codigo>` | (per public docs; not live-verified) |
| `/imoveis/anexos` ❓ | `imovel=<Codigo>` | (per public docs) |
| `/imoveis/historicos` ❓ | `imovel=<Codigo>` | (per public docs) |

Always URL-encode values containing whitespace (e.g. `"Porto Alegre"` →
`Porto+Alegre` or `Porto%20Alegre`).

---

## 3. Response envelope

### Collection responses (`/imoveis/listar`, `/usuarios/listar`, etc.)

The response is **a top-level dict keyed by primary id**, with pagination
metadata as **sibling keys**, NOT a JSON array:

```json
{
  "CA2830": {"Codigo": "CA2830", "Cidade": "Cotia"},
  "TE0080": {"Codigo": "TE0080", "Cidade": "Cotia"},
  "total": 1784,
  "paginas": 595,
  "pagina": 1,
  "quantidade": 3
}
```

Normalizers must dict-iterate, **filtering out** the pagination keys
(`total`, `paginas`, `pagina`, `quantidade`). The adapter exposes the helper

```python
extract_items(payload: dict) -> tuple[list[dict], dict]
```

defined in `noctusai_lib/integrations/vista/client.py`. The pagination-key set is a
module constant `PAGINATION_KEYS = {"total", "paginas", "pagina", "quantidade"}`
— callers don't pass it. Behavior:

- **Non-dict payload** → returns `([], {})` defensively (never raises).
- **Items** → every dict-valued key whose name is NOT in `PAGINATION_KEYS`
  is appended to the items list, in insertion order.
- **Pagination** → every key in `PAGINATION_KEYS` becomes a key in the
  returned pagination dict; missing keys are simply absent (callers
  must `.get(key)` defensively, no `KeyError` guarantee).
- **The dict key is NOT the id.** Read the `Codigo` field from the payload
  itself — Vista uses alphanumeric ids for `/imoveis` (`"CA2830"`) and
  numeric-as-string for `/usuarios` / `/agencias` (`"16"`, `"1"`).

> **Public-doc claim mismatch.** Public docs print
> `{"results": [...], "total": ..., "pagina": ..., ...}`. The live tenant does
> NOT use `results: [...]` — items are top-level keys. Trust the live shape.

### Detail responses (`/imoveis/detalhes`)

Returns a flat object keyed by field, e.g.

```json
{
  "Codigo": "CA2830",
  "Cidade": "Cotia",
  "Caracteristicas": {"Piscina": "Sim"}
}
```

### Error responses

All non-200 responses use the **same envelope**: `{"message": ..., "status": <int>}`.
The shape of `message` varies — sometimes string, sometimes array, sometimes
embedded substring. Live probe results 2026-05-03:

| HTTP | Body shape (live) | Meaning |
|---|---|---|
| 200 | normal | OK |
| 400 | `{"message": ["Campo Estado não está disponível. Consulte a documentação para obter os campos disponíveis."], "status": 400}` — note `message` is an **array** in the field-rejection case | Field-level permission denied or unknown field |
| 401 | `{"message": "Permissão Negada: \"<API KEY VERBATIM>\" Método: <path>", "status": 401}` — a string embedding **the raw API key** + the method path | Endpoint exists; key lacks permission |
| 404 | `{"message": "No route found for \"GET http://<tenant>/<path>\"", "status": 404}` — Symfony-style routing message. Method-specific: a route that exists but rejects GET answers **405**, not 404 | Endpoint not exposed on this tenant |

#### ⚠️ Credential echo — Vista returns our API key in error text

> **Corrected 2026-08-05.** This table previously called the 401 token a
> "masked key hash". It is **not masked** — it is the tenant API key
> verbatim, confirmed by string-matching the live 401 body against
> `VISTA_API_KEY`. That mistaken belief is why the leak sat unnoticed.

Two paths carry the credential out of the HTTP layer:

1. **4xx bodies** — the 401 `message` embeds the key (above).
2. **Transport errors** — httpx renders the full request URL, and the key
   is a *query parameter* (`?key=…`, § 1), so any `httpx.HTTPError` /
   timeout string contains it too.

Both used to reach `VistaUpstreamError.body` and `str(exc)`, and from there
the MCP's `typed_error.message` — which is read straight into an AI agent's
context window. **Contract: redact at the client boundary.**
`noctusai_lib.integrations.vista.redact_api_key(text, api_key)` replaces the
key with `KEY_REDACTION_PLACEHOLDER`; `VistaClient._redact` applies it to
every body and transport-error string before they enter the error/log model,
and `VistaRESTAdapter` (`real.py`, a second independent HTTP path) applies it
to its own two error strings.

Guarded by `test_401_body_reaches_the_caller_redacted` +
`test_transport_error_url_reaches_the_caller_redacted`
(`seed/lib/backend/tests/test_vista_integration.py`) — both verified to go
red when the redaction is removed.

**If you add a third Vista HTTP path, it redacts too.** The rotation
question is separate and open: the key has been exposed in agent contexts
and any log built from `str(exc)` prior to 2026-08-05.

The adapter's `_extract_unavailable_field` (`client.py:278-286`) does
substring search for `"Campo "` against the JSON-serialized body, which
works for both the string and array shapes — but if Vista changes the
phrase or moves the field name to a structured key, the field extraction
will degrade to `<unknown>`.

### Typed error hierarchy

The adapter typifies these in an 8-class hierarchy
(`noctusai_lib/integrations/vista/client.py:26-65`). **Inheritance matters for
`except` ordering** — every router and service catches the leaves before
the parent, otherwise the parent swallows them:

```
VistaError                                   # base — catch-all for all Vista failures
├── VistaConfigError                         # missing/empty VISTA_BASE_URL or VISTA_API_KEY
│                                            # raised at request time, NOT at __init__
├── VistaTimeout(endpoint)                   # httpx.TimeoutException wrapper
└── VistaUpstreamError(status, body, endpoint)
    ├── VistaPermissionDenied                # HTTP 401, "Permissão Negada"
    ├── VistaNotFound                        # HTTP 404, endpoint not exposed on tenant
    ├── VistaFieldNotAvailable(field, ...)   # HTTP 400, "Campo X não está disponível"
    │                                        # `.field` is best-effort parsed from body
    │                                        # (returns `<unknown>` if parsing fails)
    └── VistaRecordUnpublished(codigo, ...)  # HTTP 200, but the body describes no
                                             # property — unpublished record, § 4.1
```

**Catch-order rule** (concrete example from
`app/routers/vista_showcase.py:111-118`):

```python
except VistaPermissionDenied: ...      # 401 → 403
except VistaNotFound: ...              # 404 → 404
except VistaFieldNotAvailable as e: ...# 400 → 422 — MUST come before VistaUpstreamError
except VistaTimeout: ...               # → 504
except VistaUpstreamError as e: ...    # everything else → 502
```

Reversing `VistaFieldNotAvailable` and `VistaUpstreamError` would silently
mask field-permission errors as generic 502s — exactly the symptom that
Phase 4.5 hardening was filed to prevent.

**Result carrier** — successful requests return a `VistaCallResult`
(`client.py:68-89`) with `data, status, latency_ms, endpoint, params_keys`.
Audit-logging downstream uses these fields directly so it never re-runs
the request.

---

## 4. Endpoint inventory

### 4.1 `/imoveis` (Properties)

| Op | Method | Path | ID param | This tenant | Public docs | Notes |
|---|---|---|---|---|---|---|
| List | GET | `/imoveis/listar` | — | ✅ | 📖 | 2,017 properties without flags; **14,204** with top-level `showInternal=1` + `showSuspended=1` (2026-12-21, § 4.9). |
| Detail | GET | `/imoveis/detalhes` | `?imovel=` | ✅ | 📖 | `Foto` field NOT available on detalhes — use `FotoDestaque` from listar instead. |
| List enum content | GET | `/imoveis/listarConteudo` | — | ✅ | ❓ | Returns enum values for fields like `Status`, `Categoria`, `Cidade`, `Bairro`. Drives filter dropdowns. |
| Photos | GET | `/imoveis/fotos` | `?imovel=` | ⚠️ **405** | 📖 | **Corrected 2026-09-11: this row said 404/"not enabled for this tier". It is 405** — `Method Not Allowed (Allow: POST, PUT, DELETE)`, i.e. the route EXISTS and is **write-only**, which is what the prose in § 4.2 said all along. There is no GET read for photos (workaround stands: `FotoDestaque` from `/imoveis/listar`), but treating it as "absent" understated the surface — it is write-capable, `DELETE` included. **Full POST contract + permission verdicts → § 4.7.** |
| Documents | GET | `/imoveis/anexos` | `?imovel=` | ❓ | 📖 | Not probed. |
| History | GET | `/imoveis/historicos` | `?imovel=` | ❓ | 📖 | Public-doc spelling is `historicos`; we also tried `historico` → 404. |
| Available fields | GET | `/imoveis/campos` | — | ❓ | 📖 | Returns field-name reference. Not probed. |
| Create | POST | **`/imoveis/detalhes`** | — | 📖 in the tenant's own spec, never tried live | 📖 | `/imoveis/cadastrar` is 404: creation is POST on `detalhes` (§ 4.9). |
| Delete | DELETE | `/imoveis/detalhes` | `?imovel=` | 📖 in the tenant's own spec, never tried live | 📖 | No code of ours calls it. |
| Update | PUT | **`/imoveis/detalhes`** | `?imovel=` | ✅ | 📖 | In production (§ 4.8). `/imoveis/alterar` (our invention) and `/imoveis/update` are both 404. |
| Add photo | POST | `/imoveis/fotos` | `?imovel=` | ✅ **405 = exists** | 📖 | **Not `cadfoto` (404) nor `/imoveis/fotos/cadastrar` (404).** The live route is the flat resource with `POST/PUT/DELETE`. **Our key: PERMITTED** since 2026-10-26 (denied until then). Client: `cadastrar_fotos_imovel` · MCP: `vista.imoveis.add_photos` — § 4.7. |
| Add doc | POST | ~~`/imoveis/caddoc`~~ | `?imovel=` | ❌ 404 | 📖 | Also 404 as `/imoveis/documentos` and `/imoveis/documentos/cadastrar`. |
| Add history | POST | ~~`/imoveis/cadhis`~~ | `?imovel=` | ❌ 404 | 📖 | Also 404 as `/imoveis/historico` and `/imoveis/historico/cadastrar`. |
| Register owner | POST | ~~`/imoveis/cadprop`~~ | `?imovel=` | ❌ 404 | 📖 | Also 404 as `/imoveis/proprietario` and `/imoveis/proprietario/cadastrar`. |
| Assign broker | POST | ~~`/imoveis/cadcor`~~ | `?imovel=` | ❌ 404 | 📖 | Also 404 as `/imoveis/corretor` and `/imoveis/corretor/cadastrar`. |
| Search variants | GET | `/imoveis/buscar`, `/imoveis/pesquisar`, `/imoveis/proximos`, `/imoveis/destaque` | — | ❌ | — | Not on this tenant; not in public docs. |

#### Confirmed `/imoveis/listar` field set (this tenant) — **calibrated 2026-05-02, re-verified 2026-05-03**

The earlier table listed several fields as available that this tenant's
key actually rejects with HTTP 400 (`Campo X não está disponível`). The
cause was Phase 1's smoke probe never tested the full field bundle in
one request. Live discovery on 2026-05-02 produced the corrected list
below; 2026-05-03 re-probe confirmed all fields still work.

✅ **Available** (request these):

```
Codigo            string   primary id (e.g. "CA2830", "ONE10006")
TituloSite        string   marketing title
Categoria         string   property type (e.g. "Casa", "Casa em Condomínio", "Terreno")
Status            string   listing status — values "Venda" / "Aluguel" / "Venda e Aluguel"
Finalidade        string   sometimes empty; "Residencial" when populated
Empreendimento    string   development name (nullable, in IMOVEL_DETAIL_FIELDS only)
Construtora       string   builder name (nullable, in IMOVEL_DETAIL_FIELDS only)
Cidade            string
Bairro            string
Endereco          string
Numero            string   (in IMOVEL_DETAIL_FIELDS only)
Complemento       string   (in IMOVEL_DETAIL_FIELDS only)
CEP               string
UF                string   two-letter state ("SP")
Latitude          string   decimal as string
Longitude         string   decimal as string
ValorVenda        string   decimal as string ("2350000")
ValorLocacao      string   decimal as string
AreaTotal         string   m² as string
AreaPrivativa     string
AreaConstruida    string
Dormitorios       string   integer as string
Suites            string
Vagas             string
BanheiroSocial    string   "Sim" / "Nao" — NOT a count; aggregate `Banheiros` is denied
Caracteristicas   object   nested boolean/text features (only on /imoveis/detalhes; ~75 keys per property — Adega, Piscina, Lavabo, …)
DataCadastro      string   ISO-ish, space separator (in IMOVEL_DETAIL_FIELDS only)
DataAtualizacao   string
FotoDestaque      string   primary photo URL (the only photo field this tenant exposes — in IMOVEL_LIST_FIELDS only; NOT valid on /imoveis/detalhes)
Corretor          object   nested dict keyed-by-corretor-id: {"103": {"Codigo": "...", "Nome": "..."}}
                            — NOT a flat {"Nome": "..."} object on this tenant
```

🔒 **Rejected** by this tenant's API key (HTTP 400 if requested):
`Estado` (use `UF` instead), `Banheiros` (use `BanheiroSocial`),
`Foto` (use `FotoDestaque`), `FotoPrincipal`, `Slug`, `PalavrasChave`,
`CodigoImobiliaria`.

**Auto-included fields (Vista returns these unrequested — confirmed live
2026-05-03):**

- `CodigoImobiliaria`: returned as `null` on `oneconsu-rest`, even though
  requesting it explicitly returns 400. Don't filter, don't try to
  request — just accept it in the response payload.
- **MAIN broker vs partners (2026-11-09, live read-only):** `CodigoCorretor` (with `CorretorNome` = `"<cod>:<nome>"`) and `Agenciador` are equal on every sample — that code is the MAIN
  broker; every other entry of the `Corretor` relation is a PARTNER. Requested via `CANDIDATE_IMOVEL_DETAIL_FIELDS`, parsed onto `Imovel.codigo_corretor` / `corretor_nome` / `agenciador`.
  An unpublished record's stub (`VistaRecordUnpublished`) keeps the `Corretor` relation on `.payload` (no `CodigoCorretor` there). `listar_corretores(fields=...)` sends
  `pesquisa.fields`; the 2026-10-26 finding (only `Codigo`+`Nome`, `fields` ignored) is UNVERIFIED for the re-granted key; no `/corretores/listarcampos` on `oneconsu-rest`.
  SW usage: `products/social-wiring/projects/ad-lead-intake-CONTRACT.md` § 2.3b / § 6b.
- `Corretor_Codigo`: a flat string copy of the first corretor's id,
  returned alongside the nested `Corretor` dict. Useful as a faster
  ID-only check than walking the nested dict; the `_first_corretor_nome`
  normalizer ignores this and reads `Corretor[*].Nome` directly.

The reference adapter's `IMOVEL_LIST_FIELDS` constant carries the
calibrated set; future tenants may have different splits and need their
own probe pass — see §6 for the calibration gap.

🔴 **`Endereco`/`Numero` can be a DELIBERATE DECOY — never treat them as
"the property's address" without checking the tenant's policy.** On
`oneconsu-rest` (ONE Consultoria Imobiliária), the office publishes the
PORTARIA (gatehouse) street/number in these two fields — the public listing
is visible to agents outside the firm, and the office does not want them
harvesting the real property address from it. The actual address lives only
on the matrícula (the registry document), never synced back into `Endereco`/
`Numero`/`Complemento` here: this API surface has no distinct
"endereço interno"/registry-address field for this tenant — confirmed
against the full 107-candidate, 32-accepted `/imoveis/detalhes` probe in
`noctusai_lib.integrations.vista.calibration.CANDIDATE_IMOVEL_DETAIL_FIELDS`
(measured live 2026-09-04) — there is nothing to ask Vista to add to the
sync; a distinct field would have to be requested from Vista as a product
change (see §9 for the support-request shape).

Corroborating evidence this is policy, not bad data (one worked example,
imóvel `ONE7515`): `Numero`/`Endereco` name a street that does not appear in
the matrícula's own quoted description, while the matrícula NÚMERO and AREA
both match closely (`AreaTotal` 1052 vs. the registry's 1.050,24 m² — well
within measurement/rounding noise) — four independent signals corroborating
it is the SAME property, with only the street differing, and that difference
being the one thing the tenant's policy deliberately changes.

**Consequence for any consumer that prints or quotes this address** (a
contract, a legal notice, anything a bank or a lawyer might read): source the
address from the matrícula, never from `imoveis.logradouro`/`.numero` (the
DB mirror of this `Endereco`/`Numero` pair) — `social-wiring`'s
`card_hub.contrato_gerador` is the first consumer that hit this
(`derivacao.resolver_endereco_posse`, backed by the seed's
`noctusai_lib.integrations.documents.matricula_endereco.derivar_endereco` —
the abertura's own street plus the LATEST averbação that officialises a
número, since a número is often assigned well after the abertura and a
property can be renumbered more than once). `Endereco`/`.Cidade`/`.UF`/
`.Bairro` are NOT called out by this policy (only the street + number are
substituted) and stay safe for labelling/geography. See
`products/social-wiring/backend/app/modules/card_hub/contrato_gerador/
dados.py`'s `Imovel.endereco` docstring for the code-level warning, and
`derivacao.py`'s "imóvel/matrícula address" section for the full mechanism.

#### `/imoveis/detalhes` quirks

- Accepts the same `pesquisa.fields` shape, but the **field set differs from
  `/imoveis/listar`** (see `IMOVEL_DETAIL_FIELDS` in
  `app/services/vista_showcase_service.py:70-81`):
  - **Adds:** `Numero`, `Complemento`, `DataCadastro`, `Caracteristicas`,
    `Empreendimento`, `Construtora`, plus `Fone` inside the nested
    `Corretor` object.
  - **Drops:** `FotoDestaque` (no photo field works on detalhes — see next
    bullet) and the listing-only `Status` filter.
- `Foto` / `FotoDestaque` are NOT valid fields here (return 400). The
  adapter works around this by **prefetching the matching listing row first**
  (see `fetch_imovel_detalhes` in `vista_showcase_service.py:234-273`):
  1. Calls `listar_imoveis(filter_={"Codigo": codigo}, page=1, page_size=1)`
     to grab the row's `FotoDestaque`. Audit-logs this with
     `extra={"phase": "detail-listing-prefetch"}`.
  2. **If the prefetch fails (any `VistaUpstreamError` family), the failure is
     non-fatal** — `fetch_imovel_detalhes` continues to call `/imoveis/detalhes`
     anyway. The detail view simply renders without a photo.
  3. Calls `detalhes_imovel(codigo, fields=IMOVEL_DETAIL_FIELDS)`.
  4. Merges the two payloads via
     `vista_imovel_detalhes_to_showcase(detalhes_payload, listing_payload=...)`
     (`normalizers.py:108-128`). **Merge strategy: `{**listing, **detalhes}`
     — detail fields win.** Plus a special override: if `listing.Foto` is
     truthy and `detalhes.Foto` is falsy, `Foto` is copied from listing.
- `imovel=<Codigo>` MUST be at the top level (`extra_params`), not inside
  `pesquisa`. The adapter handles this via `client.detalhes_imovel`
  (`client.py:224-229`).
- `Caracteristicas` is a free-form dict the seller fills in (e.g.
  `{"Piscina": "Sim", "Quintal": "Não"}`). Keys vary per property — the
  normalizer treats it as opaque and exposes it untransformed in
  `ShowcaseImovelDetalhes.caracteristicas`. Defensive: if Vista returns
  it as a non-dict, the normalizer substitutes `{}`. Live sample 2026-05-03
  shows ~75 boolean-flag keys per property (Adega, Banheiro Social, Piscina,
  Lavabo, Vista Mar, etc.).

#### 🟢 `showInternal=1` + `showSuspended=1` — per-property reads SEE unpublished listings (probe 2026-12-16)

**Live, read-only** (`GET /imoveis/detalhes?imovel=ONE11120`, `fields=[Codigo, ExibirNoSite, Status]`, ONE11120 = pending,
"Exibir no site" unchecked in the CRM):

| Top-level params | Body |
|---|---|
| (none) | `[]` |
| `showInternal=1` | `[]` |
| `showSuspended=1` | `[]` |
| `showInternal=1&showSuspended=1` | `{"Codigo":"ONE11120","ExibirNoSite":"Nao","Status":"Pendente"}` |

Only BOTH flags together return the record. **Seed:** ONE seam — `VistaClient(incluir_nao_publicados=True)` (module default
`INCLUIR_NAO_PUBLICADOS`) makes `_request_once` add `PARAMS_NAO_PUBLICADOS` to every call on `ENDPOINTS_POR_IMOVEL`
(`/imoveis/detalhes` GET+PUT, `/imoveis/videos` POST+PUT); `VistaRESTAdapter` passes it through. `VistaRecordUnpublished` stays
for a body that still carries no `Codigo` WITH the flags (`[]` = the code does not exist). The Fakes mirror it:
`FakeVistaClient(nao_publicados={codigo: record})` returns the record only with the flags (`[]` otherwise), and
`FakeVistaAdapter(incluir_nao_publicados=True)` (default) refreshes an `exibir_no_site=False` imóvel instead of raising the stub
(`incluir_nao_publicados=False` = the flag-less behaviour below, still exercised). Consequence: the per-code refresh
(`refresh_codigo` / `sync_detalhes`) now upserts an unpublished listing with `exibir_no_site=false` (the showcase still hides it)
instead of the `DETALHE_OCULTO` "removed" path, and social-wiring fetches a code missing from its catalog on demand
(`imoveis_service.garantir_no_catalogo`, Vídeos Prontos pre-upload).
- 🔴 **UNPROVEN:** whether the WRITES (`PUT /imoveis/detalhes`, `/imoveis/videos`) honour the flags — the owner attests on ONE11120.
  (The 2026-12-16 `/imoveis/videos` probes all carried both flags and Vista parsed them normally; the relation writes now read
  back, so an ignored write on an unpublished listing surfaces as `VistaWriteNotApplied`, never as success.)
- **Follow-up (not changed):** `/imoveis/listar` is still flag-less, so the catalog sync never LISTS unpublished/pending
  listings; whether the flags widen `listar` too is unprobed. Destination: `NOC-REMEDIATE[vista-listar-nao-publicados]`.

#### 🔴 Unpublished (`ExibirNoSite=Nao`) records answer 200 with NO property data (flag-less reads)

**Root-caused live 2026-09-16** on codes `ONE8065`, `ONE9615`, `ONE10194`,
`AP0632`, `ONE7135`, `ONE8323`, `ONE9547` (reported via `vista.imoveis.get`
returning an item with `codigo: ""` and every field null except a nested
`Corretor`). This is a silent-error surface, now fixed
(`VistaRecordUnpublished`, below) — the finding:

- This API key's grant on `/imoveis/listar` is scoped to `ExibirNoSite="Sim"`
  ONLY. A bare unfiltered page never contains any other value; an explicit
  `filter={"ExibirNoSite": "Nao"}` — even combined with an exact `Codigo` that
  is known to be unpublished — returns **zero rows**
  (`"A pesquisa não retornou resultados."`), tenant-wide, not just for one
  code.
- `/imoveis/detalhes?imovel=<Codigo>` for such a code does **NOT** 404 — the
  record resolves — but every scalar/property field is suppressed. The body
  is:
  - `{"Corretor": {"<id>": {...}}}` if `Corretor` was in the requested
    `fields` (the nested relation survives independently of site-visibility
    — it is a broker assignment, not a listing field), or
  - `[]` (empty list) if `Corretor` was NOT requested.
  - A **genuinely nonexistent** `Codigo` returns `[]` regardless of whether
    `Corretor` is requested — that asymmetry is the discriminator that rules
    out "never existed" for the unpublished case.
- Corroborated against the Vista CRM UI: `ONE8065`'s record has "Exibir no
  site" **unchecked**; `AP0643` (full payload, `ExibirNoSite: "Sim"` on
  `/imoveis/listar`) has it checked.

**Fix.** `VistaClient.detalhes_imovel` (and `FakeVistaClient.detalhes_imovel`,
via the shared `_assert_detalhes_describes_record` helper) now raise
`VistaRecordUnpublished(codigo, endpoint, payload_keys)` — a new leaf of the
error hierarchy (§ 3) — whenever the 200 body carries no `Codigo`, instead of
letting every downstream consumer (`vista_imovel_detalhes_to_showcase`,
`vista_to_imovel`, `vista.imoveis.get`) silently build an "empty but
successful" result from the `Corretor`-only stub. Consumers: `vista.imoveis.get`
(MCP) returns `item=null` + a typed error naming the codigo; the ERP showcase
router (`GET /api/vista-showcase/imoveis/{codigo}`) maps it to `404` with a
Portuguese message distinct from the "não encontrado" 404 `VistaNotFound`
already owns; `VistaRESTAdapter.get_imovel` / `list_imovel_fotos` degrade to
`None` / `[]`, the same outcome as a 404, since that domain layer doesn't
distinguish "not found" from "not visible".

#### `/imoveis/listarConteudo` quirks

- The adapter calls this with **`CONTEUDO_FIELDS = ["Status", "Categoria",
  "Cidade", "Bairro"]`** (`vista_showcase_service.py:85`) — the only
  combination probed live. Other field names may work but haven't been
  verified against this tenant.
- Returns a flat dict keyed by field name with the enum values for each.
  Used to populate filter dropdowns without scanning the full catalog.
- The `extract_items` envelope-splitter is **not** used here — the
  response isn't dict-keyed-by-id. The service just passes the raw dict
  through as a single-element items list (`fetch_imoveis_conteudo`,
  `vista_showcase_service.py:276-292`).

**Live enum content for `oneconsu-rest` 2026-05-03** (the response is a
flat dict keyed by the requested field names):

| Field | Values returned |
|---|---|
| `Status` | `["Aluguel", "Venda", "Venda e Aluguel"]` (3 — exhaustive on this tenant) |
| `Categoria` | 20+ values incl. `Apartamento`, `Casa`, `Casa em Condomínio`, `Chácara`, `Galpão`, `Salas/Conjuntos`, `Área`, `Casa comercial`, `Cobertura`, `Empreendimento`, `Galpão Industrial`, `Loft`, `Ponto Comercial`, `Prédio Comercial`, `Sítio`, `Sobrado`, `Terreno Comercial`, `Terreno de Rua`, `Terreno em Condomínio`, `Loja`, … |
| `Cidade` | 17 values: `Cotia`, `Carapicuíba`, `Vargem Grande Paulista`, `Embu das Artes`, `Barueri`, `Guarujá`, `Osasco`, `Santana de Parnaíba`, `São Paulo`, `Embu Das Artes` (note casing dup), `Itapecerica da Serra`, `Itapevi`, `Jandira`, `Ilhabela`, `São Roque`, `Ibiúna`, `Vinhedo` |
| `Bairro` | Long list (60+) including `Granja Viana`, `Alphaville Granja Viana`, `Portal da Granja - Km 22`, etc. |

**Casing duplicates.** Note the `Cidade` enum contains both `Embu das Artes`
and `Embu Das Artes` — Vista does NOT canonicalize. A filter using
exactly one form will miss properties listed under the other. Surface
this to the user / model when populating dropdowns.

### 4.2 `/clientes` (Clients) — ✅ two routes GRANTED 2026-08-21 (+ `anexos` write 2026-10-26), history via relation, the rest ❌ absent

**Re-probed live 2026-08-21 — the § 9 Tier-1 grant LANDED.** The critical
distinction this table carries: **🔒 401 ≠ ❌ 404**. Only 🔒 is unlocked by a
Vista support request — a 404 route does not exist on this tenant's REST
deployment, so asking them to "grant permission" on it is a category error.
That split is exactly what played out: the two 🔒 rows opened, and every ❌
row is still 404 after the same grant.

> **✅ 2026-08-21 — the grant is in effect on key `…644c`.** Vista replied
> that they had re-applied the permissions and cleared their system cache.
> Verified — not taken on their word (§ 7.0): `vista.diagnostics.probe`
> **and** raw HTTP in a fresh process both show `/clientes/listar` → **200**
> (42,960 clients) and `/clientes/detalhes?cliente=<id>` → **200**. The
> 2026-08-19 "grant not landed" finding was accurate when written; what
> changed was on Vista's side, and their cache flush is the most likely
> reason the first attempt appeared to do nothing.
>
> **`/corretores/listar` was in the SAME request and did NOT open** on
> 2026-08-21 — it still returned 401 (§ 4.5). Record this ask as *partially*
> satisfied; two of three methods.
>
> **✅ 2026-10-26 update — it opened.** `/corretores/listar` → 200 on `…644c`
> (§ 4.5); the ask is now fully satisfied. The paragraph above is history.

| Op | Method | Path | ID param | This tenant (2026-08-21) | Public docs | MCP tool |
|---|---|---|---|---|---|---|
| List | GET | `/clientes/listar` | — | ✅ 200 | 📖 | `vista.clientes.list` |
| Detail | GET | `/clientes/detalhes` | `?cliente=` | ✅ 200 | 📖 | `vista.clientes.get` |
| By broker | GET | `/clientes/porcorretor` | — | ❌ 404 | 📖 |
| By agency | GET | `/clientes/poragencia` | — | ❌ 404 | 📖 |
| History | GET | `/clientes/historico` | `?cliente=` | ❌ 404 as a *route* — **but history exists as the `historicos` relation on `/clientes/listar`/`detalhes` (✅, 2026-10-26; see correction block)** | 📖 | `vista.clientes.history` |
| Favorites | GET | `/clientes/favoritos` | `?cliente=` | ❌ 404 | 📖 |
| Available fields | GET | `/clientes/campos` | — | ❌ 404 — **the real route is `/clientes/listarcampos` ✅ 200 (91 fields + relations, 2026-10-26)** | 📖 | `vista.diagnostics.list_fields` |
| **Create** | **POST** | **`/clientes/detalhes`** | — | ✅ proven live 2026-12-21 (§ 4.9) | 📖 | `/clientes/cadastrar` is 404. Client: `criar_cliente` |
| **Update** | **PUT** | **`/clientes/detalhes`** | `?cliente=` | ✅ proven live 2026-12-21 (§ 4.9) | 📖 | `/clientes/update` is 404. Client: `atualizar_cliente` |
| Add history | POST | `/clientes/cadhis` | `?cliente=` | ❌ 404 | 📖 |
| Assign broker | — | no route of its own | — | ⚠️ replace a known one on PUT; add the first only through `POST /lead` (§ 4.9) | 📖 | `/clientes/cadcor` is 404 |
| ~~Submit lead~~ | ~~POST~~ | ~~`/clientes/lead`~~ | — | ❌ 404 | 📖 | **Wrong name — see `/lead` below.** |
| **Submit lead** | **POST** | **`/lead`** (top-level) | — | ✅ **405 = exists, write-only** | 📖 | Confirmed 2026-09-11 by GET → `405 (Allow: POST)`. **Our key: PERMITTED** (empty-POST probe 2026-09-16). Contract — § 4.7. ⚠️ Merges into any client with a similar phone and overwrites its source: create with `POST /clientes/detalhes` (§ 4.9). Client: `enviar_lead` · MCP: `vista.leads.submit`. |
| **Add attachment** | **POST** | **`/clientes/anexos`** | — | ✅ **405 = exists, write-only** | — | Confirmed 2026-09-11 by GET → `405 (Allow: POST)`. **Our key: ~~DENIED~~ (2026-09-16) → PERMITTED (2026-10-26, empty POST → `400 formato`, past the auth check).** No write tool — no consumer needs it. |

> **🔴 Two route names in the pre-2026-08-21 table were OUR typos, not
> Vista's routes.** `/clientes/pesquisar` is not a documented Vista method at
> all (it was invented here and then "confirmed absent" — a 404 for a route
> nobody publishes proves nothing), and history is documented singular,
> `/clientes/historico`, where we had probed `historicos`. Both are corrected
> above and both were re-probed under the published name: still 404. The
> lesson generalises — **probe the vendor's published method names, and treat
> a 404 on a name you cannot cite in their docs as untested, not absent.**
>
> **Earlier corrections vs the 2026-05-03 snapshot** (always-doc-the-trim):
> the ❓ rows (`porcorretor`, `poragencia`, `historico`, `favoritos`,
> `campos`, and the four write ops) are confirmed ❌ — they had simply never
> been probed.

> **🔴 CORRECTION 2026-10-26 — "no history" was WRONG; this is the 4th instance
> of the same error.** Everything this section says about history being absent
> (and the "what a grant would not buy" paragraph below) described only the
> *route* `/clientes/historico`. History is served as a **field relation**, not
> a route: `historicos` on `/clientes/listar`/`detalhes` (15 sub-fields: Data,
> Hora, Assunto, Pendente, Texto, Codigoimovel, …) and `prontuarios` on
> `/imoveis/detalhes` (20 sub-fields; `CA2830` → 333 entries). Neither relation
> was reachable via any route name we probed. Tools: `vista.clientes.history`,
> `vista.imoveis.history`.
>
> The four instances of "a 404 on a guessed name ≠ absent": (1) `/clientes/pesquisar`
> (invented name), (2) `historicos` vs documented `historico`, (3) `/clientes/lead`
> vs top-level `/lead`, (4) history-as-relation vs history-as-route.
> **New rule — check `/<family>/listarcampos` (and the relations it lists) before
> concluding a field, relation or capability is absent.** The catalogs existed the
> whole time; we simply never asked. Relation sub-fields MUST come from
> listarcampos — `Codigo` is not universal (400 `"Origem X e campo Codigo"`).

**How the write rows were probed without issuing a write.** Vista's router
returns **405** for a route that exists but rejects the method, and **404**
when there is no route at all — verified by `/imoveis/fotos`, which answers
GET with 405. So a *read-only* GET distinguishes "exists, needs POST" from
"absent" with no risk to a live CRM. Every write row above answered 404, so
they are genuinely absent, not merely method-mismatched.

**What a permission grant would and would not buy.** Granting
`clientes/listar` + `clientes/detalhes` yields the client roster and
per-client detail. It does **not** yield history (`historicos`),
broker↔client assignment (`porcorretor`/`cadcor`), or favourites — those
routes are absent regardless of permission.

> **🔴 RETRACTED 2026-09-11 — this paragraph used to end: *"there is therefore
> no API path to write a captured lead back into Vista on this tenant; an
> inbound-lead flow terminates in our own database."* That is FALSE.**
>
> **`/lead` exists** and answers a GET with `405 (Allow: POST)`. The original
> conclusion came from probing **`/clientes/lead`** — which really is 404 —
> and generalising from one wrong name. Lead submission is namespaced at the
> **top level**, not under `/clientes`.
>
> This is the third instance of the same error, and the section directly above
> already states the rule it breaks: *"probe the vendor's published method
> names, and treat a 404 on a name you cannot cite in their docs as untested,
> not absent."* The generalisation the earlier note missed: a route can also
> be **at a different level of the path** than its siblings. A 404 under the
> namespace you expected is not evidence of absence anywhere else.
>
> **Do not build on "we cannot push leads to Vista" without re-probing.**
> What is still unknown is whether our key is *permitted* to POST there — 405
> proves the route exists and the verb routes, not that auth passes. No write
> has been sent (live-CRM write-probe rule, § 9).

**The full write surface on this tenant** (mapped 2026-09-11, GET-only; the
`/imoveis/fotos` POST contract + per-key permission verdicts are in **§ 4.7**):
`/lead` (POST) · `/imoveis/fotos` (POST, PUT, **DELETE**) · `/clientes/anexos`
(POST). Everything else is genuinely absent under all three naming
conventions tried — our abbreviated forms (`cadfoto`/`caddoc`/`cadhis`/
`cadprop`/`cadcor`/`alterar`), the vendor's documented nested forms
(`/imoveis/fotos/cadastrar`, `/imoveis/update`, …), and the flat resource
names. **This tenant routes by verb on the resource**, not by a `/cadastrar`
sub-path — which is why both our table and the public docs missed all three.
`/imoveis/fotos` accepting `DELETE` is the sharp edge: a third-party key with
write permission there can delete production listing photos.

#### Field set — ✅ CONFIRMED live 2026-08-21 (11 of 32 candidates), on BOTH routes

The eleven below were confirmed on `/clientes/listar` on 2026-08-21 and on
`/clientes/detalhes` on 2026-08-23 (bogus-code probe, below). The second check
was not ceremony: `CLIENTE_DETAIL_FIELDS` had been shipped on the assumption
that both routes share an accepted set, and a single rejection there would
have turned every detail-dialog open into a 422 in production.

Established **without reading a single client record**: Vista's 400 names
every field it rejects, so `accepted = requested − rejected` is derivable
from error messages alone. Use that technique whenever a field set must be
mapped ahead of an LGPD intake.

```
✅ ACCEPTED   Codigo  Nome  Celular  DataCadastro  DataNascimento
              Corretor  Status  Profissao  EstadoCivil  Sexo  Interesse

❌ REJECTED   Email  Fone  FoneCelular  Telefone  CPF  Observacao
              Bairro  Cidade  Estado  UF  CEP  Endereco  Numero  Complemento
              Tipo  Origem  Categoria  Finalidade  ValorMaximo  ValorMinimo
              DataAtualizacao
```

**🔴 The old guess was wrong in BOTH directions, and each direction bites
differently.** It listed `Email`/`Fone`/`Endereco`/`CEP`/`Cidade` — all
rejected here — and it *omitted* seven fields this tenant does expose
(`DataNascimento`, `Corretor`, `Status`, `Profissao`, `EstadoCivil`, `Sexo`,
`Interesse`). The false positives are harmless: calibration drops them. The
omissions are not — **calibration narrows and can never widen**, so a field
missing from `calibration.CANDIDATE_CLIENTE_FIELDS` is invisible to every
consumer forever, regardless of what the tenant offers. Keep those lists as
generous supersets. Guarded by
`test_candidate_cliente_fields_cover_the_live_tenant_set`.

**⚠️ LGPD — the intake was re-done against this list.** The pre-grant note
claimed "CPF, addresses and phones". The truth is *neither* worse nor milder,
but different: **no CPF, no address, no email**, yet `DataNascimento`, `Sexo`,
`EstadoCivil`, `Profissao` and `Celular` are all returned. That is a
demographic profile, and a data-category intake written against the old
assumption would have classified the wrong categories entirely.

> 🔴 **RETRACTED 2026-10-27 — "no CPF, no address, no email" is FALSE.** The
> 2026-08-21 probe asked for the guessed names `CPF` / `Email` / `Endereco`,
> which Vista rejects. The real names, read from `/clientes/listarcampos`, are
> `CPFCNPJ`, `RG`, `EmailResidencial`, `EnderecoResidencial` (+ bank fields) —
> re-probed live 2026-10-27 on `…644c`: **all accepted (200)**. This is the
> 5th instance of the guessed-name trap (§ 4.2 correction block): a rejected
> *guessed* field name proves nothing. Clients DO carry identity PII; the seed's
> default clientes projection and `CANDIDATE_CLIENTE_FIELDS` were stripped of
> it (identity PII only by explicit `fields`), and `LGPD-WARNINGS.md` carries
> the corrected intake.

#### The bogus-code probe — verify a DETAIL field set with zero data exposure

`/clientes/detalhes` validates `fields` **before** it resolves the record. That
ordering is the whole trick, and it was established on 2026-08-23 rather than
assumed:

```
cliente=__NOC_FIELD_PROBE__  fields=[…the 11…]  → 400 "O cliente solicitado não foi encontrado."
cliente=__NOC_FIELD_PROBE__  fields=[Codigo, CPF]       → 400 "Campo CPF não está disponível."
cliente=__NOC_FIELD_PROBE__  fields=[Codigo, Endereco]  → 400 "Campo Endereco não está disponível."
cliente=__NOC_FIELD_PROBE__  fields=[Codigo, NoctusNaoExiste] → 400 "Campo NoctusNaoExiste não está disponível."
```

The three known-bad runs are the discriminator: they prove field validation
wins the race, so the clean run's *record*-not-found means the eleven fields
were all accepted. **Send a code that cannot exist and neither branch returns
anyone's data** — a rejection names the field, a pass names nothing.

Do this before wiring any detail endpoint over a personal-data family. It is
the same lever as the `accepted = requested − rejected` derivation on
`/clientes/listar` (above), applied to the one endpoint shape where you cannot
simply ask for one row without getting one person.

> ⚠️ **Still unverified, deliberately:** the *shape* of a populated
> `/clientes/detalhes` response. Only a real record reveals whether it is the
> flat dict `/imoveis/detalhes` returns, and reading one to find out is the
> thing this whole section avoids. `vista_cliente_detalhes_to_showcase` reads
> a flat dict and the ERP service degrades a non-dict to `{}`, so the failure
> mode is a detail dialog of em-dashes, not a crash. First real open by an
> admin settles it.

**✅ Consumed since 2026-08-22 — under a two-tier minimisation split.** The ERP
Clientes tab reads this family live. Seven fields in the list, the four
demographic ones only on opening one named client, nothing persisted, admin
only, every call audited. The design and its enforcement points are in § 5.1;
the three residual controller decisions were **answered by the owner on
2026-08-24** and are recorded in `LGPD-WARNINGS.md`: NoctusAI acts as
**operador** on the agency's basis (art. 39) rather than declaring its own; the
agency's existing Vista contract covers the read-through, so no separate DPA is
sought; and the `erp.user_actions_log` rows are **retained indefinitely** — an
explicitly accepted risk, since those rows are themselves personal data about
both the admin and the titular and are now the one place this feature retains
personal data without limit.

⚠️ The operador answer is **conditional on the surface staying read-only**.
Storing, deriving from, or re-purposing this data is controlador behaviour and
reopens the basis question. The minimisation split and the no-persistence rule
are what hold that line — treat them as compliance controls, not as style.

**🔴 No `DataAtualizacao` ⇒ `clientes` cannot be delta-synced.** Unlike
`/imoveis` (§ 2 `filter`), there is no modification timestamp to filter on,
so the only way to refresh 42,960 clients is a full crawl — **860 requests**
at the 50-row cap. Ask Vista for the field before designing any sync loop
over this family (§ 9 Tier 4).

#### `/clientes/listarConteudo` — the PHP crash is FIXED, still unwrapped

Probed 2026-08-19 it returned **404 with a raw PHP error** on a well-formed
`pesquisa` (`in_array(): Argument #2 ($haystack) must be of type array, null
given`) — an unhandled server-side crash. **Re-probed 2026-08-21 it answers
a normal `400 "Campo X não está disponível"`**, i.e. it now behaves like
every other endpoint and validates fields properly. Most likely repaired by
the same maintenance that applied the grant.

It is still **not wrapped by a tool** and its useful field set is unmapped
(`Cidade` — the obvious analogue of `/imoveis/listarConteudo` — is rejected).
If a `clientes` filter-enum UI is ever needed, map it then; do not assume
parity with the `/imoveis` version.

**UI behavior now that the grant landed:** render real client data. Keep the
"Permissão pendente — solicite expansão junto à Vista" placeholder wired to
the typed `VistaPermissionDenied` path — it is the correct rendering if the
grant is ever rolled back, and for any tenant that lacks it. The MCP tool
still surfaces 401 as a typed error with the key redacted (§ 3).

### 4.3 `/usuarios` (internal Vista users) — ✅

| Op | Method | Path | This tenant | Notes |
|---|---|---|---|---|
| List | GET | `/usuarios/listar` | ✅ | Returns **at most 10 rows and does not page** (observed 2026-11-29) — not a full user roster; use `/corretores/listar` (24 brokers) for that |

#### Confirmed field set

```
Codigo   string
Nome     string
Email    string
Foto     string   URL
Setor    string   department/team (e.g. "Sócios")
```

Fields that returned `400 "Campo X não está disponível"` on this tenant:
`Apelido`, `Login`, `FotoPequena`, `DataCadastro`, `CodigoImobiliaria`. Do not
request these unless the tenant key changes.

### 4.4 `/agencias` (agency metadata) — ✅

| Op | Method | Path | This tenant | Notes |
|---|---|---|---|---|
| List | GET | `/agencias/listar` | ✅ | Single row on this tenant: "ONE CONSULTORIA IMOBILIARIA" |

#### Confirmed field set

```
Codigo   string
Nome     string
Endereco string
Cidade   string
Bairro   string
Site     string
```

Fields that returned 400 on this tenant: `Estado`, `UF`, `CEP`, `Telefone`,
`Email`, `Foto`, `Logo`, `Status`, `DataCadastro`. Avoid.

### 4.5 `/corretores` (brokers) — ✅ list OPEN since 2026-10-26, detail/content ❌ absent

**✅ 2026-10-26 — `/corretores/listar` is OPEN on `…644c`** (bare GET → 200;
was 401). It returns a **new envelope** `{"items":[{Codigo,Nome}],"meta":{currentPage,
totalItems,itemCount,itemsPerPage,totalPages}}` — NOT the classic numeric-keyed
dict. Paging is **top-level** `page=` + `limit=` (`limit=50` → all 24 brokers);
`pesquisa.paginacao` and `fields` are **ignored** — items only ever carry
`Codigo` + `Nome`. The pre-fix `vista.corretores.list` misparsed this envelope
(returned `meta` as an item); fixed by the 2026-10-26 code slice. The roster is
still thin (no Email/Creci) — `/usuarios/listar` (§ 4.3) remains the richer
source, and `CorretorCliente`/`Corretor` relations (§ 4.8) carry broker detail.
The 2026-08-21 text below is history.

**Re-probed live 2026-08-21 — still gated, and now notably so.** Vista
granted `clientes/listar` + `clientes/detalhes` on the same key the same
day (§ 4.2) and `corretores/listar` did **not** open — the three were asked
for together in one request (§ 9 Tier 1). So this is not "the grant hasn't
propagated": it is a per-method decision that came back partial. When
re-asking, quote this method name alone, plus the live 401, and note that
the sibling methods in the same ticket did land.

| Op | Method | Path | This tenant (2026-08-21) | MCP tool |
|---|---|---|---|---|
| List | GET | `/corretores/listar` | ~~🔒 401~~ → ✅ **200** (2026-10-26) | `vista.corretores.list` |
| Detail | GET | `/corretores/detalhes` | ❌ 404 | — |
| Content | GET | `/corretores/listarConteudo` | ❌ 404 | — |

> The two ❌ rows are **new evidence from 2026-08-19** — they had never been
> probed. They matter for scoping the ask: even a granted `corretores/listar`
> buys the roster only, with no per-broker detail route behind it.

#### Candidate field set — ⚠️ UNPROVEN (same caveat as § 4.2)

```
Codigo  Nome  Email  Fone  Celular  Creci
Setor  Foto  Status  DataCadastro
```

Lives in `calibration.CANDIDATE_CORRETOR_FIELDS`. Never confirmed against a
200 — see § 4.2's field-set caveat, which applies verbatim.

#### ✅ The ungated substitute — prefer it

`/usuarios/listar` (§ 4.3, ✅) **already returns the broker roster** with
`Setor: "Corretores"`, and `/imoveis/listar` embeds the listing broker's
name + email per property. So the *practical* gap `/corretores` leaves is
small. This is codified in the tool surface, not just here: the
`vista.corretores.list` MCP descriptor names `vista.usuarios.list` as the
substitute, so a host LLM that hits the 401 is routed to the working call
instead of reporting itself blocked. Weigh that before spending a support
request on this family.

### 4.6 Endpoint families — what exists, what is genuinely absent

**Rewritten 2026-10-26.** The 2026-08-05 version of this section listed ~13
families as "❌ not exposed" from `<family>/listar` GETs. A wider probe on
2026-10-26 showed that was too quick: several of them **do exist under a
different name or with different params** (the "404 on a guessed name ≠ absent"
lesson, § 4.2). Current verdicts, key `…644c`:

| What we wanted | Real route (2026-10-26) | Notes | § |
|---|---|---|---|
| leads / negociações / propostas | `/negocios/listar`, `/negocios/detalhes` + `/pipes/listar` | pipelines & deals; `codigo_pipe` is TOP-LEVEL | 4.8 |
| agendamentos / atendimentos / tarefas | `/agenda/listar`, `/agenda/detalhes` | activities & visits (3,954) | 4.8 |
| owners | `/proprietarios/listar`, `/proprietarios/detalhes` | 8,555 rows; **PII** | 4.8 |
| vendas / contratos | `/contratos/listar`, `/contratos/detalhes`; `/vendas` exists but answers **500** | contracts list works (3 rows) | 4.8 |
| highlights / purposes | `/imoveis/destaques`, `/imoveis/finalidades` | | 4.8 |
| field discovery | `/{imoveis,clientes,usuarios,agencias,agenda}/listarcampos` | full field catalogs | 4.8 |
| service health / cache | `/status`, `/reloadcache` | `/reloadcache` flushes Vista's cache — never put in an automatic probe | 4.8 |

**Still genuinely 404 "No route found"** (2026-08-05 sweep, not contradicted by
the 2026-10-26 sweep; each was probed under the guessed name only, so treat as
"no route under that name" and consult `listarcampos` before any stronger claim):

```
/leads/*          /atendimentos/*     /agendamentos/*    /negociacoes/*
/propostas/*      /condominios/*      /empreendimentos/* /portais/*
/buscas/*         /campanhas/*        /tarefas/*         /reservas/*
```

Several of these concepts are served by the families above (e.g. `/negociacoes`
→ `/negocios`, `/agendamentos` → `/agenda`; `FotoEmpreendimento` is a relation
on imóveis). Still ❓ unprobed: `/bairros/*`, `/cidades/*`, `/categorias/*`,
`/tabelas/*`, `/ancillary-revenue/*` (enum values already come from
`/imoveis/listarConteudo`, so no consumer need).

**A 404 cannot distinguish** "not provisioned for this tenant" from "not built
in this Vista REST version" from "you guessed the wrong name" — and the third
turned out to be the common case.

### 4.7 The WRITE surface — `/imoveis/fotos`, and the permission split

**Mapped 2026-09-11** as three routes: `/lead` (POST) · `/imoveis/fotos` (POST,
PUT, **DELETE**) · `/clientes/anexos` (POST). **Superseded 2026-12-21: there are
many more, and the full list is in the tenant's own spec — § 4.9.**

#### The photo-upload contract — ✅ PROVEN end-to-end on the sandbox

```
POST https://<tenant>-rest.vistahost.com.br/imoveis/fotos
     ?key=<KEY>
     &imovel=<CODIGO>                         ← TOP-LEVEL param, not inside cadastro
     &cadastro={"fields":{"foto1":"<URL>","foto2":"<URL>"}}
Header: Accept: application/json              Body: EMPTY
```

Four properties of this contract, each established by a failing probe, not
by reading docs (the public docs do not specify it):

1. **Vista PULLS the image from a URL. You never upload bytes.** It fetches
   server-side and re-hosts on its own CDN, returning `CodigoFoto` + `Foto` +
   `Thumbnail` per photo. **Architectural consequence: a publisher needs a
   publicly reachable image host, not a multipart client.** A URL Vista cannot
   reach fails the photo, not the request.
2. **A set of photos goes in ONE call.** `fields` is a **keyed object** with
   arbitrary distinct keys (`foto1`/`foto2`/`foto3`); each key returns its own
   result. A JSON **array is rejected** — `"A foto 0 informada está em formato
   inválido"`.
3. **base64 is NOT supported** — `"A foto <k> informada não é uma URL válida"`.
4. **A failed fetch is safe and per-photo.** Response is `207` with
   `Fotos.<key> = ["Erro ao resgatar imagem <url> (http_code: N)"]`, and the
   `CodigoFoto` counter is **not** consumed — nothing is created. This is what
   makes a non-mutating permission probe possible (below).

#### 🔴 RULE — on this API, read the MESSAGE, not the status

**Vista's status codes are not capability verdicts. Its messages are.** Three
independent instances in two days, so this is a rule, not a footnote:

| # | surface | the status said | the message said |
|---|---|---|---|
| 1 | `/clientes` lead-writeback (§ 4.2) | `401` → "denied" | missing parameter — produced a **retracted KB claim** |
| 2 | `/imoveis/fotos` write (below) | `401` → "denied" | *also* `401` for a missing parameter |
| 3 | `Foto` relation (§ 2 `fields`, 2026-09-16) | `400` → "no such field" | "não está disponível **para este método**" — field real, **method** wrong |

**The discriminator: fire a deliberately fake name and compare error SHAPES.**
A real name used wrongly and a name that does not exist produce *different*
messages — but the same status. Probe #3 was settled exactly this way:

```
{"fields":[{"naoExiste":["Xyz"]}]}   → "Origem naoExiste e campo Xyz não está disponível"   ← control
{"fields":[{"fotos":["Foto"]}]}      → "Origem fotos e campo Foto não está disponível"      ← IDENTICAL ⇒ not a relation
{"fields":[{"Foto":["Foto"]}]}       → "A tabela Foto não está disponível para este método" ← DIFFERENT ⇒ real, wrong method
```

Byte-identical to the control ⇒ the name does not exist. Different ⇒ it exists and
something else about the call is wrong. Reach for this **before** concluding a
capability is absent — twice now the "absent" reading was wrong and cost a rewrite.

#### 🔴 `401` means TWO different things — never read it as "denied"

Every missing-parameter step of the discovery returned **401**, not 400:
missing `cadastro` → `"Você deve informar os dados em json no parâmetro
cadastro"`; missing `fields` → `"Você deve informar os dados no indice
fields"`; misplaced imóvel code → `"Você deve informar o código do imóvel"`.
A genuine permission failure is **also** 401: `"Permissão Negada: "<key>"
Método: imoveis/fotos"`.

**Discriminate on the MESSAGE, never the status.** This is the same trap that
produced the retracted lead-writeback claim in § 4.2 — a status code read as a
capability verdict.

#### The non-mutating permission probe (reusable recipe)

Send a **well-formed** request whose image URL uses the RFC 2606 reserved
`.invalid` TLD, which can never resolve:

```
&cadastro={"fields":{"permprobe":"https://<anything>.invalid/probe.jpg"}}
```

- `401` + `Permissão Negada` → the key may **not** write photos.
- `207` + `Erro ao resgatar imagem … (http_code: 0)` → the key **may** write;
  the fetch failed by construction, so nothing was created.

Verified non-destructive on production 2026-09-11: listing `CA2830` still
carried its 28 real photos with zero probe artifacts afterwards.

#### Permission verdicts — the two keys DIFFER (production, 2026-09-11)

> 🔴 **CORRECTION (2026-11-03, owner):** "we dont actually have a quinto andar key. they havent granted us one."
> NoctusAI holds exactly **one** Vista key, `…644c` (full access since 2026-10-26, § 4.8). Every `…bced`
> "Quinto Andar portal key" row below was in fact **a test key the owner was trying** (owner: "It was another vista key i was testing").
> It is stored nowhere (2026-11-03 sweep: the prod `.env` + 18 backups, the root `.env` and the vista MCP connector's local env file all hold `…644c`), so it is **not a credential we hold**:
> never search for, configure or test a second key. Kept for history only.


| key | `/imoveis/fotos` write | owner data (§ 4.1 `proprietarios`) |
|---|---|---|
| `…644c` — **ours**, the ERP's key | ❌ **DENIED** (`Permissão Negada`) → ✅ **PERMITTED 2026-10-26** | ❌ 403 → ✅ **200 2026-10-26** |
| `…bced` — issued for the **Quinto Andar** portal | ✅ **PERMITTED** | ✅ 200 |

> ✅ **READS ARE UNGATED — do not over-read this table.** It covers photo **writes**.
> The photo **gallery read** (`Foto` on `/imoveis/detalhes`, § 2 `fields`) works on the
> ERP's own `…644c`: production `CA2830` returns **28 photos**, verified independently
> by two sessions on 2026-09-16. A consumer that only *reads* photos needs **no portal
> key and no new credential**. Inferring "reads need `…bced`" from the write denial
> below is a wrong architecture call — it was nearly made once already.
>
> 🔴 **The portal key is a superset of ours, in both directions.** It can
> `POST`/`PUT`/**`DELETE`** photos on live listings *and* read full owner PII
> (CPF/CNPJ, RG, Nascimento, Renda, Banco/Agência/Conta, endereço, spouse
> data). Our own key can do neither.
>
> **The delete right is the sharp edge and is almost certainly an unrequested
> default** — a portal that receives a property feed has no reason to hold it.
> A bug or compromise on their side could strip photos from production
> listings, and `…644c` **cannot re-upload them**, so there is no API-side
> recovery. Carried into the § 9 ask as a read-only request.

> **✅ 2026-10-26 — the table above is HISTORY for `…644c`.** Both rows flipped:
> photo write permitted, owner data 200 (CPF/CNPJ, Celular, Email reachable).
> `/clientes/anexos` write also permitted. The **sharp edge now applies to OUR
> key too**: `…644c` can `POST`/`PUT`/**`DELETE`** `/imoveis/fotos` on live
> listings and read full owner PII. Keep `VISTA_MCP_ALLOW_WRITES` off by
> default and treat the key as high-privilege (§ 4.8 LGPD notes).

#### 2026-09-16 — re-probed after Vista said the grants were fixed: they were NOT (superseded 2026-10-26)

Vista told the owner the permission grants had been resolved. Verified by probe,
not by their word (project § 7.0), on production with `…644c`, twice, minutes
apart:

| surface | 2026-09-11 | 2026-09-16 |
|---|---|---|
| `/imoveis/fotos` write | ❌ `Permissão Negada` | ❌ **`Permissão Negada` — unchanged** |
| owner data (`{"proprietarios": [...]}` on `detalhes`) | ❌ 403 | ❌ **403 — unchanged** (`"A chave de API não possui as permissões necessárias para acessar os dados do proprietário."`) |
| `/corretores/listar` | 🔒 401 | 🔒 401 (not re-asked, § 10a of the project) |
| `/clientes/anexos` write | untested | ❌ `Permissão Negada` |
| `/lead` write | untested | ✅ **PERMITTED** |

The 2026-08-21 grant needed a Vista-side **cache flush** before it showed —
the likeliest explanation again. Re-run `vista.diagnostics.probe_write_permissions`:
`/imoveis/fotos` appearing in `unexpected` with `verdict: permitted` is the
signal the grant has landed.

#### 🔑 Vista authorises BEFORE it validates — the empty-POST probe

Proven on both sides of the gate 2026-09-16: an **empty** `POST /imoveis/fotos`
answers the sandbox key (permitted) with the missing-`cadastro` 401, and our
key (denied) with `Permissão Negada`. So a POST with **no parameters at all**
is a conclusive permission check that cannot create anything — simpler than the
`.invalid`-URL recipe above (no imóvel code needed) and it generalises to every
write route. Canonical implementation: `VistaClient.probe_write_permission`;
baseline: `VISTA_WRITE_PERMISSION_BASELINE`. A permitted key may also answer
`400 "O formato dos dados não está correto"` (`/clientes/anexos`) — still past
the auth check, still a `permitted` verdict.

The client now encodes the message rule too: a 401 whose body is a
`"Você deve informar …"` reply raises **`VistaMissingParameter`**, not
`VistaPermissionDenied`; a field-level **403** raises `VistaPermissionDenied`
with `status == 403`.

#### The lead contract — `POST /lead` — derived on the sandbox

```
POST https://<tenant>-rest.vistahost.com.br/lead
     ?key=<KEY>
     &cadastro={"lead":{"nome":"…","mensagem":"…","veiculo":"<source>","email":"…"|"fone":"…",
                        "anuncio":"<CODIGO>","interesse":"Venda"}}
Header: Accept: application/json              Body: EMPTY
```

- Wrapper key is **`lead`**; `{"fields": …}` is rejected.
- Required (Vista's own message): **`nome`, `mensagem`, `email` ou `fone`, `veiculo`**.
  `veiculo` is the lead *source* label shown to the agency.
- `200 {"message":"Ok.","Codigo":<cliente>,"Corretor":<id>,"message_integration":{…}}`
  for a new client; `200 {"message":"O cadastro foi encontrado.", …}` when
  Vista matched an existing client (by phone/e-mail).
- 🔴 **That match is loose and it writes (live 2026-12-21).** A lead whose phone
  only resembled another client's landed on THAT client: its `VeiculoCaptacao` was
  overwritten and a history entry added. Never use `/lead` to create a person:
  create with `POST /clientes/detalhes`, which refuses a duplicate (§ 4.9), and
  send `/lead` only when no other client shares the last digits of the phone.
- `"corretor":"<code>"` adds that broker to the client it lands on.
- **Not validated:** unknown keys are ignored silently and `anuncio` accepts a
  non-existent code. The caller owns both.
- `/clientes/lead` stays 404 — the route is top-level.

⚠️ This is the write that § 9 Tier 3 treated as impossible. Pushing captured
leads into Vista is now a **product decision** (and an LGPD one — a third
party's data leaving our boundary), no longer a technical blocker.

#### Sandbox — use it, never production, to learn a write contract

Vista publishes a test tenant **`sandbox-rest.vistahost.com.br`** with the key
`c9fdd79584fb8d369a6a579af1a8f681` **in their own public docs** (so it is not a
secret). It carries the **identical** write surface to production, which makes
it the correct place to work out any payload shape — the entire contract above
was derived there without a single write to the live CRM (§ 9 rule).

⚠️ **Sandbox reads under-report.** After a `200 OK` upload with a real CDN
object (verified: distinct 22 KB / 24 KB JPEGs, HTTP 200), the sandbox listing
still read `Foto: []`. That is a **demo-tenant limitation, not an upload
defect** — the same `Foto` group on production returns 28 photos for `CA2830`.
Do not conclude "upload does not attach" from a sandbox read-back.

---

### 4.8 Families mapped 2026-10-26/27 (live probe, key `…644c`)

**Method:** non-mutating — GETs and empty POSTs only. Raw catalogs were
captured from `/<family>/listarcampos`; counts below are what matters. All
families need the standard `key` param; top-level params are called out because
**filters placed in `pesquisa` that belong at top level return 400**.

#### The imóvel WRITE route — probed 2026-11-04 (non-mutating, key `…644c`)

- **Update = `PUT /imoveis/detalhes?imovel=<codigo>` with `cadastro={"fields":{…}}`.** `/imoveis/detalhes` answers `Allow: GET, POST, PUT, DELETE`. An EMPTY `PUT` on a non-existent code is answered `401 "Você deve informar os dados em json no parâmetro \"cadastro\""` — past the permission check, i.e. **PERMITTED** (a denied key answers `Permissão Negada`). The guessed routes `update` / `alterar` / `cadastrar` are all 404 (the old `PUT /imoveis/alterar` of the video-URL helper never existed and was fixed to this route). The seed: `VistaClient.atualizar_imovel` / `probe_write_permission(endpoint, method="PUT", extra_params={"imovel": <non-existent>})`, adapter `atualizar_imovel` + `pode_atualizar_imovel` (Fake+Real parity).
- **Duplicity refusal on update (ONE10520, prod 2026-12-16).** `PUT /imoveis/detalhes?imovel=ONE10520` (only `VideoDestaque` +
  `ObsVenda`) answered `400 "A edição deste cadastro gera duplicidade. Campos de duplicidade: … {'Codigo': 'CA0437'}"` — CA0437 is
  Suspenso, ExibirNoSite Nao, same address (Maracatu 515 compl 4, Cotia); the Vista UI saves the same record fine. The API
  re-validates the whole record on every update (the older `Fones` variant: `vista-agent/knowledge/api.md`). **No documented
  parameter skips it** — searched this doc, `vista-agent/knowledge/`, the adapter and the public endpoint docs we hold; none
  found, and none is guessed with write probes. The seed reports it: `recusa_de_duplicidade` / `codigos_duplicados` (the
  `{'Codigo': …}` Vista names), and the video flow still writes the `Video` relation (`gravar_video`); social-wiring records
  `enviado` with the partial detail and the named record's status read from Vista (flags on: suspended records are visible).
- **`/imoveis/prontuario` (history) is GET-only** — a write cannot carry a comment into Vista's own history; the note goes into the property's INTERNAL OBSERVATIONS instead (next bullet), mirrored in OUR `imovel_historico.detalhe`.
- **RULE (owner 2026-11-04, binding): never edit Vista data without a reason and without leaving a note behind.** `VistaClient.atualizar_imovel` / the adapters (Fake+Real) REQUIRE a non-empty `motivo` + an author label and refuse without them. In the SAME `PUT … cadastro.fields` they write the updated `ObsVenda` (sale; `ObsLocacao` for rental, presumed twin — unverified) read via `detalhes` immediately before the PUT (a failed read writes NOTHING; `listar` is silent, only `detalhes` per code works). The team's pattern (`observacoes.py`): header lines first, then a dated log NEWEST FIRST, `DD/MM/YY <fonte> informa <o quê>. (<autor>)` (variants `DD/MM/YYYY - texto (CY)`, `DD/MM/YY: texto`; a dated line = leading `\d{2}/\d{2}/\d{2,4}`). Ours — `DD/MM/YY <fonte> informa via <canal>: <campo> <antes> → <depois>. <motivo>. Conversa: <url> (NoctusAI)`, one line, no phone/e-mail — is inserted before the first dated line (none: after the header with one blank line; empty field: just the line); the header is never modified. Examples (anonymized): `18/09/26 Parceiro informa Venda SUSPENSA em 11/09/2026. (Atendente)` · `04/11/26 Proprietário informa via WhatsApp (Julia): valor de venda 900000 → 850000. proprietário confirmou o valor e o Vista estava diferente. Conversa: https://app.example/julia/conversas?contato=ID (NoctusAI)`. The `mcp/vista` write tools (photos, leads) do not take `motivo` yet: `NOC-REMEDIATE[vista-mcp-escrita-motivo-nota]`.
- **Client (cliente) edits — same rule, docs only (probe 2026-11-04, owner-approved, empty request on a non-existent code, no write):** `PUT /clientes/detalhes?cliente=<codigo>` → `401 "Você deve informar os dados em json no parâmetro \"cadastro\""` = past the permission check, so editing clients is **PERMITTED** for key `…644c`. `POST /clientes/detalhes` CREATES a client (the empty probe's `400 "informar os dados no indice fields"` was misread here as "a read" until 2026-12-21, § 4.9). The reason + note rule applies to client edits too: the note field is clientes **`Observacoes`**, same dated-line pattern (header first, newest-first dated log, our line before the first dated line, read the current value right before the PUT, a failed read writes nothing). Code since 2026-11-30: `VistaClient.atualizar_cliente` / `VistaCRMAdapter.atualizar_cliente` (Fake + Real; refuses setting `Observacoes` directly). **Live limits (operator sessions, 2026-11-29/30; see `vista-agent/knowledge/api.md`):** a client's broker is NOT writable (`PUT` with `Corretor` → 200 "Ok", nothing changes; `CorretorCliente`/`CodigoCorretor`/`Corretor_Codigo` → "campo não disponível" — transfers are UI-only "Repassar"); an old record with a duplicated phone answers any PUT `400 "…gera duplicidade… Fones"`; **`Status` IS writable but Vista accepts ANY string** — write only the canonical labels (`Ativo`, `Inativado`, `Já alugou`, `Já comprou`) and count the value afterwards; `CorretorCliente` shows only the MAIN broker (partners hidden) and the `Corretor` filter is broader than the relation; `DataAtualizacao` is not a valid client field; `/clientes/listar` throws intermittent nginx 502 (retry). **Still owed on the sandbox tenant before the first production client write:** the PUT itself (200 vs soft error body), that `Observacoes` is the field Vista shows as the client note, and the `/clientes/listar` filter on `EmailResidencial` / `Celular` + the stored phone format (mask or digits) that `buscar_clientes` relies on.
- **Creating a listing**: `POST /imoveis/detalhes` is in the tenant's own spec (§ 4.9) but was never tried live, so no create is built.
- Never run a real write in a test or a probe: the `FakeVistaAdapter` records `atualizacoes`, the Real client is only exercised through `httpx.MockTransport`.

#### `listarcampos` — the field catalogs (use these FIRST)

`GET /{imoveis,clientes,usuarios,agencias,agenda}/listarcampos` → 200, a dict
of `{group: [field names]}`. Counts: **imoveis 266** root fields + 13 relations
(`carac` 76, `infra` 67, `Corretor` 59, `Agencia` 23, `Autorizacao` 8, `Foto` 13,
`FotoEmpreendimento` 9, `Anexo` 8, `Video` 10, `PontoInteresse` 13,
`prontuarios` 20, **`proprietarios` 149**); **clientes 91** + `Anexos` 10,
`Relacionamentos` 6, `Google` 1, `historicos` 15, `CorretorCliente` 54;
**usuarios 56** + `Equipe`, `GerenteDoCorretor` 4; **agencias 23**;
**agenda 29**. Relation sub-fields must be taken from here — `Codigo` is not
universal and a wrong one yields `400 "Origem X e campo Codigo"`. Tool:
`vista.diagnostics.list_fields`.

#### Relations (history lives here)

| Relation | On | Content |
|---|---|---|
| `prontuarios` | `/imoveis/detalhes` | property **history** (Data, Hora, Assunto, Pendente, Texto…); `CA2830` → 333 entries. Tool `vista.imoveis.history` |
| `historicos` | `/clientes/listar`/`detalhes` | client **history** (… Codigoimovel). Tool `vista.clientes.history` |
| `proprietarios` | `/imoveis/detalhes` | owners, 149 fields, **PII** |
| `Video`, `Autorizacao`, `PontoInteresse`, `FotoEmpreendimento`, `Anexo`, `Foto` | `/imoveis/detalhes` | media / authorizations / POIs |
| `Anexos`, `Relacionamentos`, `CorretorCliente` | `/clientes` | attachments / relations / **broker PII** (CPF_CGC, RG…) |

#### `/negocios` + `/pipes` (deals & pipelines)

- `GET /negocios/listar` — **top-level** `codigo_pipe=` or `codigo_cliente=` (inside
  `pesquisa` → 400). Pipe 1 ≈ 8,700 deals, pipe 2 ≈ 1,991. `showtotal=1` →
  `total/paginas/pagina/quantidade` (pipe 1 = 8,712, 10 per page).
  **Paging (settled 2026-10-27):** only `pesquisa.paginacao` **together with
  `fields`** pages — `paginacao` without `fields` → **500**; top-level
  `pagina=` is ignored; `quantidade` max **50** (above → 400). The response
  also carries a `valorTotal` beside the rows. `codigo_pipe` XOR
  `codigo_cliente` is enforced client-side before any request. `filter` is
  unproven (`Status:"Aberto"` → empty) and NOT exposed. `fields` IS validated
  (unknown → 400 naming it); `TempoDaEtapaAtualDoNegocioDias` appears in rows
  but is rejected as a requested field. Row keys: FotoCliente, Codigo, NomeNegocio, Status, DataInicial,
  DataFinal, ValorNegocio, PrevisaoFechamento, VeiculoCaptacao, CodigoMotivoPerda,
  MotivoPerda, ObservacaoPerda. Tools `vista.negocios.list`/`.get`.
- `GET /negocios/detalhes?codigo_negocio=N` (top-level) → 200 incl. `CodigoPipe`.
- `/negocios/etapas` → 405 Allow PUT (write; untouched).
- `GET /pipes/listar` — requires `pesquisa.filter.Empresa` (agency `Codigo` = 1);
  top-level or pesquisa-root → 400 "informar Empresa"; with the filter → 200 `[]`
  (empty on this tenant). Tool `vista.pipes.list`.

#### `/agenda` (activities & visits)

`/agenda/listar` — classic numeric-keyed envelope, 3,954 rows with `showtotal=1`;
`fields` from `/agenda/listarcampos` (29); `filter` works (`DataHora >= 2026-10-01`
→ 102). `/agenda/detalhes` exists. Tools `vista.agenda.list`/`.get`.

#### `/proprietarios` (owners) — PII

`/proprietarios/listar` — classic envelope, 8,555 rows; `fields` validated
(unknown → 400). `/proprietarios/detalhes` exists (bare → 400). Tools
`vista.proprietarios.list`/`.get`.

#### `/contratos`

`GET /contratos/listar` returns a **JSON list** (not a dict) with **UPPERCASE**
keys (CODIGO, IMOVEL, VLR_VENDA, VLR_COMISSAO, VLR_COMISSAO_CORRETOR,
DATA_CONTRATO, ANO, NUMERO_CONTRATO, SEQUENCIA_VENDA, PERC_COMISSAO, PERC_IMOB,
PERC_CORRETOR); 2–3 rows, all `ANO` 2024; a filter on `ANO` → 500.
`/contratos/detalhes` GET → 405 (Allow POST, PUT); empty POST → 400
`"informar os dados no indice fields"` (auth passed). Tool `vista.contratos.list`.
`/vendas` (bare) → 500: exists, query shape unknown.

#### Small routes

- `/imoveis/destaques` — needs `pesquisa`; returns `{CODE:{Codigo,CodigoImovel}}` (10).
  Tool `vista.imoveis.list_destaques`.
- `/imoveis/finalidades` → `["Venda","Aluguel"]`. Tool `vista.imoveis.list_finalidades`.
- `/clientes/listarConteudo` works with a real field (`fields=["Status"]` →
  `{"Status":[...]}`; `Codigo` → 400). Tool `vista.clientes.list_filters`.
- `/status` → `{"status":200,"message":"ok","ip":…}`.
- `/reloadcache` GET → 200 list: **flushes Vista's cache** (benign but
  side-effecting — never in an automatic probe).

#### Tool names (MCP, shipped by the 2026-10-26 code slice)

`vista.corretores.list` (envelope fixed) · `vista.negocios.list`/`.get` ·
`vista.pipes.list` · `vista.agenda.list`/`.get` · `vista.proprietarios.list`/`.get` ·
`vista.contratos.list` · `vista.imoveis.list_destaques` · `vista.imoveis.list_finalidades` ·
`vista.imoveis.history` · `vista.clientes.history` · `vista.clientes.list_filters` ·
`vista.diagnostics.list_fields`. The stale `VISTA_ENDPOINT_BASELINE`,
`VISTA_WRITE_PERMISSION_BASELINE` and `_UNPROBED_KNOWN` constants were re-graded
by the same slice (§ 5.3).

#### 🔴 LGPD notes (2026-10-26)

- **`proprietarios`** (relation on imóveis *and* the `/proprietarios` family)
  exposes CPF/CNPJ, RG, Nascimento, Renda, Banco/Agência/Conta, endereço and
  spouse data — Art. 5 personal data, some of it financial. `…644c` can now read
  all of it. A grant is not an authorisation to ingest (§ 9): no bulk pull, no
  caching of these fields, and the MCP/adapter must keep them behind admin-gating
  (§ 5.6) and out of audit-log values (§ 5.4).
  **Authorised exception, owner 2026-12-21:** the owner(s) and the spouse of an
  imóvel that HAS A LEAD, CPF and RG included, one listing at a time
  (`GET /imoveis/detalhes`, seed `list_imovel_proprietarios(codigo, fields=…)`).
  The caller names every field; the adapter refuses login/password, bank, credit
  and income fields before any call (`PROPRIETARIO_CAMPOS_PROIBIDOS`). Consumer:
  social-wiring `imovel_hub/vendedores_vista.py` (allowlist `CAMPOS`), contract
  `products/social-wiring/projects/pre-venda-CONTRACT.md` § 5d. Field names come
  from `imoveis/listarcampos`; `proprietarios/listarcampos` is 404. The bulk
  `/proprietarios/listar` pull stays unauthorised.
- **`CorretorCliente`** (clients) carries broker CPF_CGC/RG — third-party PII
  riding on an otherwise "client" call; request only the sub-fields needed.
- `historicos`/`prontuarios` are free-text (`Texto`) and may contain sensitive
  data; treat as personal data, never log bodies.
- Photos: with write now permitted on our key, `DELETE /imoveis/fotos` is
  reachable from the ERP key (§ 4.7) — writes stay opt-in.
- Record new categories in `LGPD-WARNINGS.md` before any intake; the data-category
  intake (`KB § PATTERNS/security/lgpd.md`) still gates ingestion.

---

### 4.9 The tenant's own spec, and what live tests proved (2026-12-21)

**Read this first: the full contract is public per tenant** at `https://<tenant>-rest.vistahost.com.br/doc/`, inside
`<script id="swagger-data">`. Look there before probing a guessed name. The spec sends `cadastro` in the **body**; the query string works on
some routes and not on others (table below).

| Family | Writes in the spec |
|---|---|
| imóveis | `/imoveis/detalhes` POST PUT DELETE · `/imoveis/proposta` · note: "somente imóveis criados pela mesma chave de API podem ser alterados" (a video write on another's record succeeded all the same) |
| clientes | `/clientes/detalhes` POST PUT, **no DELETE** |
| proprietários | `/proprietarios/inserir` POST · `/proprietarios/atualizar` PUT |
| negócios | `/negocios/detalhes` POST PUT DELETE · `/negocios/visita` POST PUT · `/negocios/atividades` · `/negocios/etapas` PUT · `/negocios/fechar` POST · `/propostas/inserir` |
| agenda | `/agenda/detalhes` POST PUT DELETE · `/agenda/cancelar` PUT |
| chaves | `/retiradas/detalhes` POST DELETE (permanent) · `/retiradas/devolver` POST |
| other | `/registrar/historico` · `/feedback/visita` · `/webhook/{action}` |

**`cadastro` transport.** Form body: proven live on `/retiradas/detalhes` (its URL form is refused by the CDN with an HTML 400). Query string:
proven live on `/clientes/detalhes`, `/lead`, `/imoveis/*`. Our client sends `/clientes/detalhes` and `/lead` in the body, so personal data stays
out of URLs and access logs; that body form follows the spec and is **UNPROVEN live on these two routes**.

**Clients**
- Create: `POST /clientes/detalhes`, `cadastro={"fields":{…}}`. `Interesse` and `FonePrincipal` are required (400 without them), so a lead with only an
  e-mail cannot be created. Success returns `Codigo` and **no broker**. A phone Vista already has = `400 [message, {"FonePrincipal":…,"Cliente_codigo":…}]`,
  nothing written: that makes a re-send safe.
- `FonePrincipal` is stored as `99 99999.9999`. `Interesse` accepts Locação, Venda, Venda e Aluguel, Visita, Aluguel or empty.
- Update: `Profissao`, `EstadoCivil` "Casado", `DataNascimento` `YYYY-MM-DD`, `Status` "Inativado" were written and read back. Refused with 400 when the
  phone is duplicated in another record.
- Broker: `idCorretorAlterar` + `idCorretorNovo` works only when the first names the broker already there. Blank, alone, or as `Corretor` the answer is
  **200 "Ok" and nothing changed**; `CorretorCliente` as a field = 400. The first broker goes in only through `POST /lead` with `corretor`, or by creating a
  deal (the deal's broker is added). Always read it back.
- Search: `filter` `["like","%4417.2683"]` works on `FonePrincipal`, `Celular`, `FoneResidencial`; `EmailResidencial` works by equality. Nothing found =
  200 with a `message`, no records.
- 🔴 **A relation with no rows answers "O cliente solicitado não foi encontrado" (400) on `detalhes`, and drops the client from `listar`.** Read the record
  first and each relation apart, or a client without history looks deleted.
- 🔴 **`historicos.Data` comes only from `/clientes/listar`**; `detalhes` drops it without saying so (`Hora`, `VeiculodeCaptacao`, `Referenciaimovel` do come).
- `DataCadastro` is a date. The hour exists only in `historicos`, which leads captured by Laís have and leads pushed by Senseys do not.
- Who created it: `VeiculoCaptacao` (`[Senseys] <imóvel>`, `GrupoZapLais`, `WhatsAppLais`, `ImovelWebLais`, `Instagram`, …).

**Deals, visits, owners.** `POST /negocios/detalhes` (pipe 1 Venda starts at stage 1, pipe 2 Locação at stage 5); PUT `Status` "Perdido" closes it.
`POST /negocios/visita` with `Realizada` "Nao"; cancel with PUT `Acao:"Cancelar"` and `numero_visita` = the activity code. `POST /proprietarios/inserir`
answers **201**; `PUT /proprietarios/atualizar?proprietario=`; an owner is read through `listar` only. `/pipes/listar` needs `Empresa` and returned `[]`.

**Keys.** `/chaveiros/listarcampos` (Codigo, Chaveiro, Situacao, Departamento, CodigoAgencia, Imovel; 79 positions) and `/retiradas/listarcampos` exist.
`POST /retiradas/detalhes` works; `/retiradas/devolver` answered 500 "erro ao montar sua consulta" to 12 payload shapes: **return a key in the Vista screen**.
There is no route-of-visits ("roteiro") object.

**Listing counts.** 2,017 without flags, 14,204 with `showInternal=1` + `showSuspended=1` (Suspenso 4,528 · Vendido Terceiros 4,041 · the three live
statuses 3,110). `listar` is no longer silent on this key (§ 6c was written when it was).

**Webhook** events: CADASTRAR/ATUALIZAR/ATIVAR/DESATIVAR_IMOVEL, CADASTRAR_CORRETOR, TOKEN_ZAP, CADASTRAR/ATUALIZAR/EXCLUIR_CLIENTE,
CADASTRAR_PROPRIETARIO. None is registered.

---

## 5. Adapter contract — what the NoctusAI ERP code does with this

> **Formalized 2026-05-03.** The Vista client + error hierarchy + normalizers
> + showcase DTOs live in **`seed/lib/backend/noctusai_lib/integrations/vista/`**
> — the canonical platform home consumed by both the ERP showcase AND the
> in-repo MCP server (`mcp/vista/`). See `KB § PATTERNS/common/accept-with-rationale.md
> § Vista CRM client + normalizers + showcase DTOs duplicated at N=2 — FORMALIZED 2026-05-03`
> for the historical entry.

```
seed/lib/backend/noctusai_lib/integrations/vista/   # canonical platform home
├── __init__.py              # public surface: VistaClient + error hierarchy
│                            #   + extract_items + 4 normalizers + 4 ShowcaseDTOs
├── client.py                # VistaClient + 8-class error hierarchy + extract_items
├── normalizers.py           # vista_*_to_showcase() — Vista payload → ShowcaseDTO
└── types.py                 # ShowcaseImovel/Usuario/Agencia/ImovelDetalhes Pydantic DTOs

ERP backend (consumer #1)
├── app/services/vista_showcase_service.py
│                            # imports from noctusai_lib.integrations.vista
│                            # Field-set constants + per-tab fetchers + audit path
│                            # + diagnose() probe runner + KNOWN_TABS catalog
├── app/services/vista_showcase_types.py
│                            # ERP-router-specific response wrappers
│                            # (ShowcasePagination, ShowcaseEnvelope, ShowcaseTabStatus,
│                            #  ShowcaseDiagnostic) — NOT Vista-protocol shapes
└── app/routers/vista_showcase.py
                             # imports from noctusai_lib.integrations.vista
                             # /api/vista-showcase/{tabs, imoveis, imoveis/{codigo},
                             #   imoveis-conteudo, usuarios, agencias, diagnostico}
                             # admin-only via require_admin

mcp/vista/ (consumer #2 — see mcp/vista/README.md)
├── settings.py              # VistaSettings — per-tenant config separate from platform .env
├── calibration.py           # per-tenant field-set probe-and-drop routine
├── types.py                 # MCP-tool-IO Pydantic schemas only
├── server.py                # stdio MCP entry point
└── tools/                   # vista.<service>.<action> tools — all import from noctusai_lib

ERP frontend
└── pages/VistaShowcase.tsx
                             # Admin-only page with seven sub-tabs:
                             # Imóveis, Detalhes, Usuários, Agência,
                             # Clientes 🔒, Corretores 🔒, Fotos ❌, Diagnóstico
```

### 5.1 Field-set constants

The adapter sends seven distinct field sets, all hardcoded in
`app/services/vista_showcase_service.py`:

| Constant | Endpoint | Field count | Notes |
|---|---|---|---|
| `IMOVEL_LIST_FIELDS` | `/imoveis/listar` | 24 | Includes `FotoDestaque`, `BanheiroSocial`, `UF`, nested `{Corretor: [Nome, Email]}` |
| `IMOVEL_DETAIL_FIELDS` | `/imoveis/detalhes` | 27 | Adds `Numero`, `Complemento`, `Caracteristicas`, `Empreendimento`, `Construtora`, `DataCadastro`; nested Corretor adds `Fone`; **no photo field works** |
| `CONTEUDO_FIELDS` | `/imoveis/listarConteudo` | 4 | `Status`, `Categoria`, `Cidade`, `Bairro` — populates filter dropdowns |
| `CLIENTE_LIST_FIELDS` | `/clientes/listar` | 7 | 🔴 **Deliberately 7 of the 11 the tenant accepts** — see the minimisation note below |
| `CLIENTE_DETAIL_FIELDS` | `/clientes/detalhes` | 11 | The list set + `DataNascimento`, `Sexo`, `EstadoCivil`, `Profissao` |
| `USUARIO_FIELDS` | `/usuarios/listar` | 5 | `Codigo`, `Nome`, `Email`, `Foto`, `Setor` |
| `AGENCIA_FIELDS` | `/agencias/listar` | 6 | `Codigo`, `Nome`, `Endereco`, `Cidade`, `Bairro`, `Site` |

> **All sets are calibrated for `oneconsu-rest.vistahost.com.br` on 2026-05-02
> and re-verified 2026-05-03** (the two `CLIENTE_*` sets: 2026-08-21). A
> different tenant key may need a different split — see §6 ("Per-tenant
> calibration — current state vs design intent") for the gap.

#### 🔴 The clientes split is a privacy decision, not a performance one

`CLIENTE_LIST_FIELDS` withholds four fields the tenant *would* return —
`DataNascimento`, `Sexo`, `EstadoCivil`, `Profissao`. A 42,960-row family
rendered 50 at a time is the worst place to carry a demographic profile: every
page view would pull fifty of them to display a name and a phone number. The
detail endpoint asks for them instead — once, for one named `codigo`, with its
own audit row carrying `projection: "detail"`, so the log can distinguish
"listed fifty names" from "opened one person's profile".

The constants are the *policy*; the enforcement is structural. `ShowcaseCliente`
has no field to hold a birth date and no `raw` passthrough, so the list
endpoint cannot leak one even if a tenant over-answers. Widening the list
therefore takes a type change — which is exactly the moment the decision
should be re-made rather than drifted into. Guarded by
`test_cliente_list_projection_cannot_carry_a_demographic_field` (seed) and
`test_the_list_never_ASKS_vista_for_a_demographic_field` (ERP router — the
wire-level half, since a projection that requests fields and then drops them
has already transmitted them).

### 5.2 Normalizer field-mapping contract

`noctusai_lib/integrations/vista/normalizers.py` exposes six payload mappers plus
helpers. Every mapper preserves the original Vista payload in the DTO's
`raw` field for debug + future-migration use — **except the two cliente
mappers**, which do not, because `ShowcaseCliente` has no `raw` field. There is
no clientes migration to hold a payload for, and an unstructured copy of
personal data would re-admit through the back door precisely what the field
selection excludes through the front. The ERP envelope reports
`raw_available: false` for that family, and the Clientes tab consequently
offers no "mostrar payload bruto" button.

`vista_cliente_to_showcase` reuses `_first_corretor_nome`: Vista returns
`Corretor` dict-keyed-by-id on clientes exactly as on imóveis, so the quirk has
one reader and cannot be re-solved differently twice.

**Type-coercion helpers** (defensive against Vista's everything-is-a-string
payload):

| Helper | Behavior |
|---|---|
| `_to_float(value)` | `None`/`""` → `None`. `0`/`"0"` → `0.0` (kept distinct from "no data"). Comma decimal separator (`"250000,50"`) normalized to dot before parsing. |
| `_to_int(value)` | `None`/`""` → `None`. Else `int(float(str(value)))`. |
| `_str_or_none(value)` | `None`/`""` → `None`. Else `str(value)`. |
| `_first_corretor_nome(payload)` | Walks BOTH the flat shape (`Corretor.Nome`) and the nested-by-id shape (`Corretor["103"].Nome`), returning the first usable name. `None` if no Corretor. |

**Mappers:**

| Mapper | Vista key → ShowcaseDTO field (selected) |
|---|---|
| `vista_imovel_to_showcase` | Direct: `Codigo→codigo`, `TituloSite→titulo`, `Categoria→categoria`, `Finalidade→finalidade`, `Status→status`, `Cidade→cidade`, `Bairro→bairro`, `Endereco→endereco`, `CEP→cep`, `DataAtualizacao→data_atualizacao`. **Per-tenant fallbacks (try-first-then-second):** `UF` ‖ `Estado` `→estado`; `Banheiros` ‖ `BanheiroSocial` `→banheiros` (int); `Foto` ‖ `FotoDestaque` `→foto_url`. **Float coerced:** `ValorVenda`, `ValorLocacao`, `AreaTotal`, `AreaPrivativa`, `AreaConstruida`, `Latitude`, `Longitude`. **Int coerced:** `Dormitorios`, `Suites`, `Vagas`. **Special:** `Corretor` → `corretor_nome` via `_first_corretor_nome` (returns ONLY the first matched name, NOT a list). Always: `payload→raw`. |
| `vista_imovel_detalhes_to_showcase` | Merges `{**listing, **detalhes}` (detail fields win), then runs `vista_imovel_to_showcase` on the merged payload. Plus a `Foto` override: if `listing.Foto` truthy and `detalhes.Foto` falsy, listing's photo wins. Returns `ShowcaseImovelDetalhes(codigo, base=ShowcaseImovel(...), caracteristicas, raw=detalhes_payload)`. `caracteristicas` is opaque (passed through as-is); a non-dict response substitutes `{}`. |
| `vista_usuario_to_showcase` | `Codigo→codigo`, `Nome→nome`, `Email→email`, `Setor→setor`, `Foto→foto_url`, `payload→raw`. |
| `vista_agencia_to_showcase` | `Codigo→codigo`, `Nome→nome`, `Endereco→endereco`, `Cidade→cidade`, `Bairro→bairro`, `Site→site`, `payload→raw`. |

**Field-fallback rationale.** The `Estado`/`UF`, `Banheiros`/`BanheiroSocial`,
and `Foto`/`FotoDestaque` fallbacks exist because public docs advertise the
first form but `oneconsu-rest` only exposes the second. A tenant with
different permissions may have either or both. The normalizer trying both
shapes makes the adapter survive most tenant variations without code
changes — **but the `IMOVEL_LIST_FIELDS` constant must still match the
tenant** (see §6).

### 5.3 Diagnostic probe surface

`VistaClient.probe(endpoint)` (`client.py:247-270`) is a separate,
minimum-impact probe path distinct from per-tab fetchers:

- Sends `pesquisa={"fields": ["Codigo"]}` — the smallest viable probe.
- Catches every typed Vista error and returns a JSON-friendly status row
  instead of raising.
- Returns `{endpoint, status, http_status, latency_ms (only on "ok")}`.

Status values: `"ok" | "permission_denied" | "not_found" | "timeout" |
"not_configured" | "upstream_error"`.

**The endpoint list is seed-canonical** — `VISTA_ENDPOINT_BASELINE` in
`noctusai_lib.integrations.vista`. Both consumers import it: the MCP's
`vista.diagnostics.probe` and `vista_showcase_service.diagnose()`.

> **Lifted to the seed 2026-08-05 at N=2 (always-doc-the-trim).** The
> identical list had been hand-copied into `mcp/vista/tools/diagnostics.py`
> *and* `vista_showcase_service.py`, and **both carried the same two stale
> labels** — a hand-maintained list in two places drifts in two places.
> Do not re-inline it; a re-probe must update exactly one tuple.

```python
# (path, expected bare-GET status, probe_status, note)
VISTA_ENDPOINT_BASELINE = (
    ("/imoveis/listar",        200, "live_probed",      "reachable"),
    ("/imoveis/listarConteudo",400, "live_probed",      "bare GET needs `pesquisa`"),
    ("/usuarios/listar",       200, "live_probed",      "reachable"),
    ("/agencias/listar",       200, "live_probed",      "reachable"),
    ("/clientes/listar",       200, "live_probed",      "granted 2026-08-21"),
    ("/clientes/detalhes",     400, "live_probed",      "granted 2026-08-21; bare GET → missing-`cliente` 400"),
    ("/corretores/listar",     200, "live_probed",      "granted 2026-10-26; {items, meta} envelope"),
    ("/imoveis/fotos",         405, "write_only",       "GET not allowed"),
    ("/status",                200, "live_probed",      "health route, found 2026-10-26"),
)
# Excerpt — the code is canonical (client.py). Write verdicts for …644c
# (VISTA_WRITE_PERMISSION_BASELINE, 2026-10-26): /imoveis/fotos, /lead,
# /clientes/anexos → all `permitted`.
```

> **`/clientes/detalhes` joined the baseline 2026-08-19.** It is the second
> Tier-1 method, and the probe is how we find out the grant landed — leaving
> it out meant the only signal for half the ask was a manual re-probe. Note
> its expected status is **401, not 400**: Vista runs the permission check
> *before* parameter validation, so a bare GET with no `cliente=` still reads
> as denied. A future agent who "fixes" this row to 400 will have broken the
> grant detector.

**`expected` encodes that a non-200 is not automatically a fault.** Two
labels were corrected 2026-08-05:

- `/imoveis/listarConteudo` — needs a `pesquisa` param, so the bare probe
  GET is *always* 400. The old probe reported `upstream_error` on an
  endpoint whose own tool works fine: a permanent false alarm that trains
  an operator to ignore the report.
- `/imoveis/fotos` — answers GET with **405**, not 404, and was labelled
  `tier_gated`. It is a *write-only* (POST upload) route that exists. The
  405-vs-404 distinction is what makes read-only write-surface probing
  possible at all (§ 4.2).

`probe` therefore returns `{…, expected_http_status, as_expected, note}` per
row plus a top-level `unexpected: [...]` — **read `unexpected`, not
`status`**, to decide whether a tenant has actually drifted.

Probes run **sequentially** (~1.4s wall-clock for the eight baseline rows).
The MCP tool descriptor states this count too — **derived** via
`len(VISTA_ENDPOINT_BASELINE)`, never typed, since the hand-written "7" went
stale the day `/clientes/detalhes` joined the baseline and told a host LLM to
expect one fewer row than the probe returns, on precisely the row that detects
the Tier-1 grant landing. Guarded by
`test_probe_descriptor_endpoint_count_matches_the_baseline`.
Acceptable for an admin-only debug tool;
`vista_showcase_service.py:357-359` flags parallelization via
`asyncio.gather` as a future perf knob if the probe count grows.

The probe surface powers the Diagnóstico sub-tab. It is **NOT** the
field-set calibrator — see §6.

### 5.4 Audit-log contract

Every outbound Vista call writes one row to `erp.user_actions_log` via
`_audit()` (`vista_showcase_service.py:115-156`):

| Column | Value |
|---|---|
| `tipo_acao` | `'consulta_externa'` *(added by migration 023)* |
| `tipo_entidade` | `'integracao_vista'` *(added by migration 023)* |
| `entidade_id` | Vista record id (e.g. `"CA2830"`) on detail/per-record calls; `null` on listings and probes |
| `descricao` | `'OK GET /imoveis/listar'` on success; `'ERRO GET /imoveis/listar'` on failure |
| `detalhes` | JSON dict — schema below |

`detalhes` schema (every key optional unless flagged "always"):

```jsonc
{
  "endpoint": "/imoveis/listar",          // always
  "tenant_call": true,                    // always (marker for outbound calls)
  "status": 200,                          // success → 200; failure → error.status (when VistaUpstreamError)
  "latency_ms": 412,                      // present on success only
  "params_keys": ["key","pesquisa","showtotal"],  // sorted keys; NEVER values (LGPD)
  "error_class": "VistaPermissionDenied", // failure only
  "error": "Vista /clientes/listar returned 401: ...",  // failure only; truncated to 300 chars
  "phase": "detail-listing-prefetch",     // present when fetch_imovel_detalhes prefetches listar
  "probe_endpoints": ["..."],             // from diagnose()
  "probe_outcomes": ["ok","ok"]           // parallel to probe_endpoints
}
```

The Vista **response payload itself is never persisted** — `detalhes`
carries only metadata, not field values. This satisfies the LGPD
live-read constraint (Vista clientes payloads carry CPF / addresses /
phones — anything personal-data-shaped needs explicit consent gating,
audit-log per call, no payload persistence). A future migration phase
that caches Vista data (e.g. ingesting properties into `erp.ativos`)
would land in dedicated cache tables; `user_actions_log` stays
metadata-only.

**Audit-on-failure ordering.** Service fetchers call `_audit(...)` BEFORE
re-raising the typed error (`vista_showcase_service.py:213-215` and
parallel sites). Failed calls are auditable; the audit row exists even
when the request never returns 200 to the user. The `_deps.log_action`
call is itself wrapped in a `try/except` (`service.py:155-156`) so an
audit-write failure cannot mask a Vista call result — it logs a warning
and continues.

### 5.5 Router HTTP status mapping

Every router endpoint (`app/routers/vista_showcase.py`) maps Vista errors
to FastAPI `HTTPException` with a fixed status code:

| Vista error | HTTP | User-facing message (port. — copied verbatim) |
|---|---|---|
| `VistaConfigError` | 503 | "Vista não configurada (VISTA_BASE_URL / VISTA_API_KEY ausentes)." |
| `VistaPermissionDenied` | **403** | "Permissão pendente — solicite expansão de chave junto à Vista." |
| `VistaNotFound` | 404 | "Endpoint Vista não disponível neste tenant." / "Imóvel não encontrado em Vista." |
| `VistaFieldNotAvailable` | **422** | "Campo Vista 'X' indisponível para este tenant — atualize IMOVEL_LIST_FIELDS." |
| `VistaTimeout` | 504 | "Vista demorou mais que 15s para responder." |
| `VistaUpstreamError` (other) | 502 | "Vista respondeu erro {status}." |

**Why 422 (not 502) for `VistaFieldNotAvailable`.** Field-permission drift
is a known, semi-frequent failure mode — different tenant keys have
different per-field permissions. Surfacing it as 422 lets the frontend
distinguish "configuration drift — update the field-set constants" from
"real upstream outage" (502). This was the explicit fix from the Phase
4.5 hardening (see §8 changelog).

**Why 401 → 403 (not 401).** A Vista 401 is a *tenant key* permission
problem, not an *end-user* auth problem. Returning 401 to the browser
would trip the SPA's auth interceptor and log the user out — wrong
semantic. The user IS authenticated to ERP; ERP just lacks Vista
permission. 403 is the right surface.

### 5.6 Admin-gating

Every `/api/vista-showcase/*` endpoint depends on `require_admin`
(`vista_showcase.py:43-58`). Resolution order:

1. **SSO role** via `noctusai_lib.api.auth.resolve_sso_role(user)`. If
   `platform_admin` (or org-level admin/owner), allow.
2. **ERP-native role** via `user.user_metadata.erp_role` or
   `noctus_role`. Allowed set: `{"platform_admin", "admin", "owner"}`.
3. Otherwise → `HTTPException(403, "Admin privileges required for the
   Vista showcase")`.

This is the v1 LGPD mitigation — Vista carries personal data (CPFs,
phones, addresses on the `/clientes/*` family) and full read access
stays admin-only until proper consent gating lands.

---

## 6. Per-tenant calibration — current state vs design intent

> **Honesty section.** The Phase 4.5 failure (the deployed UI showed
> `[502] Vista respondeu erro 400` because the smoke probe never sent the
> full field bundle) established the **design intent** that any
> Vista-talking surface must run a probe routine and cache per-tenant safe
> field sets — different tenant keys have different per-field permissions,
> and hardcoding the public-doc field set is the wrong move.
>
> **Current adapter state — calibration is NOT runtime-probed.** The field
> sets `IMOVEL_LIST_FIELDS`, `IMOVEL_DETAIL_FIELDS`, `USUARIO_FIELDS`,
> `AGENCIA_FIELDS`, `CONTEUDO_FIELDS` (`vista_showcase_service.py:58-85`)
> are MODULE-LEVEL CONSTANTS calibrated once on 2026-05-02 against the
> `oneconsu-rest.vistahost.com.br` tenant. A different tenant key with
> different per-field permissions WILL hit `VistaFieldNotAvailable` on the
> first request. The router's 422 surface (§5.5) makes that recoverable
> but does NOT auto-correct the constants.
>
> **The `VistaClient.probe()` method exists** (`client.py:247-270`) but
> is used only by the Diagnóstico tab health check (§5.3) — it sends
> `["Codigo"]` only and learns nothing about which other fields work.
>
> **Status (2026-05-03):** Phase 1 of the in-repo Vista MCP server
> (`mcp/vista/`) ships the calibration routine described below. It runs
> lazily on first call to any imoveis/usuarios/agencias tool, caches per
> process, and is inspectable via `vista.diagnostics.show_calibrated_fields`.
> The showcase adapter still uses hardcoded constants — see §8 changelog
> 2026-05-03 for the architectural absorb-to-seed-lib path (gated on
> `mcp-server-expansion` substrate).
>
> **Implication for the MCP server.** Phase 0/1 of the in-repo Vista MCP
> server (NOW BUILT — see `mcp/vista/calibration.py`) ships the actual
> per-tenant calibration routine. Algorithm:
>
> 1. At first call (or boot), send a "discovery probe" per endpoint
>    family that requests the **public-doc full field set** plus a
>    safety bracket of NoctusAI-known fields.
> 2. On 400, parse the rejected field from the body, drop it, retry.
>    Repeat until the request succeeds (or the field count hits a
>    floor of `["Codigo"]`).
> 3. Cache the resulting safe field set per tenant key. TTL discussion
>    is open — recommend "until restart" for v1; tenant key rotation is
>    rare enough that explicit re-probe on key change is fine.
> 4. Surface the calibrated set as MCP-readable metadata so a host
>    operator can inspect what the server discovered.
>
> Until that lands, an MCP that imports the showcase adapter inherits
> its hardcoded constants — fine for `oneconsu-rest`, broken for any
> tenant with a different permission split.

---

## 6a. High-level adapter layer + real-estate domain (consume side)

> Added 2026-05-20 (the vista seed-lift; social-wiring is the first consumer). Composes on top of §5's low-level `VistaClient` to ship a thin product-facing surface the YouTube upload pipeline (and any future real-estate-shaped consumer) uses without re-implementing the Vista REST handshake.

### Adapter surface — `noctusai_lib.integrations.vista`

```python
from noctusai_lib.integrations.vista import (
    VistaCRMAdapter,        # Protocol — async get_property(code) -> PropertyData | None
    FakeVistaAdapter,       # in-memory; dev/test default
    VistaRESTAdapter,       # Real; wraps the Vista REST `/imoveis/detalhes` endpoint
    get_vista_adapter,      # factory: base_url/api_key/fake → adapter
    VistaError,             # transport / auth / 5xx
    VistaNotConfigured,     # aliased to VistaConfigError from §5 client.py
    PropertyData,           # re-exported from domain.real_estate for ergonomics
)
```

Factory contract:

```python
get_vista_adapter(
    *,
    base_url: str | None,
    api_key:  str | None,
    fake:     bool = False,
) -> VistaCRMAdapter
```

- `fake=True` → `FakeVistaAdapter` (constructor takes `dict[code, PropertyData]`).
- `base_url+api_key both set + fake=False` → `VistaRESTAdapter`.
- `base_url or api_key empty + fake=False` → raises `VistaNotConfigured`.

### Domain surface — `noctusai_lib.domain.real_estate`

Pure logic; no IO. The YT metadata shape is real-estate-specific (could come from any CRM, not just Vista) — sits in `domain/`, not `integrations/`.

```python
from noctusai_lib.domain.real_estate import (
    PropertyData,              # @dataclass(frozen=True) — title/address/price/bedrooms/area_sqm/description/…
    build_youtube_metadata,    # (prop, code) → {title, description, tags}
    validate_product_code,     # (code) -> bool — ONE\d+ pattern check
)
```

`build_youtube_metadata` output shape:

- `title`: `f"{product_code} — {prop.title}"[:100]` (YT title cap honored)
- `description`: multi-line with 📍/💰/🛏️/📐 emoji block + full property description, capped at 5000 chars
- `tags`: `[product_code, address, "imóvel", "real estate", "imobiliária"]`

### Consume recipe (social-wiring is the first consumer)

```python
# whatsapp_intake_service.py / routers/upload.py / any consumer
from noctusai_lib.integrations.vista import (
    VistaRESTAdapter as CRMService,           # alias keeps caller-side naming stable
    VistaError as CRMServiceError,
    VistaNotConfigured as CRMNotConfigured,
)
from noctusai_lib.domain.real_estate import (
    PropertyData,
    build_youtube_metadata,
    validate_product_code,
)

# Construct + call:
crm = CRMService(base_url=settings.crm_base_url, api_key=settings.crm_api_key)
prop = await crm.get_property("ONE10010")
if prop is not None:
    metadata = build_youtube_metadata(prop, "ONE10010")
    # → metadata["title"], metadata["description"], metadata["tags"]
```

### Composition vs §5 low-level client

The new adapter and §5's `VistaClient` co-exist. The adapter is consumer-facing; the client is endpoint-level. Today the adapter re-implements the `/imoveis/detalhes` HTTP call (byte-for-byte port of the original `products/social-wiring/.../crm_service.py`). **Triage:** [R] refactor — at N=2 (next consumer joins) the adapter should compose `VistaClient.detalhes_imovel(...)` + `vista_imovel_detalhes_to_showcase` + a small showcase→PropertyData mapper, eliminating the duplicated httpx code path. Tracked as a follow-up; not blocking.

### What's deliberately NOT here

- **MCP exposure** — §7 covers the future MCP server design; this adapter is library-only.
- **Per-tenant calibration** — §6 is the pre-existing gap; the adapter inherits the same constants.
- **Other CRMs / a `RealEstateCRMAdapter` superclass** — N=1 (Vista only). If a second CRM appears, refactor at that point per the recurrence rule.

---

## 6b. Julia catalog map — Vista LIVE (julia-v3, 2026-11-03)

> Julia's listing tools (`buscar_imoveis`, `imovel_campanha`, `detalhes_imovel`) can read Vista live instead of the `imoveis` mirror. The source is **per org** (`social_wiring.julia_catalogo_config.fonte`, migration 314; `GET|PUT /api/julia/catalogo-fonte`, org admin; a missing row = `espelho`). Code: SW `app/services/julia_catalogo_service.py` (`CatalogoImoveis` seam: `EspelhoCatalogo` / `VistaCatalogo`) over the seed `VistaCRMAdapter.search_imoveis` (Fake + Real; `§ 6a`). `consultar_empreendimento` still reads the mirror (`NOC-REMEDIATE[julia-empreendimento-vista-live]`).

**New seed method.** `search_imoveis(*, filter_, order, max_results=200, with_detalhes=False) -> ImovelPage` — a filtered catalog read: page 1 reports `total`/`paginas`, the remaining pages (50 each, the server cap) are fetched concurrently (4 at a time) up to `max_results`; `with_detalhes` adds one `detalhes` call per imóvel (the ONLY source of `Caracteristicas`; a single failure is logged and that imóvel is yielded listar-only). A 404/empty match is an empty page; any other failure raises.

**Tool arg → Vista `filter`** (server-side narrowing only; `julia_busca_imoveis` re-applies every rule in Python):

| Tool arg | Vista `filter` |
|---|---|
| `operacao` compra / aluguel | `Status` in `["Venda","Venda e Aluguel"]` / `["Aluguel","Venda e Aluguel"]` |
| (always) | `ExibirNoSite = "Sim"` (+ a Python published check) |
| `preco_min` / `preco_max` | `ValorVenda` / `ValorLocacao`: the widest widening band (−15% … +20%) as `[lo, hi]`; one-sided → `[">=", lo]` / `["<=", hi]` |
| `quartos_min` | `Dormitorios` `[">=", quartos_min − 1]` (the tipologia widening lowers it by one); 0 → not sent |
| `vagas_min` | `Vagas` `[">=", n]` |
| `cidade` | `Cidade` `["like", "%cidade%"]` (the tenant has `Embu das Artes` / `Embu Das Artes`) |
| `bairro` / `bairros` | `Bairro` `["like", "%bairro%"]`, **one query per region** (≤ 3 regions; more → not sent). The Python match (bairro OR empreendimento, accent/case-folded) decides |
| `tipo` | **not sent** — `Categoria` is matched by stem in Python (`casa` also takes `Casa em Condomínio`; the tipologia widening drops it) |
| `excluir_codigos` | **not sent** — applied in Python (a `["!=", x]` filter holds one value) |
| `similar_a` | `imoveis/listar` (`Codigo`) + `imoveis/detalhes` of the reference (`get_imovel`); bairro / price band derived as for the mirror |
| ordering | `order = {"DataAtualizacao": "desc"}`; at most 500 candidates (60 when the lead asked for features — see below) |

**Features cost a call each.** `Caracteristicas` exist only on `detalhes`. When the lead asked for items (`itens_essenciais` / `itens_desejaveis` / `caracteristicas`) the candidates are enriched (cap 60, so `restantes_estimados` is a lower bound); otherwise only the ≤ 5 returned listings are enriched for the card's `destaques`.

**Vista field → `_item` key** (the mirror's column names are the common row shape):

| Vista field | row key | `_item` / detalhes key |
|---|---|---|
| `Codigo` | `codigo` | `codigo` |
| `TituloSite` | `titulo` | `titulo` (fallback `Categoria`) |
| `Categoria` | `categoria` | `tipo` |
| `Status` / `FinalidadeStatus` | `status` / `finalidades` | operation gate |
| `Bairro` / `Cidade` / `UF` | `bairro` / `cidade` / `uf` | `bairro`, `cidade` |
| `Empreendimento` | `empreendimento` | `condominio` |
| `ValorVenda` / `ValorLocacao` | `valor_venda` / `valor_locacao` | `preco`, `preco_venda`, `preco_aluguel` |
| `ValorCondominio` / `ValorIptu` | `valor_condominio` / `valor_iptu` | `valor_condominio`, `valor_iptu` (IPTU in `detalhes_imovel` only if the org opted in) |
| `Dormitorios` / `Suites` / `Vagas` | same | `quartos`, `suites`, `vagas` |
| `AreaPrivativa` (else `AreaTotal`) | `area_privativa` / `area_total` | `area_m2` |
| `Caracteristicas` | `caracteristicas` | `destaques` (≤ 3) |
| `DescricaoWeb` | `descricao_web` | `descricao` (detalhes) |
| `Endereco` / `Numero` | `logradouro` / `numero` | `endereco` (only when the org opted into the full address) |
| `Pavimentos` | `pavimentos` | `terreo_sem_escadas` check |
| `DataAtualizacao` | `data_atualizacao` | owner-confirmation freshness |
| `ExibirNoSite` | `exibir_no_site` | published gate |

**Privacy allow-list.** The row is rebuilt field by field (`linha_de_imovel`); `Corretor`, `Observacoes`, `Chave`, `Matricula`, `InscricaoMunicipal`, the proprietário relation and `vista_raw` are never copied. Same as the mirror's `COLUNAS`.

**Links.** Unchanged: the org's `link_imovel` template (Meu negócio › Perfil do WhatsApp), default `{site}/imovel/{codigo}`.

**Owner-confirmed price/status** (`julia_proprietarios_contatos`) still overrides Vista's value, with provenance, exactly as for the mirror.

**Error semantics.** Any Vista failure (not configured, 401/permission, per-field 400, 5xx, timeout, malformed payload) is the tool error `catalogo_indisponivel` (HTTP 503 `{"error": {"code": "catalogo_indisponivel"}}`); it is logged by type and **never** falls back to the mirror (a stale answer that looks fresh is worse than an honest "unavailable"). An empty match is a normal empty result; an unpublished / unknown code is `encontrado: false` (detalhes) or `[]` (campanha).

**Credentials.** Per org, from the encrypted `CredentialStore` (§ 1) — `VistaCatalogo` builds its adapter with `vista_credenciais.adapter_da_org(org_id)`; an org with no record gets `catalogo_indisponivel`. (`NOC-REMEDIATE[vista-key-per-org]` is resolved.)

**Live verification status.** Filter operators (`Status` list, ranges, `[">=", n]`, `like`) are the ones §2 documents; `Bairro like` and the multi-value `Status` list were NOT re-probed live for this feature (the 2026-11-03 attempt returned empty pages for every filter incl. a bare listing, and the follow-up probe was blocked) — re-probe (a read-only `imoveis/listar` with each filter) before the One org is flipped to `vista`.

---

## 6c. The imóveis mirror when `listar` is silent — per-code refresh, schedule, divergences (2026-11-03/04)

> **Outage.** `/imoveis/listar` answers "A pesquisa não retornou resultados" to EVERY request since the 2026-10-23 sync (Vista-side; reported by the owner). Still working: `/imoveis/detalhes?imovel=CODE`, `/imoveis/destaques` (≤ 17 codes), `listar` on clientes / proprietários / agenda. No bulk alternative exists (`listarConteudo` refuses a code filter; `/proprietarios/listar` rejects every `imoveis` relation field with 400). The mirror `social_wiring.imoveis` is therefore kept current CODE BY CODE.

**Refresh run** (`imoveis_atualizacao_service.executar`, one row per run in `imoveis_sync_execucoes`, migration 316; single flight per org = DB lease `imoveis_vista_sync:<org>` + the `em_andamento` row):

1. `modo=auto` (scheduler, "Atualizar agora"): `listar` first (`ImovelSyncService.sync`). If it is empty while the mirror has rows → `status=listar_vazio` **and the registry sweep is REFUSED** (it would mark the whole catalog removed; logged at ERROR) → fall back to the per-code refresh. The report records which path ran; the first such run of a day raises ONE in-app notice to the org admins ("Vista não está listando imóveis — atualização feita imóvel a imóvel"). The day `listar` answers again the auto path uses it (≈ total/50 calls) and the walk stops by itself.
2. **Per-code refresh** (`ImovelSyncService.sync_detalhes`): seed `adapter.refresh_imovel(code)` = ONE detalhes call (no listar; the detail-field calibration is done with the code itself), mapped through the same `vista_to_imovel` + `_imovel_to_row` + upsert as the listar path (a test pins both paths build the same row; listar-only fields `foto_destaque`/`banheiro_social`/`codigo_imobiliaria` keep the mirror's value). Concurrency 4, the `vista` rate-limit bucket. A code whose detalhes `DataAtualizacao` equals the mirror's is only touched (`sincronizado_em`).
3. **Tiers.** Every run: the *vitrine* (mirror Status Venda/Aluguel/Venda e Aluguel, not hidden, not delisted in the registry) + discovery. Once per `imoveis_sync_resto_intervalo_s` (default 86400): also the rest (sold / suspended / hidden / removed, so a come-back is noticed) — scope `todos`.
4. **Gone / unpublished.** `VistaNotFound` (detalhes `[]`) or `VistaRecordUnpublished` (the stub keeps `Corretor`) → marked removed in `imovel_registry` the way the sweep does (`ativo_no_vista=false`, `delistado_em`, `snap_*`); unpublished also sets `imoveis.exibir_no_site=false`. **Never deletes.** A transport error is a reported failure, never a removal. Circuit breaker: more than max(50, 20 %) of the walked codes "removed" → `status=removidos_excessivos`, nothing marked.
5. **Discovery of NEW listings** (named seams, `imoveis_descoberta`): `por_destaques` (`/imoveis/destaques`) and `por_sonda` — a forward probe above the highest known numeric suffix of each prefix (`ONE#####`, `CA####`, `AP####`…), stopping after `imoveis_sonda_max_falhas` (default 40) CONSECUTIVE misses per prefix. Code gaps in the real mirror could not be measured from this branch (no read access to the production mirror from the build environment): 40 is a conservative upper bound for sequential issuing; **measure the real hole widths (`SELECT prefix, max gap`) and tune the setting** — a hole wider than the setting is invisible until probed again.
6. **Report** (`GET /api/imoveis/sync/ultimo`, the list page's "Última atualização do Vista"): when, path (`listar`|`detalhes`), status, novos / atualizados / inalterados / removidos / falhas, **HTTP calls per kind** (`listar`, `detalhes`, `destaques`, `sonda`).

**Schedule.** Seed scheduler interval job `imoveis_vista_refresh`, every `imoveis_sync_intervalo_s` (default 7200 s), for every org that has a Vista credential in the DB (§ 1); misfire grace 1 h; startup catch-up for orgs older than one interval. API: `POST /api/imoveis/sync?modo=auto|listar|detalhes&escopo=vitrine|resto|todos` (org admin, 202, poll `ultimo`). MCP: `noctus.sw.imoveis_sync` (action status|run; run is a dry-run without `confirm=true`).

**Our data is an overlay.** The sync writes ONLY Vista columns of `imoveis` (`COLUNAS_VISTA`, enforced by `_assert_so_vista`) and the lifecycle columns of `imovel_registry`. Owned: `imovel_dados` (118…), `imovel_captacao` (226, `atualizar_manual`), the duplicate pairs, proprietário links, documents, `julia_proprietarios_contatos` (owner confirmations read through `julia_imovel_confirmado`), `imovel_notas`. No Vista column has a manual override on `imoveis` itself; precedence lives at read time (`imoveis_catalogo` unions Vista with manual captação rows; `julia_imovel_confirmado` lets a confirmation newer than Vista's `DataAtualizacao` win, always with provenance).

### Vista sync with history — TRANSITIONAL, removable (`vista_divergencias.py`, owner 2026-11-04)

> **Decision reversed (2026-11-04).** The first version only RECORDED a pending divergence for every difference and sent ONE WhatsApp digest per run to a chosen user (`destino_user_id`, hourly cap, in-app fallback). The owner reversed it: "no one receives the alert, we update our database to the Vista data and history gets an action register… in-app notification only. no whatsapp, no email." **Amended 2026-11-15 (owner, option 1): the WhatsApp digest of the approvals a run opens is KEPT** -- switchable per kind on the core Notificações page (`vista_divergencias`), sent to `vista_divergencias_config.destino_user_id`, hourly cap and in-app fallback unchanged; migration 349 does NOT drop `destino_user_id`.

During every refresh (either path) the sync handles each difference between Vista and what we hold (normalised: money, counts, accents/case/whitespace, CEP digits, UF; a side that is empty is not a difference). **Every case writes a row to `imovel_historico`** (migration 349, append-only: UPDATE/DELETE revoked; columns `origem` vista_sync|usuario|julia|sistema, `acao`, `campo`, `valor_anterior/novo`, `ator_user_id`, `conversa {id,url}`, `detalhe`, `conflito_id`):

| Case | What happens | History `acao` |
|---|---|---|
| A mirror column changed (`CAMPOS_ESPELHO`: status, exibir_no_site, categoria, condomínio/IPTU, áreas, dormitórios/suítes/vagas, address, empreendimento) | the upsert applies it, as always; the sync read the row before the upsert to know what changed. Prices are NOT repeated: migration 262's trigger already records them (`imovel_preco_historico`, timeline kind `preco`) | `campo_atualizado` |
| An OVERLAY field (captação, `imovel_dados` manual address / empreendimento / áreas) differs and is not owner-confirmed | **Vista wins**: captação gets Vista's value, an `imovel_dados` override is cleared so Vista shows through (`_escrever_nosso`) | `vista_prevaleceu` |
| An OWNER-CONFIRMED price/availability (`julia_imovel_confirmado`) differs, Julia CERTAIN + switch `vista_escrita_ativa` on + `PUT` permitted + field pushable (the two prices) | `PUT /imoveis/detalhes?imovel=<cod>` with `cadastro={"fields":{"ValorVenda":"850000"}}` sets Vista to our value AND writes the dated note (reason + conversation link) into `ObsVenda`/`ObsLocacao` in the same PUT; the history `detalhe` mirrors that line and `conversa` carries `{id,url}` | `enviado_ao_vista` (failure: `envio_vista_falhou` + the row below) |
| Owner-confirmed, otherwise (switch off / not permitted / unknown / not certain / availability / send failed) | **Vista wins** AND an approval opens: a PENDING `imovel_campo_conflitos` row (`origem_proposto='vista_sync'`, our value in `valor_anterior`, Vista's in `valor_proposto`, the drift note + conversation link in `notas`); the owner's confirmation is cleared (Vista wins) but kept in the row; an in-app notice `imovel_aprovacao_pendente` goes to the admins | `vista_prevaleceu` + `aprovacao_pendente` |

`imovel_notas`, documents, owners and duplicates have no Vista counterpart and are never touched.

**"Julia certain" = an explicit, recorded owner confirmation**: the `julia_proprietarios_contatos` row carries `confirmado_at` (and the confirmed value); `julia_proprietarios_service.confirmar` only stores one after the owner answered a Cloud template and not when opted out. There is no finer confidence signal in the data, so nothing weaker counts. The confirmation must also be newer than Vista's own `DataAtualizacao` (`julia_imovel_confirmado`). A value already sent in the last 24 h is not sent again while Vista has not reflected it.

**Switches** (`vista_divergencias_config`, per org, missing row = OFF; the One org is seeded `ativa` ON by 317): `ativa` (keep the imóveis in line with Vista) and `vista_escrita_ativa` (**default OFF**, the owner's "edit Vista" switch; "Em validação — mantenha desligado até a Julia estar em operação"). `GET /api/imoveis/divergencias/config` also returns `vista_escrita_disponivel`: a CACHED (15 min; 60 s when unknown), non-mutating probe — an empty `PUT /imoveis/detalhes` on the non-existent code `ZZNOCPROBE0`: "deve informar … cadastro" = permitted, "Permissão Negada" = denied, anything else = null. The key is never printed (every 401 body is redacted at the client boundary).

**`vista_escrita_ativa` gates the PRICES only, never the YouTube video** (owner 2026-12-11/15): the horizontal video published on YouTube is ALWAYS written to Vista by `imovel_video_youtube_service.definir` when the value did not come from Vista, through the seed `substituir_video_destaque` (`video_destaque.py`): ONE fresh detalhes read (`ObsVenda`, `VideoDestaque`, the `Video` relation), ONE `PUT /imoveis/detalhes` with the new link + a dated line naming the OLD video it replaces (`DD/MM/YY Julia informa via YouTube: vídeo antigo <old> substituído pelo novo vídeo <new>. <motivo>. (NoctusAI)` — the old video = the root field, else the relation's featured entry, else its first), then the relation write (contract + read-back proof: § Video relation, above). `remover_video_destaque` undoes a mis-attributed video: clears `VideoDestaque` (only while it still holds that video) or restores the previous link, hides the wrong relation entry, notes why.

**Note encoding — Latin-1, never `?` (2026-12-15, ONE8048).** Vista stores `ObsVenda` / `Observacoes` as Latin-1: our `→` and `—` came back as `?`, while accented Portuguese letters survive (Vista's own replies carry `Permissão` / `Você`). `observacoes.texto_seguro_vista` transliterates the symbols Latin-1 lacks (`→` -> `->`, `—` -> `-`, curly quotes, `…`) and drops the rest (emoji); every note line goes through it.

**The send outcome** (`vista: {status, detalhe}` on every result): `enviado` | `falhou_transitorio` (5xx / timeout / connection / 429: retried by the job `imovel_video_youtube.reenviar_vista`, 2/10/60 min, max 3) | `falhou_permanente` (4xx — Vista's own message, key masked; `A edição deste cadastro gera duplicidade. Campos de duplicidade: …` names the record Vista returns (`{'Codigo': …}`) with its status read from Vista, else the probable duplicates from our catalog's address match — and since 2026-12-16 a duplicity refusal of the ROOT PUT alone is `enviado` with a partial detail when the `Video` relation landed (`Lista de vídeos do Vista atualizada; campo VideoDestaque … recusado … por duplicidade com CA0437 (suspenso, fora do site)`, owner notified), `falhou_permanente` only when both failed; `VistaRecordUnpublished` = the listing is not published (`ExibirNoSite = Nao`, ONE11120) and Vista refuses edits to it; retries exhausted) | `nao_aplicavel` (from Vista, or no credential). History `enviado_ao_vista` / `envio_vista_reagendado` / `envio_vista_falhou` / `envio_vista_ignorado`; a permanent failure notifies the owner, never raised. A video set but never sent — or sent by an older code that wrote only `VideoDestaque` (ONE8048, 2026-12-14) — is brought in step by `reenviar_ao_vista` — `POST /api/imoveis/videos-youtube/reenviar-vista` (platform tier, dry run by default) / MCP `noctus.sw.imovel_video_youtube_reenviar` (`confirm=True` sends). **"Already sent" is decided by READING Vista (2026-12-16)**, never by our history alone: the seed `verificar_video_destaque` (`video_destaque.diferencas_video`) says in step = `VideoDestaque` holds the link AND its `Video` relation entry is featured + shown AND no other entry is featured or shown (ids compared, never raw strings: the relation holds the bare id). Out of step => `realinhar_video_destaque` re-applies the whole contract (every other link not yet in `ObsVenda` noted once — a link already in the note is never noted twice —, the others demoted+hidden, the current one promoted (`destacar_video_imovel`, `PUT ...&codigo_video=<entry Codigo>` `{Destaque: Sim, ExibirNoSite: Sim}`, confirmed by read-back) or added, `VideoDestaque` re-set); the dry run answers `enviaria` + `diferencas`. Vista unreadable => the history decides and `leitura_vista` says why. `substituir_video_destaque` (the `definir` path) also hides every other featured/shown entry since 2026-12-16.

**API** (org-scoped; writes admin-only; strict 401/403): `GET|PUT /api/imoveis/divergencias/config` `{ativa?, vista_escrita_ativa?}` · `GET /api/imoveis/{codigo}/divergencias` · `POST …/{id}/resolver {escolha: aprovar|recusar}` (`aprovar` = push our value when the switch is on and the PUT is permitted, else record "atualizar manualmente no Vista" and keep the link; `recusar` = keep Vista; both write `aprovacao_decidida`; the first version's `vista|nosso|manual` still resolve its old rows) · `GET /api/imoveis/{codigo}/historico?cursor=&limit=` — built with the SEED card_hub timeline engine (`noctusai_lib.domain.card_hub.timeline.get_timeline` + a `CardHubConfig` for entity `imovel`), kinds `vista` / `aprovacao` / `vista_envio` / `alteracao` (from `imovel_historico`), `preco` (`imovel_preco_historico`), `nota` (`imovel_notas`).

**Notices** (operational class, in-app only, org owners + admins; `KB § PATTERNS/backend/notifications.md`): ONE `imoveis_vista_sincronizado` per run when Vista changed ≥ 1 imóvel ("Vista atualizou N imóveis (M campos)", link `/imoveis`) and one `imovel_aprovacao_pendente` per approval opened (link `/imoveis/<codigo>`). Never e-mail. WhatsApp is only the switchable approvals digest above — any other WhatsApp/e-mail needs an explicit owner decision per event.

**Open markers:** `NOC-REMEDIATE[vista-mcp-escrita-motivo-nota]` (the MCP photos/leads write tools), `NOC-REMEDIATE[vista-escrita-disponibilidade]` (availability is not pushed: the tenant's `Status` vocabulary for sold/suspended is unproven), `NOC-REMEDIATE[notificacoes-destinatarios-seed]` (recipients come from `julia_notificacoes_service.admins_da_org` until the seed helper lands), `NOC-REMEDIATE[imovel-historico-alteracao-usuario]` (a user's own edit of captação/`imovel_dados` does not write `alteracao` yet).

**Removal recipe** (`NOC-REMEDIATE[transicao-vista-divergencias]`): delete `app/services/vista_divergencias.py`, `app/routers/imovel_divergencias_router.py` (+ its registration in `main.py`) and their tests; in `imoveis_service.py` drop the `self._div` field, `_div_antes` / `_divergencias` / `_fechar_divergencias` and their call lines plus the `divergencias_*` / `vista_*` report fields; in `imoveis_atualizacao_service.py` drop `_avisos_da_sincronizacao`; in `divergencia_resolucao.py` drop `ORIGENS_DECISAO_HUMANA` and its early return, and the two `ORIGENS_DECISAO_HUMANA` lines in `imovel_hub/campos_extraidos_service.py`; add a migration that drops `vista_divergencias_config` and `imovel_campo_conflitos.notas` and deletes the rows with `origem_proposto='vista_sync'`. KEEP `imovel_historico` and `imovel_historico_service` (the imóvel Histórico card outlives the Vista mirror). The FE side is the Settings › Vista card switches and the imóvel "Histórico" card.

---

## 6d. social-wiring -> Vista: the outbound leg (`modules/vista_saida`, 2026-12-14; validation mode 2026-12-21)

Owner goal (2026-12-14): the team works in social-wiring or the assistant, social-wiring is where data lives, and it keeps Vista up to
date until the agency leaves it.

🔴 **Owner 2026-12-21: nothing is sent yet.** Laís and the Senseys campaigns already create the records in Vista; a third writer would collide with
them. First our side is validated (does every lead reach us, and is it the same one Vista has?); taking over the sending is a later, separate
decision of the owner. The switch stays `desligada`, and the sender itself refuses unless it is `ligada`. **This leg has never written to a real Vista.**

- **Switch** `vista_saida_config.modo`, per org, owner only: `desligada` (default) / `simulacao` / `ligada`. It governs PEOPLE only.
  `vista_divergencias_config.vista_escrita_ativa` keeps governing the imóvel writes (prices, YouTube). The queue refuses imóvel operations, so
  the two can never disagree about one record.
- **What goes:** `CAMPOS_EXPORTAVEIS` (name, phone, e-mail, birth date, marital status, profession, address), next to the inbound allowlist.
  Never CPF, RG, documents or financial data. And a new lead, as `cliente.criar`.
- **Capture.** Clients: a trigger on `clientes` (migration 429), so every screen and the document reading are covered, in the change's own transaction.
  Leads: `registro.registrar_lead(porta=)` at four doors: `digitado`, `venda` (a buyer registered in a sale, who may have no channel), `meta`, `julia`. A bulk
  backfill and a lead from before the switch (`modo_desde`) are not captured. A lead closed for a missing field is taken up again when it is filled in.
- **Not sent, with the reason recorded:** a value that came from Vista, one of unknown origin, a cleared field, a client with no Vista link, a lead
  from a portal or the site (Vista already receives those), a lead with no channel, name or phone, a lead born in Vista
  (`leads.external_source='vista'`; also left out of the comparison below).
- **Simulation** records per lead the route, the field names, the target broker and where `Interesse` came from (`vista_saida_mudancas.detalhe`).
- **Read-only comparison** (`comparacao.py`; owner button, `POST /api/vista-saida/comparacao`, MCP `noctus.sw.vista_saida_comparar`, daily job for orgs not
  `desligada`): for each lead we would send, does Vista have that person, who created it, on which broker, same imóvel, how many minutes apart. It works with
  the switch off and writes only our fact log. Minutes exist only when Vista has a history entry (§ 4.9): not for Senseys leads.
  First read-only rehearsal on real leads (2026-12-21, 40 of the last 7 days, nothing stored): 34 already in Vista, 4 under another name, 2 missing; source label Senseys on 37.
- **A new lead, when the switch is on:** create → read back → name the org's default broker (`corretor_padrao_vista`) → read back. The broker needs `POST /lead`,
  so it is sent only when no other client shares the last 8 digits; otherwise the fact says `nao_confirmado` and why.
- **Vista already had the phone:** linked only when the whole phone and the name match what the record holds; otherwise a person says whether it is the same
  person. Either way its brokers and source are not touched (`corretor_existente='manter'`; any other policy is the owner's to decide).
- **Facts** `vista_saida_verificacoes` (migration 440, append-only; codes, labels and times, never a person's data): created / already there / in doubt / failed, and
  the broker's outcome. A delivery that stops, or a broker not confirmed, notifies the org's owners and admins in the app.
- **Compare before writing** (client edits): Vista is read first. A value we never knew means somebody changed it there: nothing is written over it and a
  person decides. This is the **tech lead's default, not an owner answer**; the owner's "Vista wins" (2026-11-04) still governs changes that start in Vista.
  The address is decided whole.
- **Unknown outcome** (timeout, 5xx): a client edit is read back once, otherwise it stops for a person. A creation is sent again: Vista refuses the duplicate.
- **Inbound sync** leaves a field alone while our change to it waits.
- **The two imóvel prices still go by direct PUT.** `enviar_ao_vista`'s callers use the answer at once (the history row, the approval it opens,
  "Vista wins" in the same run); a queue would change that behaviour and that history.

**Still unproven before a first real org is `ligada`:** `cadastro` in the body on `/clientes/detalhes` and `/lead`; the marital status labels other than "Casado";
that `Observacoes` is the note the team sees.

## 6e. Vista -> social-wiring: leads that are born in Vista (`leads/services/vista_leads_leitura.py`, 2026-12-21)

Read-only, off by default per org. `list_clientes(filter_={"DataCadastro": [">=", d]}, order={"Codigo": "desc"})`: order by `Codigo`, because
ordering by `DataCadastro` repeats rows across pages (47 of 50 measured). `DataCadastro` is a date, so the window overlaps and clients are
skipped by code. Contract: `products/social-wiring/projects/ad-lead-intake-CONTRACT.md` § 9.

**A client who returns keeps the old `DataCadastro`**, so since 2026-12-22 each run makes a SECOND read of the same window (migration 444,
contract § 9 "Returns"): `list_clientes(fields=[..., {"historicos": ["Data", "Hora", "Assunto", "VeiculodeCaptacao", "Referenciaimovel"]}],
filter_={"historicos": {"Data": [">=", d], "Assunto": "Novo atendimento"}}, order={"Codigo": "desc"})`. Each (client, entry date) after the
registration day is one lead (`Codigo@YYYY-MM-DD`). How Vista answers it (measured 2026-12-22, read-only, counts only):

- It pages one row PER ENTRY and merges a client's entries inside the page (`total` 96 rows -> 31 clients on page 1 of 3 days), so a client's
  entries can span two pages: the reader joins them by entry `Codigo`. The relation comes back holding ONLY the matching entries.
- `Assunto` matches case-insensitively ("Novo Atendimento" came back). The entry has no broker field (`/clientes/listarcampos` -> `historicos`:
  Data, Hora, Assunto, Pendente, Texto, Codigoimovel, Referenciaimovel, VeiculodeCaptacao, Imovel, DataRetorno, Aceitacao, Lead, ValorProposta,
  MotivoLost, Statusvisita): the broker is the client's.
- Run through the shipped reader (`_ler_janela` + `retornos_de`), window of 8 days (from 2026-12-14): 138 new clients (3 pages) and 119 clients
  with a "Novo atendimento" (6 pages); 101 returns (client, day) from 90 clients; 48 days were the registration itself (not returns); 35 returns
  had no channel on the entry and took the client's label; by channel senseys 41, imovel-web 24, zap 17, whatsapp 13, instagram 2, e-mail 1,
  site 1, indicação 1, none 1. Window of 3 days: 34 returns from 30 clients, 2 + 2 pages. Of the Senseys returns, how many are already here as a
  Meta lead is decided by the run (not measured here: no database read).
- `FakeVistaAdapter.list_clientes` models the relation filter (one entry matching every condition; only those entries returned).

Measured before (2026-12-21):

- `/clientes/listar` ACCEPTS a filter on the history relation: `{"historicos": {"Data": [">=", d], "Assunto": "Novo atendimento"}}`. For 8
  days: 244 clients, 122 of them registered before the window. Same cost as the reading itself (about 3 more pages for 8 days).
- The entry carries `Data` and `Hora`, but `VeiculodeCaptacao` was empty in 34 of the 42 entries read: the channel of a return is mostly unknown.
- `/negocios/listar` is weaker: 70 deals since 07/12 against 16 of old clients; most returns open no new deal.
- Not proven: that the two conditions on `historicos` are matched on the SAME entry (38 of 43 clients read had one that satisfies both). The reader
  re-checks every entry (date in the window AND the subject), so a client matched across two entries yields no return, only a read.

## 7. Future MCP design notes

When an in-repo MCP server is built (or the external-environment one
ships):

1. **Tool surface.** One tool per row in §4 marked ✅ or 🔒 (the 🔒 ones still
   matter — different tenants have permission). Skip ❓ rows until probed.
2. **Auth as MCP secret.** The MCP server reads a per-tenant API key from its
   own config; do not propagate `VISTA_API_KEY` from this repo's `.env`.
3. **Re-use this document as the schema source.** The MCP can codegen tool
   schemas from §4 tables — every row's "ID param", method, path, and
   confirmed-field-set are sufficient to type the request/response.
4. **Error model.** Mirror the typed errors in §3 — the MCP host will see
   them as structured tool-error payloads, not raw 4xx text. Keep the
   catch-order rule (subclass before parent — see §3).
5. **Dict-keyed-by-id response shape** (§3) is unusual; the MCP wrapper
   should always normalize to `items: [...]` + `pagination: {...}` so the
   model never has to re-discover this.
6. **Live-probe gating.** Each MCP tool registers with a `probe_status`
   field — `live_probed | doc_only | referenced` — so a host operator can
   filter to only-known-good tools.
7. **Per-tenant calibration is mandatory at the MCP layer.** See §6 — the
   showcase adapter's hardcoded field sets are NOT a generic-tenant
   solution. The MCP must implement the discovery-probe routine before any
   production tool use.

---

## 8. Change log

### 2026-12-22 — returning clients become leads (§ 6e); the Fake filters on a relation

`vista_leads_leitura` reads the clients with a "Novo atendimento" history entry in its window too (one lead per client + date, migration 444).
`FakeVistaAdapter.list_clientes` gained the relation filter (`{"historicos": {...}}`): one entry matching every condition, the relation
returned with only those entries, text matched case-insensitively.

### 2026-12-21 — the tenant's own spec found; client creation is `POST /clientes/detalhes` (§ 4.9); the outbound leg enters validation (§ 6d)

Corrected: "creating a client stays `POST /lead`" (it merges into similar phones and overwrites the source), the create / update / photo rows of § 4.1 and § 4.2,
the listing counts. Seed: `criar_cliente`, `ficha_cliente`, form-body `cadastro` for the two personal-data routes, `cliente.criar` in the delivery handler.

### 2026-12-17 — `/imoveis/videos` read-after-write lag: bounded re-read + no duplicate POST (§ Video relation)

ONE8048: the entry a POST created was listed only on a later read, so the immediate read-back raised a false `VistaWriteNotApplied`
and retries could POST a duplicate. Read-backs now re-read with backoff (`RELEITURA_ESPERAS`, 9 s bound) — POST and the PUT key
fallback alike — and `cadastrar_video_imovel` never POSTs a video the relation already holds.

### 2026-12-14 — social-wiring consumes the outbox for clients and typed leads (§ 6d)

Protocol gained `get_cliente(codigo, fields=)` (an empty answer is `VistaNotFound`, never blank fields). `atualizar_cliente`, `atualizar_imovel` and
`anotar_imovel` now refuse the PUT when the read before it did not return the record or its note field: the PUT carries the whole note, so an empty
read used to replace the team's log with our one line. `vista_outbox_handler(retry_seguro=())` dead-letters a lead whose outcome is unknown.

### 2026-11-30 — outbox organ + the Vista delivery handler (one-agentic-ops §D)

Every Vista write now goes through the seed `outbox` organ (`noctusai_lib.domain.outbox`: idempotent enqueue, drain with jittered
backoff, `morta` dead letter, `retido` while the org's switch is off, `nao_suportado` -> the consumer's demand callback) and
`noctusai_lib.integrations.vista.outbox_handler.VistaDeliveryHandler`: `imoveis.atualizar` (PUT + dated ObsVenda/ObsLocacao),
`imoveis.fotos` (POST + a dated note; photos are NOT idempotent, a failed note after landed photos is a warning, never a re-send),
`lead.enviar`, `clientes.atualizar` (PUT /clientes/detalhes + dated `Observacoes`), `cliente.criar_via_lead` (no create route:
POST /lead, client code from the `/lead` echo, else a search by e-mail/phone); `agenda.*` is `nao_suportado`. An unknown outcome
(timeout/5xx) of a non-idempotent write is dead-lettered for a human, never blindly retried
(`NOC-REMEDIATE[outbox-vista-reconcile-read]`). New adapter writes: `enviar_lead`, `cadastrar_fotos_imovel`, `atualizar_cliente`,
`buscar_clientes`. Sandbox-only items listed in § 4.8 (client edit).

### 2026-11-04 — imóvel update route found (`PUT /imoveis/detalhes`), sync-with-history replaces the divergence digest

Live probe (non-mutating) fixed the write route (§ 4.8); the divergence mechanism became "Vista wins + history + approval" (§ 6c), with the owner's `vista_escrita_ativa` switch (default OFF) gating a PUT of owner-confirmed prices. The WhatsApp digest was first retired, then KEPT again 2026-11-15 (owner option 1; switchable in Notificações).

### 2026-10-26 — ✅ "Full access" grant LANDED on `…644c` + a large never-seen surface

Live probe 2026-10-26/27, non-mutating (GETs + empty POSTs):

- **Grants landed:** `/corretores/listar` 200 (new `{items,meta}` envelope,
  top-level `page`/`limit`, `fields` ignored); owner data 200; `/imoveis/fotos`
  write + `/clientes/anexos` write permitted; `/lead` still permitted. § 9 Tier 1
  is fully satisfied (3 of 3). §§ 4.2/4.5/4.7 current-state rows flipped; the
  prior text is kept as history.
- **Never-seen routes:** `listarcampos` on 5 families, `negocios`+`pipes`,
  `agenda`, `proprietarios`, `contratos`, `destaques`, `finalidades`, `status`,
  `reloadcache`, `vendas` (500) — § 4.6 rewritten, § 4.8 added.
- **🔴 Correction:** history is a field relation (`prontuarios`, `historicos`),
  not a route — 4th instance of "404 on a guessed name ≠ absent"; new rule:
  check `/<family>/listarcampos` first (§ 4.2).
- **Code (parallel slice):** `vista.corretores.list` envelope fix, 12 tool
  additions (§ 4.8), baselines re-graded. Stale before this probe:
  `VISTA_ENDPOINT_BASELINE`, `VISTA_WRITE_PERMISSION_BASELINE`, `_UNPROBED_KNOWN`.
- **Open:** `/contratos/listar` filter 500; `/vendas` 500; `/pipes/listar`
  empty with `filter.Empresa=1`; negocios `filter` unproven; `/agenda/detalhes`
  500 when `TipoAtividade` is requested; client `historicos` drops `Data`.
  (`/negocios` paging was settled 2026-10-27 — § 4.8.)
- **🔴 Client identity PII correction (2026-10-27):** `CPFCNPJ`/`RG`/
  `EmailResidencial`/`EnderecoResidencial` ARE readable on `/clientes` — the
  2026-08-21 "no CPF" finding probed guessed names (§ 4.2 retraction).

### 2026-09-16 — Vista's "grants resolved" NOT verified + write surface built

- **Re-probed after the owner's ticket:** photo write and owner data are still
  denied on `…644c` (§ 4.7 table). Nothing moved.
- **New:** `/lead` is **permitted** on our key; `/clientes/anexos` is denied.
  Found with the empty-POST probe, which works because Vista authorises
  before it validates (§ 4.7).
- **Lead contract derived** on the sandbox (§ 4.7).
- **Code:** `VistaClient.cadastrar_fotos_imovel` / `enviar_lead` /
  `probe_write_permission` (+ Fake parity, shared validators);
  `VistaMissingParameter` split out of the 401 path; 403 → `VistaPermissionDenied`;
  207 returned as a partial-success result. MCP: `vista.imoveis.add_photos`,
  `vista.leads.submit` (both behind `VISTA_MCP_ALLOW_WRITES`),
  `vista.diagnostics.probe_write_permissions`; `_client`/`_typed_error`
  lifted to `tools/_common.py` (was copied ×6).

### 2026-09-16 — 🔴 Silent-error fix: unpublished records answered `vista.imoveis.get` with an empty "success"

Reported live on the `oneconsu` tenant: `vista.imoveis.get` for `ONE8065`,
`ONE9615`, `ONE10194`, `AP0632`, `ONE7135`, `ONE8323`, `ONE9547` returned
`probe_status: "live_probed"` with a non-null but empty item (`codigo: ""`,
every scalar field null, only a nested `Corretor` populated) — a silent
error, not a typed failure. Root-caused (§ 4.1, new subsection) to
`ExibirNoSite=Nao` (unpublished) records: this API key's `/imoveis/listar`
grant is scoped to `ExibirNoSite="Sim"` only, and `/imoveis/detalhes`
answers 200-with-no-property-data instead of 404 for such a code. Fixed by
a new error-hierarchy leaf, `VistaRecordUnpublished`, raised from
`VistaClient.detalhes_imovel` (and mirrored in `FakeVistaClient` via a
shared guard) whenever a 200 body carries no `Codigo`. Hierarchy is now
8 classes, not 7. Consumers updated: `vista.imoveis.get` (MCP), the ERP
showcase router (`/api/vista-showcase/imoveis/{codigo}` → 404 with a
distinct message), and `VistaRESTAdapter.get_imovel` / `list_imovel_fotos`
(degrade to `None` / `[]`, same as `VistaNotFound`).

### 2026-08-21 — ✅ The Tier-1 grant LANDED (2 of 3) + live field map + delta sync solved

Vista replied that they had re-applied the endpoint permissions on key
`…644c` and cleared their system cache. Verified by probe, not by their word
(§ 7.0 of the project doc), in a fresh process as well as through the MCP:

- **`/clientes/listar` 401 → 200** (42,960 clients) and
  **`/clientes/detalhes` 401 → 200**. The § 4.2 gate is open.
- **`/corretores/listar` is still 401** — same key, same ticket, did not
  open. The ask is *partially* satisfied; § 4.5 carries the re-ask.
- **`/clientes/listarConteudo`'s raw-PHP crash is fixed** — it now returns a
  normal field-validation 400 (§ 4.2).
- **Live `clientes` field set mapped** — 11 of 32 candidates accepted,
  established from 400 error messages **without reading any client record**.
  The old guess was wrong in both directions; the seven omissions were the
  dangerous half, because calibration narrows and never widens (§ 4.2).
- **LGPD categories corrected** — *(🔴 the "no CPF/address/email" half was
  RETRACTED 2026-10-27: guessed field names; see § 4.2)* — no CPF/address/email on this tenant, but
  `DataNascimento`/`Sexo`/`EstadoCivil`/`Profissao`/`Celular` are returned.
  The intake must be re-done against the real list.
- **Delta sync solved for `/imoveis`** (§ 2) — `filter` on `DataAtualizacao`
  works in both operator and range form; no Vista request needed. It does
  **not** work for `/clientes`, which has no such field.
- **Two route names in § 4.2 were our own typos** — `/clientes/pesquisar`
  (never a documented Vista method) and `historicos` (published singular,
  `historico`). Re-probed under the published names: still 404. Generalised
  rule now in § 4.2: a 404 on a name you cannot cite in the vendor's docs is
  *untested*, not absent.
- **Code:** the endpoint baseline re-graded (`/clientes/*` → `live_probed`,
  so a future 401 reads as a ROLLBACK); `VistaFieldNotAvailable` now carries
  `.fields` and calibration drops the whole rejected set per pass —
  **13 HTTP round-trips → 2**, measured live, since Vista names every
  rejected field in one 400 and we only ever read the first; `.field` kept
  for the ERP router. Public-doc surface re-swept into
  `diagnostics._UNPROBED_KNOWN`.

### 2026-08-19 (later) — Third re-probe from a restarted session; probe count derived

The earlier entry's verdict was re-tested under the one condition it had not
yet been: a **restarted MCP session**, so nothing about the answer could be
blamed on a long-lived process holding old state. Same answer —
`clientes/listar`, `clientes/detalhes`, `corretores/listar` all 401 on key
`…644c`, and `imoveis/listar` + `usuarios/listar` still 200 in the same pass
(so the key itself is live; it is the per-method grant that is missing). The
401 body still echoes the API key verbatim, confirming the § 9 Tier-4 upstream
defect is unfixed on their side. **Tier 1 remains open.**

One drift found and fixed on contact: `vista.diagnostics.probe`'s tool
**description** still advertised "7 endpoints" while the seed-canonical
baseline had grown to 8. A hand-typed count against a derived source — the
same failure shape as `PROBE_ENDPOINTS` forking at N=2 (2026-08-05 entry), one
layer up. It mattered specifically because the 8th row **is** the grant
detector: a host LLM was told to expect a probe that does not include the row
it most needs. The count is now `len(VISTA_ENDPOINT_BASELINE)`, guarded by
`test_probe_descriptor_endpoint_count_matches_the_baseline` (verified red
against the pre-fix string).

### 2026-08-19 — Grant NOT landed (re-verified) + gated-surface refined to parity

**The status answer first.** Vista reportedly granted the § 9 Tier-1 ask. It
is **not in effect**: `clientes/listar`, `clientes/detalhes` and
`corretores/listar` all still return 401, confirmed twice — via
`vista.diagnostics.probe` and via raw HTTP in a fresh process using
well-formed `pesquisa` payloads (ruling out both the MCP module cache and a
malformed-request false negative). The full § 2.3 404 surface was re-swept
in the same pass: **nothing moved** — 13 families and 11 `clientes`
sub-routes still 404. Recorded per § 7.0: *verify by probe, not by their
word.*

**Two new pieces of endpoint evidence.** `/corretores/detalhes` and
`/corretores/listarConteudo` are ❌ 404 (never probed before) — so even a
granted `corretores/listar` buys the roster alone. And
`/clientes/listarConteudo` is the odd one out: it neither 401s nor 404s on a
bare GET, but answers a well-formed request with a raw PHP `in_array()`
crash. Documented in § 4.2 so its 400 is not misread as a partial grant.

**The gated half had rotted while waiting.** `clientes`/`corretores` were
stubs diverging from the ✅ families in ways that each lied to a caller, and
were fixed to parity:

| Defect | Consequence |
|---|---|
| `ListClientesInput` declared `page`/`page_size`; `listar_clientes` accepted neither | A host asking for page 2 silently got page 1 — a wrong answer delivered confidently. Both client helpers are now paginated + `showtotal`, clamped to the server's 50 cap. |
| `CLIENTE_CANDIDATE_FIELDS` declared, never referenced; call hardcoded `["Codigo","Nome"]` | Dead constant masquerading as configuration. Replaced by real `CANDIDATE_CLIENTE_FIELDS`/`CANDIDATE_CORRETOR_FIELDS` driven through the calibrator. |
| **A 401 cached the full un-narrowed candidate set as "safe fields"** | `VistaPermissionDenied` subclasses `VistaUpstreamError`, so the generic handler swallowed it and cached every candidate for the process lifetime. The day the grant lands, the first live call would ship that superset and 400 on the first unexposed field — recoverable only by restart. `_calibrate` now returns the floor **without caching** a denial, so the grant self-heals on the next call. |
| `/clientes/detalhes` had no tool despite being 🔒 401 (unlockable), not ❌ 404 | Half the Tier-1 ask was unreachable even if granted. Added `vista.clientes.get`; also added to the probe baseline so the grant is *detected*, not discovered by hand. |
| `FakeVistaClient` claimed signature parity with `VistaClient` in a docstring, enforced by nothing | The Fake kept the old signatures; a consumer passing `page=` would work live and `TypeError` in tests. Fake updated **and** a mechanical parity test added over all 8 client helpers. |

Tool surface 10 → 11. Gated tools now return `probe_status:
"permission_gated"` so a host LLM reads "ask Vista", not "retry". Regression
tests were each verified to go **red** against the pre-fix code.

### 2026-08-05 — Live re-probe (24 routes) + credential-echo fix + baseline seed-lift

Triggered by a capability audit ("what can we actually reach, and what would
we have to ask Vista for?"). Three findings, all fixed same-commit:

1. **🔴 Credential echo (§ 3).** Vista returns the API key **verbatim** in
   401 bodies, and httpx renders the `?key=` URL in transport errors. Both
   reached `VistaUpstreamError.body` / `str(exc)` and the MCP's
   `typed_error.message` — i.e. into agent context. This doc had called the
   token a "masked key hash", which is why it went unnoticed. Fixed by
   `redact_api_key` applied at both HTTP boundaries (`client.py` +
   `real.py`), with regression guards verified to go red without it.
   The ERP router was already clean (fixed strings, not `str(exc)`).
   **Open:** key rotation is a separate decision — it was exposed before
   2026-08-05.
2. **Endpoint-status drift (§ 4.2, § 4.5, § 4.6).** `/clientes/pesquisar`
   was recorded 🔒 but is ❌ 404; six ❓ client sub-routes confirmed ❌ 404;
   thirteen families confirmed ❌ 404. `/imoveis/fotos` is **405
   write-only**, not 404/`tier_gated`. Established the read-only
   405-vs-404 technique for mapping a write surface without issuing writes.
3. **`PROBE_ENDPOINTS` forked at N=2 (§ 5.3).** The same list was
   hand-copied into `mcp/vista/tools/diagnostics.py` and
   `vista_showcase_service.py`, and both carried the same two stale labels.
   Lifted to seed-canonical `VISTA_ENDPOINT_BASELINE`; both now consume it.
   The probe also gained `expected_http_status`/`as_expected`/`unexpected`,
   retiring a permanent false alarm on `/imoveis/listarConteudo`.

Live tenant numbers at probe time: **1,928 properties** (964 pages), 10
users, 1 agency. `Latitude`/`Longitude` are returned but empty on every row
(a data-entry gap at the agency, not an API gap).

Support-request content derived from this probe → § 9.

### 2026-05-20 — High-level adapter layer + real-estate domain (vista-seed-lift)

Lifted the social-wiring product-local `app/services/crm_service.py` into two seed modules:

1. `noctusai_lib.integrations.vista` — added the adapter layer (`VistaCRMAdapter` Protocol + `FakeVistaAdapter` + `VistaRESTAdapter` + `get_vista_adapter` factory) alongside the pre-existing `VistaClient` low-level surface. See §6a for the consume recipe.
2. `noctusai_lib.domain.real_estate` — new module ships `PropertyData` + `build_youtube_metadata` + `validate_product_code` (pure functions; the YT metadata shape is real-estate-specific, not Vista-specific).

Product-local `crm_service.py` deleted (zero local copy). All callers consume from seed. Live-validated against ONE10010 (Casa em Alphaville).

Follow-up filed: refactor `VistaRESTAdapter` to compose `VistaClient.detalhes_imovel(...)` at N=2 (DRY).

### Older entries

| Date | Change | By |
|---|---|---|
| 2026-05-02 | Initial authoring inside `products/erp-imobiliario/projects/vista-crm-wiring/VISTA-API.md` (the showcase project, since closed and folder deleted). Folded Phase 1 live-probe results, public-doc imoveis/clientes specs, and adapter contract into a single MCP-ready reference. | Claude Opus 4.7 |
| 2026-05-02 | **Re-calibrated `/imoveis/listar` and `/imoveis/detalhes` field sets after live failure.** UI showed `[502] Vista respondeu erro 400` because Phase 1's smoke probe never sent the full field bundle in one request. New live discovery: this tenant rejects `Estado`, `Banheiros`, `Foto`, `FotoPrincipal`, `Slug`, `PalavrasChave`, `CodigoImobiliaria` with HTTP 400. Replacements: `UF` (for `Estado`), `BanheiroSocial` (for `Banheiros`), `FotoDestaque` (for `Foto`). Also discovered: `Corretor` is returned as a dict keyed by corretor id (`{"103": {"...": "..."}, "104": {"...": "..."}}`), not a flat `{"Nome": "..."}` object. Adapter constants and normalizer updated; `/imoveis` router now catches `VistaFieldNotAvailable` explicitly (422) so the next field-permission drift surfaces clearly instead of as a generic 502. Verified end-to-end against live tenant: 1,783 properties, 10 users, 1 agency. | Claude Opus 4.7 |
| 2026-05-02 | Doc relocated from the now-deleted `products/erp-imobiliario/projects/vista-crm-wiring/` showcase project into `projects/vista-api-mcp/VISTA-API.md` (project-internal scope) when the showcase project closed. | Claude Opus 4.7 |
| 2026-05-03 | **Live re-probe (8 endpoints + 1 negative test) against `oneconsu-rest`.** All previously-known statuses still hold: `/imoveis/listar` ✅ 200 (1,783 properties, 595 pages at 3/page), `/imoveis/detalhes` ✅ 200 with full DETAIL field bundle, `/imoveis/listarConteudo` ✅ 200, `/usuarios/listar` ✅ 200 (10 rows — was wrongly documented as "16+"), `/agencias/listar` ✅ 200 (1 row, "ONE CONSULTORIA IMOBILIARIA"), `/clientes/listar` 🔒 401, `/corretores/listar` 🔒 401, `/imoveis/fotos` ❌ 404. Negative test: requesting `Estado` still returns 400. **New findings folded in:** error response envelope is uniformly `{"message", "status"}` (doc previously claimed `{"mensagem"}` — wrong key); 400 `message` field is an **array** in field-rejection cases; 404 has Symfony "No route found" shape; 401 embeds the masked key hash + path; `/imoveis/listar` returns `Corretor_Codigo` (flat broker-id copy) and `CodigoImobiliaria` (`null` here) **unrequested**; `/imoveis/listarConteudo` Status enum is exhaustively `["Aluguel", "Venda", "Venda e Aluguel"]`; Cidade enum has a casing-dup quirk (`Embu das Artes` ‖ `Embu Das Artes` both appear). | Claude Opus 4.7 |
| 2026-05-03 | **Adapter-implementation refresh — closed the gap between the doc and the showcase code.** Driven by user "evolve the API" intent. Concretely: (a) §1 added client-wiring details (lenient `__init__`, `configured` property, `DEFAULT_TIMEOUT_SECONDS=15.0`, `http_client` injection seam). (b) §2 noted client-side `quantidade` clamp and the showtotal-per-endpoint asymmetry. (c) §3 fixed `extract_items()` signature (was wrongly documented as taking `pagination_keys=...`; real signature is `(payload: dict) -> tuple[list[dict], dict]`); added `VistaError` base + corrected the inheritance picture (`VistaPermissionDenied`/`NotFound`/`FieldNotAvailable` are subclasses of `VistaUpstreamError`); added the catch-order rule with the exact router example. (d) §4.1 expanded `/imoveis/detalhes` quirks with the listing-prefetch + `{**listing, **detalhes}` merge orchestration; expanded `listarConteudo` with the `CONTEUDO_FIELDS` constant and the live enum content. (e) §5 full rewrite: corrected layout, added §5.1 (5 field-set constants), §5.2 (full normalizer field-mapping contract incl. type-coercion helpers + per-tenant fallback chains), §5.3 (diagnostic probe surface), §5.4 (audit-log payload schema with the actual `detalhes` dict structure), §5.5 (router HTTP status mapping with 401→403 and 400→422 rationales), §5.6 (admin-gating resolution order). (f) NEW §6: explicit honesty about per-tenant calibration — the showcase adapter does NOT implement runtime calibration; field sets are constants frozen 2026-05-02. Sketched the calibration routine the in-repo MCP server should ship in Phase 0. | Claude Opus 4.7 |
| 2026-05-03 | **Vista MCP server Phase 1 shipped — `mcp/vista/`.** Per user directive 2026-05-03 ("implement the mcp phase"). Shipped: (a) ported VistaClient + 7-class error hierarchy + extract_items + VistaCallResult into `mcp/vista/client.py` (recommendation β from PROJECT.md §7 Q3 — port now, absorb to seed-lib later when `mcp-server-expansion` substrate lands). (b) Ported the 4 normalizers + helpers into `mcp/vista/normalizers.py`. (c) Pydantic In/Out per tool in `mcp/vista/types.py`. (d) **NEW: per-tenant calibration routine** at `mcp/vista/calibration.py` — addresses the §6 gap; lazy probe-and-drop loop per endpoint family, cached per process. (e) 8 tools across 6 services using the `vista.<service>.<action>` dotted naming convention from `KB § PATTERNS/architect/mcp-tool-conventions.md`. (f) Hierarchical registration via `tools/__init__.py`. (g) MCP stdio server entry at `mcp/vista/server.py`. (h) 12 smoke tests at `mcp/vista/tests/test_smoke.py` (all pass). (i) README at `mcp/vista/README.md` documenting Phase 1 scope, known limitations, and the calibration routine. **Bug surfaced AND fixed during live verification:** the showcase adapter's `VistaFieldNotAvailable` detector used `"não está disponível" in body_text`, which silently failed because Vista's wire body uses JSON unicode escapes (`não está disponível`) — meaning Phase 4.5's 422 surface NEVER fired. Fixed in BOTH `mcp/vista/client.py` AND `products/erp-imobiliario/backend/app/integrations/vista/client.py` (parse-message-then-search; handles array-shaped messages too). Recurrence rule: this fix lives in two places now → triage time when the seed-lib absorption ships, this becomes a single helper. **Live verification:** `vista.imoveis.list` returned 1,783 properties with valor_venda correctly coerced; calibration dropped exactly the 7 known-bad fields (Estado, Banheiros, Foto, FotoPrincipal, Slug, PalavrasChave, CodigoImobiliaria) ending at 25 valid fields. **Phase 1 deferred (Phase 2-5 work):** keeper detector for guide↔adapter drift; full integration tests against live tenant; nested-sub-field calibration; per-endpoint probe sentinels (`/imoveis/listarConteudo` rejects the generic `["Codigo"]` probe — UX nit, not a functional bug). | Claude Opus 4.7 |
| 2026-05-03 | **Doc relocated to `KNOWLEDGE-BASE/CONTEXT/INTEGRATIONS/vista.md` (durable home).** Project folders (`projects/vista-api-mcp/`) are deleted at project close — the doc would be lost there. KB is the single durable source of truth: (a) the in-repo Vista MCP server build will reference this doc; (b) the portable repo-root `VISTA-API-MCP-GUIDE.md` is re-authored from this doc; (c) any future agent walking into Vista work cold starts here. New folder `KB/CONTEXT/INTEGRATIONS/` established as the namespace for vendor-integration references; INDEX.md updated. PROJECT.md `Related docs` line updated to point here. | Claude Opus 4.7 |

---

## 9. Support request to Vista — what to ask for, and why

> **Derived from the 2026-08-05 live probe (§ 4, § 8).** Ordered by cost to
> Vista, cheapest first, so the easy wins are not held hostage by the hard
> questions. Tier 1 is a config flag; Tier 2 is a question; Tier 3 depends
> on Tier 2's answer.
>
> **Ask per METHOD, not per resource.** Vista's authorization is
> method-scoped — the 401 body literally names `Método: clientes/listar`.
> A request phrased as "give us access to clients" is ambiguous; a request
> naming `clientes/listar` + `clientes/detalhes` is a one-line change on
> their side.

### Tier 1 — ✅ FULLY SATISFIED (2026-10-26)

> **2026-10-26: all three methods are 200 on `…644c`** (`corretores/listar`
> opened; owner data and photo/anexos writes were granted too — § 4.7, § 8).
> The table and status text below are the history of how it got there; do not
> re-ask. Still outstanding on their side: the credential-echo defect and key
> rotation (Tier 4).

| Method | Today | Why we need it |
|---|---|---|
| `clientes/listar` | ✅ **200** (granted 2026-08-21) | Client roster — the base for any CRM-side view |
| `clientes/detalhes` | ✅ **200** (granted 2026-08-21) | Per-client record |
| `corretores/listar` | ~~🔒 401~~ → ✅ **200** (2026-10-26) | Broker roster (partially substitutable — see § 4.5) |

These three are the **only** routes a permission grant can unlock; every
other gap below is a 404, where permission is not the blocker.

> **Status 2026-08-21 (history) — ✅ 2 of 3 granted; the tier stayed open on one.**
> Vista re-applied the permissions on key `…644c` and cleared their system
> cache; `clientes/listar` and `clientes/detalhes` now return 200, verified
> by live probe in a fresh process (§ 4.2). No key rotation was involved —
> the same `…644c` key works, which retires the whole "which key did they
> grant?" question that blocked this from 2026-08-05 to 2026-08-19.
>
> **`corretores/listar` did not open.** Asked in the same ticket, on the same
> key, granted the same day — so this is a per-method decision, not
> propagation lag. Re-ask naming *only* this method, quoting the live 401
> (**with our key redacted**) and noting that its two siblings did land. Weigh
> § 4.5 first: `/usuarios/listar` already returns the broker roster ungated,
> so this is a completeness ask, not a blocker.
>
> **The credential-echo rotation (§ 4) is still outstanding** and still
> desirable on its own merits — it is now decoupled from this tier, since no
> new key is needed to use the grant.

### Tier 2 — questions that decide whether Tier 3 exists

For each of the following, ask: **(a)** a separately-contracted module,
**(b)** available in a newer API version we are not pointed at, or
**(c)** not offered at all?

- `clientes/historico` — client interaction timeline
- `clientes/porcorretor` / `clientes/cadcor` — broker↔client assignment
- `clientes/lead` — inbound lead submission
- `imoveis/campos` + `clientes/campos` — the "available fields" introspection
  routes. Both 404 here, which is why field discovery has to be done by
  reading 400 error messages (§ 4.2). Cheap for them, high value for us.
- `negociacoes/*`, `propostas/*`, `vendas/*` — the deal pipeline

**The version question is now much stronger — lead with it.** Re-sweeping
the *published* method names on 2026-08-21 showed the mismatch runs both
ways, which a "these features don't exist" explanation cannot account for:

- Documented by Vista, **404 here**: `imoveis/listas`, `imoveis/campos`,
  `imoveis/historico`, `imoveis/docs`, `imoveis/porcorretor`,
  `imoveis/poragencia`, and every `/imoveis` write route
  (`cadastrar`, `update`, `cadfoto`, `caddoc`, `cadhis`, `cadprop`, `cadcor`).
- **Live here, documented nowhere**: `/imoveis/listarConteudo`,
  `/clientes/listarConteudo`, `/usuarios/listar`, `/agencias/listar`,
  `/corretores/listar`.

A tenant that is missing half the published surface *and* serving five
methods that appear in no public doc is running a **different API version**,
not a reduced feature set. So ask outright: **which REST version is
`oneconsu` on, is there a newer base URL, and where is the documentation for
the version we are actually served?** If they name a newer base URL, treat
it as a new integration surface — re-probe all of § 4 and expect response
shapes to move (§ 7.2 of the project doc).

### Tier 3 — the write path (only if Tier 2 says it is available)

> **2026-09-16 — answered by probe, not by Vista:** the lead write exists at
> top-level `/lead` and our key is **permitted** on it (§ 4.7). What remains
> is the product/LGPD decision, not an API gap. `clientes/cadastrar` is still 404.

`clientes/lead` (POST) and `clientes/cadastrar` (POST). This is the one
that changes the architecture: **without it there is no API path to write a
captured lead back into Vista**, so any lead-capture flow we build
terminates in our own database and the agency has two places to look. If
Vista cannot offer it, that is a product decision to surface, not a
technical detail.

### Tier 4 — ask regardless (operational)

1. **Page-size cap.** `quantidade` is capped server-side at 50, enforced with
   an explicit `400 "O limite de resultados por página deve ser 50"`
   (confirmed live 2026-08-21 by requesting 200). At 1,943 properties that is
   39 requests; at **42,960 clients it is 860**. The clientes number is the
   one that makes this worth asking — ask whether the cap is raisable.
2. ~~**Delta sync.**~~ ✅ **ANSWERED — no longer an ask for `/imoveis`.**
   `filter` on `DataAtualizacao` already does it, in both operator and range
   form, confirmed live 2026-08-21 (§ 2). **Still an ask for `/clientes`**,
   which exposes no `DataAtualizacao` field — so a 42,960-row family can only
   be full-crawled. Ask them to expose it there.
3. **🔴 Credential echo.** Report it as a security defect on their side:
   *the 401 response body contains the caller's API key in plaintext.* Any
   customer logging error bodies is persisting a credential. We redact on
   receipt (§ 3), but the fix belongs upstream.
3a. **(VOID 2026-11-03 — we hold no Quinto Andar key; see the correction in § 4.7.)** **🔴 Scope the Quinto Andar key DOWN — the highest-value ask (added
   2026-09-11).** The portal key `…bced` was issued with full photo **write +
   DELETE** on live listings and full owner-PII read (§ 4.7). Neither is needed
   to receive a property feed, and our own key holds neither, so this is an
   unrequested default rather than a considered grant. Ask for:
   **(a)** read-only — revoke `POST`/`PUT`/`DELETE` on `/imoveis/fotos`;
   **(b)** field-restriction on the `proprietarios` group — owner name and
   contact only, **no** CPF/CNPJ, RG, Nascimento, Renda, Banco/Agência/Conta,
   or spouse data.
   **This ask is well-founded, not speculative:** Vista demonstrably gates at
   both method level (`corretores/listar` 401 on both keys) and field level
   (owner fields 403 on `…644c` but 200 on `…bced`), so the mechanism plainly
   exists — it simply was not applied to this key.
4. **Key rotation.** Ask for the rotation procedure — ours has been exposed
   in logs/agent contexts and should be rotated once Tier 1 lands.

### What we deliberately did NOT do

- **No write probes.** The write surface was mapped read-only via the
  405-vs-404 distinction (§ 4.2). Never POST to a live CRM to discover a
  route.
- **No `/clientes` or `/proprietarios` data pulled — still true after the
  2026-10-26 grant** (owner PII is now reachable too; § 4.8 LGPD notes).
  Superseded in part: the `/clientes` sync is documented above, and since
  2026-12-21 the owners of imóveis with a lead are read one listing at a time
  (§ 4.8, authorised exception). Still no `/proprietarios` bulk pull.
- **(2026-08-21 text)** **No `/clientes` data pulled — still true after the grant.**
  The 401 is gone, so LGPD is now the *only* thing holding this line, and it
  holds it just as firmly: **a permission grant is not authorization to
  ingest.** The field set in § 4.2 was mapped by reading which names Vista's
  400 *rejects*, so the whole family was characterised without reading a
  client record. Prefer that technique — it answers "what is in here?"
  before the intake, rather than requiring the intake to answer it.
  Bulk ingestion stays blocked on the data-category intake
  (`KB § PATTERNS/security/lgpd.md`) and the user's go-ahead.

## Pacing + clientes read seam (2026-11-09)

`VistaClient._request` is paced and bounded: a token from the org's bucket (`vista:<org_id>`, default 5 rps / burst 10, per-org override through `get_vista_adapter_for_org(rate_per_sec=)`) before every attempt; HTTP 429 (and 5xx on READS only) is retried with jittered backoff honouring `Retry-After` (`VistaRateLimited`; > 300 s raises `RetryLater`); bodies stay redacted. The Protocol gained `list_clientes` (Fake + Real, read-only, same shape as `list_corretores`; the Real drops a field the key rejects and re-asks). SW consumes it in `vista_clientes_sync` (fill-empty-only, `products/social-wiring/projects/ad-lead-intake-CONTRACT.md` § 8).
