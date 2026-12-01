# Field crypto + master-key escrow

> Sensitive columns (CPF, RG, documents, conversation text) and media are stored encrypted under a per-cofre key,
> so a database leak alone reveals nothing, a person's data can be destroyed by destroying one key
> (crypto-shredding), and the master key can never be lost by human error (K-of-N escrow). Seed organ:
> `noctusai_lib.security.field_crypto` (project one-agentic-ops, slice seed-field-crypto, 2026-11-30).

## Key hierarchy

| Level | Where it lives | Wrapped by | Rotation |
|---|---|---|---|
| MK (versioned ring) | docker secret file `noctus_field_crypto_keys` (`$NOCTUS_FIELD_CRYPTO_KEYS_FILE`, default `/run/secrets/noctus_field_crypto_keys`), mounted only into the decrypting products | — (escrowed K-of-N) | `Custodia.rotacionar_mk` + `concluir_rotacao_mk` |
| org KEK (random 256-bit) | `cripto_chaves_org(org_id, versao, kek_wrapped, mk_versao, ...)` | MK | `FieldCrypto.rotacionar_kek` (re-wraps DEKs) |
| DEK per cofre (`pessoa`/`conversa`/`documento`) | `cripto_cofres(id, org_id, tipo, dek_wrapped, kek_versao, retencao_legal_ate, fragmentado_em)` | KEK | never (shred instead) |
| field / media | the product's own TEXT column / bucket object | DEK | never (re-wraps above keep it valid) |

The keys file holds two rings in the `key_ring` shape (`active_from` / `retire_at`, version id = display-safe
fingerprint): `mk` (wraps KEKs) and `indice` (root of the per-org blind-index keys). The index ring is separate so an
MK rotation never invalidates every blind index.

## Format and binding

- Field token (TEXT, never bytea): `enc:v1:<cofre_id>:<b64url(nonce‖ct‖tag)>`, AES-256-GCM, random 96-bit nonce.
- AAD: `org_id|schema.table.column|row_id|cofre_id`. Copying a token to another row, column, org or cofre fails
  authentication (tested).
- Media: `selar_bytes` / `abrir_bytes`, AAD `org_id|midia:<object path>|cofre_id`.
- Blind index: HMAC-SHA256 under a per-(org, tipo) key derived in memory from the index ring, truncated to 16 bytes
  (hex). Normalization: CPF digits · CNPJ alphanumerics upper · phone E.164 · e-mail trim+lower · RG digits(+X)+UF.
  During an index-key rotation look up with `indices_cegos_aceitos` (`IN`).

## API

`FieldCrypto(store, chaves, registro=None, cache_ttl_s=60)` · `criar_cofre` · `selar(valor, ctx)` ·
`abrir(token, ctx, finalidade)` (purpose required; with a registry, checked) · `indice_cego` · `fragmentar(cofre_id,
motivo)` (refused before `retencao_legal_ate`) · `reaplicar_fragmentacoes(ledger)` · `rewrap_mk` · `rotacionar_kek`.
Module slot: `field_crypto.api.configure_field_crypto(motor)` then `api.selar/abrir/...`.
Storage: `KeyStore` Protocol + `FakeKeyStore` + `SupabaseKeyStore` + `make_key_store(client=)`.
DEKs/KEKs cache in process only (never Redis); the TTL bounds how long a sibling process can still open a cofre
another process just shredded.

## Column registry (data)

`products/<slug>/backend/campos_sensiveis.json` = `{"v": 1, "campos": [{coluna, cofre, indice_cego?, finalidades?}]}`;
`RegistroCampos` / `registro_de_produto(root)` read it. The fitness keeper (tooling slice) reads the same API.

## Tables

`field_crypto_migration(schema)` renders the five tables (`cripto_chaves_org`, `cripto_cofres`,
`cripto_cofre_titulares`, `cripto_fragmentacoes` append-only, `cripto_custodia`) + the `cripto_fragmentar` RPC (DEK
null + ledger row in ONE transaction). Every table is `tier:service`. A product renders it into its own numbered
migration; the seed never renders into products. A shredded cofre can never be written again (trigger).

**Restore procedure:** a backup restore resurrects shredded DEKs. Export `cripto_fragmentacoes` out of band and run
`FieldCrypto.reaplicar_fragmentacoes(entradas)` after every restore, BEFORE the product serves traffic.

## Master-key escrow (never lose the MK)

`Custodia(store, locais, k=2, n=3)` splits every ring secret with pycryptodomex Shamir (`Cryptodome` namespace) (16-byte blocks) and places the
shares round-robin over `ShareStore` locations. Policy, refused at construction:

- no location holds K shares (each ≤ K-1);
- no location is Supabase (the DB holds only `cripto_custodia`: K, N, placement, the secret's VERIFIER = HMAC of a
  constant under the secret — never a share);
- the readable locations alone hold ≥ K (the drill can prove recoverability without the owner).

Locations: `ArquivoShareStore` (0600 files; VPS A + VPS B host dirs; `gravavel=False` for a read-only docker-secret
mount) · `R2ShareStore` (Cloudflare R2, S3 API, boto3) · `ExportacaoManualShareStore` (one-shot export for the owner's
password manager; write-only, drill reports it `nao_verificavel`) · `FakeShareStore`.
Config: `share_stores_do_ambiente()` reads `NOCTUS_FIELD_CRYPTO_SHARE_DIR_A`, `..._SHARE_DIR_B`, `..._R2_ACCOUNT_ID`,
`..._R2_BUCKET`, `..._R2_ACCESS_KEY_ID`, `..._R2_SECRET_ACCESS_KEY`, `..._R2_PREFIX`, `..._OWNER_EXPORT_DIR`,
`..._ESCROW_K`, `..._ESCROW_N`.

Operations:

- `custodiar_pendentes(chaves)` — bootstrap: escrow every live ring version that has no record (verified on write).
- `recuperar(papel, versao, partes_extras=)` / `recuperar_arquivo_chaves()` — rebuild from any K shares, accepted only
  when it matches the stored verifier (K-1 / corrupt / foreign shares refused).
- `verificar(chaves)` — the drill: every expected share present, every K-subset reconstructs; `relatorio.alertar` on
  any gap; `resumo()` carries no key material. Schedule monthly and alert the owner on `alertar`.
- `rotacionar_mk(motor, ativacao_apos=1h)` — the refresh path for a COMPROMISED MK: the new MK is escrowed and
  verified FIRST (never only in memory), the keys file handed off (docker secret of every decrypting process); after
  it is active everywhere, `concluir_rotacao_mk(motor)` re-wraps every org KEK and retires (record + shares) every MK
  version no KEK uses. A LOST key cannot be refreshed — escrow is what prevents loss.

## Composes with

`KB § PATTERNS/security/lgpd.md` · `KB § PATTERNS/backend/logging.md` (value redaction) ·
`KB § PATTERNS/security/access-tiers.md` · `KB § PATTERNS/backend/database-rls.md`.
