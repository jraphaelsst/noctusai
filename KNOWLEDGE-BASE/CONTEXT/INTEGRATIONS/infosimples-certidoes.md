# InfoSimples certidões — what the docs say vs. what we observe (social-wiring)

> **Purpose.** Reference for the InfoSimples certidão integration
> (`products/social-wiring/backend/app/modules/certidoes/`): the contract we rely on, the Receita
> "positiva com efeitos de negativa" (PCEN) 2ª-via rule, and a **living** section of behaviour we
> measured ourselves — so our docs can become better than the vendor's.
>
> **Owner directive (2026-10-01).** "Implement a watcher on this process to catch signals so we find
> value regarding 'positiva com efeitos de negativa', so we can improve our own docs and be better
> than their official docs and API … deal well with the process itself and learn and improve/increase
> our repertoire." Reporting is not the goal — the learned classification feeds back into runtime
> behaviour (§3) and into this doc + the artifact's knowledge sidecar (§5).

## 1 · Receita / PGFN (`receita-federal/pgfn`) — documented contract

Source: `https://api.infosimples.com/consultas/docs/receita-federal/pgfn.md`.

- For a person/company holding a PCEN certidão the PGFN portal **cannot issue a new one**. The vendor's
  recipe is `preferencia_emissao=2via`: the API retrieves the still-valid previously issued certidão
  ("o efeito prático para uso da certidão é o mesmo de emitir uma nova certidão"). Vendor suggestion:
  always prefer 2ª via.
- `preferencia_emissao`: `nova` (default) | `2via`. `birthdate` required for CPF.
- Response `data[0]` carries (among others): `tipo` ("Positiva com efeitos de negativa" / "Negativa" …),
  `situacao`, `emissao_data`, `validade` / `validade_data` / `validade_prorrogada`,
  `conseguiu_emitir_certidao_negativa`, `certidao_codigo`. `header.price` + `header.billable` give the cost.
- Failure range: `code in range(600, 799)`. **The docs give NO code or message for "nova refused because a
  PCEN is in force"** — that is the gap the watcher measures.

## 2 · How the integration behaves (code, not docs)

- `service._fetch_certidao` — every HTTP call is turned into an observation row
  (`aprendizado.montar_observacao`), success or failure, **every tipo** (not only Receita).
- Receita (`segunda_via_fallback`): `nova` refused in the 600–798 range ⇒ ONE `2via` retry (no backoff),
  unless the failure signature is **confirmed transitória** (§3). The result is stamped
  `api_response.noctus_segunda_via` and the visible note "2ª via — data de emissão original".
- Per-documento shortcut: when this exact documento's latest successful Receita emission was a PCEN 2ª via
  whose printed validity still covers today, the first call is `2via` (a `nova` would be a billed call that
  must fail); if that `2via` is itself refused, one `nova` follows.
- `resultado` is set deterministically to `positiva_com_efeito_de_negativa` from the source's own printed
  `data[0].tipo` (Receita only) — no AI guess.
- LGPD: observations store **no token, birthdate, name or full CPF/CNPJ**. `params` is an allowlist
  (`tipo`, `abrangencia`, `modelo`, `preferencia_emissao`) plus the *names* of the keys sent; the documento is
  an org-scoped HMAC (`documento_hash`, salt env `CERTIDAO_OBS_SALT`).
- Recording is best-effort: a failure is logged at ERROR and never breaks the emission.
- **Pre-call requirements (F112/F113).** `registry.pendencia_pre_chamada` runs before every paid call: a
  tipo's `requer_credencial` (org GOV.BR login) or `requer_campos` (`{tipo_documento: (consulta field,…)}` —
  `cnd_federal` declares `{"cpf": ("data_nascimento",)}`) unmet ⇒ InfoSimples is NOT called; the cell parks
  `pendente` with a pt-BR message (`credencial_govbr` | `dados_parte` pendência, `tipo_de_pendencia`). Class
  guards for undeclared requirements: a login-naming failure (`e_erro_login_govbr`, 606 and 604) or a
  "parâmetro obrigatório" failure (`e_erro_parametro_obrigatorio`) parks the same pendência + logs a WARNING.
  A 606 is never retried nor 2ª-via'd (the same request fails the same way). Observed: `trf3` once answered
  606 "são necessários os seguintes parâmetros adicionais: nome_mae, birthdate, tipo_documento, documento"
  (1 of 73 calls, 29 successes) and `trf3_sp` once asked `telefone`/`endereco`/`tipo_telefone` — the TRF3
  site's conditional "dados complementares" step, so NOT declared pre-call; instead the builder sends
  `nome_mae`/`birthdate`/`tipo_documento=2`+`documento` (RG) whenever the consulta knows them, and the guard
  parks the rest as a `dados_parte` pendência naming each field.
- **Account/vendor-level refusals are not retried (2026-11-07).** `registry.falha_de_conta_ou_fonte`: 603
  (sem saldo / token recusado), 615 whose text says "API pausada" and 608 (excesso de tentativas do TRF)
  end the fetch at once — no backoff retries, no 2ª via — and the row carries a pt-BR reason
  (`MSG_SEM_SALDO`, `MSG_API_PAUSADA`, …) with the raw answer kept in `api_response`. Prod saw 257 CENPROT
  calls answered "API pausada" and 19 "sem saldo" (vendor/account side: owner action, not a code fix). A plain
  615 without "pausada" (source momentarily down) keeps the retry loop.
- **CENPROT moved to `ieptb/protestos` (2026-12-18).** InfoSimples retired the SP-only `cenprot-sp/protestos`
  ("não está mais disponível desde que o site oficial foi reformulado"): prod answered 379/379 calls with 615
  "API pausada" / 603 — not a pause, a dead endpoint. `ieptb/protestos` ("IEPTB (CENPROT) / Protestos") is the
  national search: POST with the org's GOV.BR login (`params_fn: govbr`, `requer_credencial: govbr` — no login =
  `credencial_govbr` pendência, no billed call); the GOV.BR CPF must hold an account at pesquisaprotesto.com.br
  and the source caps requests per login per day. The vendor `timeout=600` is sent (`timeout_fonte`) and our
  HTTP wait is 660 s. The answer states its own verdict: `quantidade_titulos == 0` / no `cartorios` = negativa,
  any title = positiva (a count that contradicts the cartórios stays undetermined); `emitida_em` =
  `consulta_data`; the operator summary is `registry.resumo_cenprot` (count, cartórios/UFs, total value) — no AI
  call. There is NO protocol number in the response (`NOC-REMEDIATE[cenprot-ieptb-resposta-real]`: confirm on the
  first live 200); SP cartórios carry no detail (`ieptb/protestos/detalhes-sp`,
  `NOC-REMEDIATE[cenprot-ieptb-detalhes-sp]`). Stored legacy `cenprot-sp` answers keep their
  `protocolo_consulta` read.
- **TJSP e-SAJ in two steps (2026-12-21, migration 437).** `tjsp_esaj` = "Certidão Estadual de Distribuições
  Cíveis". Step 1, `tribunal/tjsp/pedido-certidao` (modelo 4, `email_envio`), only returns a protocol
  (`numero_pedido`, `pedido_data`); step 2, `tribunal/tjsp/obter-certidao` (`numero_pedido`, cpf/cnpj,
  `pedido_data` ISO), returns the PDF once the court releases it. The legacy `tjsp` type stored the RECEIPT as if
  it were the certidão; it is never requested any more, its rows keep reading. **CPF**: `nome_completo` + RG (or
  `cin`), and the PDF may carry the homonym clause (`negativa_com_homonimos`), so the verdict comes from the PDF
  text, never from `conseguiu_emitir_certidao_negativa`. **CNPJ**: `razao_social` + CNPJ, no RG, no homonyms.
  - State: `certidao_resultados.pedido_*` + `pedido_estado.py`. `na_fila` without a number = waiting its turn;
    with a number = waiting for the PDF; `pendente` = the operator's upload slot, never turned into a pedido. A
    pedido alone is never `sucesso`, and a 612 to a pedido is an error, not a negativa.
  - One queue and one 45-min cooldown per org, shared with legacy `tjsp` (same source, 1 request / 30 min).
  - The pedido is billed and not idempotent: single attempt, claimed by a conditional UPDATE, no re-request while
    one is open (409 `PEDIDO_EM_ABERTO`), the same document's open pedido (30 days) is reused, and a lost answer
    becomes an error that says the pedido may exist.
  - Fetch: `pedidos_tjsp.buscar_pedidos`, from the 5-min sweep, 12 spaced attempts (10 min to 24 h, ~5 days), then
    an error naming the pedido; "tentar de novo" resumes the same one. The PDF goes through
    `process_manual_extraction`, the manual upload's reader; an upload made meanwhile wins.
  - Not documented, only a live call confirms: `NOC-REMEDIATE[tjsp-esaj-resposta-real]`: the code answered while the
    PDF is not out, and whether `site_receipt` of obter-certidao is the certidão itself — 2026-12-21.
- **TJSP e-Proc: we ask, the court e-mails (2026-12-21).** `tjsp_eproc` calls `tribunal/tjsp/pedido-civel`
  (`email` = the org's `infosimples_email_envio`, `finalidade` "Levantamento para venda de imóvel", `instancia` 1,
  GOV.BR login). **CPF**: `cpf` + `nome`. **CNPJ**: `cnpj` + `razao_social` + `pais` "Brasil" + `uf` + `municipio` of
  the HEAD OFFICE (the certidão covers the CNPJ root). No endpoint returns the certidão.
  - Head office (`certidoes/sede_empresa.py`): `atendimento_partes.pj_sede_*` when typed, else the public CNPJ
    registry (`cnpj_registry`, now with `municipio`/`uf`/`matriz`); a branch is looked up as its matriz (`0001`).
    Unknown = pendência `sede_empresa`, nothing billed, never guessed. `empresas` keeps no address (migration 167).
  - After the pedido the cell is `pendente` with `pedido_numero` and pendência `aguardando_email_tjsp`; uploading the
    PDF closes it. No polling, no queue, no cooldown (the source documents none for this endpoint).
  - Not asked again for 30 days while open (409 `PEDIDO_EM_ABERTO`). A certidão issued on/after the pedido's day and
    attached to another row of the same person counts as its answer (`pedido_estado.pedido_atendido`).
  - `NOC-REMEDIATE[tjsp-eproc-leitor-de-email]`: reading the mailbox waits for the owner to choose it and consent —
    2026-12-21. Not live-tested: the municipality spelling the source accepts (we send the registry's: upper case,
    no accents).
- **Every tipo declares** `requer_campos` for both `cpf` and `cnpj` (empty allowed) plus a one-line
  `requisitos_evidencia`; `test_certidoes_requisitos.TestTodoEndpointDeclara` refuses an undeclared endpoint and
  a declared field its builder never sends. Credentials live in `registry.CREDENCIAIS` (`govbr`, `email_envio` —
  TJSP's delivery address, pendência `credencial_email`). A CIN holder (RG == CPF) goes to TJSP as `cin` (the
  docs: an RG filled with the CPF is not processed). `registry.requisitos_catalogo()` feeds
  `GET /api/guia-documentos`.

### 2a · Requisitos por tipo (generated)

<!-- AUTOGEN:certidoes-requisitos:begin -->
<!-- DO NOT EDIT BY HAND — regenerate via `app.modules.certidoes.registry.bloco_requisitos_kb()`. -->

| Tipo | Endpoint | CPF exige | CNPJ exige | Credencial do escritório | Evidência |
|---|---|---|---|---|---|
| `cnd_federal` | `receita-federal/pgfn` | `data_nascimento` | — | — | docs receita-federal/pgfn: birthdate obrigatório para CPF; prod 606 'birthdate é obrigatório' (F113) |
| `trf3_sp` | `tribunal/trf3/certidao-distr` | — | — | — | docs tribunal/trf3/certidao-distr: dados complementares só quando o TRF3 pede; prod 30/71 emitidas sem eles, 1 pedido condicional (606) |
| `trf3` | `tribunal/trf3/certidao-distr` | — | — | — | docs tribunal/trf3/certidao-distr: dados complementares só quando o TRF3 pede; prod 29/73 emitidas sem eles, 1 pedido condicional (606) |
| `trt2_digital` | `tribunal/trt2/ceat-digital` | — | — | — | docs tribunal/trt2/ceat-digital: só cpf/cnpj_raiz; prod sem 606 |
| `trt2_fisico` | `tribunal/trt2/ceat` | `nome` | `nome` | — | docs tribunal/trt2/ceat: 'nome' obrigatório (cpf e cnpj) |
| `cnd_trabalhista_tst` | `tst/cndt` | — | — | — | docs tribunal/tst/cndt: só cpf/cnpj; prod sem 606 |
| `tjsp` | `tribunal/tjsp/pedido-certidao` | `nome`, `rg` | `nome` | `email_envio` | docs tribunal/tjsp/pedido-certidao: email_envio* + nome; prod 606 'rg não pode ser vazio caso cpf' (3x) |
| `cenprot` | `ieptb/protestos` | — | — | `govbr` | docs ieptb/protestos: cpf/cnpj + login GOV.BR (login_cpf/login_senha) com conta em pesquisaprotesto.com.br; cenprot-sp/protestos aposentado (prod 379/379 falhas 615/603) |
| `certidao_unica_sp` | `sefaz/sp/certidao-debitos` | — | — | `govbr` | docs sefaz/sp/certidao-debitos (SIDEB eCND) + prod 606/604: login GOV.BR (login_cpf/login_senha); nenhum dado da parte; CNPJ sai pela raiz de 8 dígitos |
| `tjsp_esaj` | `tribunal/tjsp/pedido-certidao` | `nome`, `rg` | `nome` | `email_envio` | docs tribunal/tjsp/pedido-certidao (modelo 4) + obter-certidao; prod 606 'rg não pode ser vazio caso cpf' (3x) |
| `tjsp_eproc` | `tribunal/tjsp/pedido-civel` | `nome` | `nome` | `govbr`, `email_envio` | docs tribunal/tjsp/pedido-civel: email + finalidade + instancia + login GOV.BR; CNPJ exige pais/uf/municipio da sede (cadastro público do CNPJ) |
<!-- AUTOGEN:certidoes-requisitos:end -->

## 3 · The learned trigger

A failure is fingerprinted as a **signature** = `"<code>|<message>|<errors>"`, lowercased, accent-folded,
every digit/URL/e-mail stripped (so protocol numbers and dates do not split identical failures).

For each `nova` failure the outcome is read off the next calls:

| Outcome | Meaning |
|---|---|
| `pcen` | the immediate 2ª via succeeded **and** `data[0].tipo` is PCEN |
| `transitoria` | the 2ª via failed too, or a later `nova` for the same documento+tipo succeeded |
| `via2_outro` | the 2ª via succeeded but is not PCEN (informational) |

A signature is **confirmed** only with `LIMIAR_CONFIRMACAO = 3` conclusive observations **and** a
`MARGEM_CONFIRMACAO = 3×` lead over the opposing class; otherwise `desconhecida`. Effect on
`service._precisa_segunda_via`: confirmed **transitória** ⇒ no 2ª-via retry (saves the billed call);
confirmed **pcen** and **desconhecida** ⇒ retry exactly as before (unknown = try once, record, learn).

Every reclassification is an append-only row in `certidao_emissao_aprendizados` (when did the system learn
what) and a `WARNING` log line carrying the marker `CERTIDAO_APRENDIZADO` for the ops log review.

## 4 · Contract gate for the Receita PCEN 2ª via (owner decision A + amendment, 2026-10-01)

The 2ª via carries the ORIGINAL emission date by design, so the 30-day emission rule would reject a perfectly
valid certidão. Narrow exception (`contrato_gerador/certidao_pcen.py` — ONE rule shared by the contract gate,
the per-party cell and the party summary): `resultado = PCEN ∧ came via 2ª via ∧ validade parsed` ⇒ judged by
the **printed validity** (`validade_ate ≥ data de assinatura`). All other tipos/cases keep the 30-day rule.

It is never a silent pass: the readiness report gets a `confirmacoes` entry and the contract is **not
`pronto`** until the operator acknowledges it ("Entendi — seguir com esta certidão") or asks support
("Tenho dúvida — falar com o suporte"). The acknowledgment is stored per resultado
(`certidao_resultados.pcen_ciente_por/_em/_validade`), is valid only for the printed validity it was given for,
and is cleared whenever the row is re-processed. `POST …/gerar` re-checks it.
"Tenho dúvida" routes to the office's **support contact** — `org_dados_cadastrais.suporte_*` (migration 189,
Configurações → Imobiliária → Contato de suporte). It is deliberately separate from the lead-notification
recipients (owner decision 2026-10-02) and never falls back to them: unset ⇒ the UI says none is configured.

## 5 · Comportamento observado (vs documentação oficial)

Regenerate with the MCP tool (dev-side; commit the result):

```
noctus.dev.certidoes_emissao_aprendizado mode=report   # read-only: stats, signatures, novos aprendizados
noctus.dev.certidoes_emissao_aprendizado mode=sync     # idempotent: rewrites the region below + the sidecar
```

The same run updates the artifact's knowledge sidecar
`products/social-wiring/backend/app/modules/certidoes/infosimples.knowledge.yaml` (`[observado]` entries of
known_facts / errors_encountered / drifts_surfaced — hand-written entries are preserved). Output is derived
only from the data, so re-running on unchanged data writes nothing.

### Certidão Única de Débitos (SP) — `certidao_unica_sp` (2026-12)

[Resolução Conjunta SFP/PGE nº 1/2026] Desde ~14/10/2026 SEFAZ-SP e PGE-SP emitem UMA certidão pelo SIDEB
(validade 90 dias; 180 no Cadastro Fiscal Positivo) no lugar de `cnd_fazenda_sp` + `divida_ativa_sp`. Um tipo
automático só, endpoint `sefaz/sp/certidao-debitos` (o mesmo que `cnd_fazenda_sp` já chamava; `pge/sp/cndt` foi
aposentado), `requer_credencial='govbr'` (`login_cpf`/`login_senha`; certificado A1 `pkcs12_*` não tem
caminho de credencial). CNPJ sai pela raiz de 8 dígitos. Atendimento: **dias úteis, 06h–21h (Brasília)**.

- **Janela**: fora dela a linha fica `na_fila` ("A SEFAZ-SP só atende em dias úteis…"), sem chamada e sem cobrança;
  o varredor de 5 min (`scheduler.sweep_stranded` → `service.agendar_retomada_janela`) retoma quando abre.
  Feriados nacionais não são modelados (uma chamada em feriado falha como qualquer falha da fonte).
- **Número**: `certidao_codigo` (código de controle) antes de `numero`; `resultado='negativa'` só quando
  `certidao_negativa` E `conseguiu_emitir_certidao_negativa` vêm `true` — o resto fica para o leitor do texto
  impresso (`certidao_resultado.LEITORES['certidao_unica_sp']`) ou para um humano.
- **Legado**: um cartão que ainda guarda `cnd_fazenda_sp`/`divida_ativa_sp` com documento ou leitura continua
  mostrando-o na linha 5.11 (`separar_legado_da_unica`: o com apontamento primeiro, depois o mais novo); sem
  documento, a linha legada some da vista (nada é apagado) e a Única aparece vazia. O contrato continua aceitando
  o par antigo enquanto o cartão tiver OS DOIS lidos e nenhuma Única válida (`derivacao.tipos_exigidos`).
- **Não comprovado**: a resposta viva da certidão unificada (nenhuma chamada real foi feita); confirmar na primeira
  emissão `numero`/`emitida_em`/`validade_ate`/`resultado` (`NOC-REMEDIATE[certidao-unica-resposta-real]`).

<!-- BEGIN observed-behaviour (generated by noctus.dev.certidoes_emissao_aprendizado) -->
Gerado a partir de `certidao_emissao_observacoes` / `certidao_emissao_aprendizados` (`noctus.dev.certidoes_emissao_aprendizado mode=sync`). Não editar à mão.

Observações analisadas: **1206** (limiar de confirmação: 3, margem: 3×).

### `cenprot`

- Chamadas: 303 · sucesso: 0 (0%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `615|o site ou aplicativo de origem parece estar indisponivel|a api foi pausada temporariamente o motivo mais provavel para isso ter sido feito e instabilidade na fonte de origem se voce notou que a fonte de origem esta se comportando normalmente entre em contato com o suporte via email` | 282 | desconhecida |
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 21 | transitoria |

### `cnd_fazenda_sp`

- Chamadas: 120 · sucesso: 6 (5%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `615|o site ou aplicativo de origem parece estar indisponivel|a api foi pausada temporariamente o motivo mais provavel para isso ter sido feito e instabilidade na fonte de origem se voce notou que a fonte de origem esta se comportando normalmente entre em contato com o suporte via email` | 48 | desconhecida |
| `606|parametros obrigatorios nao foram enviados por favor verifique a documentacao de uso do servico|um dos pares de parametros deve ser informado para login no gov br login cpf login senha ou pkcs cert pkcs pass` | 30 | desconhecida |
| `604|a consulta nao foi validada antes de pesquisar a fonte de origem|o portal de origem da consulta sefaz sp certidao negativa de debitos passou a exigir autenticacao via gov br para realizar a consulta passe a informar os parametros login cpf e login senha ou pkcs cert e pkcs pass para autenticacao` | 18 | desconhecida |
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 18 | transitoria |

### `cnd_federal`

- Chamadas: 146 · sucesso: 65 (45%) · emissões PCEN: 0
- Retentativas 2ª via: 18 (sem sucesso: 16) · custo: R$ 2.4000 (sem sucesso: R$ 1.8000)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|` | 20 | transitoria |
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 19 | transitoria |
| `611|os dados estao incompletos no site ou aplicativo de origem e nao puderam ser retornados|as informacoes disponiveis na receita federal sobre o contribuinte sao insuficientes para emitir a certidao pela internet` | 18 | transitoria |
| `620|o site ou aplicativo de origem emitiu um erro que provavelmente nao mudara em breve para esta consulta leia o para saber mais|inscricao no cnpj inapta omissao de declaracoes emissao de certidao nao permitida` | 9 | transitoria |
| `615|o site ou aplicativo de origem parece estar indisponivel|` | 6 | desconhecida |
| `|readtimeout|` | 3 | desconhecida |
| `606|parametros obrigatorios nao foram enviados por favor verifique a documentacao de uso do servico|o parametro birthdate e obrigatorio para a consulta por cpf deve estar no formato aaaa mm dd` | 3 | desconhecida |
| `611|os dados estao incompletos no site ou aplicativo de origem e nao puderam ser retornados|as informacoes disponiveis na receita federal e na procuradoria geral da fazenda nacional sobre o contribuinte sao insuficientes para emitir a certidao pela internet` | 2 | desconhecida |
| `615|o site ou aplicativo de origem parece estar indisponivel|nao foi possivel emitir a certidao tente novamente em alguns minutos` | 1 | desconhecida |

### `cnd_trabalhista_tst`

- Chamadas: 100 · sucesso: 82 (82%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 18 | transitoria |

### `trf3`

- Chamadas: 170 · sucesso: 67 (39%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|` | 44 | transitoria |
| `|readtimeout|` | 36 | desconhecida |
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 19 | transitoria |
| `608|os parametros foram recusados pelo site ou aplicativo de origem que processou esta consulta|os dados enviados foram recusados pelo site do trf devido ao envio de muitas tentativas em pouco tempo desse mesmo cpf cnpj tente novamente mais tarde` | 2 | desconhecida |
| `606|parametros obrigatorios nao foram enviados por favor verifique a documentacao de uso do servico|sao necessarios os seguintes parametros adicionais para solicitar esta certidao nome mae birthdate tipo documento e documento` | 1 | desconhecida |
| `|remoteprotocolerror server disconnected without sending a response|` | 1 | desconhecida |

### `trf3_sp`

- Chamadas: 164 · sucesso: 66 (40%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|` | 41 | transitoria |
| `|readtimeout|` | 38 | desconhecida |
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 19 | transitoria |

### `trt2_digital`

- Chamadas: 104 · sucesso: 81 (78%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 18 | transitoria |
| `600|um erro inesperado ocorreu e sera analisado|` | 3 | desconhecida |
| `609|tentativas de consultar o site ou aplicativo de origem excedidas|` | 2 | desconhecida |

### `trt2_fisico`

- Chamadas: 99 · sucesso: 81 (82%) · emissões PCEN: 0
- Retentativas 2ª via: 0 (sem sucesso: 0) · custo: R$ 0 (sem sucesso: R$ 0)

| Assinatura da falha | Ocorrências | Classe |
|---|---:|---|
| `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` | 18 | transitoria |

### Aprendizados em vigor

- `cnd_federal` · `603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api` → **transitoria** (desde 2026-10-23)
- `cnd_federal` · `611|os dados estao incompletos no site ou aplicativo de origem e nao puderam ser retornados|as informacoes disponiveis na receita federal sobre o contribuinte sao insuficientes para emitir a certidao pela internet` → **transitoria** (desde 2026-10-23)
- `cnd_federal` · `618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|` → **transitoria** (desde 2026-10-23)
- `cnd_federal` · `620|o site ou aplicativo de origem emitiu um erro que provavelmente nao mudara em breve para esta consulta leia o para saber mais|inscricao no cnpj inapta omissao de declaracoes emissao de certidao nao permitida` → **transitoria** (desde 2026-11-03)

### Sugestões

- cenprot: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_fazenda_sp: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_federal: a assinatura '618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|' é transitória (5 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_federal: a assinatura '615|o site ou aplicativo de origem parece estar indisponivel|' ainda é desconhecida (faltam ~2 observações conclusivas).
- cnd_federal: a assinatura '611|os dados estao incompletos no site ou aplicativo de origem e nao puderam ser retornados|as informacoes disponiveis na receita federal sobre o contribuinte sao insuficientes para emitir a certidao pela internet' é transitória (3 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_federal: a assinatura '|readtimeout|' ainda é desconhecida (faltam ~3 observações conclusivas).
- cnd_federal: a assinatura '620|o site ou aplicativo de origem emitiu um erro que provavelmente nao mudara em breve para esta consulta leia o para saber mais|inscricao no cnpj inapta omissao de declaracoes emissao de certidao nao permitida' é transitória (3 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_federal: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- cnd_federal: a assinatura '606|parametros obrigatorios nao foram enviados por favor verifique a documentacao de uso do servico|o parametro birthdate e obrigatorio para a consulta por cpf deve estar no formato aaaa mm dd' ainda é desconhecida (faltam ~2 observações conclusivas).
- cnd_federal: a assinatura '611|os dados estao incompletos no site ou aplicativo de origem e nao puderam ser retornados|as informacoes disponiveis na receita federal e na procuradoria geral da fazenda nacional sobre o contribuinte sao insuficientes para emitir a certidao pela internet' ainda é desconhecida (faltam ~2 observações conclusivas).
- cnd_federal: a assinatura '615|o site ou aplicativo de origem parece estar indisponivel|nao foi possivel emitir a certidao tente novamente em alguns minutos' ainda é desconhecida (faltam ~2 observações conclusivas).
- cnd_trabalhista_tst: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- trf3: a assinatura '618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|' é transitória (5 casos) — o gatilho já NÃO pede 2ª via para ela.
- trf3: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- trf3: a assinatura '|readtimeout|' ainda é desconhecida (faltam ~3 observações conclusivas).
- trf3_sp: a assinatura '|readtimeout|' ainda é desconhecida (faltam ~3 observações conclusivas).
- trf3_sp: a assinatura '618|o site ou aplicativo de origem esta sobrecarregado tente novamente em alguns instantes|' é transitória (5 casos) — o gatilho já NÃO pede 2ª via para ela.
- trf3_sp: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- trt2_digital: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
- trt2_fisico: a assinatura '603|o token informado nao tem autorizacao de acesso ao servico verifique se ele continua ativo e se ele nao possui algum limite de uso especificado|a conta esta sem saldo adicione saldo para conseguir usar a api' é transitória (6 casos) — o gatilho já NÃO pede 2ª via para ela.
<!-- END observed-behaviour -->

## 5b · Live probe — 2026-11-07 (owner-requested, 6 tipos, real One Consultoria consultas)

Run inside the prod `noctus-social-wiring` container through the app's own `_fetch_certidao` and credential chain; every call is recorded in `certidao_emissao_observacoes` with `resultado_id IS NULL`. Cost R$0.84; failed calls weren't billed.

| tipo | doc | result | what it settles |
|---|---|---|---|
| `cnd_trabalhista_tst` | CPF | 200, 3.0 s | Working. |
| `trf3_sp` | CNPJ | 200, 21 s | Working; well under the 240 s cap today. The 14-day p95 of 241 s is source-side slowness, not our timeout being wrong. |
| `trf3` | CPF | 200, 20 s | Working. |
| `trt2_digital` | CNPJ | 600 "erro inesperado" ×3, free | The full 14-digit CNPJ sent as `cnpj_raiz` IS accepted: 38 CNPJ successes all-time, 3 more on 2026-11-07 from real use. The 600 is specific to this one company (vendor-side "será analisado"), not a format bug. |
| `cnd_federal` | CPF + birthdate | 615 "indisponível" ×3, free | Receita source momentarily down (44 s, then fast 615s). Transient; the same day's real use emitted fine. |
| `cenprot` | CNPJ | 615 "API pausada" ×3, free | The vendor pause is STILL in effect. Owner support ticket needed; until then CENPROT stays manual upload. **Superseded 2026-12-18:** the endpoint was retired, not paused — CENPROT now calls `ieptb/protestos` (§2). |

Not probed: `cnd_fazenda_sp` / `divida_ativa_sp` (need the org's gov.br login, which isn't configured; the registry parks them as `pendente` without a billed call) and `tjsp`.

## 6 · Composes with

`KB § PATTERNS/common/build-learn-cache-mindset.md` (the sidecar) · `KB § PATTERNS/backend/seed-fake-real-adapter.md` ·
`KB § PATTERNS/common/remediation-markers.md`.
