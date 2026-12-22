# CONTRACT — ad-lead intake (Meta form lead -> property, both ways)

Status: backend built on `feat/sw-ad-lead-intake` (migration 331). Not deployed. Scope = Meta lead-form leads only
(NOT click-to-WhatsApp). Roteiros and corretor performance are a LATER slice; this contract only lays their base
(`imovel_corretores`, `lead_corretor_divergencias`).

Owner goal: for every new Meta lead-form lead — lead created -> the ad's property code (REF) fetched on Vista -> OUR property row
created OR updated (fetched and compared even when it already exists) -> lead <-> property linked both ways (many-to-many) ->
corretor recorded and warned on divergence. Notification of the new lead itself is out of scope (the existing `lead_novo` notice
stays as is).

## 1. Pipeline (one lead)

`ingest_meta_lead` (existing) creates `leads` + card + cliente, then calls `ad_lead_intake_service.tentar_intake(client, org_id, lead_id)`
(never raises). The public function is `intake_imovel_do_lead(client, org_id, lead_id, codigo=None, *, adapter=None, adapter_factory=None)`
(`..._async` twin). Steps, in order, each idempotent (read-then-write or NULL-only):

| # | Step | Writes |
|---|------|--------|
| 0 | Code = `codigo` arg, else `leads.codigo_imovel`, else the Meta row's `codigo_imovel` / answer `REF`; canonical = trim+upper. None => status `sem_codigo` (qualification still mapped). | — |
| 1 | `dados_service.registrar_imovel(origem='lead')` — the registry identity exists before anything links to it. | `imovel_registry` (insert if new) |
| 2 | `ImovelSyncService.refresh_codigo` — ALWAYS fetches `/imoveis/detalhes` (no `data_atualizacao` short-circuit), upserts the Vista columns, reactivates the registry row, runs `vista_divergencias` (flag per org), returns `mudancas` (`{coluna: {antes, depois}}`, mirror vs Vista) and the divergence rows opened. Per-org credential only (`vista_credenciais.adapter_da_org`). Shared internals with `sync_detalhes`: `buscar_detalhe`, `gravar_imoveis`, `_mesclar_com_espelho`. | `imoveis`, `imovel_registry`, `imovel_campo_conflitos` |
| 3 | `leads.imovel_ref_id := imovel_registry.id` (G1); `leads.qualificacao_form := mapped answers` (G5, § 2). | `leads` |
| 4 | `atendimento_imoveis_service.vincular_lead(codigo=canonical)`: card link `origem='lead'` + cliente interesse carrying `lead_id` AND `meta_ads_lead_id` (G2); an interesse written earlier by the old ingest gets its NULL `lead_id` filled (`interesses_service.preencher_ids_do_lead`). A soft-deleted interesse stays removed. | `atendimento_imoveis`, `cliente_imovel_interesses` |
| 5 | Property corretores -> `imovel_corretores` (key = Vista corretor `Codigo`); the lead's corretor vs the property's -> `lead_corretor_divergencias` + ONE in-app warning to the org owners/admins (`lead_notice.avisar_corretor_divergente`, kind `lead_corretor_divergente`). | `imovel_corretores`, `lead_corretor_divergencias`, `lead_corretores.vista_codigo` |
| 6 | Outcome persisted. | `lead_imovel_intakes` |

Intake `status` (`lead_imovel_intakes.status`): `ok` · `imovel_nao_encontrado` (Vista answered not-found/unpublished; links still written,
nothing invented) · `sem_codigo` · `pendente_retry` (Vista not configured / down / transport error / a step failed; retryable) · `falhou`
(`pendente_retry` after 5 attempts; still retryable by hand). Vista unavailable NEVER blocks the lead and is never a silent skip: the row
carries `ultimo_erro`, and `retomar` = `POST /api/leads/ad-intake/lead/{id}/retry` or the backfill with `modo=pendentes`.
Steps 3–5 run even when Vista failed (corretores then come from the mirror's `imoveis.corretores`, `resultado.corretores.fonte='espelho'`).

## 2. Field mapping

### 2.1 Form -> lead (`meta_form_aliases`, `meta_ingest_service.map_meta_lead_to_lead_payload`, `leads_sync_service.upsert_lead`)

| Form answer (as seen) | Goes to |
|---|---|
| `REF` | `leads.codigo_imovel` / `meta_ads_leads.codigo_imovel` (existing, owner decision D1) |
| `Nome completo` \| `full_name` \| `nome` | `leads.cliente_nome` (typed promotion first, alias only fills a gap) |
| `Email` \| `email` | `leads.contato` fallback |
| `Telefone` \| `phone_number` \| `phone` \| `celular` \| `whatsapp` \| `fone` (form drift) | `meta_ads_leads.phone` (E.164) -> `leads.contato`. **Fix:** `phone_number` with no PHONE type in the form schema used to leave the phone NULL. |
| "Até qual valor você pretende investir?" (budget; keywords investir/orçamento/faixa) | `leads.qualificacao_form.orcamento_texto` + `orcamento_max` (largest BRL amount in the text: `R$ 1.500.000`, `1,5 milhão`, `500 mil a 800 mil`; numbers < 1000 without a suffix are not money) |
| "…em qual fase da compra você se encontra?" (fase/momento/estágio) | `qualificacao_form.fase_compra_texto` |
| "Você está buscando um imóvel na Granja Viana?" (região/bairro/…) | `qualificacao_form.regiao_interesse = {pergunta, resposta, confirmou: true\|false\|null}` |

`qualificacao_form` (jsonb on `leads`) is the SW-side structured store. Julia's store (`agents.lead_qualificacao_estado.valores`) is NOT
written (no existing cross-product seam; the owner can add one later). `leads.regiao` (spreadsheet legacy) is left alone. The raw answers
remain in `meta_ads_leads.answers` and `leads.observacoes`.

### 2.2 Vista -> `imoveis` -> contract (`DadosContrato` / `Imovel`, `card_hub/contrato_gerador/dados.py`)

The Vista columns of `imoveis` are written ONLY by the sync (`_assert_so_vista`); what WE own (captação, dados, owner confirmation) lives in
`imovel_captacao` / `imovel_dados` / `julia_proprietarios_contatos` and wins over the mirror.

| Vista field (`/imoveis/detalhes`) | `imoveis` column | Meaning in the contract (`Imovel`) |
|---|---|---|
| `Codigo` | `codigo` (PK with org) | the property identifier on the instrument/card |
| `ValorVenda` | `valor_venda` | price; the divergence check compares it with OUR owned value |
| `Categoria`, `Dormitorios`, `Suites`, `Vagas`, `AreaTotal`, `AreaPrivativa` | same names | description of the object |
| address fields (logradouro, número, complemento, bairro, cidade, UF, CEP) | same-named columns | address of the object; `imovel_dados` manual address wins |
| `Empreendimento` | `empreendimento` | condomínio name (`imovel_dados.condominio_id` wins) |
| `Corretor` `{Codigo, Nome, Email, Fone}` (dict keyed by code, or `[]`) | `corretores` jsonb (kept) **+ `imovel_corretores`** | the corretor/intermediary side of the deal; NOT a party of the sale |
| (owner / proprietário) | not read by the intake | the seller `Pessoa` comes from the cliente/atendimento parts (`card_hub`), never from this refresh |

### 2.3 Corretor

`imovel_corretores(org_id, codigo_canonical, chave, vista_corretor_codigo, nome, email, fone, ordem, corretor_id, ativo, visto_em)`, unique
`(org_id, codigo_canonical, chave)` (`chave` = the Vista `Codigo`, else `nome:<folded name>`). `corretor_id` -> `lead_corretores` (SW's corretor
dimension, which is NAME-keyed through `lead_corretor_aliases`): resolved first by `lead_corretores.vista_codigo` (new, nullable, unique per org),
else by the same alias map the lead's corretor uses; a name match with no `vista_codigo` yet STAMPS it (so the Vista `Codigo` is the key from then
on). Unmatched => `corretor_id NULL` (never a guess). A corretor that left the property flips `ativo=false`, never deleted. Multi-corretor
properties (13%) keep every row (`ordem`).

### 2.3b Main broker vs partners (owner 2026-11-09, verified live read-only against Vista)

The property fields `CodigoCorretor` (with `CorretorNome` = "<cod>:<nome>") and `Agenciador` are equal on every sample: that code is the MAIN broker; every other entry of the
`Corretor` relation is a PARTNER (ONE10972: 112 main, 56 partner; ONE10866: 57 main, 63 partner). `CodigoCorretor`/`CorretorNome`/`Agenciador` are in
`CANDIDATE_IMOVEL_DETAIL_FIELDS` (the calibrator drops what a tenant rejects) and on the seed `Imovel` (`codigo_corretor`, `corretor_nome`, `agenciador`).
`imovel_corretores.papel` = `principal|parceiro`, `principal_origem` = `vista|fallback`, `nota`. A main that Vista names but the relation does not list is added.
FALLBACK: when no main is determinable (no `CodigoCorretor`; also the unpublished-record stub, ONE10959-like, whose `Corretor` relation is now read from
`VistaRecordUnpublished.payload`), the org's configured fallback broker is the main (`ad_lead_intake_config.corretor_principal_fallback_vista_codigo`, per org; One = `16`,
Gilson Tangerino, seeded by migration 334; `GET/PUT /api/leads/ad-intake/config`), `principal_origem='fallback'`, `nota` = "Vista não informou o corretor principal; <nome> usado
como padrão — reavaliar". No fallback configured => no main recorded and `nao_e_principal` cannot fire. When Vista could not be read now (mirror source) the main already recorded is kept — never
invented from a stale mirror. Meta leads carry no broker name, so the warnings are low-volume by nature.

Divergence (`lead_corretor_divergencias`, migrations 331+332): three distinct `tipo`s, each its own row, its own in-app warning (`kind = lead_corretor_<tipo>`) and one OPEN row per `(lead, código, tipo)` (unique key):
* `fora_dos_corretores` — the lead has a corretor and it is none of the property's Vista corretores.
* `nao_e_principal` — the lead's corretor is one of them but not the MAIN one (§ 2.3b: Vista's `CodigoCorretor`, NOT list order). Not raised when `fora_dos_corretores` holds for the same pair: "not among them" already implies "not the main one", so a second warning adds nothing (decision; the two are therefore mutually exclusive in practice).
* `lead_sem_corretor` — the lead has no corretor at all (recorded + warned, NOT assigned).
Each run re-evaluates all three: a still-`pendente` row whose condition stopped holding is auto-closed (`resolvida`, `nota` = the reason, e.g. "auto: o lead passou a ter corretor"); a human-closed row (`resolvida`/`ignorada`) is never reopened or re-notified. No property corretor => `fora`/`nao_e_principal` cannot be evaluated. The result carries `divergencia_corretor: {divergencia, tipos[], novas[], fechadas[]}`. Humans close any tipo through the same `POST /corretor-divergencias/{id}/resolver`; `GET /corretor-divergencias?status=&tipo=`.
Name-stamping of `lead_corretores.vista_codigo` is audited: every stamp is listed in `resultado.vista_codigo_stamps` (`{corretor_id, nome, vista_codigo, codigo_canonical}`) and logged.
The warning reuses core in-app notifications to org owners+admins (`notify_org_admins`, same recipients as `lead_novo`); the WhatsApp digest of the
Vista-divergence mechanism is NOT reused (it is per Vista-sync run and transitional, `NOC-REMEDIATE[transicao-vista-divergencias]`).

We do NOT assign `leads.corretor_id` from the property (owner decision: warn via `lead_sem_corretor`, never assign).

## 3. Data model (migrations 331 + 332 — forward-only, idempotent, backward-compatible)

* `lead_imovel_intakes` (tier:org) — one row per lead (`unique (org_id, lead_id)`): `status`, `tentativas`, `ultimo_erro`, `resultado` jsonb (see § 4), `concluido_em`.
* `imovel_corretores` (tier:org), `lead_corretor_divergencias` (tier:org) — above.
* `lead_corretores.vista_codigo`, `leads.qualificacao_form` — new nullable columns.
* `cliente_imovel_interesses`: CHECK `cliente_imovel_interesses_lead_unico` (at most ONE of lead_id/meta_ads_lead_id) DROPPED so a row carries both.
  The first lead keeps the interesse (one row per (cliente, código)); further leads of the same cliente for the same code are reachable through `leads.imovel_ref_id`.
* All three tables: RLS on, service-role only, `REVOKE ALL FROM PUBLIC, anon, authenticated`, `COMMENT … 'tier:org'`. No SECURITY DEFINER.

"Leads linked to a property" = `leads.imovel_ref_id = registry.id` ∪ `cliente_imovel_interesses.lead_id` (live rows) — both populated by the intake.

## 3b. Ref-divergence notices — the sync never erases our data, it warns (migration 333, owner 2026-11-09)

`imovel_ref_avisos(org_id, codigo_canonical, tipo, status, exibir_antes, notas jsonb, notificado_em, …)` — a SIBLING of `lead_corretor_divergencias`, not one generalised
table: its subject is an imóvel (no lead), its resolutions differ (`restaurar` / `confirmar_sumiu` / `ciente`), and its open-uniqueness key is `(org, código, tipo)`.

| `tipo` | When | What happens |
|---|---|---|
| `ref_sumiu_no_vista` | a ref WE HAVE (a mirror row exists) that Vista no longer has: per-code `DETALHE_SUMIU` (sync_detalhes or the intake refresh) or a listar registry sweep that delisted it | every datum kept (no delete); the imóvel is PAUSED: `imoveis.exibir_no_site=false` — the flag the site, Julia's catalog/offers (`julia_catalogo_service.publicado`) and the campaign card (`campanha_resolucao._codigos_da_campanha` now drops paused codes) already honour; notice `pendente` + ONE in-app warning per sync run to owners/admins. A transport failure is never a disappearance. A mass removal is still refused by the 20%/50 circuit breaker (`removidos_excessivos`): no pause, no notice. A code we never had (a typo'd REF) gets none. |
| `ref_nova_no_vista` | a ref Vista has that we did not (discovery, listar, intake) | created on our side as before; informational notice; ONE batched in-app warning per run; not recorded on an org's very first import (empty mirror). |

The pause is STICKY: while a `ref_sumiu_no_vista` notice is `pendente` or `confirmada_sumiu`, the sync's upserts force `exibir_no_site=false` (Vista's value is not applied). If the code reappears in Vista the notice gets a note (`tipo: reapareceu`) and stays paused; a confirmed-gone one REOPENS to `pendente` (a new fact needs a human). Nothing ever unpauses automatically.
Resolutions: `POST /ref-avisos/{id}/restaurar` (sets `exibir_no_site` back to `exibir_antes`, status `restaurada` — if Vista still lacks it, the next sync opens a new notice) · `POST /ref-avisos/{id}/resolver {acao: confirmar_sumiu}` (stays paused, `confirmada_sumiu`) · `{acao: ciente}` (a `ref_nova`). Mirror field updates stay automatic; owned-layer divergences (`vista_divergencias`) are unchanged.

## 4. Endpoints (`/api/leads/ad-intake`, org-tier; admin where it writes/calls Vista; registered before `/api/leads/{lead_id}`)

| Method | Path | Who | Result |
|---|---|---|---|
| POST | `/backfill?dry_run=true&limite=25&cursor=&modo=novos\|pendentes\|refazer&pausa_s=0` | org admin | batch report: `lote, sem_lead, ja_feitos, a_processar, processados, por_status, falhas[], codigos_distintos, proximo_cursor` |
| GET | `/resumo` | member | `{intakes:{status:n}, total, divergencias_corretor_pendentes}` |
| GET | `/lead/{lead_id}` | member | `{lead:{id, meta_lead_id, codigo_imovel, imovel_ref_id, corretor_id, qualificacao_form}, intake, imovel, interesses[], corretores_do_imovel[], divergencia_corretor}` |
| POST | `/lead/{lead_id}/retry` | org admin | re-runs the intake (Vista is called) |
| GET | `/imovel/{codigo}/leads?limite&offset` | member | **"Leads interessados"**: `{items:[{id, cliente_nome, contato, data_entrada, origem_raw, corretor_id, created_at, meta_lead_id}], total, codigo}` |
| GET | `/corretor-divergencias?status=pendente` | member | `{items, total}` |
| POST | `/corretor-divergencias/{id}/resolver` `{status: resolvida\|ignorada, nota?}` | org admin | the updated row |
| GET | `/ref-avisos?tipo=&status=pendente` | member | `{items, total}` of ref-divergence notices (§ 3b) |
| POST | `/ref-avisos/{id}/restaurar` `{nota?}` | org admin | unpause + clear |
| POST | `/ref-avisos/{id}/resolver` `{acao: confirmar_sumiu\|ciente, nota?}` | org admin | the updated row |

`intake.resultado` shape: `{codigo, vista: ok|sumiu|oculto|falhou|null, imovel: novo|atualizado|inalterado, mudancas:{col:{antes,depois}}, divergencias_vista:[{campo,vista,nosso}], imovel_ref_id, interesse:{cliente, atendimentos}, corretores:{fonte: vista|espelho, total, codigos[]}, divergencia_corretor:{divergencia, nova?, id?}, qualificacao, erros[]}`.

Note on "divergence": `mudancas` = our MIRROR vs Vista (what changed since the last pull, e.g. ONE10669 `valor_venda` 1.290.000 -> 1.250.000, the mirror is
then updated); `divergencias_vista` = Vista vs OUR OWNED layer (captação/dados/owner confirmation) via the existing `imovel_campo_conflitos` mechanism
(only when `vista_divergencias_config.ativa` for the org — it is ON for the One org).

## 5. Backfill (existing One `meta_ads_leads`, ~2,431)

MCP tool `noctus.sw.ad_lead_intake` (`mcp/noctusai/tools/noctus/sw/ad_lead_intake.py`, same `NOCTUS_SW_URL`/`NOCTUS_SW_TOKEN` convention as `noctus.sw.imoveis_sync`):
`action=status` | `action=backfill` — dry-run by default (server-side dry-run: classifies and counts, no writes, no Vista); a real run needs `dry_run=False`
AND `confirm=True`. Batches of `limite` (<=100) ordered by `meta_ads_leads.id`, resumable (`proximo_cursor` -> `cursor`), `max_lotes` per call, each distinct code
fetched ONCE per batch, Vista pacing = the shared `vista` rate-limit bucket (+ optional `pausa_s`). A Meta row with no mapped `leads` row is reported
(`sem_lead`), not created (`backfill_meta_ads_leads` owns that). Re-running skips finished leads (`ja_feitos`); `modo=pendentes` re-drives only the retryable ones;
`modo=refazer` re-compares everything against Vista. NOT run against prod by the build.

## 6. Post-deploy check (run for ONE new `meta_ads_leads.id`, replace `:meta_id`; org One = `fd169d29-4d0a-4b04-9a5e-25e69407614d`)

```sql
-- 1. lead created + linked to the registry (G1) + qualification
select l.id as lead_id, l.codigo_imovel, l.imovel_ref_id, r.codigo_canonical, l.corretor_id, l.qualificacao_form
from social_wiring.leads l
left join social_wiring.imovel_registry r on r.id = l.imovel_ref_id
where l.org_id = 'fd169d29-4d0a-4b04-9a5e-25e69407614d' and l.meta_lead_id = :meta_id;
-- expect: imovel_ref_id not null, codigo_canonical = upper(codigo_imovel), qualificacao_form not null when the form had budget/fase/região answers

-- 2. the intake outcome (+ what Vista changed)
select i.status, i.tentativas, i.ultimo_erro, i.resultado->>'vista' as vista, i.resultado->>'imovel' as imovel,
       i.resultado->'mudancas' as mudancas, i.resultado->'divergencias_vista' as divergencias_vista, i.concluido_em
from social_wiring.lead_imovel_intakes i join social_wiring.leads l on l.id = i.lead_id
where l.meta_lead_id = :meta_id;
-- expect: status 'ok' (or 'imovel_nao_encontrado' with ultimo_erro); vista 'ok'; imovel in (novo, atualizado, inalterado)

-- 3. property created/updated now (refresh actually happened)
select m.codigo, m.valor_venda, m.sincronizado_em, now() - m.sincronizado_em as idade
from social_wiring.imoveis m join social_wiring.leads l on m.codigo_norm = upper(l.codigo_imovel) and m.org_id = l.org_id
where l.meta_lead_id = :meta_id;
-- expect: idade of minutes, not 2026-10-23

-- 4. property -> lead link (G2): both ids on the interesse; and the card link
select c.id, c.codigo, c.lead_id, c.meta_ads_lead_id, c.origem, c.deleted_at
from social_wiring.cliente_imovel_interesses c where c.meta_ads_lead_id = :meta_id;
-- expect: lead_id not null AND meta_ads_lead_id = :meta_id (unless the cliente has an older interesse for that code: then lead_id of the first lead)
select ai.atendimento_id, ai.codigo from social_wiring.atendimento_imoveis ai
join social_wiring.atendimentos a on a.id = ai.atendimento_id where a.meta_ads_lead_id = :meta_id and ai.deleted_at is null;

-- 5. corretor recorded (G4) + divergence
select ic.vista_corretor_codigo, ic.nome, ic.corretor_id, ic.ativo
from social_wiring.imovel_corretores ic join social_wiring.leads l on ic.codigo_canonical = upper(l.codigo_imovel) and ic.org_id = l.org_id
where l.meta_lead_id = :meta_id and ic.ativo;
select d.status, d.lead_corretor_nome, d.imovel_corretores, d.notificado_em
from social_wiring.lead_corretor_divergencias d join social_wiring.leads l on l.id = d.lead_id where l.meta_lead_id = :meta_id;
-- expect: >=1 corretor row when Vista has a Corretor; a divergence row only when the lead has its own corretor that differs

-- 6. health of the whole feature
select status, count(*) from social_wiring.lead_imovel_intakes where org_id = 'fd169d29-4d0a-4b04-9a5e-25e69407614d' group by 1;
select count(*) from social_wiring.leads l left join social_wiring.lead_imovel_intakes i on i.lead_id = l.id
where l.org_id = 'fd169d29-4d0a-4b04-9a5e-25e69407614d' and l.meta_lead_id is not null and l.codigo_imovel is not null
  and l.imovel_ref_id is null;   -- leads not linked yet (pre-backfill backlog; must stay ~0 for NEW leads)
```
Same facts through HTTP: `GET /api/leads/ad-intake/lead/{lead_id}` and `GET /api/leads/ad-intake/resumo`.

## 6b. In-house brokers refined from Vista (`corretores_vista_sync`, migration 334)

Daily job `corretores_vista_sync` (seed scheduler, per-org `sync_lease` `corretores_vista_sync:<org>`, orgs with a Vista credential) + `POST /api/leads/ad-intake/corretores/sync`
(admin, `dry_run=true` default) sync `/corretores/listar` into `lead_corretores`: matched by `vista_codigo`, else the org's alias map, else the normalised name (a name match STAMPS
`vista_codigo`; a conflicting existing code is not reassigned); an unmatched Vista broker is CREATED. Vista fields kept: `Nome`→`vista_nome` (OUR `nome` — the alias/analytics key — is
never overwritten), `Nomecompleto`→`nome_completo`, `Email`, `Celular`, `CRECI`→`creci`, `Equipe`/`CodigoEquipe`, `Gerente`, `Agenciador`, `Corretor`→`eh_corretor`, `Inativo`+`Datasaida`→`vista_status`/`data_saida`,
`AtuacaoVenda`/`AtuacaoLocacao`. NEVER DELETE: a broker missing from a COMPLETE roster, or `Inativo`, is marked (`vista_status` `ausente|inativo`, `vista_ausente_em`; `ativo` — the owner's flag — untouched) and
noticed (`corretor_avisos`, tipo `corretor_sumiu_no_vista`, one open per broker, ONE in-app warning per run; `GET /corretor-avisos`, `POST /corretor-avisos/{id}/resolver {acao: resolvida|ignorada}`).
A returning broker keeps the notice open with a note. Guards: a partial/failed/empty roster marks nobody missing; > 50% of the linked brokers missing is refused (Vista fault until proven otherwise).
**LIVE FACT (verified read-only 2026-11-09):** `/corretores/listar` IGNORES `pesquisa.fields` entirely (no 400; only `Codigo`+`Nome` for every broker) and `/corretores/detalhes` 404s on this
tenant; there is no `/corretores/listarcampos`. So the roster is always read in its BASIC shape, in one call per page, with no field list (`campos: "basico"` is normal, not an error), and `Inativo` / `Datasaida` /
`Email` / `CRECI` / `AtuacaoVenda`... do NOT arrive from the roster on this tenant (the mapping and the inativo handling stay for a tenant that sends them; today a listed broker is `ativo`, and only `ausente` is ever
concluded). The richer data comes through the property detail's `Corretor` relation (Nome, Codigo, Agenciador, Gerente, Corretor, Equipe, Email, Fone): whenever a property is read (Vista sync, listar page, intake incl. the
unpublished stub) `corretores_enriquecimento.enriquecer` fills the EMPTY `lead_corretores` columns `equipe`, `gerente`, `agenciador`, `eh_corretor`, `email`, `celular` (<- Fone) of the broker matched by
`vista_codigo` — never overwriting a non-null value, never writing a null, never creating a broker — and stamps `campos_origem='imovel_relacao'` (migration 335). CRECI does not come from either source.
Same-org staff reading colleagues' email/phone/CRECI is accepted (owner): `lead_corretores` keeps its own-org SELECT policy.

## 8. Vista clientes -> our lead people, fill-empty-only (`vista_clientes_sync`, migration 337; owner 2026-11-09)

Owner: "sync our lead data with theirs. they only add to leads, divergencies get warned but never overwritten. we bring what we have from leads there and enrich our own data" · "do it paced and respecting
rate limits" · "only test. i'll say when to bring the 2k+ ... i'll decide when to run it batch".
Interpretation (orchestrator's; flagged to the owner): the data flows ONE WAY, Vista -> us. NOTHING is written to Vista (the seed `VistaCRMAdapter.list_clientes` is read-only; there is no client write on the Protocol).

**Canonical home.** A lead's PERSON is `social_wiring.clientes` (`chave_canonica` = `leads.contato_norm`, phone E.164 or e-mail). `leads` itself has no email/CPF/birth-date columns; `clientes` is where
`nome_completo`, `celular`, `email`, `data_nascimento`, `estado_civil`, `profissao`, `endereco_*`, `cpf`, `rg`, `rg_orgao_expedidor` live, with their `*_origem` / `*_em` provenance columns (stamped `vista`).

**The rule.** A Vista value fills an EMPTY column. A different non-empty value is NEVER overwritten: it becomes one pending `vista_cliente_avisos` row (`campo_divergente`, with both values; CPF/RG stored MASKED to the last 3) and ONE in-app
warning per run to the org admins (same warn-never-overwrite organ as `lead_corretor_divergencias` / `imovel_ref_avisos`; resolve `resolvida|ignorada`). The address is a BLOCK (filled only when ours is entirely empty; else per-field divergences).
Our phone/e-mail equal to ANY phone/e-mail Vista holds for that person is not a divergence. `nome_completo` is filled from Vista `Nome`; the lead's channel `nome` is untouched.

**Matching.** Normalised phone (`noctusai_lib.primitives.phone.normalize_phone` over `Celular`/`FonePrincipal`/`FoneResidencial`/`FoneComercial`) or e-mail (`EmailResidencial`/`EmailComercial`) against `clientes.chave_canonica` /
`celular` / `email`; CPF only while the LGPD flag is on. Several of our people for one Vista cliente => a `match_ambiguo` notice, NO write. Archived people are not matched. The link `vista_cliente_links` (`vista_codigo` unique per org, `casado_por`
cpf|telefone|email, `flags`, `campos_preenchidos`) makes later runs incremental: `modo=novos` skips linked clientes, `modo=refazer` re-compares them (Vista has no `DataAtualizacao` on clientes, so there is no delta read).
**A Vista cliente with no matching person is NOT created** (owner decision, open question): it is counted by the Vista flags `Cliente` / `Proprietario` / `Fiador` (`sem_match_por_flag`).

**Allowlist (one place: `vista_clientes_sync.CAMPOS_IMPORTAVEIS` / `CAMPOS_IDENTIDADE`).** Vista `Nome`, `Celular`, `EmailResidencial`|`EmailComercial`, `DataNascimento`, `EstadoCivil` (-> our token), `Profissao`, the address set
(`EnderecoResidencial` + `Numero/Complemento/Bairro/Cidade/UF/CEP Residencial` — only `EnderecoResidencial`/`CEPResidencial` are live-verified names; the Real adapter drops a field the key rejects and re-asks), plus the phone fields
as match keys only. Behind `importar_identidade` (default OFF): `CPFCNPJ` (an 11-digit CPF only), `RG`, `RGEmissor`. NEVER requested, read or stored (`VISTA_PROIBIDOS`, asserted at import; the item is projected to the allowlist on arrival):
`SenhaWeb`, `UsuarioWeb`, `Banco`, `Agencia`, `Conta`, `CreditoSituacao`, `CreditoMensagem`, `CODIGO_CREDPAGO`. Spouse data (`NomeConjuge`/`CPFConjuge`...) is not imported at all (no home column; it would mean creating a person).

**Endpoints** (`/api/leads/vista-clientes`, registered before `/api/leads/{lead_id}`; tier **org**, admin where it calls Vista or writes):
`POST /sync` (admin; `dry_run=true` default, `limite` 1..500 default 50, `cursor` = the offset into Vista's list (a number), `modo` novos|refazer, `pausa_s`; one bounded batch, plain `def`) · `GET /resumo` (member) · `GET /avisos?status=&tipo=` (member) ·
`POST /avisos/{id}/resolver` (admin) · `GET|PUT /config` (member / admin: `vista_rps` 0.2..10 or null, `importar_identidade`). MCP: `noctus.sw.vista_clientes_sync` (action status|sync; dry-run unless `dry_run=False` AND `confirm=True`; never loops past `max_lotes`, default 1, max 20).
**Dry-run** (default) reads Vista (paced), writes NOTHING (no clientes, link, notice, estado, notification) and reports counts plus a sample of matches / fills / divergences / ambiguities by field NAME only — never a value.
Usage: `POST /api/leads/vista-clientes/sync?limite=50` -> inspect -> `...&dry_run=false&limite=50` -> follow `proximo_cursor` until null (44k clientes ~ 890 pages at 50).
**A full pass is manual and owner-triggered: no scheduler runs it** (the daily job syncs only the corretor roster; the retry job only re-drives `pendente_retry` intakes).

**Pacing (Vista client, all callers).** `VistaClient._request` takes a token from the org's rate-limit bucket before EVERY attempt (`rate_limit.acquire_async`); each org has its OWN bucket `vista:<org_id>` (one org's batch never starves another's).
Default budget: the platform `vista` bucket, **5 requests/s, burst 10** (process env `NOC_RL_VISTA_RPS` / `NOC_RL_VISTA_BURST`); per-org override `vista_clientes_sync_estado.vista_rps` (0.2..10, `PUT /config`, handed to `adapter_da_org(rate_per_sec=)`). Backoff:
HTTP 429 and (READS only) 5xx are retried up to the bucket's `max_retries` (default 5) with jittered exponential backoff honouring `Retry-After`; a `Retry-After` past 300 s raises `rate_limit.RetryLater` (the job layer reschedules); a write (`cadastro`) is never
retried on a 5xx (unknown outcome). Every log line / exception body is redacted (`redact_api_key`; a Vista 401 body echoes the key). `NOC-REMEDIATE[rate-limit]` is closed.

**LGPD (purpose + lawful basis).** Purpose: enrich the SW lead/client record the org already holds for the same person (one natural person, already our data subject through the ad lead / WhatsApp contact), so the corretor does not re-ask for data
the agency already has in Vista and the contract/qualification checklist is complete. Basis proposed: legitimate interest (LGPD art. 7, IX) of the same controller (the imobiliária; Vista is its own CRM, not a third party) for contact, birth date, civil status,
profession and address; minimisation = allowlist + fill-empty-only + masked identity values in notices + no values in dry-run output. CPF / RG are a heavier category (identity documents): they stay behind `importar_identidade`, **default OFF**,
until the owner records a legal read (see open questions). Retention follows the `clientes` row (anonymised/deleted with it; links and notices cascade). The notice rows hold the two differing values so a human can decide: tier org, service-role only.

## 9. Leads born in Vista -> here, read-only (`vista_leads_leitura`, migrations 441 + 444; owner 2026-12-21, returns 2026-12-22)

Laís, the portals, Instagram and referrals create the client in Vista; the lead also lands here, with nothing changed for them. Vista is only read.

* **Switch** `vista_leads_config` (`ativa` default false, `desde`, `cursor_em`). Job `vista_leads_leitura`, every 30 min, per-org lease, 100 leads per run.
* **One lead per client**: `external_source='vista'`, `external_lead_id=Codigo`, fixed id, `data_entrada=DataCadastro`, broker by `vista_codigo`. The
  window re-reads 3 days before the cursor; a client already recorded (`vista_leads_eventos`, one `cliente_lido` fact) is skipped.
* **Returns** (owner 2026-12-22): a client who contacts the agency again keeps the old `DataCadastro`. Each run ALSO reads the clients with a
  `historicos` entry `Assunto="Novo atendimento"` since the same window start. Each (client, entry date) is ONE more lead of the same person:
  `external_lead_id=Codigo@YYYY-MM-DD`, fixed id per (org, code, date), `data_entrada` = the entry date, one `retorno_lido` fact (unique per org +
  code + date; `cliente_lido` stays one per code). An entry on the registration day (or older) is the registration itself, never a return
  (`mesmo_dia_do_cadastro`). Channel: the day's first entry naming one (`VeiculodeCaptacao`), else the client's label (`canal_do_cadastro`); none =
  the unknown-channel rule (`sem_canal`). Broker: the client's (the entry has no broker field). Property: the entry's `Referenciaimovel` / ONE code.
  The person: the first lead's person when it is here (its phone is used first), else the same attach. Same exclusions as below; a person deleted
  here keeps their returns out. A Senseys return is "already here" only when a Meta lead with its phone arrived within one day of the return.
  The dry run reports them apart under `retornos` (`lidos`, `ja_lidos`, `novos`, `resultado`, `por_fonte`, `sem_canal`, `canal_do_cadastro`, ...).
  If Vista drops the history relation, `sem_historico` is counted, the status is `historico_indisponivel` and the cursor does not move.
* **Channel** = `FONTE_DO_ROTULO` (GrupoZapLais, PropWebsiteLais, ImovelWebLais, WhatsAppLais, PropEmailLais, ImovelWeb, INSTAGRAM_JOSI, ...), then the
  org's own aliases. Unknown to both: no channel, raw label kept, `needs_review`, counted. Mapping an alias later re-links those leads.
* **Senseys**: the Meta lead is here (exact phone, or the same unreadable number) = recorded, no second lead. Not here after one day = imported
  under `senseys` and counted as `senseys_perdido`.
* **Not imported**: test records, owners who are not clients, people deleted here, clients our own outbound leg created.
* **Silent**: no notice, no Julia, no card (migration 441 on `spawn_funil_card_on_lead`), no pré-venda case unless the org lists the channel in
  `entrada.fontes`; never captured by `vista_saida` and no `vista_cliente_links` row. Several people for one client = the existing `match_ambiguo` notice.
* **Endpoints** (`/api/leads/vista-leads`, tier org): `POST /executar` (admin; `dry_run=true` default, `desde` for a dry run, `limite`; a real run is 409
  while off) · `GET /resumo` (member) · `PUT /config` (admin, `{ativa, desde?}`). Answers and facts hold counts, codes and labels only.
* **Records / metrics**: outcome per client and per return, leads per channel that never passed through us, returning clients per channel and
  without one, Senseys losses, unknown labels, unusable contacts.
* **Limits**: there is no arrival time, only a date; several returns of one client on one day are one lead. That Vista matches both history
  conditions on the SAME entry is not proven: the code re-checks each entry itself, so a mismatch only costs pages (`INTEGRATIONS/vista.md` § 6e).
* **LGPD**: same controller and purpose as § 8; name, phone, e-mail and broker only. Retention follows the lead and the person.

## 7. For the next slices

* FE "Leads interessados" reads `GET /api/leads/ad-intake/imovel/{codigo}/leads`; pending corretor warnings from `GET /corretor-divergencias`.
* Corretor performance: `imovel_corretores` (property -> corretor, by Vista Codigo) x `leads.imovel_ref_id` (lead -> property) x `lead_corretores.vista_codigo`.
* Roteiros: not built here.
* Retry job (`ad_lead_intake_retry_job`, interval 10 min on the seed scheduler, per-org `sync_lease` `ad_lead_intake_retry:<org>`): drains `pendente_retry` rows whose backoff has passed (`updated_at + min(5min * 2^(tentativas-1), 6h)`), 25 per org per pass; `falhou` rows (after 5 attempts) are never auto-retried — backfill `modo=pendentes` or `POST /lead/{id}/retry`.
