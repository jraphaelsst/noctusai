# SPEC — Processos de venda da ONE + Assistente do Gilson

> Status: **consolidado 2026-12-05** (owner interview, sessão noctusai-0e). Fonte viva com histórico das decisões:
> https://claude.ai/artifact/Y9i5AdXgdKw3mgkJeeGeXh. Este arquivo é a versão que o build segue.
> Nenhum nome de cliente, CPF ou transcrição entra aqui (dados de AMOSTRA apenas).

## 1. Problema

O Gilson (gestor comercial e dono da ONE Consultoria) conduz pessoalmente cada venda da proposta até o aceite, e o
time leva o processo do contrato até as chaves. Hoje:

- a proposta chega picada por WhatsApp, ligação e e-mail; o jurídico (Marina) leva ~1 h por contrato quando a
  informação vem completa e até 1 dia quando não vem; ~15 processos correm em paralelo;
- o contrato vai e volta até ~20 vezes, porque compradores e vendedores revisam com IA (cláusulas sem base no
  Código Civil, que tiram garantias do vendedor); o Gilson perdeu 6–8 h num único caso;
- ninguém sabe "com quem está a bola"; corretores e clientes ligam para o Gilson para saber o status;
- o WhatsApp e o e-mail do Gilson estão lotados, e ele não sabe o que responder primeiro.

Sinal de sucesso: o Gilson abre o celular e vê só o que espera decisão dele; o corretor acompanha sozinho; ninguém
pergunta status por telefone; o contrato fecha em menos rodadas.

## 2. Decisões (owner, 2026-12-05)

| # | Decisão |
|---|---|
| D1 | Org: ONE Consultoria (org One). |
| D2 | **Todas as telas no `assistant`** (mobile-first). O **agregado vive no social-wiring (SW)**; o assistant é cliente da API de comandos do SW. Cadeia de escrita: assistant → SW → Vista (outbox, motivo + nota datada). Na fase 1 o SW lê do Vista. |
| D3 | Event-store (E2) por **negociação** (seed `es_*` + `execute()`), `imported_initial_state` no corte; quadro, ficha, Status e linha do tempo são projeções. |
| D4 | Fonte da verdade por campo: processo (etapa, subetapa, campos de status, comentários, próxima ação) = nosso; cadastro (cliente, imóvel, valor de tabela) = Vista. |
| D5 | O sistema começa em **"proposta recebida"**; leads e funil anterior não aparecem. |
| D6 | O processo nasce quando o **corretor registra a proposta** (admins também podem abrir). |
| D7 | Etapas **e subetapas**, com campos de status estruturados em todas. |
| D8 | **Duas assinaturas**: financiado = contrato de compra e venda (CCV) + contrato do banco; à vista = CCV + escritura. |
| D9 | Fim: … → chaves → nota fiscal → encerrado. |
| D10 | Contrato: admin/Marina redige → **Gilson ou Marina aprovam** (vira vigente) ou devolvem com apontamentos → enviado às partes; cada pedido das partes vira apontamento e o ciclo se repete. **Revisado 2026-12-05 (dono):** Marina também dá o aceite e **pode aprovar a minuta que ela mesma redigiu** (sem segunda revisão obrigatória); quem redige pode também "enviar para aprovação" para o outro revisar. Aviso de minuta enviada/aprovada vai para **Gilson, Marina e Raphael** (dono da NoctusAI). Substitui "só o Gilson aprova". |
| D11 | Papéis: Gilson = dono (acesso total, MFA). Admins = Josi, Tami (secretárias), Marina (jurídico; contratos do negócio e do financiamento), Cindy (corretora com papel de admin aqui) — **todos os admins fazem tudo**, com log de quem fez o quê. Corretores = só os processos das casas deles, **só aba Status + registrar propostas**. |
| D12 | Indicador **"não visto"** por usuário, como conversas não abertas do WhatsApp. |
| D13 | Avisos: WhatsApp interno + e-mail + resumo diário do Gilson. **Revisado 2026-12-05 (dono):** o WhatsApp dos avisos usa a **seam da Julia** — mesmo número e mesma conexão da ONE, já em produção — então os avisos nascem funcionando. A conexão do WhatsApp do próprio Gilson (para a triagem, D15) é feita depois pela UI da plataforma e não é pré-requisito dos avisos. |
| D14 | Documentos: upload no sistema (bucket privado, URL assinada curta, acesso registrado) + "Baixar pasta do processo" (.zip) ao encerrar. Documentos pessoais apagáveis a pedido; certidões da venda ficam. |
| D15 | Triagem IA: WhatsApp (WAHA, número atual, risco aceito por escrito) + Gmail (Workspace; app externo em produção não verificado, `gmail.modify`, admin do Workspace da ONE marca o app como confiável). **Acesso (dono, 2026-12-05): o módulo de WhatsApp/e-mail — conversas, análises, priorizações — é visível só para Gilson e Raphael.** Negociações e acompanhamento de contratos seguem acessíveis a todos conforme os papéis. |
| D16 | Mockup interativo para o Gilson comentar; **o build segue em paralelo até prod** exatamente como o mockup; os comentários dele viram mudanças. |
| D17 | assistant vai para produção (aprovado). O dono autorizou em chat, 2026-12-05: "eu autorizo deploy para produção de tudo" — registrar essa frase via `noctus.dev.prod_consent` em cada promoção. |
| D18 | (2026-12-05) Admin pode registrar proposta em nome de um corretor; o corretor escolhido vira participante na hora. |
| D19 | (2026-12-05) Encerrar exige NF emitida; o Gilson pode encerrar sem NF com motivo escrito (registrado). |
| D20 | (2026-12-05) Apagar documento pessoal a pedido do cliente: Gilson e admins, com motivo e log, **sem** código do celular. |
| D21 | (2026-12-05) Comentário de corretor: ele escolhe "visível no Status" ou "só equipe ONE". |
| D22 | (2026-12-05, Mônica revisando o mockup) **Rodadas de negociação com valores**: proposta → contraproposta do vendedor → contra-contraproposta do comprador → … (quantas houver), cada rodada com quem propôs, valor, composição e resposta (aceita/recusada/contraproposta/expirada). O histórico de valores **nunca some** — é o que o Gilson olha para validar. |
| D23 | (2026-12-05, Mônica) **Composição do pagamento estruturada** (não texto livre): valor do imóvel (tabela), valor proposto, sinal, entrada 1, entrada 2 (+ mais parcelas se houver), FGTS, saldo financiado; a soma é checada contra o valor proposto. Financiado ⇒ **banco** (Itaú, Caixa, Bradesco, Santander, Inter, BB, outro) + **origem do financiamento**: "já aprovado em outro lugar" ou "vai fazer com a ONE" (receita de correspondente — campo de métrica). |
| D24 | (2026-12-05, dono + Mônica) **Formatação em todo campo**: dinheiro em BRL com máscara ao digitar (`1.290.000,00`, armazenado em centavos inteiros, nunca string/float); datas por seletor e `date` ISO no banco (exibidas `dd/mm/aaaa`), nunca string livre; percentuais, telefone, CPF/CNPJ, CEP com máscara e validação. Regra para mockup, API (tipos no contrato) e banco. |
| D25 | (2026-12-05, dono) **Versionamento de contratos fácil de consultar**: lista de versões (vigente/substituída/devolvida, quem redigiu, quem aprovou, data), abrir qualquer versão em um toque, comparar quaisquer duas (vN × vM), PDF por versão, a assinada marcada; atalho "Contrato vigente: vN · ver versões" no topo da ficha. |
| D26 | (2026-12-05, dono) **Upload na própria trilha**: comprovante do sinal anexado no formulário da trilha Sinal **e** visível em Documentos (um documento, dois lugares; categoria "Sinal / comprovantes"); mesmo padrão para laudo, contrato do banco, ITBI, matrícula registrada e NF. Documento ligado à trilha/subetapa por id. |
| D27 | (2026-12-05, dono) **ITBI na trilha de Financiamento/Escritura (T4), não no Fechamento**: a guia é emitida junto com o contrato (do banco ou a escritura) para o comprador pagar; tem prazo legal (por município, configurável); o Registro só protocola com ITBI pago. Registro ganha **data de entrada no cartório**. |
| D28 | (2026-12-05, Mônica) **Rodadas como versões compactas**: Proposta v1, v2, v3… em abinhas; só existe a aba que foi usada (botão "+ contraproposta" cria a próxima, sem número máximo — já houve 6 idas e vindas); uma aba "Todas" mostra o histórico inteiro para o Gilson consultar durante uma ligação (substitui o papel na pastinha). Nada é apagado. Pensado para celular. |
| D29 | (2026-12-05, Mônica) **Condições de pagamento no contrato**: sinal com **data prevista** (na assinatura, ou em até 24 h / 48 h — fim de semana); **entradas fracionáveis** (1 a 3+, "+ entrada"), cada uma com o marco de pagamento (na assinatura · na entrega das certidões dos vendedores · na assinatura do contrato de financiamento · data) — todas até a assinatura do financiamento (o contrato do banco tem força de escritura; **nenhum saldo depois do financiamento** → validação); **saldo** via financiamento bancário **ou** escritura (à vista). Bancos: Itaú, Bradesco, Santander, Caixa, Banco do Brasil, C6, Inter, outro. |
| D30 | (2026-12-05, Mônica) **Painel financeiro só do Gilson** (permissão exclusiva do Dono): comissão de compra e venda, comissão do financiamento bancário (sem imposto), imposto sobre a comissão de venda e o líquido por negócio. Nenhum outro papel vê (nem admins). Base para o organ de finanças/`accountant` depois. |
| D31 | (2026-12-05, Mônica) **Ordem e separação das trilhas**: Proposta → Sinal → Documentos e certidões → Contrato → Financiamento (ou Escritura) → **Registro (trilha própria)** → Encerramento (pagamento ao vendedor, chaves, NF). "Quanto mais delimitado, melhor." |
| D32 | (2026-12-05, Mônica) **Finalidade (contexto para produto e IA)**: o Gilson abre o processo durante uma ligação e responde na hora a comprador, vendedor ou corretor; o corretor consulta sozinho em que etapa está (inclusive para programar o recebimento da comissão) sem demandar o Gilson. Tudo visível, claro, legível. |
| D33 | (2026-12-05, Gilson via Mônica) **Versões do contrato por número** (v1, v2, v3, v4…), mostrando também data **e hora** — pode haver 3–4 versões no mesmo dia. |
| D34 | (2026-12-05, Mônica) **Nota fiscal**: quem emite é a Marina; campos = número + data de emissão, **sem valor** (o valor é a comissão, só no financeiro do Gilson). |
| D35 | (2026-12-05, Mônica) **Corretor vê valores e datas no Status do próprio processo** (versões da proposta, previsões), para programar o recebimento da comissão; toda data futura é rotulada "previsão" (depende de exigência de cartório etc.). Substitui a regra antiga de "sem valores" para o corretor — só dos processos dele. |
| D36 | (2026-12-05, Mônica) **Financeiro do Gilson simples, não contábil**: comissão de venda digitada como **valor (R$) ou %** (negociável, ex.: 120 mil → 95 mil); comissão do financiamento **digitada por negócio** (cada banco paga diferente; sem padrão de 1%); **alíquota do imposto da NF lançada no começo de cada mês** num campo próprio → recalcula o líquido de todos os negócios abertos; vale a alíquota do mês em que a NF é emitida; **sem histórico de alíquota**; campo opcional **"outros custos"** (portaria, motoboy, certidões, cartório) — se preenchido, debita do líquido; senão, nada. Regras contábeis: **agora não** (dono). |
| D37 | (2026-12-05, Mônica + dono) **Histórico de tudo**: toda mudança registra quem fez, o quê e quando (queixa do Vista: não se sabe o que o corretor mexeu). Inclui o financeiro do Gilson, num histórico que só ele vê. |
| D38 | (2026-12-09, dono) **Quem pede os documentos às partes no início são os corretores**, pelo checklist da plataforma. A Marina sai desse pedido; o agente nunca pede documento nem cobra cliente sozinho. |
| D39 | (2026-12-09, dono) **Checklist antes da etapa da Marina**: o negócio *pode* chegar incompleto, mas não deve. Antes de passar à Marina, o processo mostra o checklist do negócio fechado (partes, imóvel, composição do pagamento, documentos); o que falta fica visível e é avisado a quem envia. Aviso, não bloqueio. |
| D40 | (2026-12-09, dono, **provisório — validar com a Marina**) **Receita "positiva com efeitos de negativa" (2ª via com data antiga)**: só a Marina aceita, e só com comprovante recente de que as parcelas estão em dia. Substitui o aceite por qualquer operador (`contrato_gerador/certidao_pcen.py`, decisão A de 2026-10-01). |

## 3. Papéis e permissões

| Papel | Quem | Vê | Faz |
|---|---|---|---|
| Dono | Gilson | todos os processos, tudo | tudo; aprova minuta; concede/revoga acessos; configura avisos |
| Aprovadora (Marina, papel admin + permissão `minuta.aprovar`) | Marina | todos os processos, tudo | tudo do admin **+ aprova/devolve a minuta** (inclusive a que ela redigiu), com AAL2 |
| Admin | Josi, Tami, Marina, Cindy | todos os processos, tudo | tudo exceto aprovar a minuta (salvo Marina, linha acima) e conceder papel de dono; registra campos, documentos, comentários, envia minuta para aprovação |
| Corretor | cada corretor | só processos em que é participante; **só a aba Status** (linha do tempo didática) | registrar proposta/contraproposta e retornos na própria negociação; comentar na aba Status |

- Participação é por processo: o corretor que registra a proposta vira participante automaticamente; o Gilson (ou
  admin) adiciona/remove participantes. Concessões são eventos (`AcessoConcedido`/`AcessoRevogado`) projetados em
  `processo_participantes`.
- Checagem **no servidor** (SW) e por RLS em toda tabela e projeção, inclusive documentos e links diretos. Ids não
  enumeráveis (uuid). Sem bucket público. Toda rota e tabela declara tier (`security/access-tiers.md`). Testes de auth
  `== 401` / `== 403` estritos.
- A visão do corretor é uma **projeção própria e mais estreita** (Status), não uma cópia filtrada da ficha: nunca
  carrega CPF/RG, documentos, minuta, valores internos ou comentários internos.
- "Senha master" = papel Dono com MFA, nunca senha compartilhada. Aprovar minuta (Gilson ou Marina), conceder acesso (só Dono)
  e a exportação .zip exigem **AAL2** no JWT (step-up), não só MFA cadastrado.

**Módulo de triagem = cofre de 2 pessoas.** Conversas do WhatsApp/e-mail do Gilson, análises e priorizações: só
Gilson (Dono) e Raphael (grant explícito `triagem.ler`, conta própria com MFA). Admins (Josi, Tami, Marina, Cindy) e
corretores **não** veem o menu, as rotas nem os dados; tabelas da triagem com RLS por `user_id` dono da conexão +
grant, nunca por org; testes `== 403` para admin e corretor. Um vínculo "mensagem → processo" aparece na ficha só como
"há conversa ligada" para quem não tem o grant, sem conteúdo.

**Controles obrigatórios (security, P0/P1):**

- **P0 — RLS por participação.** As policies atuais do SW são org-wide `FOR ALL` e o corretor é `member`: hoje qualquer
  corretor lê todos os processos via PostgREST. Substituir por policy por papel; corretor só lê
  `processo_status_didatico` onde `EXISTS processo_participantes(ativo)`; revogar `authenticated` de ficha, detalhes,
  linha do tempo e documentos. Toda tabela nova `tier:org` com REVOKE explícito. Prova: JWT do corretor B lendo ids do
  caso A por PostgREST e pela API → 0 linhas / `== 403`; idem logo após `acesso_revogado`.
- **P0 — sem confused deputy.** assistant = BFF (backend) → URL interna do SW com token de plataforma `noc_` escopo
  `processos:*` + **identidade do usuário numa asserção assinada de vida curta**; o SW resolve papel e participação
  sozinho (de `noctus_users`, nunca de `user_metadata`) e nunca confia num papel enviado pelo assistant; o front do
  assistant nunca fala direto com o SW; o assistant não guarda a service key do SW. Testes `== 401/403` nos dois saltos.
- **Documentos:** URL assinada só após checagem no servidor (papel + participação), TTL ≤ 60 s, caminho
  `org/processo/uuid`, sem list no bucket, toda leitura registrada. Zip: só Dono/admin, gerado no servidor, AAL2 +
  motivo, evento com hash do pacote, rate-limit.
- **Avisos sem PII:** templates só com código do imóvel, etapa e link que exige login (teste de snapshot contra regex de
  PII).
- **Tokens:** refresh token do Gmail com field-crypto em tabela service-only; WAHA com API key, nunca exposto; o
  Protocol do Gmail para triagem **não tem** `send`/`delete`.
- **Injeção de prompt:** texto de entrada como dado delimitado; agente só emite comandos da allow-list; humano aprova
  tudo que sai; revisão do `agents-security` antes da Wave 2.

## 4. Fluxo: fase de proposta + trilhas paralelas

O processo real **não é uma fila**: documentos correm junto com o contrato, e a simulação e o crédito do financiamento
costumam começar antes da assinatura do CCV (noctusai-10, 2026-12-05). Por isso:

- **Fase Proposta** (antes do aceite) — uma máquina só.
- **No aceite abrem-se trilhas paralelas**, cada uma com a sua máquina e as suas subetapas: (T1) Documentos e
  certidões · (T2) Contrato de compra e venda · (T3) Sinal · (T4) Financiamento **ou** Escritura (pela modalidade) ·
  (T5) Fechamento (Registro → Pagamento ao vendedor → Chaves → Nota fiscal). **ITBI fica dentro de T4** (D27).
- **Etapa principal** (mostrada na lista e no Status) é **derivada** por regra declarada: a primeira trilha, na ordem
  T1→T5, que ainda não terminou; empate → a que tem prazo mais próximo.
- **Dependências são guardas**, não ordem: Registro exige "CCV assinado" ∧ "contrato do banco/escritura assinado";
  Pagamento ao vendedor (financiado) exige Registro concluído; Chaves exige Pagamento (financiado) ou Escritura
  assinada (à vista). Dentro de uma trilha, definir subetapa é permissivo (pula onde a realidade pula).
- Cada trilha tem: subetapa atual, responsável pela próxima ação, próxima ação, prazo, campos próprios (abaixo),
  comentários e anexos.

A tabela abaixo lista as subetapas e os campos por trilha (a numeração antiga 1–10 vira Proposta + T1–T5).

| Etapa | Subetapas (ordem típica) | Campos de status próprios |
|---|---|---|
| 1. Proposta | recebida → em avaliação (Gilson) → devolvida ao corretor · em negociação com o vendedor → contraproposta → **aceita** · recusada · desistência | valor proposto, forma (à vista / financiado / FGTS / permuta / parcelado), sinal proposto, condições, validade, rodada nº, quem propôs (comprador/vendedor), motivo de recusa |
| 2. Documentos e certidões | solicitados → recebidos parcialmente → completos → certidões emitidas → certidão positiva em análise → aprovado pelo jurídico | checklist por parte (RG/CNH, estado civil, residência; FGTS se houver), matrícula, IPTU, certidões (vendedor, cônjuge, empresas, antigos proprietários < 5 anos), pendências |
| 3. Contrato de compra e venda | em redação → aguardando aprovação → devolvido para ajuste → **aprovado (vN vigente)** → enviado às partes → em revisão pelas partes (rodada N) → aguardando assinatura (D4Sign) → assinado | versão vigente, rodada, apontamentos abertos, modalidade de assinatura, link/estado D4Sign |
| 4. Sinal | aguardando pagamento → pago | valor, data prevista, data paga, comprovante |
| 5a. Financiamento (financiado) | documentação do comprador → simulação → análise de crédito (em análise / aprovado / reprovado) → avaliação do imóvel (vistoria agendada / laudo emitido) → análise jurídica / conformidade → contrato do banco (em confecção / enviado ao banco / em análise / aprovado / reprovado) → assinatura do contrato do banco agendada → assinado | banco (Caixa, Itaú, Santander, Bradesco…), contato no banco, valor financiado, uso de FGTS, previsão, pendências/exigências, documento faltante |
| 5b. Escritura (à vista) | documentos da escritura → minuta com o escrevente → **guia do ITBI emitida → ITBI pago** → data agendada → escritura assinada | cartório, escrevente, data/hora, partes confirmadas, pendências |
| 6. ITBI (**sub-etapa de T4**, D27) | guia emitida (junto com o contrato do banco / a escritura, para o comprador pagar) → aguardando pagamento → pago · **vencido** | município, valor (centavos), data de emissão, **prazo legal** (data; regra por município, configurável no pack — nunca fixa no código), data paga, guia e comprovante anexados na trilha (D26). Guarda: Registro só protocola com ITBI pago. Aviso de prazo a vencer/vencido. |
| 7. Registro | protocolado → em exigência → emolumentos pagos → registrado | cartório, **data de entrada no cartório** (data do protocolo/prenotação, date), nº do protocolo, exigência (texto + data), data de registro, previsão (10–30 dias a partir da entrada) |
| 8. Pagamento ao vendedor | aguardando liberação do banco → pago | data prevista, data paga (financiado: após registro devolvido ao banco) |
| 9. Chaves | agendada → entregue | data, quem entregou |
| 10. Nota fiscal | a emitir → emitida | número, valor da comissão |
| — | **Encerrado** · **Cancelado** (de qualquer etapa, com motivo) | motivo, data |

Declaração **uma vez**, em `seed domain/real_estate` (configuração de imobiliária), sobre a `state_machine` da seed:
uma máquina de processo (proposta → em andamento → encerrado | cancelado) + **uma máquina por trilha** com as
subetapas. Os eventos são os **nomes das arestas** (`credito_aprovado`, `laudo_emitido`, `registro_concluido`,
`chaves_entregues`…), para que políticas assinem o evento certo; uma aresta genérica `subetapa_corrigida{motivo}` só
para correção manual. Guardas: papel via `grants=` (Dono ou permissão `minuta.aprovar` — Marina — aprova a minuta), participação via `facts=`, ambos
resolvidos pelo SW na fonte da verdade. **Mudança de seed necessária:** a `state_machine` aceitar eventos de criação
nomeados (`proposta_registrada`, `imported_initial_state`) — hoje só aceita `created` (architect B6). A lista final é
validada pelo Gilson no mockup e pela Marina.

### Mapeamento das 8 etapas atuais do SW (corte com `imported_initial_state`)

| SW hoje (`processos_venda`) | Novo |
|---|---|
| — (proposta em `atendimento_propostas`) | 1. Proposta (status da proposta → subetapa) |
| elaboracao_contrato | 3. CCV / em redação |
| analise_partes | 2. Documentos e certidões |
| revisao_contrato | 3. CCV / em revisão pelas partes |
| assinatura | 3. CCV / aguardando assinatura · assinado (pela assinatura D4Sign) |
| financiamento_escritura | 5a ou 5b conforme modalidade |
| finalizacao | ITBI (em T4) · Registro · Pagamento — subetapa inferida dos detalhes, senão "7. Registro / protocolado" |
| entrega_chaves | 9. Chaves |
| nota_fiscal | 10. Nota fiscal |

Regras do corte (fim da Wave 1, **antes** do Gilson usar o sistema — architect; ~15 processos):

- um `imported_initial_state` por `processos_venda.id` (stream_id = esse id), com os **ids das linhas de origem** para
  auditoria e o **estado de cada trilha inferido** das tabelas de detalhe (documentos/contrato/financiamento), não só a
  etapa atual;
- propostas ainda abertas em `atendimento_propostas` entram como processos na fase Proposta;
- processos cancelados/parados no SW entram como Cancelado com o motivo original;
- `processo_id` nulo é **adicionado** às tabelas de detalhe (expand → migrate → contract), nunca renomeado.

## 5. Contrato com versões (agregado próprio, ligado à negociação por id)

- Base existente: `atendimento_contrato_versoes` (append-only, numerada), gerador PDF+docx, revisão jurídica, D4Sign.
- Novo: **uma versão vigente** (flag pela aprovação de Gilson ou Marina; o evento guarda quem aprovou); **apontamentos por cláusula**: cláusula, quem pediu
  (comprador/vendedor/advogado/interno), pedido, quem decide, decisão (aceito/recusado/ajustado), justificativa,
  versão em que entrou, **reincidência** (o mesmo ponto voltou — liga ao apontamento anterior).
- Telas: Minuta (vigente + cópia de trabalho editável) · Apontamentos · Histórico (lê qualquer versão desde a v01,
  quem/quando).
- Fluxo D10 com eventos `MinutaRedigida`, `MinutaEnviadaParaAprovacao`, `MinutaAprovada`, `MinutaDevolvida`,
  `MinutaEnviadaAsPartes`, `ApontamentoRegistrado`, `ApontamentoDecidido`.
- IA (só aponta; pessoa decide): **Comparar versões** (o que mudou entre vN e vM, em linguagem simples) e **Cláusulas
  a revisar** (sem base, desequilibradas, tiram garantia do vendedor; referência: Código Civil) — recomenda advogado
  quando relevante. Eventos guardam ids/metadados, nunca o texto da minuta.

## 6. Telas (assistant, mobile-first 360 px → desktop)

1. **Processos** — lista (não Kanban): imóvel · etapa/subetapa · com quem está · próxima ação · prazo; ponto/negrito
   e contador de **não vistos**; filtros: Aguardando minha decisão · Comigo · Atrasados · Todos · por etapa; busca.
   Contadores no topo. Botão "+ Registrar proposta".
2. **Processo (ficha)** — cabeçalho (imóvel, código, modalidade, corretor, valor) · régua de etapas · abas:
   Etapa atual (campos + próxima ação + responsável + prazo) · Documentos · Contrato · Comentários · Histórico
   (auditoria) · **Status**.
3. **Status** — linha do tempo didática, linguagem leiga, passo a passo, com datas e quem fez; o que falta; previsão.
   Atualiza sozinha a cada registro. É a única aba do corretor. Desenhada para um dia poder ser compartilhada com
   comprador/vendedor por link (não nesta fase).
4. **Registrar proposta** (corretor e admin) — imóvel (Vista), comprador, valor, forma, sinal, condições, validade.
5. **Contrato** — Minuta · Apontamentos · Histórico; botões conforme papel (Enviar para aprovação / Aprovar /
   Devolver).
6. **Acessos** (Dono/admin) — participantes do processo; adicionar/remover; papéis globais.
7. **Triagem** (só Gilson e Raphael) — WhatsApp + e-mail: P1/P2/P3/Ignorar/Arquivar, etiqueta de etapa, resumo, rascunho, ações de
   um clique, grupos à parte, "Analisar agora", horários configuráveis; cada item mostra o processo ligado (telefone
   ou e-mail das partes).
8. ~~Hoje~~ — **removida pelo dono (2026-12-05)**: tudo já está em Processos (filtros Aguardando minha decisão · Comigo · Atrasados · Não vistos); P1 fica na Triagem. Processos é a tela inicial.

**Não visto (D12):** por usuário e processo, cursor da última versão do stream vista. Não visto = há evento visível
**para aquele usuário** (a projeção dele), de outra pessoa, depois do cursor. Abrir a ficha (ou a aba Status, para o
corretor) avança o cursor. Lista em negrito + ponto + contador; ícone do app com total. O cursor é estado de leitura
(tabela), não evento de domínio; a métrica "tempo até visto" é registrada.

## 7. Modelo de eventos (SW, EOA) — revisado pelo architect

- **Streams:** `processo_venda/<uuid>` (um por negociação; id criado em `proposta_registrada`; não `negociacao`,
  que colide com o slug de etapa renomeado na migration 060). Minuta: `minuta/<uuid>`. A "pasta por imóvel" é visão.
- **Nomes de evento em snake_case no passado** (o `es_append` recusa outros — `event_store/config.py:15`) e iguais às
  arestas das máquinas: `proposta_registrada`, `proposta_avaliada`, `proposta_devolvida_ao_corretor`,
  `contraproposta_do_vendedor_registrada`, `contraproposta_do_comprador_registrada`, `proposta_expirada`, `proposta_renovada`, `proposta_aceita{modalidade}`, `proposta_recusada`, `documentos_solicitados`,
  `certidao_positiva_analisada`, `minuta_enviada_para_aprovacao`, `minuta_aprovada`, `minuta_devolvida`,
  `minuta_enviada_as_partes`, `apontamento_registrado`, `apontamento_decidido`, `ccv_assinado`, `sinal_pago`,
  `credito_aprovado`, `laudo_emitido`, `contrato_banco_aprovado`, `escritura_assinada`, `itbi_pago`,
  `registro_concluido`, `vendedor_pago`, `chaves_entregues`, `nota_fiscal_emitida`, `processo_encerrado`,
  `processo_cancelado{motivo}`, `subetapa_corrigida{motivo}`, `campos_da_trilha_atualizados{trilha, campos}` (tipado por
  trilha, versionado para upcasters), `proxima_acao_definida{responsavel, prazo, texto_id}`, `comentario_adicionado
  {comentario_id}`, `documento_anexado{documento_id}`, `documento_vinculado{documento_id,trilha,evidencia}`, `acesso_concedido`, `acesso_revogado`,
  `contrato_versao_gerada{versao_id}`, `imported_initial_state{origem_ids, trilhas}`. Todo evento leva o **ator**.
- **Sem texto livre em evento** (LGPD: não dá para apagar por titular em store imutável): corpo de comentários,
  pendências e textos de próxima ação vão em tabela mutável; o evento guarda só o id. Campos estruturados (banco,
  valor, previsão) podem ir no payload. Teste de schema garante.
- **Transação (architect B2):** o store grava por PostgREST, uma chamada por escrita — não há "evento + linha de detalhe
  na mesma transação" a partir do Python. Por isso cada tabela é de um destes dois tipos (declarar por tabela no build):
  (a) **dono = processo** (etapa, trilhas, campos, próxima ação, ponteiros de comentário, participantes) → **projeções
  síncronas** do stream (`es_register_projection … mode=sync`), escritas dentro do `es_append`, nada mais escreve;
  (b) **dono = outro subsistema** (`atendimento_contrato_versoes`, assinaturas D4Sign, certidões, documentos) → a linha é
  a verdade e o comando anexa um **evento de referência** com `event_id` derivado do id da linha (retry = replay, não
  duplicata); drift pego por `noctus.dev.projection_reconcile`.
- **Acoplamento entre agregados:** `minuta_aprovada` (stream da minuta) move a trilha T2 por uma **política** que emite
  comando ao processo, idempotente pelo id do evento; um handler nunca escreve dois streams.
- **Autorização lê a fonte da verdade:** `processo_participantes` é projeção **síncrona** (ou fold do stream); nunca uma
  projeção assíncrona — revogação vale na hora.
- **Não visto:** cursor por usuário em tabela própria `processo_leitura(user_id, processo_id, ultima_versao_vista)`,
  **fora do stream** (senão cada abertura disputaria `expected_version`); cada avanço também vira linha append-only em
  `transition_log` (métrica "tempo até visto"). Não vistos = linhas da projeção de linha do tempo **com audiência do
  usuário**, versão > cursor, ator ≠ usuário (o corretor só conta eventos que a visão dele mostra).
- **Agentes = políticas de evento:** emitem comandos validados pelo agregado; rascunhos nunca auto-enviados; aprovação é
  evento; correlation/causation id, limite de saltos, teto de custo por org.
- **Projeções:** `processos_lista` (por usuário, com não vistos e etapa principal derivada), `processo_ficha`,
  `processo_status_didatico` (templates determinísticos, endpoint próprio do corretor), `processo_linha_do_tempo`
  (auditoria, com audiência), `pendencias_gilson`, `processo_participantes` (síncrona). Tabelas de projeção:
  service-role only, RLS ligada sem policies, nunca expostas ao `authenticated` via PostgREST.

## 8. Avisos (D13)

| Gatilho | Para quem | Canal |
|---|---|---|
| Próxima ação muda de responsável | novo responsável | WhatsApp interno + e-mail |
| Prazo vence hoje / venceu | responsável (+ Gilson se venceu há 2 dias) | WhatsApp + e-mail |
| Minuta enviada para aprovação / aprovada | Gilson, Marina, Raphael | WhatsApp |
| Proposta registrada | Gilson | WhatsApp |
| Mudança de etapa da casa dele | corretor participante | WhatsApp |
| Resumo diário (horário configurável) | Gilson | WhatsApp + e-mail |

**Canal WhatsApp = a linha de equipe da Julia** (mesmo número/conexão da ONE, já funcionando). Caminho existente no SW:
destinatário resolvido pela lista de equipe (`/api/julia/equipe-whatsapp`: `user_id` ↔ telefone), envio pelo mesmo
emissor de equipe que a Julia já usa (`julia_relatorio_service._enviar_texto`: trava de saída `interno`, ritmo, teto
por hora da equipe), in-app por `write_in_app`, evento intent-named registrado — **nunca um emissor novo** (molde:
`julia_conversa_equipe_service.avisar_equipe`). Consequências:
- Gilson, Marina, Josi, Tami, Cindy, corretores e Raphael precisam estar na **equipe da Julia** com telefone (um
  número de equipe nunca é roteado para a Julia como lead) — conferir/cadastrar na Wave 1d.
- Processos de venda é o 2º consumidor do emissor de equipe → promover `_enviar_texto` (privado) a uma função pública
  da seam (ex.: `julia_linha_equipe.enviar_aviso`) na Wave 1b, sem copiar; tipos novos no catálogo, sem PII no texto.
- Não depende da conexão do WhatsApp do Gilson (triagem, D15), que é feita depois pela UI.
Cada pessoa pode silenciar tipos.

## 9. IA e automações (ordem de entrega)

1. Status didático automático (determinístico) e não vistos.
2. Avisos de responsável/prazo e resumo diário do Gilson.
3. Triagem WhatsApp do Gilson, ligada aos processos.
4. Comparar versões + cláusulas a revisar na minuta.
5. Triagem Gmail (após o admin do Workspace confiar no app).
6. Pendências extraídas das conversas (Marina: cobrança vai para ela, não para o cliente).
7. Agente do Gilson (GILSON.md → Claude Project → runtime do produto agents).

## 10. Integrações

- **Vista**: leituras de negócios provadas (`/negocios/listar`, `/negocios/detalhes`). Escritas **não provadas**:
  Fase 0 testa no sandbox `PUT /negocios/etapas`, observação em negócio e criação de negócio. Upserts idempotentes por
  id do Vista; o mapeamento trilha/etapa ↔ pipe do Vista sai da Fase 0. Escrita no tenant de produção só depois de a
  Fase 0 provar a rota (autorização de deploy do dono não cobre uma rota não testada).
- **WhatsApp**: seed WhatsApp adapter; `archive_chat`/`mark_unread` entram na seed (Protocol+Fake+Real+factory).
- **Gmail**: **o adapter da seed já existe** (`integrations/gmail`: history, watch, push) — estender com ações só de
  rótulo (`modify`: arquivar = tirar INBOX, lida = tirar UNREAD) e uma capacidade de triagem **sem envio**. Piloto:
  app externo em produção não verificado + admin do Workspace da ONE marca como confiável; polling de `history.list`;
  push via Pub/Sub depois.
- **D4Sign**: já integrado (seed `integrations.signature`).

## 11. Métricas (measurement-by-design)

Tempo por etapa e subetapa · rodadas de minuta por processo e reincidência de apontamentos · tempo aguardando o Gilson
· tempo até visto · processos atrasados por responsável · taxa de aceite de propostas · acerto da triagem P1 (marcada
vs respondida) · avisos enviados/silenciados.

## 12. LGPD (legal-advisor; decisões finais com advogado/encarregado)

- ONE = controladora; NoctusAI = operadora (adendo DPA ONE↔NoctusAI; fornecedor de LLM como suboperador).
- **Retenção por prazo, não "para sempre"** (LGPD arts. 15–16): cadastro PLD (inclui RG/CPF/estado civil) ≥ 5 anos
  após a conclusão (Lei 9.613, art. 10 §2º; Res. COFECI 1.336/2014 — prazo próprio a confirmar); contrato e certidões
  10 anos após o encerramento (CC art. 205 — defesa em processo, art. 7º VI); depois apagar/anonimizar. Apagáveis a
  pedido: o que não está nessas listas (rascunhos, triagem, dados de quem não fechou). Ao negar, informar o titular do
  que ficou e por quê.
- **Exportação .zip**: Dono/admin, AAL2, motivo, evento com hash; HD criptografado; a cópia segue a mesma retenção e é
  responsabilidade da ONE; nada de exportação em lote fora do encerramento.
- **Corretor**: Status com papéis (comprador/vendedor), sem nomes, valores, documentos ou comentários internos;
  corretor autônomo = terceiro com dever de sigilo no contrato de parceria.
- **IA na minuta**: só sinaliza para revisão humana; aviso fixo "Não é parecer jurídico; confirme com advogado"; não
  reescreve cláusula com efeito vinculante nem dá nota de válida/inválida; decisão registrada com o nome de quem decidiu
  (fora do art. 20; Lei 8.906 art. 1º II).
- **Triagem WhatsApp/Gmail**: legítimo interesse (art. 7º IX) com teste de balanceamento escrito (art. 10) — o "risco
  aceito por escrito" do D15 cita esse teste; filtrar dado sensível (art. 11); linha no ROPA (art. 37); `store=false`
  **e** retenção zero/sem treino no contrato do fornecedor; transferência internacional por cláusulas-padrão da ANPD
  (Res. CD/ANPD 19/2024, Anexo II) (art. 33); Limited Use do Google é condição adicional, não base legal.
- **Aviso de privacidade da ONE** (art. 9º) na proposta, no contrato e na primeira mensagem de WhatsApp: finalidades
  (incl. PLD e triagem com IA), prazos, transferência aos EUA, canal do encarregado (art. 41). Consentimento **não** é a
  base.
- Eventos sem conteúdo de documento/minuta/comentário; corretor nunca recebe dado pessoal das partes; triagem guarda
  resumos, não texto bruto.

## 13. Fases (architect + owner: build até prod sem esperar a validação do Gilson)

- **Wave 0** — mockup de simulação completa (artifact) para o Gilson comentar; Fase 0 Vista (sandbox); pareceres feitos.
- **Wave 1a (seed)** — nomes de criação na `state_machine`; organ `record_access` (participantes/concessões por
  registro; N=2 com `thread_participante` do agents); organ `read_cursor` (compartilhado com o mark-read do
  WhatsAppInbox); timeline do `card_hub` com filtro de audiência + templates determinísticos; declaração das trilhas em
  `domain/real_estate`. Cada um com o seu keeper (fitness function).
- **Wave 1b (SW)** — contrato primeiro (`noc-contract-first`); agregado `processo_venda`, projeções síncronas, API de
  comandos e leituras, RLS por participação, documentos, minuta com aprovação, avisos (novos tipos no catálogo).
- **Wave 1c (assistant)** — BFF + telas (Processos, Ficha/Trilhas, Status, Registrar proposta, Contrato, Acessos,
  não vistos), contra o contrato com Fake, em paralelo à 1b.
- **Wave 1d** — corte `imported_initial_state` dos processos existentes + promoção a prod (`prod_consent` com a frase
  do dono) **antes** do Gilson usar.
- **Wave 2** — triagem WhatsApp; IA da minuta (com `agents-security`); comentários do Gilson no mockup aplicados.
- **Wave 3** — triagem Gmail; escrita no Vista (se a Fase 0 provar); agente do Gilson.

## 13a. Alocação função → organ (product-architect)

| Função | Onde | Camada |
|---|---|---|
| Lista de processos + não vistos | projeção SW `processos_lista`; tela no assistant com peças do design system (lista, não kanban) | L2 + L0 UI |
| Ficha | projeção SW `processo_ficha`; tela no assistant reusando badges/checklist do `card_hub` | L1 (seam) |
| Trilhas, subetapas, campos tipados | `state_machine` + `event_store.execute()`; lista de trilhas e schemas de campos = **pack imobiliário** (dados, nunca `if org == One`) | L0 + pack |
| Status didático | organ `Timeline` (FE) + projeção SW; templates determinísticos = pack | L0 UI + pack |
| Participantes/concessões por caso | **novo na seed**: concessão por stream (event-sourced) + helper de RLS em `domain/permissions` | L0 |
| Cursor de leitura (não visto) | **novo na seed**: cursor por (usuário, stream), não é evento de domínio | L0 |
| Contrato versionado + aprovação | `domain/approvals` (`StaleVersion`) + `VersionDiff`/`VersionsTab`/`ContractTimeline`; comentário por cláusula = SW | L1 + L2 |
| Upload / zip | `integrations/storage` + `resumable_uploads` + `UploadZone`; **zip de um caso = novo na seed** | L0 |
| Avisos / resumo diário | `notification_catalog` (novos tipos = pack) + `notification_dispatch` + `domain/digest` | L0 |
| Triagem WhatsApp | `integrations/whatsapp` + `whatsapp/inbox` (+ archive/mark_unread); classificação em `domain/ai`; vínculo mensagem↔caso = SW | L0 + L2 |
| Triagem Gmail | `integrations/gmail` (estender: `history.list` + `modify`, sem send) | L0 |
| Vista | `integrations/vista` + `domain/outbox` (escrita após Fase 0) | L2 |
| IA da minuta | `domain/ai` + `integrations/llm` via `prompt_registry`; referências do CC = pack | L1 + pack |
| Agente pessoal | `integrations/agents` | L0 |

- O assistant é cliente da API de comandos do SW: só telas, nenhuma lógica de agregado.
- A Esteira (commerce, `sw.pipeline.esteira`) é o 2º consumidor de stream + cursor + participantes + timeline +
  avisos + pasta/zip (N=2 → triagem); por isso essas peças nascem na seed agora. O `pipeline` organ não pode virar
  fork da nova state machine — convergência decidida pelo `architect` na Wave 1a.

## 14. Em aberto (não bloqueiam o build)

- [ ] Quem é admin do Google Workspace da ONE (para marcar o app como confiável).
- [ ] Gilson aceitar por escrito o risco do WAHA no número atual (só para a triagem; avisos usam a linha da Julia).
- [ ] Respostas das sessões 1 e 2 do questionário do Gilson (calibram triagem e GILSON.md).
- [ ] Resultado da Fase 0 do Vista (escrita e mapeamento de etapas).
- [ ] Validação da lista de trilhas/subetapas e campos pelo Gilson (no mockup) e pela Marina.
- [ ] Marina: confirmar D40 (aceite da Receita com efeitos de negativa).
- [ ] Dono: o Status nasce já compartilhável por link com comprador/vendedor (desenho de seed) ou só interno?
- [ ] Dono: a Esteira migra para a mesma state machine numa wave futura ou fica no `pipeline`?
- [ ] Raphael com acesso à triagem (conteúdo do WhatsApp/e-mail do Gilson): base legal e registro no DPA/ROPA (operador acessando conteúdo), aceite do Gilson por escrito.
- [ ] Raphael como destinatário de avisos de minuta: qual usuário/papel ele tem na org da ONE (só recebe aviso, sem acesso a dados?) e cobertura no DPA.
- [ ] Advogado/encarregado: tabela final de retenção (prazo COFECI), teste de balanceamento da triagem, mecanismo do
  art. 33 com o fornecedor de LLM, aviso de privacidade, aviso de não-parecer, cláusula de sigilo dos corretores, DPA.

> Contrato da API (fonte para tipos, rotas, erros e ACs): `products/social-wiring/projects/processos-venda-CONTRACT.md` (branch `feat/sw-processos-venda-contract`).
