# Leads: planilha substituta + Relatórios — CONTRACT (backend ↔ assistant frontend)

> Status: backend delivered on branch `worktree-agent-ab92b253dc8115a28` (migration 420). Frontend builds the Leads table, the Relatórios tab and the
> report-config screen against this document. Model: `processos-venda-CONTRACT.md` (two-hop door, flat `{detail, code}` errors, money in centavos).
> Owner decisions 2026-12-11: the database replaces the "CONTROLE LEADS" workbook; the monthly report is the real closing ("fechamento").

## 1. Vocabulary

| Term | Meaning |
|---|---|
| **canal** | The channel a lead came from. It IS the existing `origem_id` → `lead_sources`; the API keeps the name `origem`/`origem_id` (**canal = origem**). |
| **atendente** | Who answered the lead (new dimension, `lead_atendentes`, with aliases). Names are DATA, never code. |
| **Tráfego pago** | The canal of the automatic Meta lead-ads leads AND of the spreadsheet's SENSEYS (same canal; slug `meta-lead-ads`). |
| **plano** | The ad tier: `simples`, `destaque`, `super_destaque`, `triplo_destaque` (`leads.anuncio_tier`). |
| **transacao** | `venda` or `locacao`. **temperatura**: `frio`, `morno`, `quente`. **tipo_lead**: `novo`, `retorno`, `desconhecido`. |

Origin split on import: `ZAP/<atendente>`, `WHATSAPP/<atendente>`, `IMOVELWEB/<atendente>`, `SITE/<atendente>` → canal + atendente; plain `IMOVEL WEB`, `ZAP`,
`SITE`, `WHATSAPP` → canal only. Own canais: INSTAGRAM JOSI, FOLLOW-UP, LOFT, CASA MINEIRA, INDICAÇÃO, PARCERIA, INSTAGRAM, FACEBOOK.
Unmapped tokens are kept raw (`origem_raw`, `atendente_raw`) and listed in the import preview; creating the alias re-links the leads.

## 2. Doors

* **Web (existing, extended):** `/api/leads/*` (org session). New: `/api/leads/atendentes` (CRUD + `/aliases`), import `?anos=2025&anos=2026` / `?todos_os_anos=true`.
* **Assistant BFF (new):** `/api/assistant/leads/*`, tier `service`, same two-hop door as pre-venda (product token + signed user assertion). Reads need the `read`
  scope, commands the `write` scope. Report **config and reconciliation are owner-only** (`403 papel_insuficiente` otherwise).
* Envelope `{data: ...}`; errors `{detail, code}`; money in **centavos** (integers); dates ISO; timezone of the org is America/Sao_Paulo.

## 3. The Leads table (month / week / free)

`GET /api/assistant/leads?visao=mes|semana|livre&ref=YYYY-MM-DD&de=&ate=&origem_id=&atendente_id=&corretor_id=&transacao=&temperatura=&imovel=&q=&page=&page_size=`
→ `{data: [Lead], total, page, page_size, periodo: {de, ate}}`, newest first. `visao=mes` = calendar month of `ref` (default today), `semana` = Monday–Sunday of `ref`,
`livre` requires `de` and `ate`. Repeatable params: `origem_id`, `atendente_id`, `corretor_id`, `imovel`.

`Lead` (same shape as `GET /api/leads/{id}`, plus the new keys): `id, data_entrada, codigo_imovel, origem{id,label,slug}, atendente{id,nome}|null, atendente_raw,
transacao, tipo_lead, nome, contato, corretor{id,nome}, anuncio_tier (plano), temperatura, observacoes, needs_review, ...`.

### Quick add

`POST /api/assistant/leads` (same steps as `POST /api/leads`). Body: `data_entrada` (default today), **`codigo_imovel` (required, must be a known imóvel — rule D2)**,
`transacao`, `origem_id` (canal), `atendente_id`, `tipo_lead`, `nome`, `contato`, `corretor_id`, `anuncio_tier`, `temperatura`, `observacoes`. Everything but the código has a default
(`tipo_lead` desconhecido, the rest empty). `201 {data: Lead + atendimento_id, imoveis}`.

## 4. Reports

A run is a **dated, frozen fact**: `lead_relatorios` (kind, period, filters, who/when, payload frozen — the database refuses any UPDATE/DELETE) plus append-only
`lead_relatorio_eventos` (generated, delivered per channel, skipped, failed, config changed). Scheduled kinds are idempotent per (org, kind, period).

| Route | Effect |
|---|---|
| `GET /relatorios?kind=&limit=&offset=` | Runs newest first, **without** payload: `{data:[{id,kind,periodo_inicio,periodo_fim,filtros,origem(agendado\|manual),gerado_por,gerado_em}], total}` |
| `GET /relatorios/{id}` | The run with `payload` and `eventos` (delivery history) |
| `POST /relatorios` | Custom report `{de, ate, filtros:{canal_id[],atendente_id[],corretor_id[],transacao,tipo_lead,temperatura,plano,imovel[]}}` → `201 {data: run}` |
| `GET /relatorios/{id}/exportar?formato=xlsx\|pdf` | The file (attachment) |
| `GET /relatorios/configuracao` · `PUT` | Owner-only config (section 6) |
| `GET /relatorios/reconciliacao?de=YYYY-MM&ate=YYYY-MM` | Owner-only: computed closing vs the hand-made tabs (section 5) |

Scheduled: **weekly** Monday 07:00 (previous Mon–Sun), **monthly** day 1, 07:00 (previous calendar month), America/Sao_Paulo. Both ship OFF per org.

### Payload (`payload_versao` 1)

`periodo{kind,de,ate,rotulo}`, `filtros`, `comparativos{anterior{de,ate}, ano_anterior{de,ate}}` (previous period = previous calendar month when the period is a whole month, else
an equal window; same period last year), and:

* `leads`: `total, novos, retornos, sem_tipo, anterior, ano_anterior, var_anterior_pct, var_ano_pct` (null when the base is 0), `por_canal|por_corretor|por_atendente [{id,label,total,share_pct,anterior,var_anterior_pct,ano_anterior,var_ano_pct}]`, `temperatura{frio,morno,quente,sem_info}`, `transacao{venda,locacao,sem_info}`, `plano{...}`, `top_imoveis[{codigo,total}]`.
* `funil`: `total` and `por_canal|por_corretor [{id,label,leads,visitas,propostas,vendas,conv_visita_pct,conv_proposta_pct,conv_venda_pct,conv_lead_venda_pct}]` — over the leads of the period (lead → visita → proposta → venda).
* `vendas` (the **fechamento**): `vendas, valor_centavos` (VGV), `anterior{..., var_vendas_pct, var_valor_pct}`, `ano_anterior{...}`, `por_canal|por_corretor|por_transacao [{id,label,vendas,valor_centavos,imoveis[],dias_ate_venda{n,media,mediana}}]`, `dias_ate_venda`, `por_fonte{processo,historico}`, `lista[{encerrado_em,imovel_codigo,valor_centavos,canal,corretor,transacao,temperatura,imovel_origem,fonte,dias_ate_venda}]` (≤300, `lista_truncada`).
* `campanhas`: `{disponivel, por_canal[{label,investimento_centavos,leads,cpl_centavos}]}` from the manually entered `lead_campanhas`; `disponivel:false` carries a note (seam `NOC-REMEDIATE[leads-campanhas-meta]`: live Meta spend/CPL is not wired here).
* `qualidade`: counts of leads/sales without canal, corretor, atendente (so the screen can say how much is unattributed).
* `referencia` (monthly runs only, when the sheet figures exist for that month): the hand-made counts per canal label.

**Where the numbers come from.** Sales are the **sale processes linked back to their lead** (`vw_lead_processo_venda`: process → case → lead, folded from the event log; the sale value is the last
proposal's value), attributed to the lead's canal / corretor / atendente. `lead_vendas` (the manual / historical table) counts ONLY where no process covers that sale (same lead or same imóvel
code) and is flagged `fonte:"historico"`. `imovel_origem` (`propria|parceira|null`) is a seam: `NOC-REMEDIATE[leads-imovel-parceira]` — null until the partner-agency marker on manual properties exists.

## 5. Reconciling the computed closing with the hand-made tabs

The workbook's FECHAMENTO / RELATORIO DE VENDAS / RESUMO LEADS matrices are read at import (month columns × canal rows, TOTAL rows dropped) and stored in
`lead_fechamento_referencia` — **only to be compared, never as a source of the reports**. `GET /relatorios/reconciliacao?de=2025-01&ate=2026-12` returns, per month × canal ×
(`leads`|`vendas`): `referencia`, `calculado`, `diferenca` (= calculado − referencia). Method: import 2025+2026 → run the reconciliation month by month → every non-zero line is read
against its cause (a sale not yet linked to a process, a canal alias missing, a lead typed twice) and fixed at the source (alias or link), not by adjusting the report.
Known limit: the tabs' per-sale listing is not imported (`NOC-REMEDIATE[leads-vendas-historico]`), so months whose sales exist only in the history compare counts per canal, not per sale.

## 6. Delivery and configuration

* `GET/PUT /api/assistant/leads/relatorios/configuracao` (**owner only**): `{semanal_ativo, mensal_ativo, entregar_whatsapp, entregar_email, emails[], configurado, atualizado_em}`. PUT is partial; turning e-mail on needs ≥1 valid address (≤20). Every change is an event listing WHICH switches moved, never the addresses.
* **WhatsApp** (short summary + link) goes through the staff line of the processos notices — to the org owner(s); while anyone holds the grant `processos.avisos_implantacao`, **only they** receive it, prefixed `[Implantação · para: dono]`. In dry-run (`PROCESSOS_AVISOS_MODE` ≠ real) the event says `simulado`. **Never a customer.**
* **E-mail** goes to the configured list with the same summary; when the provider is not configured the event says `nao_configurado` (named seam, never a fake success).
* Event results: `enviado | simulado | sem_destinatario | sem_telefone | nao_configurado | <error label>`; types `relatorio_gerado, entrega_whatsapp, entrega_email, entrega_ignorada, entrega_falhou, config_alterada`.

## 7. Importing the history

`POST /api/leads/import/preview` (dry run) and `/commit` accept the ≈5 MB workbook (50 MB body limit on those routes) and `anos` (default 2025, 2026; `todos_os_anos=true` for all). Preview returns, per tab,
`rows_read, insert, merge, update, review, skipped, fora_do_periodo` plus `totals`, `unmapped_origens|corretores|atendentes`, `referencia_linhas`. Tabs of other years contribute nothing. Header-less late tabs and the new columns
(venda/locação, temperatura, plano) are detected by content, not by header text. **Dedupe:** an automatic lead (Meta/portal) with the same normalized phone and a date within one day of a sheet row absorbs it
(keeps the external id, fills only its EMPTY fields); a re-import finds the same rows again (idempotent) and never overwrites a manual edit. Unparseable rows are flagged `needs_review`.

## 8. Entry going forward

OLX and ImovelWeb portal leads already project into `leads` idempotently by external id (`grupo-olx` / ImovelWeb pipe) with their canal set. **ZAP / Viva Real:** no integration here — `NOC-REMEDIATE[leads-canal-zap]`.

## 9. What the frontend builds

1. **Leads table** (section 3): month/week toggle, the filters, quick add, row edit via `PATCH /api/leads/{id}` (existing).
2. **Relatórios tab**: list (section 4), open a run (payload), "Gerar personalizado" (filters), export xlsx/pdf, the delivery history of a run (`eventos`).
3. **Config screen** (owner): the switches + e-mail list; show the seam states (`nao_configurado`, dry-run).
4. **Canais/Atendentes admin**: `/api/leads/atendentes` + aliases; the import preview's "unmapped" lists link here.
