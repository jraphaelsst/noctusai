# Processos de venda: rev6 (live fix + simple UX), 2026-12-06

Binding delta over `processos-venda-CONTRACT.md` rev5. Where they differ, rev6 wins. Backend and frontend build from THIS file in
parallel and release TOGETHER. Cause of the rev5 failure: each half was tested against its own fake, so the wire shapes drifted.

## 0. What the live test in prod showed

| # | Defect | Evidence |
|---|---|---|
| 1 | No proposal can be registered: UI sends `composicao.valor_tabela_centavos`, SW model forbids extras | 422, live |
| 2 | No proposal can be accepted: the pack has no edge out of `recebida` (nor counter/refuse) and the UI has no "evaluate" step | 409, live |
| 3 | Wrong org => 503 + stacked toasts + endless skeletons (the SW token serves one org) | live |
| 4 | Entrada marcos: UI `entrega_certidoes_vendedores` / `assinatura_contrato_financiamento`; pack `na_entrega_das_certidoes_dos_vendedores` / `na_assinatura_do_contrato_de_financiamento` | code |
| 5 | Banco enum: pack `bb`, catalog/UI `banco_do_brasil` | code |
| 6 | Trilha keys: UI `docs/ccv/fin/esc`; SW `documentos/contrato/financiamento/escritura` (stage filter and labels dead) | code |
| 7 | Field types: UI `money/date/select/...`; SW `valor/data/enum/booleano/inteiro/instante/referencia` (all fields render as text) | code |
| 8 | `proposta.rodadas` is newest first; UI assumes oldest first (wrong "last" round prefilled) | code |
| 9 | Contrato tab: `GET /minuta` has another shape (no `clausulas`, `copia_de_trabalho`, `pode`) => crash; `minuta_redigida` numero int vs str; `minuta_devolvida{apontamentos}`, `ccv_enviado_para_assinatura{modalidade_assinatura}` are extras => 422 | code |
| 10 | Sub-stage dropdown offers illegal jumps; labels/guards are raw codes without accents | code |
| 11 | Refusals vanish in a short toast far from the button; a generic message hides the field | live |
| 12 | Breadcrumb of Nova proposta and of a case says only "Processos"; scroll position survives navigation | live |
| 13 | Avisos: `resumo-diario` 501 is drawn as "servidor instável" | live |
| 14 | Property search offers rentals; one request per keystroke | live |
| 15 | Next actions default to the org owner, not to who decides in the business | code |

## 1. Wire changes (SW builds, UI consumes)

1. `GET /eu` -> `{data:{user_id,nome,papel:"dono"|"admin"|"corretor",capacidades:[...]}}`. BFF allow-list gains `eu`. The UI takes the
   role ONLY from here (never from the SSO org role); while pending it shows a skeleton, not a guessed role.
2. Capability `processos.dono` in `processo_permissoes` (new migration widening the CHECK; re-check the next free number on origin/dev).
   An ACTIVE member who is org `owner`, or org `admin` HOLDING it => `papel=dono` in this module. The capability alone never lifts a
   corretor. Org role `juridico` => `admin` (no financeiro). Unmapped roles stay refused. `donos` (default responsible + notices):
   capability holders first, org owners only when there is none. `equipe`/`participantes` report the resolved papel.
   Grants themselves are data, applied by the tech-lead; no user ids or names in code or migrations.
3. Org not served: signature valid but assertion org != token org => `403 {code:"org_sem_processos"}`; BFF passes it through. Every
   other 401 keeps today's handling.
4. Pack (seed): from `recebida` and `em_avaliacao` also allow `proposta_aceita`, `proposta_recusada`,
   `contraproposta_do_vendedor_registrada`, `contraproposta_do_comprador_registrada`. Who may do it is unchanged (accept/refuse: staff).
5. `ficha.passos_possiveis`: the ONLY source of action buttons, ordered, most likely first:
   `[{comando, trilha|null, rotulo, tipo:"principal"|"secundario"|"perigo", pede:[{chave,rotulo,tipo,onde:"data"|"motivo"|"raiz",opcoes?:[{valor,rotulo}],obrigatorio}], bloqueado:null|"frase pt-BR"}]`.
   `rotulo` is a plain action ("Sinal foi pago", "Documentos aprovados"). `bloqueado` says what is missing in words. Each item is
   sendable as `POST /{id}/comandos/{comando}` with `{expected_version, trilha?, data?|motivo?|composicao?}`; `onde` says where each
   asked value goes. Property test: for every reachable state, every listed non-blocked item is ACCEPTED by the API.
   `ficha.agora`: `{frase, com_quem:{user_id,nome}|null, prazo|null}`: one sentence, what we are waiting for. List items carry `agora` too.
   The corretor's `status` carries `passos_possiveis` limited to what a corretor may do.
6. `tipo` vocabulary on the wire = the pack's: `valor,data,instante,inteiro,booleano,enum,texto,composicao` (`referencia` fields that hold
   text are served and accepted as `texto`; SW stores the text body, the event keeps the id). `opcoes` are `{valor,rotulo}`.
7. Labels: every state, event, field, guard and option of the pack has an explicit, accented pt-BR label; a test fails on a missing one.
8. `GET /catalogo` serves `bancos`, `marcos_da_entrada`, `sinal_vencimentos`, `trilhas` as `{valor,rotulo}`; one spelling (pack and
   catalog agree on `banco_do_brasil`; accept `bb` on read). The UI hardcodes none of them.
9. `proposta.rodadas` ascending by `rodada_n`; `ultima` = highest.
10. Contract = FILES, not a clause editor. `POST /{id}/minuta/versoes {documento_id, expected_version}` (an uploaded, confirmed document)
    creates version n (`contrato_versao_gerada`, time-stamped, idempotent). `GET /{id}/minuta` -> `{estado, vigente:{versao_n,...}|null,
    versoes:[{versao_n,criada_em,redigida_por,documento_id,nome,estado}]}` newest first. Approve still names `versao_n`, the latest, with
    the capability (the second factor was removed on 2026-12-08, see the contract decision log). Clause endpoints stay server-side, unused by the UI.
11. `GET /imoveis`: only properties for sale (`valor_venda > 0`).
12. `GET /` default hides terminal cases; `etapa=encerrado` lists them.
13. Pydantic 422 => `{code:"campo_invalido", detail:<pt-BR>, campos:[{chave,mensagem}]}`.

## 2. Anti-drift proof (construction + gate)

SW tests walk the real HTTP app (Fakes behind it) through a WHOLE sale, financed and cash: register, counter, accept, every step to closed;
also refuse, cancel, corretor view. They write each request body and response as goldens to
`products/assistant/frontend/src/processos/__goldens__/*.json`. The SW suite fails if a golden is stale; assistant vitest renders the screens
FROM the goldens and asserts that the bodies the UI builds deep-equal the golden requests. No hand-written fake response shapes remain.

## 3. UX: people who are older and not used to computers

Principle: a screen answers "where are we?" and "what do I do now?". One primary button. Nothing that does not work is shown.

- THREE screens: Processos (home; `/` goes there for users of this module), one Processo, Nova proposta. `/processos/acessos` and
  `/processos/avisos` leave the menu (redirect to `/processos`); access is a section of the case; notices return when they send.
- Menu: label always visible beside the icon (sidebar opens expanded): "Processos", "Nova proposta". Keep the platform's own group for staff.
- Breadcrumb on every screen: `Processos`; `Processos / Nova proposta`; `Processos / <imóvel>`. Every ancestor clickable. No second "Voltar".
- List: title, one big "Nova proposta", one search box, at most 3 filters ("Para eu fazer", "Todos", "Encerrados"). Card: property, "Agora:
  <frase>", "Com: <nome>", deadline in words, red only if late. No ruler legend, no etapa/corretor selects, no money banner.
- Case, one page, no tabs, in this order: (1) property, buyer, value; (2) AGORA: `agora.frase`, the main button, others under "Outras
  opções"; `pede` opens inline under the button; confirm before `perigo`; (3) Etapas: vertical list (feita / agora / depois), each opens to
  its own data, files and buttons; (4) Contrato versions and Documentos: one "Enviar arquivo", the type suggested from the stage;
  (5) Recados; (6) closed sections: Quem acompanha, Histórico, Financeiro (dono only).
- Nova proposta, 3 short blocks: imóvel, comprador, pagamento. The balance is CALCULATED (value - down payment - installments - FGTS),
  never typed. Optional fields sit behind "Mais detalhes". Corretor preselected to self.
- Words: no v1, trilha, frente, subetapa, minuta, modalidade, AAL2. Use versão, etapa, contrato, forma de pagamento.
- Readability: body >= 18 px, nothing < 16 px, contrast >= 4.5:1 (no light-grey text), targets >= 48 px, visible focus, works at 200% zoom
  and at 360 px, colour never the only signal. WCAG 2.2 AA.
- Errors: next to the button, in words, staying until fixed; focus goes to the first wrong field. Reads never raise toasts here.
  `org_sem_processos`: one calm screen, "Esta organização não usa Processos de venda", with the org switch if the user has others.
- Success: say what happened and what comes next. Scroll to top on navigation. Search debounced 300 ms.
- Target clicks from the list: next step <= 3; open the case 1; register <= 12 fields.

## 4. System-design checklist (agents report which applied)

Primary reads for decisions, read-your-writes; events never dual-written; every mutation idempotent; authn != authz (the server decides, the
UI only shows); filter/sort/paginate in the API; core free of framework; one "what we give up" line per non-obvious choice; no speculative
scale.

## 5. Server notes (backend build, 2026-12-06): additive details the frontend needs

Nothing below contradicts §§ 0-4; it pins what the first build decided where rev6 was silent. Goldens in
`products/assistant/frontend/src/processos/__goldens__/` are the truth of every shape.

1. `pede[].padrao` (optional, additive): the value to send when the user has no reason to change it. Today only `versao_n` of `minuta_aprovada`
   (the latest version). `onde: "motivo"` -> `body.motivo`; `onde: "raiz"` -> `body[chave]`; `onde: "data"` -> `body.data[chave]`.
2. Accepting needs no typing: `proposta_aceita` takes optional `modalidade` and `composicao`; by default the LAST round's terms and the proposal's
   form of payment. `pede` is `[]`.
3. Counters (`contraproposta_do_*_registrada`) take an optional `forma` (the buyer may switch financed <-> cash mid-negotiation); `pede` lists it.
4. `GET /catalogo`: every enumeration is `[{valor,rotulo}]` (including `formas_pagamento`, `origens_financiamento`, `quem_pediu`); `trilhas[]`
   carries `valor` (= `chave`), `subetapas[]` no longer has `evento`, `campos[].tipo` is the wire type, `guardas[]` is `[{valor,rotulo}]`.
5. `POST /{id}/minuta/versoes` answers `201` with the refreshed ficha view (like every command) plus `versao_n`, `criada_em`, `documento_id`.
   A document for the contract is uploaded with `tipo: "contrato"` (migration 403). `GET /minuta` versions carry `documento_id` and `nome`.
   Same file twice in a row -> `409 versao_ja_registrada`. A contract version can be added only while the contract is `em_redacao` or
   `devolvido_para_ajuste` (`409 minuta_travada` otherwise).
6. Files: SW accepts PDF, JPEG, PNG, WebP, HEIC, Word (`422 tipo_arquivo_nao_aceito` otherwise) and up to 50 MB (`413 arquivo_grande`).
7. `GET /` : `meta.contadores.encerrados`; `etapa=encerrado` lists ONLY terminal cases; the default list never shows them.
8. 422 body: `{code:"campo_invalido", detail, campos:[{chave,mensagem}]}` where `chave` is the dotted path (`composicao.sinal.valor_centavos`).
9. `403 org_sem_processos` is raised for a valid assertion whose org the platform token does not serve (any route, including `/eu`).
10. The BFF forwarded the user's JWT (AAL2) on `POST /{id}/comandos/minuta_aprovada`; since 2026-12-08 approval asks for no second factor and it no longer does (only `pasta/exportar` does).
11. `passos_possiveis[].confirmar` (additive, `string | null`): a pt-BR sentence the UI MUST show (confirm/cancel) before sending the command.
    Set for `proposta_aceita` ("Aceitar a proposta de R$ X? As outras propostas deste imóvel serão dispensadas." -- X = the last round's value),
    `processo_encerrado` and every `tipo: "perigo"` item; `null` everywhere else.
12. At most ONE `tipo: "principal"` per list (the first; any later one is demoted to `secundario`). On `recebida` the principal for staff is
    `proposta_aceita`; `proposta_avaliacao_iniciada` stays offered as `secundario`, after the counters. A principal that waits for the contract
    file keeps `bloqueado = "Envie primeiro o arquivo do contrato."` (the UI turns it into "Enviar contrato").
13. A listed step is one the caller's PAPEL may take: the list asks the same `exige_papel` the API runs (a corretor never sees `sinal_pago`).

## rev7 (2026-12-07): live-test fixes, server half. Every wire change is ADDITIVE except where it says "narrowed"

Source: `project-history/one-processos-venda/RESULTADOS-LIVE-2026-12-07.md`. Goldens in `products/assistant/frontend/src/processos/__goldens__/` are regenerated; they are the truth of every shape.

1. **L1, counters without `forma` (narrowed `pede`).** `passos_possiveis` of `contraproposta_do_vendedor_registrada` and `contraproposta_do_comprador_registrada`
   now ask ONLY `composicao` (`pede` = `[{chave:"composicao",...}]`; the `forma` entry is gone). The UI sends `{expected_version, composicao}`. The server derives
   the form of payment from `composicao.saldo.via`: it keeps the proposal's own form when it already agrees (`fgts` stays `fgts`), else `financiamento_bancario` -> `financiado`,
   `escritura` -> `a_vista`. `forma` in the body is still accepted; one that disagrees with the balance is still `422 campo_invalido` (`saldo.via`). `ficha.proposta.forma`
   follows the last counter, and `proposta_aceita` with no body follows the last round (so it opens the right tracks).
2. **L3, list is a bounded read.** No wire change. `GET /` makes a constant number of store/repo calls (owner: 11, corretor: 6, for 3 or 24 cases alike), reads the event log
   directly (read-your-writes: a case registered a moment ago is in the very next list), and `meta.financeiro` reads the financeiro rows in one batch.
3. **L7, open + closed together (new query param).** `GET /?situacao=abertos|encerrados|todos` (default `abertos`; any other value `422 filtro_invalido`).
   `situacao=todos` returns open and closed cases in the same list, same item shape, same sort (unseen first, then most recent). `etapa=encerrado` stays as an alias of
   `situacao=encerrados`. `meta.contadores.todos` counts the cases of the chosen `situacao`; `contadores.encerrados` always counts the closed ones. The BFF allow-list
   must forward `situacao`. Golden: `lista_todos_com_encerrados`.
4. **L6, how a closed case ended (new field).** `ficha.desfecho`: `null` while the case is open, else
   `{codigo:"recusada"|"desistida"|"preterida"|"cancelado"|"encerrado", rotulo, frase, motivo_rotulo:string|null, motivo:string|null, em, por:{user_id,nome,papel}|null}`.
   `frase` is a whole sentence ("Proposta recusada." / "O comprador desistiu da proposta." / "Outra proposta foi aceita para este imóvel." / "Venda cancelada." / "Venda concluída.").
   `motivo_rotulo` is "Motivo da recusa" / "Motivo da desistência" / "Motivo do cancelamento" and is `null` when there is no reason to print (outbid, closed): print the
   "Motivo" line only when `motivo` is not null. `ficha.cancelamento` is unchanged (old readers); the new screen should use `desfecho`.
5. **L9, the lead step.** `ficha.etapa_principal`, `ficha.agora` (and the list card's `agora`) and the `principal` of `passos_possiveis` no longer lead with the down payment when
   the accepted terms put it due `na_assinatura` and the purchase contract is not signed: they lead with the next open track. The sinal step stays listed (`secundario`, not blocked).
   Once the contract is signed the down payment leads again. No new field.
6. **L10, search.** `GET /?q=` ignores case and accents ("jose d" finds "José D'Ávila"). Same fields as before (the corretor's search still never reads the buyer's name).
7. **L11, empty file.** `POST /{id}/documentos/uploads` with `tamanho_bytes: 0` -> `422 campo_invalido`, `detail: "O arquivo está vazio. Escolha outro arquivo."`, `campos:[{chave:"tamanho_bytes", mensagem:"O arquivo está vazio."}]`.
8. **L12, history titles in the past tense.** `GET /{id}/historico[].titulo` says what happened ("Venda cancelada", "Proposta aceita", "Contrato aprovado"); `passos_possiveis[].rotulo` (the button) keeps the action ("Cancelar a venda").
   Same field, new text; `status.linha_do_tempo` texts are unchanged.
9. **L15, `processo_indice.terminal`.** `proposta_desistida` is terminal in the SQL projection and in its Python twin; migration `404_processo_rev7_lista.sql` corrects existing rows from the log. No wire change.

Server facts the screens may rely on: a `desistida` case is closed (listed under `situacao=encerrados`, not offered steps); `desfecho.codigo` is `ficha.estado` for every closed case.

Not in rev7 (owner has not decided / other half): L8 (responsible and deadline UI), blocking the deed/bank contract before the contract is approved, L2, L4, L5, L13, L14, L16, L17 (frontend).
Migration `404_processo_rev7_lista.sql`: apply BEFORE the image (new function + one more terminal event + a backfill; the previous image ignores all of it).

## rev8 (2026-12-07): status and progress on every row, and the sales dashboard. Server half. Every wire change is ADDITIVE

Goldens in `products/assistant/frontend/src/processos/__goldens__/` (`lista_*`, `ficha_*`, `catalogo*`, `metricas*`) are the truth of every shape. The metrics are computed from the EVENT LOG only (no table of their own).

### 1. List rows and ficha (new keys)

- `status: {codigo, rotulo}`, one closed enum, in the staff row, the corretor row and the ficha: `nova, em_avaliacao, devolvida, em_negociacao, expirada, documentos, contrato, sinal, financiamento, escritura, registro, encerramento, concluida, recusada, desistida, preterida, cancelada`.
  Derivation: `recebida`=nova, `em_avaliacao`, `devolvida_ao_corretor`=devolvida, `em_negociacao` and `contraproposta`=em_negociacao, `expirada`, a running sale (`em_andamento`)=the code of its MAIN STAGE (`etapa_principal.trilha`: documentos ... encerramento), `encerrado`=concluida, `recusada`, `desistida`, `preterida`, `cancelado`=cancelada. (`ficha.desfecho.codigo` keeps its rev7 spelling `cancelado`; `status.codigo` is `cancelada`.)
- `GET /catalogo` (both roles): `status: [{codigo, rotulo}]` in the order above (the legend; the first 12 are the open ones). `versao_catalogo` = `2026-12-07.1`.
- `progresso: {feitas, total, etapas: [{trilha, rotulo, estado}]} | null`: the tracks the accepted terms opened, in ruler order; `estado` = `nao_iniciada | em_andamento | concluida`; `feitas` = how many are `concluida`. `null` before the acceptance. A cancelled/reopened sale keeps its tracks (progress as it stood). The corretor row carries the same shape with the plain labels ("Documentos", "Contrato"...).
- `valor_proposto_centavos` (int | null: the accepted value once accepted, else the last round's) and `fase` are on BOTH rows; `imovel.codigo` already was. The corretor sees only what his status view already shows (his own case's value); his row still has no buyer, no responsible, no internal next action.
- The proposal's BANK on the corretor's `GET /{id}/status` (only on a case he can already open; any other case is `403 sem_acesso` as before): each item of `propostas[]` and `valores` carry `banco` (the catalogue code, e.g. `caixa`, `outro`) and, when `banco` is `outro` and the text was typed, `banco_texto`. Cash offers: BOTH keys are ABSENT (not null). `banco_texto` follows the offer (`propostas[i]` has the text of round i; `valores` the text of the accepted offer, else of the last round). The text lives in a text row referenced by the new event key `banco_texto_id`: offers registered BEFORE rev8 never recorded that id, so they show `banco: "outro"` WITHOUT `banco_texto` (the typed text of those is not recoverable from the log). Nothing else of the composition was widened.
- STAFF (dono and admin, ficha and `GET /{id}/propostas`): the typed bank rides INSIDE the composition, the shape the UI reads: `proposta.rodadas[i].composicao.banco` / `.banco_texto`, the same on `proposta.ultima.composicao` and on each item of `GET /{id}/propostas`; new `proposta.composicao_aceita` (the accepted composition with its `banco_texto`, `null` before the acceptance). `banco_texto` is present only when `banco` is `outro` and a text was typed (pre-rev8 offers: absent, see above); never for another bank or cash.

### 2. `GET /api/assistant/processos/metricas?periodo=30d|90d|12m|tudo`

Staff only (dono and admin). A corretor: `403 {code: "papel_insuficiente", exige: "staff"}` (before the parameter is judged); a bad `periodo`: `422 {code: "filtro_invalido"}`. Default `90d`. No commission, tax or financeiro figure anywhere.

`prazos_das_pessoas` (new, at the end of `data`): the table "Prazos de cada pessoa", whole org, no row cap, from the same cases the other numbers read (no extra store call): `[{user_id, nome, atrasados, hoje, proximos, depois, sem_prazo, total}]`, one row per CURRENT RESPONSIBLE (section 4 of this chapter) of an OPEN case; ended cases are excluded, and so are cases whose responsible is missing. Each open case lands in exactly ONE bucket, by its deadlines (the next actions of its tracks and of the proposal): `atrasados` = any deadline before today (the list's own late rule, `contadores.atrasados`); else `hoje` = the nearest deadline is today; else `proximos` = the nearest is 1 to 7 days after today; else `depois` = further away; `sem_prazo` = no next action carries a deadline. Days are Sao Paulo days. `total` = the sum of the five buckets = the person's open cases, so `sum(atrasados)` equals `meta.contadores.atrasados` of the list, `sum(total)` equals the open total of the list and every row equals the list's `facetas.pessoas` count for `situacao=abertos`. Order: most `atrasados`, then `total`, then name. (`depois` is additive to the five names asked for: the UI's "Depois" bar is `depois`, "Proximos 7 dias" = `hoje + proximos` or `proximos` alone as the screen prefers.) The BFF forwards `/api/processos/metricas?periodo=` untouched.

```
{data: {
  periodo:  {chave, de, ate},                 // Sao Paulo dates (YYYY-MM-DD), both ends inclusive
  anterior: {de, ate} | null,                 // null for "tudo"
  resumo:   {<metric>: {valor: number|null, anterior: number|null}, ...},
  funil:    [{codigo: "propostas"|"em_negociacao"|"aceitas"|"contrato_assinado"|"concluidas", rotulo, quantidade, valor_centavos}],
  por_status: [{codigo, rotulo, quantidade, valor_centavos}],     // the 12 OPEN codes, in order, zeros included
  por_mes:  [{mes: "YYYY-MM", recebidas, aceitas, concluidas, valor_aceito_centavos}],   // every month of the period, zeros included
  etapas:   [{trilha, rotulo, dias_mediana: number|null, em_andamento}],   // "proposta" first, then the tracks in ruler order
  corretores: [{user_id, nome, propostas, aceitas, taxa_aceite_bps: int|null, valor_aceito_centavos}],   // by value accepted, then proposals
  perdas:   [{codigo: "recusada"|"desistida"|"preterida"|"cancelada", rotulo, quantidade}],   // all four, zeros included
  parados:  [{processo_id, imovel_titulo, comprador_nome, status: {codigo, rotulo}, dias_sem_movimento}],   // <= 10, worst first
  meta:     {casos_analisados, teto, truncado: bool, gerado_em}
}}
```

**Periods.** `30d` / `90d`: the last N Sao Paulo days INCLUDING today; `anterior` = the N days right before. `12m`: the 12 calendar months ending with the current one; `anterior` = the 12 before. `tudo`: from the day of the first proposal; `anterior` null. A day is the Sao Paulo calendar day of the event (a proposal at 22:30 local is that day even though UTC says tomorrow).

**Two bases, never mixed inside one number.** *Cohort* = the proposals RECEIVED in the period, followed to wherever they are now (funnel, taxa de aceite, corretores). *Flow* = events that happened in the period, by the date of that event (aceitas, concluidas, por_mes, perdas, medians, etapas). *Snapshot* = the state right now (`por_status`, `parados`, the two "valor em ..." numbers; their `anterior` is the same snapshot at the START of the current period, rebuilt from the log).

Metrics of `resumo` (all `null` when there is nothing to measure; a rate with no denominator is `null`; a window that ends before the first proposal ever is `null`, not 0):

- `propostas_recebidas`: cases whose `proposta_registrada` falls in the period (cohort size).
- `propostas_aceitas`: cases whose FIRST `proposta_aceita` falls in the period (flow). A case cancelled after the acceptance STILL counts (it was accepted); a reopened one is counted once.
- `taxa_aceite_bps`: of the cohort received in the period, how many were ever accepted, in basis points (10000 = 100%); open cases stay in the denominator (the cohort is judged as it stands today). Equals `funil.aceitas / funil.propostas`.
- `valor_em_negociacao_centavos`: snapshot, sum of the value of cases in the proposal phase still alive (`recebida`, `em_avaliacao`, `devolvida_ao_corretor`, `em_negociacao`, `contraproposta`; `expirada` is not counted). Value = the last round's `valor_proposto_centavos`.
- `valor_em_vendas_centavos`: snapshot, sum of the accepted value of cases `em_andamento` (accepted, not concluded, not cancelled; a cancelled-then-reopened case counts again from its reopening).
- `vendas_concluidas`: cases CURRENTLY `encerrado` whose conclusion falls in the period (flow, date of `processo_encerrado`). A reopened sale is not concluded until it is closed again, and then counts on the new date. `valor_vendido_centavos`: their accepted value (null when none).
- `dias_ate_aceite_mediana`: median days (1 decimal, fractional) from `proposta_registrada` to the first `proposta_aceita`, over the cases accepted in the period.
- `dias_ate_conclusao_mediana`: median days from the first `proposta_aceita` to the conclusion, over the cases concluded in the period.
- `rodadas_mediana`: median number of rounds (the buyer's offer is round 1) of the cases accepted in the period.
- `desconto_sobre_tabela_bps_mediana`: median of `(tabela - aceito) / tabela` in basis points over the cases accepted in the period (positive = sold below the price table, negative = above); `tabela` = the imovel's CURRENT table price (today's, not the one of the day), cases whose imovel has no price are left out.

`funil` (cohort; a case counts in every step it reached, so the numbers never go up down the list): `propostas` = all received; `em_negociacao` = reached `em_negociacao`/`contraproposta` at some moment, or was accepted; `aceitas` = ever accepted; `contrato_assinado` = accepted and the purchase-contract track reached `assinado`; `concluidas` = accepted and CURRENTLY `encerrado`. `valor_centavos` = sum of the case values in the step.
`perdas` (flow): cases CURRENTLY refused, given up, outbid or cancelled whose end falls in the period. A cancelled case later reopened is not a loss.
`etapas`: `dias_mediana` = median days from the acceptance to the moment the track reached its final state, for the tracks that finished in the period (`proposta`: received -> accepted, for those accepted in the period); `em_andamento` = open cases that have the track and have not finished it now (`proposta`: open cases in the proposal phase).
`parados`: open cases (not closed) whose last event that is not bookkeeping (`acesso_*`, `financeiro_*`) was 7 or more Sao Paulo days ago; the 10 worst.

**Bounded reads.** One call reads: the index pages of the cases that can matter (every open case + closed cases that moved since the previous period began; 1 page per 1 000 rows), ONE batch trip of the event log per 100 cases, then one read each of the imoveis, the people (+ the org's grants) and the stalled cases' buyer names: `3 + ceil(n/1000) + ceil(n/100)` store calls for `n` cases, independent of how many events they have. Ceiling `meta.teto` = 1 000 cases (<= 10 log trips, the whole log of each case travels). Past it the NEWEST 1 000 are analysed and `meta.truncado` is `true` (the UI must say "números parciais"); it is never a silently short number. Not built, proposed: at about 2 000 cases (or when this takes more than a few seconds) a `processo_metricas_fatos` projection (one row per case: dates of received/accepted/ended, value, state, track finish dates), maintained by the same sync projection that keeps `processo_indice`, so the dashboard reads rows and not logs.

### 3. The list: order by stage, filters, facets (decisions of 2026-12-07)

**Order of `GET /` (every list, done in the API BEFORE paging, so a cursor walks one stable order).** (1) The funnel stage, which is the row's own `status.codigo`, in catalogue order: `nova, em_avaliacao, devolvida, em_negociacao, expirada, documentos, contrato, sinal, financiamento, escritura, registro, encerramento`; the UI can draw one heading per `status.codigo` change. (2) Inside a stage: the nearest CURRENT deadline first (the deadline of the case's most urgent open next action = `agora.prazo`; overdue on top), cases with no deadline after. (3) Ended cases (`concluida` and the lost ones) always last (`situacao=todos|encerrados`), the most recent end first. Tiebreak everywhere: last movement (newest first), then `processo_id`. The old "unseen first" sort is gone (`filtro=nao_vistos` stays, and the badge). A corretor sees no deadlines: inside a stage his cases go by last movement. The default list still shows open cases only.

**Query params (combinable with `filtro`, `etapa`, `q`, `corretor`, `situacao`; applied before paging, `total` is the filtered total):**
- `status=<codigo>[,<codigo>...]`: any of the 17 codes (OR). Unknown / empty -> `422 {code:"filtro_invalido"}`. Allowed for the corretor.
- `pessoa=<user_id>` (staff only; a corretor sending it gets `422 filtro_invalido`, like his `corretor=`): cases whose CURRENT RESPONSIBLE (section 4: every case has one, ended ones belong to the post-sale responsible) is that user. Not a uuid -> `422 filtro_invalido`.
- `filtro=comigo` ("Minhas tarefas", staff): OPEN cases whose CURRENT STEP the viewer is the one to act on. Normally that is the case's current responsible (section 4). While the contract awaits approval (`contrato` track `aguardando_aprovacao`) the step is the approval: the case is returned to EVERY user who can approve it (dono, and every user holding `minuta.aprovar`; either one suffices), and NOT to a responsible who cannot approve. The responsible does not change (`com_quem` stays). Ended cases never. `total` and `contadores.comigo` are truthful per viewer. Approvers are also told (notice `minuta_enviada`) when a contract is sent for approval.

**Who approves contracts (revocable): the dono role AND every user holding `minuta.aprovar`; either suffices.** It is the existing per-user capability `minuta.aprovar` in `processo_permissoes`, never a role change and never `processos.dono` (so an approver who is only `admin` still has no financeiro: `403` on every financeiro route). Approving asks for NO second factor since 2026-12-08 (the approver check is unchanged). Revoking the row removes the task, the `minuta_aprovada` step from `passos_possiveis` and the permission (`403 papel_insuficiente`), with no deploy.

**`facetas`** (new top-level key beside `data`, `total`, `meta`; DEVIATION from the brief's `meta.facetas`: it is NOT under `meta`, the UI reads `response.facetas`). Response: `{data: [...], total, meta: {...}, facetas: {...}}`:
```
facetas: { status:  [{codigo, rotulo, quantidade}],      // catalogue order; only codes with quantidade > 0, plus the selected ones even at 0
           pessoas: [{user_id, nome, quantidade}] }       // staff only: the key is ABSENT for a corretor; quantidade desc, then nome
```
Each facet counts the list with every OTHER filter applied (situacao, filtro, etapa, corretor, q and the other facet's filter) but NOT its own. `pessoas` counts the same "current responsible" as the filter. `meta.contadores` ignore `status` / `pessoa`. `meta.responsaveis_validos` (bool for staff, `null` for a corretor): `false` means a required org setting of section 4 is missing/invalid.

### 4. Who is responsible: NO ORPHAN CASES (decisions of 2026-12-07; REPLACES the free choice of responsible after the acceptance)

Every case, in every status, always has ONE active responsible person: `com_quem` of the row, `agora.com_quem` of the ficha, the `pessoa=` filter and the `pessoas` facet all use the same derivation. The first ACTIVE person of the chain (a person who is inactive or left the org never counts; the chain always ends in the post-sale responsible):

| Case | Responsible |
|---|---|
| Ended: `concluida`, `recusada`, `desistida`, `preterida`, `cancelada` (also the ones that already exist) | the post-sale responsible |
| Proposal phase (`nova`, `em_avaliacao`, `devolvida`, `em_negociacao`, `expirada`) | the responsible of its next action, else the case's corretor, else the post-sale responsible |
| Accepted sale, until the keys are delivered | the default responsible, for every step (documentos, contrato, sinal, financiamento/escritura, registro, closing payment) |
| Key handover (closing track in `vendedor_pago` / `chaves_agendadas`, keys not yet delivered) | the case's corretor, else the post-sale responsible |
| Keys delivered, invoice not yet issued | the default responsible, who issues the invoice |
| Keys delivered AND invoice issued (`chaves_entregues` and `nota_fiscal_emitida` both in the log), still open | the post-sale responsible |

Steps are not forced into an order: an invoice issued BEFORE the keys stays with the default responsible until the handover (the handover is the corretor's), and once the keys are delivered the case goes to the post-sale responsible. Sending the invoice to the parties is undecided and NOT built; the server never asks a client for documents (that stays with the default responsible; no automation). Reopening an ended case restores the normal rule (`processo_reaberto` -> accepted sale). An approval never changes the responsible. DERIVED ON READ from the case's log and main stage: nothing is written, so existing cases (ended ones included) have it with no backfill, and changing the person in the configuration moves every case at once with no migration of cases. A responsible stored by an old `proxima_acao_definida` is ignored.

**Ended cases have no deadline** (`agora.prazo` null; a deadline for them is to be defined later, as the entry to post-sale), and they stay out of `filtro=comigo` ("Para fazer") and out of the late counts even though they have a responsible. "Minhas tarefas" (`filtro=comigo`) is defined in section 3. Nothing else is built for post-sale or pre-sale: this is only who the case is with.

**The two org settings are REQUIRED by the module** (data, not code; no user id in the code): two capabilities in `social_wiring.processo_permissoes`, each held by exactly ONE ACTIVE member: `processos.responsavel` (default responsible) and `processos.pos_venda` (post-sale responsible; to reassign later to a post-sale team, move the row). A missing, duplicated or inactive holder is LOUD, never a null person:
- `GET /api/assistant/processos/configuracao` (staff): `{responsavel_padrao:{user_id, capacidade, problema}, responsavel_pos_venda:{...}, validos}`; `problema` = `null | nao_configurado | mais_de_um_titular | inativo`. The deploy check reads `data.validos == true`. `meta.responsaveis_validos` on the list (`null` for a corretor) carries the same, for a banner.
- The commands that would orphan a case are refused: `proposta_aceita` needs both people; `proposta_recusada`, `proposta_desistida`, `processo_cancelado`, `processo_encerrado` need the post-sale one. Answer `409 {code:"responsaveis_nao_configurados", detail, faltando:["responsavel_padrao"|"responsavel_pos_venda"]}`.
- While a setting is invalid the derivation still falls through the chain (an inactive default responsible: the sale shows the post-sale one); `com_quem` is `null` only if the post-sale responsible itself is missing/inactive (and then the commands above are refused).
- Production: migration `405_processo_rev8_responsavel_padrao.sql` (apply BEFORE the image: it widens the CHECK so the capability rows can exist). The two capability rows are configured by the operator for each org (the release steps live outside this repository); then `GET /configuracao` must answer `validos: true`. The approvers are users holding `minuta.aprovar` (plus the dono role); an approver stays an org `admin`, never `processos.dono`, and `/eu` `capacidades` lists only `minuta.aprovar` / `processos.dono` (the two configuration capabilities are not shown to the UI). Moving a configured person is data only: the holders are read from `processo_permissoes` on EVERY request (no cache anywhere), so changing the single `processos.pos_venda` row re-derives every ended case, and the post-sale step of the open ones, on the very next request, with no migration of cases. TWO holders of the same capability: NONE is used (never a silent pick; a warning is logged), `GET /configuracao` says `problema: mais_de_um_titular` and `validos: false`, the commands that need the person are refused with the 409 above, and the chain falls through (open sales go to the default responsible; ended cases have `com_quem: null` until exactly one holder remains). To hand over: delete the old row and insert the new one in one transaction (or insert first and delete right after: the gap shows the banner, nothing else).

### 5. Setting the deadline (no automatic deadline per stage: a product decision)

Command `proxima_acao_definida`, `POST /{id}/comandos/proxima_acao_definida`, staff (dono/admin; a corretor gets `403`). Works in the proposal phase and after the acceptance. It is NOT in `passos_possiveis`; the screen offers "Definir prazo" from `ficha.pode.definir_responsavel_prazo` (`true` for staff on an open case; `false` for a corretor and for an ended case, where the command answers `409 processo_encerrado|processo_cancelado`).

**This sale's own next step (two small icons on the sale page: "Próxima data", "Próximo passo").** The same command carries an optional `texto` (max 300): a person's own wording for THIS sale only. When present the stored next action is marked `livre: true` and `ficha.trilhas[x].proxima_acao.livre` (and the proposal phase's) says so; absent/empty `texto` keeps the standard wording. The standard steps (`passos_possiveis`) are the same for everyone and are not touched; a standard step of the track (`para`) takes the free wording back (`livre` dropped, the date stays). The date and the text change independently (the screen resends the current one with the other). No new command, no new event, no migration.

Accepted sale (what the UI sends: the deadline only, no responsible):
```
{ "expected_version": <int>, "trilha": "<ficha.etapa_principal.trilha: documentos|contrato|sinal|financiamento|escritura|registro|encerramento>", "prazo": "YYYY-MM-DD" }
```
`prazo`: today or later (`422 prazo_no_passado`); `null` = no deadline. `texto` is optional here (server default `"Prazo: <etapa>"`). Sending `responsavel_user_id` for an accepted sale is `422 campo_invalido` (chave `responsavel_user_id`): the responsible is the organisation's. Proposal phase (unchanged): `{expected_version, trilha: "proposta", responsavel_user_id, prazo, texto}`, responsible and text required. Answer `200` with the refreshed view like every command. Undo: `proxima_acao_removida {trilha, expected_version}`.
