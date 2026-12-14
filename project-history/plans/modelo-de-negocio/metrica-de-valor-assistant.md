# Métrica de valor do Assistant (definições e eventos)

Decisão do dono, 2026-12-11. Para vender "operação gerenciada" e, depois, preço por resultado, o valor do Assistant (pré-venda de imobiliárias) é medido por números gravados como eventos na hora em que acontecem, nunca reconstruídos do estado. Código: `products/social-wiring/backend/app/services/assistant_valor_service.py`. Tabela: `social_wiring.assistant_valor_eventos` (migration 427), append-only (render do seed `noctusai_lib.domain.fact_log`: UPDATE/DELETE/TRUNCATE recusados, apagamento LGPD só por `assistant_valor_eventos_erase_subject`), só service role, `tier:org`, sem texto de mensagem, nome nem telefone.

## As definições

1. **Lead qualificado (`lead_qualificado`).** Não há régua nova. É o instante em que a qualificação que o agents já calcula decide "qualificado" em `julia_envio_service.enviar_por_estagio`: o estágio calculado alcançou o `estagio_minimo` da regra da org (`gatilho = estagio_minimo`) ou o agents emitiu `lead_pronto` (estágio conclusivo, `gatilho = lead_pronto`). Um evento por contato, na primeira vez. Org sem regra de estágio só registra pelo `lead_pronto`.
2. **Visita confirmada (`visita_confirmada`).** Uma visita pré-agendada pela Julia (`julia_visitas`) que a imobiliária confirmou (`julia_visitas_service.confirmar`, status passa a `confirmada`). Pedido de visita não conta. Visita realizada (`pre_venda` `visita_feita`) é outro fato. Um evento por visita (remarcar e reconfirmar não cria segundo evento), com o início da visita em `agendada_para`.
3. **Tempo até a primeira resposta (`primeira_resposta`).** Da primeira mensagem recebida do lead (início do primeiro episódio do contato, `julia_interacoes.iniciada_at`) até a primeira resposta enviada, pela Julia (`por = agente`) ou por uma pessoa na caixa de entrada (`por = humano`). Só o primeiro episódio conta (lead que volta uma semana depois não gera nova "primeira resposta"); reengajamento não é resposta. Grava-se o par bruto (`inicio_em`, `ocorrido_em`) e os dois relógios:
   - `segundos_corridos`: tempo corrido.
   - `segundos_uteis`: só os segundos dentro do horário de atendimento da org (America/Sao_Paulo; janela e dias de `julia_reengajamento_config`, padrão 08:00-20:00 todos os dias; fechamento exclusivo). Fica nulo quando o horário não pode ser lido (declarado como ausente, nunca estimado).

   Uma linha por (contato, `por`); a "primeira resposta" do contato é a mais antiga das suas linhas (o relatório faz essa dobra).

4. **Resultado da visita (`visita_realizada` / `visita_nao_realizada`).** Decisão do dono, 2026-12-11: acompanhar quantas visitas foram confirmadas **e** quantas de fato aconteceram (indicador-chave, no painel). O resultado vem da visita do CRM (`visitas`, a que o corretor responde no feedback do roteiro): `realizada` gera `visita_realizada`; `cancelada` e `nao_compareceu` geram `visita_nao_realizada` com `nao_realizada_motivo` (enum fechado da migration 219 como ficou desde a 338: `cliente_nao_compareceu`, `cliente_desistiu`, `imovel_indisponivel`, `outro`; `nao_compareceu` vira `cliente_nao_compareceu`). `reagendada` não é resultado (a visita se move; a nova tem o seu). Um resultado por visita: o primeiro gravado vale, correção posterior não é segundo evento. Atendimento sem lead também grava (`lead_id` nulo, com `atendimento_id`): o fato existe, só não entra numa coorte de leads.

   **Taxa de comparecimento** (`taxa_comparecimento = realizadas / confirmadas`). Coorte: as visitas **confirmadas no período** e o que aconteceu com elas, mesmo que o resultado venha depois do fim do período. As duas tabelas (`julia_visitas` e `visitas`) não se referenciam, então a ligação é por `lead_id`: cada confirmação (da mais antiga para a mais nova) é resolvida pelo primeiro resultado ainda não usado do mesmo lead, igual ou posterior à confirmação. Sem resultado ainda, ou confirmação cujo contato não tem lead (não há como ligar) = `pendente` (conta no denominador, não no numerador). Sem confirmações no período a taxa é nula (traço, nunca zero inventado). Além da coorte, `visitas_desfechos_no_periodo` conta os resultados gravados no próprio período, de qualquer confirmação, com os não realizados por motivo.

5. **Propostas (`proposta_criada` / `proposta_aceita` / `proposta_recusada`).** Decisão do dono, 2026-12-11: as **taxas de conversão do funil** são indicador-chave. Uma proposta é uma entidade: um lead pode ter várias, e cada uma tem o seu ciclo (criada → aceita | recusada). Um evento por proposta e tipo, gravado onde o fato acontece. Atendimento sem lead também grava.

6. **Negócio fechado e distrato não são eventos desta tabela.** Decisão do dono, 2026-12-11: negócio fechado = contrato assinado **e** sinal confirmado como pago; pode depois ser distratado; os dois são registrados como eventos no ciclo de vida do negócio (card_hub). A métrica lê esse ciclo por **uma única função**, `assistant_valor_service.negocios_fechados(client, org_id, atendimento_ids)`, que devolve `NegocioFechado(atendimento_id, fechado_em, proposta_id, distratado_em, corretor_ids, responsavel_user_id)`. Esta métrica não inventa regra de fechamento: até a fonte ser ligada a função devolve `None` e o funil diz `fechamento_fonte = "indisponivel"`, com os números de fechamento nulos (traço, nunca zero). "Fechado" = fechado e não distratado; distratos são um número à parte. Contrato da fonte (branch `feat/sw-negocio-fechamento-e-marcos`, ainda não integrada): a função SQL `social_wiring.negocios_fechamentos(p_org, p_de, p_ate)` devolve uma linha por evento (`fechamento` | `distrato`) com `ocorrido_em`, `atendimento_id`, `proposta_id` (última proposta aceita) e `corretor_ids`; fechado = contrato de compra assinado **e** toda parcela do sinal com confirmação de pagamento viva (derivado no SQL, nunca por etapa do funil); distrato só sobre negócio fechado, terminal. `negocios_de_eventos` já converte essas linhas em `NegocioFechado` (`fechado_em` = o `ocorrido_em` do fechamento; `distratado_em` = o do distrato, aplicado ao último negócio aberto do atendimento); um distrato sem fechamento anterior ou um tipo de evento desconhecido é recusado, nunca ignorado. A ligação lerá a função a partir do início da coorte até hoje. (A emissão antiga de `fechamento` ao mover o card para a etapa `final` do funil foi removida.)

### Atribuição (a quem cada etapa pertence)

Cada linha grava, no momento da escrita, quem era dono **daquela** etapa (`atribuicao` diz a fonte):

| `atribuicao` | Eventos | Corretor(es) | Responsável | Imóvel |
|---|---|---|---|---|
| `lead` | `lead_qualificado`, `primeira_resposta` | `leads.corretor_id` | nenhum | `leads.codigo_imovel` |
| `visita_julia` | `visita_confirmada` | nenhum (a visita da Julia nomeia um usuário, não um corretor) | `julia_visitas.responsavel_user_id` | da visita, senão do lead |
| `visita_crm` | `visita_realizada`, `visita_nao_realizada` | corretores do card (`cliente_membros.lead_corretor_id`; vários = parceria, cada um é creditado) | dono do roteiro (`roteiros.gerado_por`, senão `criado_por`) | `visitas.codigo` |
| `proposta` | `proposta_*` | intermediários da casa da proposta (`intermediarios[].corretor_id`) | autor (`created_por`) | `atendimento_propostas.imovel_codigo` |

A proposta é relida a cada evento (os intermediários costumam ser preenchidos depois da criação). `origem_id` é propriedade do lead (o portal de onde veio) e vai em toda linha daquele lead. O negócio fechado é atribuído pelo que a fonte de fechamento informar (`corretor_ids`, `responsavel_user_id`).

## Onde os eventos nascem

| Evento | Ponto de disparo |
|---|---|
| `lead_qualificado` | `julia_envio_service.enviar_por_estagio`, quando `qualificado` é verdadeiro (mesmo ponto do sinal CAPI) |
| `visita_confirmada` | `julia_visitas_service.confirmar`, logo após a mudança de status |
| `visita_realizada` / `visita_nao_realizada` | `roteiros_feedback_service.responder` e `roteiros_service.atualizar_visita`, quando o status da visita deixa `pendente` |
| `proposta_criada` / `proposta_recusada` | `propostas.service.criar` / `.recusar`, logo após a gravação |
| `proposta_aceita` | `propostas.aceite.aceitar`, depois que o passo `status` gravou a aceitação |
| `primeira_resposta` | `julia_contatos_service.registrar_primeira_resposta`, quando o carimbo da coluna (`primeira_resposta_agente_at` / `_humana_at`) é gravado |

Escrita idempotente por `chave` (replay grava uma vez). O PostgREST é uma transação por chamada, então o evento vem logo depois da mudança de estado que registra; uma falha nunca desfaz a resposta/confirmação e levanta o alerta visível `supervisao_falha` (códigos `assistant_valor_*`). Sem backfill de produção.

## Leitura

`GET /api/assistant/valor/resumo?desde=&ate=&org_id=` (tier `org`): contagens, medianas e o resultado das visitas (`visitas_resultado`: confirmadas, realizadas, não realizadas por motivo, pendentes, taxa de comparecimento) por org numa janela (dias de São Paulo, inclusivos, padrão 30 dias, máximo 366). Admin da org, admin da plataforma ou chave de serviço da plataforma (esta exige `org_id`). Sem credencial: 401.

### Funil de conversão

`GET /api/assistant/valor/funil?desde=&ate=&dimensao=origem|categoria_origem|corretor|responsavel|imovel|nenhuma` (tier `org`, mesma autenticação/janela do resumo; `dimensao` inválida = 422).

- **Coorte:** os leads cuja `leads.data_entrada` cai no período (dias de São Paulo); os eventos deles contam em qualquer data.
- **Duas partes, duas unidades, com fronteira explícita.**
  - `leads` (unidade = **lead**): leads → qualificados → visita marcada → visita realizada → com proposta. Regra da **etapa mais avançada**: cada lead fica na etapa mais avançada que alcançou e conta em todas as anteriores. Ordem: `lead_qualificado` 1; `visita_confirmada` e `visita_nao_realizada` 2 (houve visita marcada); `visita_realizada` 3; qualquer `proposta_*` 4 (para o funil, proposta implica visita). `implicitos` diz, por etapa, quantos foram deduzidos e não registrados.
  - `propostas` (unidade = **proposta**): as propostas dos leads da coorte. criadas → aceitas → negócio fechado. Desfecho de cada proposta: `fechada` (negócio fechado e não distratado) | `distratada` | `aceita` (sem negócio fechado ainda) | `recusada` | `aberta`. Alcançou "aceitas" = aceita + fechada + distratada; "fechadas" = só `fechada`. O negócio liga à proposta pelo `proposta_id` da fonte; sem ele, à última proposta aceita do atendimento; sem proposta aceita, conta em `negocios_sem_proposta`. `leads_com_proposta` é a fronteira ("N leads com proposta geraram M propostas").
- **Taxa de etapa = (entidades que alcançaram N e também N+1) / (entidades que alcançaram N).** Conjuntos aninhados, então nunca passa de 100% (provado por teste de propriedade sobre 400 mundos aleatórios); nula com zero na etapa.
- **Cortes atribuídos por etapa:** a linha X na etapa N = entidades cujo dono **da etapa N** é X; a taxa dela = quantas dessas seguiram. Etapa deduzida herda a atribuição do evento que a implicou; as etapas "leads" e "qualificados" sempre usam a do lead. Proposta em criada/aceita = atribuição do seu último evento; em fechada = a do negócio. Entidade com vários corretores conta em cada um (as linhas podem somar mais que o total). Dono desconhecido = "(sem informação)" (chave `sem_informacao`); dimensão que não se aplica à etapa (responsável nas etapas do lead) fica nula, não vira balde. Rótulos: `lead_sources.label`/`categoria`, `lead_corretores.nome`, `noctus_users.nome`.
- **Detalhamento por proposta:** `GET /api/assistant/valor/propostas?desde=&ate=&dimensao=&chave=&desfecho=` lista as propostas da coorte, uma a uma, com desfecho, datas (criada, aceita, recusada, fechado, distratado), corretores e responsável; `chave` filtra pela linha do corte (`sem_informacao` para o balde sem dono), `desfecho` pelo desfecho; até 500 itens.
- **Painel:** `/julia/painel` › "Funil de conversão": tabela "Etapas do lead (unidade: lead)", faixa de fronteira, tabela "Propostas (unidade: proposta)" com os desfechos, aviso enquanto o fechamento estiver indisponível; cada célula mostra o número e, entre parênteses, a taxa para a próxima etapa; ordenável pela taxa de qualquer etapa; clicar numa linha de propostas abre a lista daquela linha, filtrável por desfecho.
- Sem backfill: negócios anteriores à migration não têm evento, então a coorte só fica completa a partir da entrada em produção.

## Pendências

- O cartão "Valor do Assistente" está no Painel da Julia (`/julia/painel`), com seletor de período (7/30/90 dias); só admin da org enxerga (os demais veem um aviso).
- A ligação confirmação -> resultado é por lead, não por visita: um lead com duas visitas confirmadas e um resultado só resolve a mais antiga. Se isso pesar, o próximo passo é o CRM guardar o `julia_visitas.id` na visita (decisão de produto).
- **Ligação por lead:** resultados de visita e propostas são gravados mesmo sem lead (`atendimento_id` sempre presente), mas o funil e a taxa de comparecimento leem a coorte por lead: atendimento sem lead não aparece no funil, e confirmação da Julia de contato sem lead fica `pendente`. Ligar atendimentos sem lead a uma coorte é decisão de produto.
- **Fonte do negócio fechado:** `negocios_fechados` devolve `None` até o ciclo de vida do negócio (branch `feat/sw-negocio-fechamento-e-marcos`) ser ligado (`NOC-REMEDIATE[assistant-valor-fechamento-fonte]`).
- Qualificação da `pre_venda` (casos/atendimentos) não gera evento próprio nesta fatia: usa-se a qualificação da Julia.
