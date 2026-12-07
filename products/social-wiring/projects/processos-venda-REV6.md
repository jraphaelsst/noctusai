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
   `[{comando, trilha|null, rotulo, tipo:"principal"|"secundario"|"perigo", pede:[{chave,rotulo,tipo,onde:"data"|"motivo"|"raiz",opcoes?:[{valor,rotulo}],obrigatorio}], bloqueado:null|"frase pt-BR", aal2:bool}]`.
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
    AAL2 + the capability: that gate does NOT change. Clause endpoints stay server-side, unused by the UI.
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
- Words: no v1, trilha, frente, subetapa, minuta, modalidade, AAL2. Use versão, etapa, contrato, forma de pagamento, código do celular.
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
10. The BFF forwards the user's JWT (AAL2) on `POST /{id}/comandos/minuta_aprovada` (the real route; the old pattern named a deferred 501 route).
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
