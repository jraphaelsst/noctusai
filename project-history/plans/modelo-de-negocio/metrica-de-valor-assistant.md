# Métrica de valor do Assistant (definições e eventos)

Decisão do dono, 2026-12-11. Para vender "operação gerenciada" e, depois, preço por resultado, o valor do Assistant (pré-venda de imobiliárias) é medido por números gravados como eventos na hora em que acontecem, nunca reconstruídos do estado. Código: `products/social-wiring/backend/app/services/assistant_valor_service.py`. Tabela: `social_wiring.assistant_valor_eventos` (migration 420), append-only, só service role, `tier:org`, sem texto de mensagem, nome nem telefone.

## As definições

1. **Lead qualificado (`lead_qualificado`).** Não há régua nova. É o instante em que a qualificação que o agents já calcula decide "qualificado" em `julia_envio_service.enviar_por_estagio`: o estágio calculado alcançou o `estagio_minimo` da regra da org (`gatilho = estagio_minimo`) ou o agents emitiu `lead_pronto` (estágio conclusivo, `gatilho = lead_pronto`). Um evento por contato, na primeira vez. Org sem regra de estágio só registra pelo `lead_pronto`.
2. **Visita confirmada (`visita_confirmada`).** Uma visita pré-agendada pela Julia (`julia_visitas`) que a imobiliária confirmou (`julia_visitas_service.confirmar`, status passa a `confirmada`). Pedido de visita não conta. Visita realizada (`pre_venda` `visita_feita`) é outro fato. Um evento por visita (remarcar e reconfirmar não cria segundo evento), com o início da visita em `agendada_para`.
3. **Tempo até a primeira resposta (`primeira_resposta`).** Da primeira mensagem recebida do lead (início do primeiro episódio do contato, `julia_interacoes.iniciada_at`) até a primeira resposta enviada, pela Julia (`por = agente`) ou por uma pessoa na caixa de entrada (`por = humano`). Só o primeiro episódio conta (lead que volta uma semana depois não gera nova "primeira resposta"); reengajamento não é resposta. Grava-se o par bruto (`inicio_em`, `ocorrido_em`) e os dois relógios:
   - `segundos_corridos`: tempo corrido.
   - `segundos_uteis`: só os segundos dentro do horário de atendimento da org (America/Sao_Paulo; janela e dias de `julia_reengajamento_config`, padrão 08:00-20:00 todos os dias; fechamento exclusivo). Fica nulo quando o horário não pode ser lido (declarado como ausente, nunca estimado).

   Uma linha por (contato, `por`); a "primeira resposta" do contato é a mais antiga das suas linhas (o relatório faz essa dobra).

4. **Resultado da visita (`visita_realizada` / `visita_nao_realizada`).** Decisão do dono, 2026-12-11: acompanhar quantas visitas foram confirmadas **e** quantas de fato aconteceram (indicador-chave, no painel). O resultado vem da visita do CRM (`visitas`, a que o corretor responde no feedback do roteiro): `realizada` gera `visita_realizada`; `cancelada` e `nao_compareceu` geram `visita_nao_realizada` com `nao_realizada_motivo` (enum fechado da migration 219 como ficou desde a 338: `cliente_nao_compareceu`, `cliente_desistiu`, `imovel_indisponivel`, `outro`; `nao_compareceu` vira `cliente_nao_compareceu`). `reagendada` não é resultado (a visita se move; a nova tem o seu). Um resultado por visita: o primeiro gravado vale, correção posterior não é segundo evento. Atendimento sem lead não grava (não há como ligar à confirmação).

   **Taxa de comparecimento** (`taxa_comparecimento = realizadas / confirmadas`). Coorte: as visitas **confirmadas no período** e o que aconteceu com elas, mesmo que o resultado venha depois do fim do período. As duas tabelas (`julia_visitas` e `visitas`) não se referenciam, então a ligação é por `lead_id`: cada confirmação (da mais antiga para a mais nova) é resolvida pelo primeiro resultado ainda não usado do mesmo lead, igual ou posterior à confirmação. Sem resultado ainda, ou confirmação cujo contato não tem lead = `pendente` (conta no denominador, não no numerador). Sem confirmações no período a taxa é nula (traço, nunca zero inventado). Além da coorte, `visitas_desfechos_no_periodo` conta os resultados gravados no próprio período, de qualquer confirmação, com os não realizados por motivo.

5. **Etapas do negócio (`proposta_criada` / `proposta_aceita` / `proposta_recusada` / `fechamento`).** Decisão do dono, 2026-12-11: as **taxas de conversão do funil** são indicador-chave, cortadas por proposta, corretor, portal (origem) e mais (imóvel, responsável). Por isso as etapas depois da visita também são fatos datados, não leitura de estado: um evento por proposta e tipo; um `fechamento` por atendimento (a primeira entrada vale; arrastar o card para fora e de volta não é segundo fechamento). `fechamento` = o atendimento **entrou** numa etapa do funil com papel `final` (hoje `fechado`). Atendimento sem lead não grava.

## Onde os eventos nascem

| Evento | Ponto de disparo |
|---|---|
| `lead_qualificado` | `julia_envio_service.enviar_por_estagio`, quando `qualificado` é verdadeiro (mesmo ponto do sinal CAPI) |
| `visita_confirmada` | `julia_visitas_service.confirmar`, logo após a mudança de status |
| `visita_realizada` / `visita_nao_realizada` | `roteiros_feedback_service.responder` e `roteiros_service.atualizar_visita`, quando o status da visita deixa `pendente` |
| `proposta_criada` / `proposta_recusada` | `propostas.service.criar` / `.recusar`, logo após a gravação |
| `proposta_aceita` | `propostas.aceite.aceitar`, depois que o passo `status` gravou a aceitação |
| `fechamento` | `POST /api/atendimentos/{id}/mover-etapa` (funil), quando o card muda para uma etapa com papel `final` |
| `primeira_resposta` | `julia_contatos_service.registrar_primeira_resposta`, quando o carimbo da coluna (`primeira_resposta_agente_at` / `_humana_at`) é gravado |

Escrita idempotente por `chave` (replay grava uma vez). O PostgREST é uma transação por chamada, então o evento vem logo depois da mudança de estado que registra; uma falha nunca desfaz a resposta/confirmação e levanta o alerta visível `supervisao_falha` (códigos `assistant_valor_*`). Sem backfill de produção.

## Leitura

`GET /api/assistant/valor/resumo?desde=&ate=&org_id=` (tier `org`): contagens, medianas e o resultado das visitas (`visitas_resultado`: confirmadas, realizadas, não realizadas por motivo, pendentes, taxa de comparecimento) por org numa janela (dias de São Paulo, inclusivos, padrão 30 dias, máximo 366). Admin da org, admin da plataforma ou chave de serviço da plataforma (esta exige `org_id`). Sem credencial: 401.

### Funil de conversão

`GET /api/assistant/valor/funil?desde=&ate=&dimensao=origem|categoria_origem|corretor|responsavel|imovel|nenhuma` (tier `org`, mesma autenticação/janela do resumo; `dimensao` inválida = 422). Devolve `total` e uma linha por valor da dimensão, com os rótulos resolvidos (`lead_sources.label`/`categoria`, `lead_corretores.nome`, `noctus_users.nome`; sem valor = "(sem informação)").

- **Coorte:** os leads cuja `leads.data_entrada` cai no período (dias de São Paulo). Cada etapa conta os **leads distintos** da coorte que a alcançaram **em qualquer data** (um fechamento depois do fim do período ainda conta para o lead que entrou nele).
- **Etapas:** leads, qualificados, visitas confirmadas, visitas realizadas, propostas (criadas), propostas aceitas, fechamentos. Além disso `propostas_total` (propostas criadas, não leads) e `propostas_recusadas` (leads com proposta recusada).
- **Taxas:** `alcançou(etapa) / alcançou(etapa anterior)` (qualificação, confirmação, comparecimento, proposta, aceite, fechamento) e `lead_fechamento`; nula (nunca zero inventado) com denominador 0. São razões de contagens alcançadas, não subconjuntos estritos (um lead pode ter visita sem qualificação registrada), então uma taxa pode passar de 100%.
- **Dimensões:** origem, corretor e imóvel vêm da linha do lead (`origem_id`, `corretor_id`, `codigo_imovel`); `responsavel` vem da primeira visita confirmada do lead (sem visita = "(sem informação)"). "Por proposta" = as etapas de proposta (criada → aceita → fechamento, mais as recusadas) em todos os cortes; o `proposta_id` fica em cada evento para um detalhamento por proposta futuro.
- **Painel:** `/julia/painel` › "Funil de conversão" ao lado do cartão de valor, com o mesmo seletor de período, seletor de dimensão e tabela ordenável por qualquer taxa.
- Sem backfill: negócios anteriores à migration não têm evento, então a coorte só fica completa a partir da entrada em produção.

## Pendências

- O cartão "Valor do Assistente" está no Painel da Julia (`/julia/painel`), com seletor de período (7/30/90 dias); só admin da org enxerga (os demais veem um aviso).
- A ligação confirmação -> resultado é por lead, não por visita: um lead com duas visitas confirmadas e um resultado só resolve a mais antiga. Se isso pesar, o próximo passo é o CRM guardar o `julia_visitas.id` na visita (decisão de produto).
- **Dimensões (cortes das taxas de conversão):** todo evento grava, quando conhecidos (nulos quando não), `origem_id` (`leads.origem_id`, portal/origem), `corretor_id` (`leads.corretor_id`), `responsavel_user_id` (`julia_visitas.responsavel_user_id`, só `visita_confirmada`), `imovel_codigo` (da visita, senão `leads.codigo_imovel`) e `proposta_id` (proposta viva da visita, só nos resultados). O detalhamento por dimensão é o funil acima.
- Qualificação da `pre_venda` (casos/atendimentos) não gera evento próprio nesta fatia: usa-se a qualificação da Julia.
