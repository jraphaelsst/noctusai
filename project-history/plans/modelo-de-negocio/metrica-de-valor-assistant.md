# Métrica de valor do Assistant (definições e eventos)

Decisão do dono, 2026-12-11. Para vender "operação gerenciada" e, depois, preço por resultado, o valor do Assistant (pré-venda de imobiliárias) é medido por três números gravados como eventos na hora em que acontecem, nunca reconstruídos do estado. Código: `products/social-wiring/backend/app/services/assistant_valor_service.py`. Tabela: `social_wiring.assistant_valor_eventos` (migration 420), append-only, só service role, `tier:org`, sem texto de mensagem, nome nem telefone.

## As três definições

1. **Lead qualificado (`lead_qualificado`).** Não há régua nova. É o instante em que a qualificação que o agents já calcula decide "qualificado" em `julia_envio_service.enviar_por_estagio`: o estágio calculado alcançou o `estagio_minimo` da regra da org (`gatilho = estagio_minimo`) ou o agents emitiu `lead_pronto` (estágio conclusivo, `gatilho = lead_pronto`). Um evento por contato, na primeira vez. Org sem regra de estágio só registra pelo `lead_pronto`.
2. **Visita confirmada (`visita_confirmada`).** Uma visita pré-agendada pela Julia (`julia_visitas`) que a imobiliária confirmou (`julia_visitas_service.confirmar`, status passa a `confirmada`). Pedido de visita não conta. Visita realizada (`pre_venda` `visita_feita`) é outro fato. Um evento por visita (remarcar e reconfirmar não cria segundo evento), com o início da visita em `agendada_para`.
3. **Tempo até a primeira resposta (`primeira_resposta`).** Da primeira mensagem recebida do lead (início do primeiro episódio do contato, `julia_interacoes.iniciada_at`) até a primeira resposta enviada, pela Julia (`por = agente`) ou por uma pessoa na caixa de entrada (`por = humano`). Só o primeiro episódio conta (lead que volta uma semana depois não gera nova "primeira resposta"); reengajamento não é resposta. Grava-se o par bruto (`inicio_em`, `ocorrido_em`) e os dois relógios:
   - `segundos_corridos`: tempo corrido.
   - `segundos_uteis`: só os segundos dentro do horário de atendimento da org (America/Sao_Paulo; janela e dias de `julia_reengajamento_config`, padrão 08:00-20:00 todos os dias; fechamento exclusivo). Fica nulo quando o horário não pode ser lido (declarado como ausente, nunca estimado).

   Uma linha por (contato, `por`); a "primeira resposta" do contato é a mais antiga das suas linhas (o relatório faz essa dobra).

## Onde os eventos nascem

| Evento | Ponto de disparo |
|---|---|
| `lead_qualificado` | `julia_envio_service.enviar_por_estagio`, quando `qualificado` é verdadeiro (mesmo ponto do sinal CAPI) |
| `visita_confirmada` | `julia_visitas_service.confirmar`, logo após a mudança de status |
| `primeira_resposta` | `julia_contatos_service.registrar_primeira_resposta`, quando o carimbo da coluna (`primeira_resposta_agente_at` / `_humana_at`) é gravado |

Escrita idempotente por `chave` (replay grava uma vez). O PostgREST é uma transação por chamada, então o evento vem logo depois da mudança de estado que registra; uma falha nunca desfaz a resposta/confirmação e levanta o alerta visível `supervisao_falha` (códigos `assistant_valor_*`). Sem backfill de produção.

## Leitura

`GET /api/assistant/valor/resumo?desde=&ate=&org_id=` (tier `org`): contagens e medianas por org numa janela (dias de São Paulo, inclusivos, padrão 30 dias, máximo 366). Admin da org, admin da plataforma ou chave de serviço da plataforma (esta exige `org_id`). Sem credencial: 401.

## Pendências

- Cartão no painel por org (frontend): sem lugar natural pronto; fica como follow-up.
- `visitas_confirmadas` mede confirmação, não comparecimento; comparecimento (`visita_feita`, `pre_venda`) é um segundo número a decidir.
- Qualificação da `pre_venda` (casos/atendimentos) não gera evento próprio nesta fatia: usa-se a qualificação da Julia.
